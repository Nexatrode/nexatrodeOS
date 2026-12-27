// SPDX-License-Identifier: BSD-2-Clause

//! Bounded one-peer request/reply transport for statically declared Microkit
//! channels. It carries bytes only; capabilities and image/font backing stores
//! require separate, statically mapped regions and are intentionally rejected
//! at the Ladybird adapter boundary.

use core::sync::atomic::{AtomicU32, Ordering};

use sel4_microkit::{get_mr, set_mr, Channel, MessageInfo};

pub const MAGIC: u32 = 0x3143_5049; // "IPC1"
pub const MAX_PAYLOAD: usize = 16 * 1024;
pub const MICROKIT_PAGE_SIZE: usize = 4096;
pub const REQUEST_LABEL: u64 = 0x510;
pub const REPLY_LABEL: u64 = 0x511;

const IDLE: u32 = 0;
const REQUEST_READY: u32 = 1;
const REPLY_READY: u32 = 2;

/// One statically mapped client/server shared region. Microkit setup must map the
/// same region into exactly the intended two protection domains. The protected
/// call serializes access; the state word publishes payload and metadata.
#[repr(C)]
pub struct SharedCall {
    magic: u32,
    sequence: AtomicU32,
    state: AtomicU32,
    request_length: u32,
    reply_length: u32,
    status: u32,
    request: [u8; MAX_PAYLOAD],
    reply: [u8; MAX_PAYLOAD],
}

/// Page-aligned region size required by one `SharedCall` mapping.
pub const SHARED_REGION_BYTES: usize =
    (core::mem::size_of::<SharedCall>() + MICROKIT_PAGE_SIZE - 1) & !(MICROKIT_PAGE_SIZE - 1);

impl SharedCall {
    pub const fn new() -> Self {
        Self {
            magic: MAGIC,
            sequence: AtomicU32::new(0),
            state: AtomicU32::new(IDLE),
            request_length: 0,
            reply_length: 0,
            status: 0,
            request: [0; MAX_PAYLOAD],
            reply: [0; MAX_PAYLOAD],
        }
    }
}

impl Default for SharedCall {
    fn default() -> Self {
        Self::new()
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u32)]
pub enum CallError {
    BadSharedRegion = 1,
    RequestTooLarge = 2,
    ReplyTooLarge = 3,
    PeerRejected = 4,
    ProtocolMismatch = 5,
    ReplyBufferTooSmall = 6,
}

pub struct Client<'a> {
    channel: Channel,
    shared: &'a mut SharedCall,
    next_sequence: u32,
}

impl<'a> Client<'a> {
    /// `shared` must be this PD's mapping of a region shared only with the
    /// channel peer. The peer must run `serve_one` for each protected call.
    pub fn new(channel: Channel, shared: &'a mut SharedCall) -> Result<Self, CallError> {
        if shared.magic != MAGIC {
            return Err(CallError::BadSharedRegion);
        }
        Ok(Self {
            channel,
            shared,
            next_sequence: 0,
        })
    }

    /// Make one synchronous bounded request. No attachment count is accepted,
    /// so the transport cannot accidentally imply arbitrary capability passing.
    pub fn call(&mut self, request: &[u8], reply_out: &mut [u8]) -> Result<usize, CallError> {
        if request.len() > MAX_PAYLOAD {
            return Err(CallError::RequestTooLarge);
        }
        let result = self.call_inner(request, reply_out);
        self.shared.request.fill(0);
        self.shared.reply.fill(0);
        self.shared.request_length = 0;
        self.shared.reply_length = 0;
        self.shared.status = 0;
        self.shared.state.store(IDLE, Ordering::Release);
        result
    }

    fn call_inner(&mut self, request: &[u8], reply_out: &mut [u8]) -> Result<usize, CallError> {
        self.next_sequence = self.next_sequence.wrapping_add(1);
        if self.next_sequence == 0 {
            self.next_sequence = 1;
        }
        let sequence = self.next_sequence;
        let shared = &mut *self.shared;
        shared.state.store(IDLE, Ordering::Relaxed);
        shared.request[..request.len()].copy_from_slice(request);
        shared.request_length = request.len() as u32;
        shared.reply_length = 0;
        shared.status = 0;
        shared.sequence.store(sequence, Ordering::Release);
        shared.state.store(REQUEST_READY, Ordering::Release);

        set_mr(0, sequence as u64);
        set_mr(1, request.len() as u64);
        let result = self.channel.pp_call(MessageInfo::new(REQUEST_LABEL, 2));
        if result.label() != REPLY_LABEL || result.count() != 3 {
            return Err(CallError::ProtocolMismatch);
        }
        let returned_sequence = get_mr(0) as u32;
        let status = get_mr(1) as u32;
        let reply_length = get_mr(2) as usize;
        if returned_sequence != sequence
            || shared.sequence.load(Ordering::Acquire) != sequence
            || shared.state.load(Ordering::Acquire) != REPLY_READY
        {
            return Err(CallError::ProtocolMismatch);
        }
        if status != 0 || shared.status != 0 {
            return Err(CallError::PeerRejected);
        }
        if reply_length > MAX_PAYLOAD {
            return Err(CallError::ReplyTooLarge);
        }
        if reply_length != shared.reply_length as usize || reply_length > reply_out.len() {
            return Err(CallError::ReplyBufferTooSmall);
        }
        reply_out[..reply_length].copy_from_slice(&shared.reply[..reply_length]);
        Ok(reply_length)
    }
}

/// Serve one request inside the protection domain receiving the protected
/// call. `handle` writes into the bounded reply buffer and returns its length.
/// A nonzero handler status is returned to the client as `PeerRejected`.
pub fn serve_one(
    shared: &mut SharedCall,
    request_info: MessageInfo,
    mut handle: impl FnMut(&[u8], &mut [u8]) -> Result<usize, u32>,
) -> MessageInfo {
    if request_info.label() != REQUEST_LABEL || request_info.count() != 2 {
        set_mr(0, get_mr(0));
        set_mr(1, CallError::ProtocolMismatch as u64);
        set_mr(2, 0);
        return MessageInfo::new(REPLY_LABEL, 3);
    }
    let sequence = get_mr(0) as u32;
    let declared_length = get_mr(1) as usize;
    if shared.magic != MAGIC
        || sequence == 0
        || shared.sequence.load(Ordering::Acquire) != sequence
        || shared.state.load(Ordering::Acquire) != REQUEST_READY
        || declared_length > MAX_PAYLOAD
        || shared.request_length as usize != declared_length
    {
        set_mr(0, sequence as u64);
        set_mr(1, CallError::ProtocolMismatch as u64);
        set_mr(2, 0);
        return MessageInfo::new(REPLY_LABEL, 3);
    }

    let request_length = declared_length;
    let (status, reply_length) =
        match handle(&shared.request[..request_length], &mut shared.reply[..]) {
            Ok(length) if length <= MAX_PAYLOAD => (0, length),
            Ok(_) => (CallError::ReplyTooLarge as u32, 0),
            Err(status) => (status.max(1), 0),
        };
    shared.status = status;
    shared.reply_length = reply_length as u32;
    shared.state.store(REPLY_READY, Ordering::Release);

    set_mr(0, sequence as u64);
    set_mr(1, status as u64);
    set_mr(2, reply_length as u64);
    MessageInfo::new(REPLY_LABEL, 3)
}
