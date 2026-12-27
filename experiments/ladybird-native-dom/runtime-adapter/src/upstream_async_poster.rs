// SPDX-License-Identifier: BSD-2-Clause

//! Bounded async request/response support for upstream Ladybird typed messages.

use alloc::boxed::Box;
use alloc::vec::Vec;
use core::sync::atomic::{AtomicU64, Ordering};

use crate::wire::{
    AsyncMessage, Decode, Decoder, EncodeError, Encoder, EndpointMessage, MessageHeader,
    decode_message_header, set_request_id,
};
use crate::microkit_connection::UpstreamCallError;
use ladybird_nexatrode_runtime_adapter::async_mailbox::{AsyncPoster, MailboxError};
use ladybird_nexatrode_runtime_adapter::bounded_ipc::MAX_PAYLOAD;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum UpstreamPostError {
    Encode,
    AttachmentsUnsupported,
    PayloadTooLarge,
    MailboxFull,
    InvalidRequestId,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AsyncConnectionError {
    PendingTableFull,
    CancelledTableFull,
    Transport(UpstreamPostError),
    InvalidResponse,
    ResponseBufferTooSmall,
}

type ResponseCallback = Box<dyn FnOnce(&[u8])>;

struct PendingCall {
    request_id: u64,
    endpoint_magic: u32,
    callback: ResponseCallback,
}

const MAX_PENDING_CALLS: usize = 16;
const MAX_CANCELLED_CALLS: usize = 64;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum DispatchResult {
    NoMessage,
    ResponseDispatched,
    CancelledResponseDiscarded,
}

/// A thread-affine post endpoint. Upstream messages and their reply types stay
/// owned by Ladybird; this transports the bounded typed wire envelope only.
pub struct MicrokitAsyncPoster<'a> {
    poster: AsyncPoster<'a>,
    next_request_id: AtomicU64,
}

impl<'a> MicrokitAsyncPoster<'a> {
    pub const fn new(poster: AsyncPoster<'a>) -> Self {
        Self {
            poster,
            next_request_id: AtomicU64::new(1),
        }
    }

    /// Posts one upstream async request and returns its nonzero correlation ID.
    pub fn post<M: AsyncMessage>(&self, request: M) -> Result<u64, UpstreamPostError> {
        let request_id = self.allocate_request_id();
        let (mut bytes, attachments) = request
            .encode_message_bounded(MAX_PAYLOAD, 0)
            .map_err(|error| match error {
                EncodeError::SizeTooLarge(_) => UpstreamPostError::PayloadTooLarge,
                EncodeError::TooManyAttachments(_) => UpstreamPostError::AttachmentsUnsupported,
                _ => UpstreamPostError::Encode,
            })?;
        if !attachments.is_empty() {
            return Err(UpstreamPostError::AttachmentsUnsupported);
        }
        set_request_id(&mut bytes, request_id);
        self.poster.post(&bytes).map_err(|error| match error {
            MailboxError::PayloadTooLarge => UpstreamPostError::PayloadTooLarge,
            MailboxError::Full => UpstreamPostError::MailboxFull,
        })?;
        Ok(request_id)
    }

    /// Posts an upstream response carrying the request ID of the incoming call.
    pub fn post_response<M: EndpointMessage>(
        &self,
        request_id: u64,
        response: M,
    ) -> Result<(), UpstreamPostError> {
        if request_id == 0 {
            return Err(UpstreamPostError::InvalidRequestId);
        }
        let (mut bytes, attachments) = response
            .encode_message_bounded(MAX_PAYLOAD, 0)
            .map_err(|error| match error {
                EncodeError::SizeTooLarge(_) => UpstreamPostError::PayloadTooLarge,
                EncodeError::TooManyAttachments(_) => UpstreamPostError::AttachmentsUnsupported,
                _ => UpstreamPostError::Encode,
            })?;
        if !attachments.is_empty() {
            return Err(UpstreamPostError::AttachmentsUnsupported);
        }
        set_request_id(&mut bytes, request_id);
        self.poster.post(&bytes).map_err(|error| match error {
            MailboxError::PayloadTooLarge => UpstreamPostError::PayloadTooLarge,
            MailboxError::Full => UpstreamPostError::MailboxFull,
        })
    }

    /// Posts upstream's request-cancel control header for a pending request.
    pub fn post_cancellation(
        &self,
        endpoint_magic: u32,
        request_id: u64,
    ) -> Result<(), UpstreamPostError> {
        if request_id == 0 {
            return Err(UpstreamPostError::InvalidRequestId);
        }
        let header = MessageHeader {
            endpoint_magic,
            message_id: crate::wire::CANCELLED_REQUEST_MESSAGE_ID,
            request_id,
        };
        let mut encoder = Encoder::with_bytes(Vec::with_capacity(MessageHeader::SIZE));
        encoder.encode(&header).map_err(|_| UpstreamPostError::Encode)?;
        let (bytes, attachments) = encoder.finish();
        if !attachments.is_empty() {
            return Err(UpstreamPostError::AttachmentsUnsupported);
        }
        self.poster.post(&bytes).map_err(|error| match error {
            MailboxError::PayloadTooLarge => UpstreamPostError::PayloadTooLarge,
            MailboxError::Full => UpstreamPostError::MailboxFull,
        })
    }

    fn allocate_request_id(&self) -> u64 {
        loop {
            let current = self.next_request_id.load(Ordering::Relaxed);
            let next = if current == u64::MAX { 1 } else { current + 1 };
            if self
                .next_request_id
                .compare_exchange_weak(current, next, Ordering::Relaxed, Ordering::Relaxed)
                .is_ok()
            {
                return current;
            }
        }
    }
}

/// Event-loop-affine async calls and response dispatch over two bounded
/// mailboxes. Callbacks run only when `dispatch_one` is called by the owning
/// protection domain; no worker thread or hidden executor is created.
pub struct MicrokitAsyncConnection<'a> {
    poster: MicrokitAsyncPoster<'a>,
    responses: &'a ladybird_nexatrode_runtime_adapter::async_mailbox::SharedAsyncMailbox,
    pending: [Option<PendingCall>; MAX_PENDING_CALLS],
    cancelled: [u64; MAX_CANCELLED_CALLS],
}

impl<'a> MicrokitAsyncConnection<'a> {
    pub fn new(
        poster: AsyncPoster<'a>,
        responses: &'a ladybird_nexatrode_runtime_adapter::async_mailbox::SharedAsyncMailbox,
    ) -> Self {
        Self {
            poster: MicrokitAsyncPoster::new(poster),
            responses,
            pending: core::array::from_fn(|_| None),
            cancelled: [0; MAX_CANCELLED_CALLS],
        }
    }

    pub fn call<M: AsyncMessage + 'static>(
        &mut self,
        request: M,
        on_response: impl FnOnce(Result<M::Response, UpstreamCallError>) + 'static,
    ) -> Result<u64, AsyncConnectionError> {
        let slot = self
            .pending
            .iter()
            .position(Option::is_none)
            .ok_or(AsyncConnectionError::PendingTableFull)?;
        let endpoint_magic = M::ENDPOINT_MAGIC;
        let request_id = self
            .poster
            .post(request)
            .map_err(AsyncConnectionError::Transport)?;
        self.pending[slot] = Some(PendingCall {
            request_id,
            endpoint_magic,
            callback: Box::new(move |bytes| {
                on_response(decode_async_response::<M::Response>(bytes, request_id));
            }),
        });
        Ok(request_id)
    }

    /// Poll and dispatch one response. Notifications may coalesce, so callers
    /// should repeat until this returns `NoMessage`.
    pub fn dispatch_one(&mut self) -> Result<DispatchResult, AsyncConnectionError> {
        let mut bytes = [0u8; MAX_PAYLOAD];
        let length = match self.responses.pop(&mut bytes) {
            Ok(Some(length)) => length,
            Ok(None) => return Ok(DispatchResult::NoMessage),
            Err(_) => return Err(AsyncConnectionError::ResponseBufferTooSmall),
        };
        let message = &bytes[..length];
        let header = MessageHeader::read(message).ok_or(AsyncConnectionError::InvalidResponse)?;
        if header.request_id == 0 {
            return Err(AsyncConnectionError::InvalidResponse);
        }
        let Some(slot) = self
            .pending
            .iter()
            .position(|pending| pending.as_ref().is_some_and(|call| call.request_id == header.request_id))
        else {
            if let Some(cancelled) = self.cancelled.iter_mut().find(|id| **id == header.request_id) {
                *cancelled = 0;
                return Ok(DispatchResult::CancelledResponseDiscarded);
            }
            return Err(AsyncConnectionError::InvalidResponse);
        };
        let pending = self.pending[slot]
            .take()
            .ok_or(AsyncConnectionError::InvalidResponse)?;
        (pending.callback)(message);
        Ok(DispatchResult::ResponseDispatched)
    }

    /// Drop a local callback and notify the peer using Ladybird's cancellation
    /// message ID. A late response is then consumed and discarded by its ID.
    pub fn cancel(&mut self, request_id: u64) -> Result<bool, AsyncConnectionError> {
        let Some(slot) = self
            .pending
            .iter()
            .position(|pending| pending.as_ref().is_some_and(|call| call.request_id == request_id))
        else {
            return Ok(false);
        };

        // Never overwrite an outstanding cancellation tombstone. If the
        // remote side has not answered older canceled requests, losing their
        // IDs would turn a valid late response into a protocol error. Find a
        // free slot before sending anything so a full table leaves the call
        // untouched and retryable.
        let cancelled_slot = self
            .cancelled
            .iter()
            .position(|id| *id == 0)
            .ok_or(AsyncConnectionError::CancelledTableFull)?;
        let endpoint_magic = self.pending[slot]
            .as_ref()
            .ok_or(AsyncConnectionError::InvalidResponse)?
            .endpoint_magic;
        self.poster
            .post_cancellation(endpoint_magic, request_id)
            .map_err(AsyncConnectionError::Transport)?;
        self.pending[slot]
            .take()
            .ok_or(AsyncConnectionError::InvalidResponse)?;
        self.cancelled[cancelled_slot] = request_id;
        Ok(true)
    }

    pub fn pending_count(&self) -> usize {
        self.pending.iter().filter(|pending| pending.is_some()).count()
    }
}

fn decode_async_response<R: EndpointMessage + Decode>(
    bytes: &[u8],
    expected_request_id: u64,
) -> Result<R, UpstreamCallError> {
    let header = MessageHeader::read(bytes).ok_or(UpstreamCallError::InvalidResponse)?;
    if header.request_id != expected_request_id {
        return Err(UpstreamCallError::InvalidResponse);
    }
    let mut decoder = Decoder::new(bytes, core::iter::empty());
    let (endpoint_magic, message_id) =
        decode_message_header(&mut decoder).map_err(|_| UpstreamCallError::InvalidResponse)?;
    if endpoint_magic != R::ENDPOINT_MAGIC || message_id != R::MESSAGE_ID {
        return Err(UpstreamCallError::InvalidResponse);
    }
    let response = decoder
        .decode()
        .map_err(|_| UpstreamCallError::InvalidResponse)?;
    if !decoder.is_at_end() {
        return Err(UpstreamCallError::InvalidResponse);
    }
    Ok(response)
}
