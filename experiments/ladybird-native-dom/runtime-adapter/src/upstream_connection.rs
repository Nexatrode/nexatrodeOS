// SPDX-License-Identifier: BSD-2-Clause

//! Typed Ladybird synchronous IPC over the statically mapped Microkit call
//! primitive. This is deliberately limited to messages without OS-handle
//! attachments; those must use a separately reviewed shared-region protocol.

use alloc::vec;

use crate::wire::{
    Decode, Decoder, EncodeError, EndpointMessage, SyncMessage, decode_message_header,
};
use ladybird_nexatrode_runtime_adapter::bounded_ipc::{CallError, Client, MAX_PAYLOAD};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum UpstreamCallError {
    Encode,
    AttachmentsUnsupported,
    Transport(CallError),
    InvalidResponse,
}

/// One thread-affine endpoint connection. `Client` enforces the Microkit
/// sequence/state protocol; this layer preserves Ladybird's typed message
/// header and response decoding contract.
pub struct MicrokitConnection<'a> {
    client: Client<'a>,
}

impl<'a> MicrokitConnection<'a> {
    pub fn new(client: Client<'a>) -> Self {
        Self { client }
    }

    pub fn send_sync<M: SyncMessage>(
        &mut self,
        request: M,
    ) -> Result<M::Response, UpstreamCallError> {
        let (request_bytes, attachments) = match request.encode_message_bounded(MAX_PAYLOAD, 0) {
            Ok(encoded) => encoded,
            Err(EncodeError::SizeTooLarge(_)) => {
                return Err(UpstreamCallError::Transport(CallError::RequestTooLarge));
            }
            Err(EncodeError::TooManyAttachments(_)) => {
                return Err(UpstreamCallError::AttachmentsUnsupported);
            }
            Err(_) => return Err(UpstreamCallError::Encode),
        };
        if !attachments.is_empty() {
            return Err(UpstreamCallError::AttachmentsUnsupported);
        }
        if request_bytes.len() > MAX_PAYLOAD {
            return Err(UpstreamCallError::Transport(CallError::RequestTooLarge));
        }

        let mut response_bytes = vec![0; MAX_PAYLOAD];
        let response_length = self
            .client
            .call(&request_bytes, &mut response_bytes)
            .map_err(UpstreamCallError::Transport)?;
        decode_response::<M::Response>(&response_bytes[..response_length])
    }
}

fn decode_response<R: EndpointMessage + Decode>(bytes: &[u8]) -> Result<R, UpstreamCallError> {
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
