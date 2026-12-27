#![no_std]
#![no_main]

extern crate alloc;

#[path = "protocol.rs"]
mod protocol;

use ladybird_nexatrode_runtime_adapter::async_mailbox::{
    AsyncPoster, PopError, SharedAsyncMailbox,
};
use ladybird_nexatrode_runtime_adapter::bounded_ipc::{
    CallError, MAX_PAYLOAD, SharedCall, serve_one,
};
use libipc_rust::microkit_async_poster::MicrokitAsyncPoster;
use libipc_rust::wire::{Decoder, EndpointMessage, MessageHeader};
use protocol::{AsyncPing, Ping, Pong};
use sel4_microkit::{
    Channel, ChannelSet, Handler, Infallible, MessageInfo, debug_println, memory_region_symbol,
    protection_domain,
};

const HEAP_BYTES: usize = 0x20_0000;

#[global_allocator]
static HEAP: sel4_dlmalloc::DeferredStaticDlmalloc<sel4_microkit::_private::heap::RawOneShotMutex> =
    sel4_dlmalloc::DeferredStaticDlmalloc::new();

struct ServerPd {
    shared: core::ptr::NonNull<SharedCall>,
    mailbox: core::ptr::NonNull<SharedAsyncMailbox>,
    reply_mailbox: core::ptr::NonNull<SharedAsyncMailbox>,
}

#[protection_domain]
fn init() -> ServerPd {
    let heap = memory_region_symbol!(ladybird_server_heap: *mut u8);
    HEAP.set_bounds(sel4_dlmalloc::StaticHeapBounds::new(
        heap.as_ptr(),
        HEAP_BYTES,
    ))
    .unwrap();
    debug_println!("LADYBIRDIPC|SERVER|READY");
    ServerPd {
        shared: memory_region_symbol!(ladybird_ipc_shared: *mut SharedCall),
        mailbox: memory_region_symbol!(ladybird_async_mailbox: *mut SharedAsyncMailbox),
        reply_mailbox: memory_region_symbol!(ladybird_async_reply_mailbox: *mut SharedAsyncMailbox),
    }
}

impl Handler for ServerPd {
    type Error = Infallible;

    fn notified(&mut self, channels: ChannelSet) -> Result<(), Self::Error> {
        if !channels.contains(Channel::new(1)) {
            debug_println!("LADYBIRDIPC|FAIL|wrong-notification-channel");
            return Ok(());
        }
        let mailbox = unsafe { self.mailbox.as_ref() };
        let reply_mailbox = unsafe { self.reply_mailbox.as_ref() };
        let poster = MicrokitAsyncPoster::new(AsyncPoster::new(Channel::new(1), reply_mailbox));
        let mut bytes = [0u8; MAX_PAYLOAD];
        loop {
            let length = match mailbox.pop(&mut bytes) {
                Ok(Some(length)) => length,
                Ok(None) => break,
                Err(PopError::OutputTooSmall) => {
                    debug_println!("LADYBIRDIPC|FAIL|async-payload-too-large");
                    continue;
                }
            };
            let mut decoder = Decoder::new(&bytes[..length], core::iter::empty());
            let header = match decoder.decode::<MessageHeader>() {
                Ok(header) => header,
                Err(_) => {
                    debug_println!("LADYBIRDIPC|FAIL|async-header-decode");
                    continue;
                }
            };
            if header.endpoint_magic != AsyncPing::ENDPOINT_MAGIC || header.request_id == 0 {
                debug_println!("LADYBIRDIPC|FAIL|async-header-invalid");
                continue;
            }
            if header.message_id == libipc_rust::wire::CANCELLED_REQUEST_MESSAGE_ID {
                if decoder.is_at_end() {
                    debug_println!("LADYBIRDIPC|PASS|async-cancel-notice-received");
                } else {
                    debug_println!("LADYBIRDIPC|FAIL|async-cancel-body");
                }
                continue;
            }
            if header.message_id != AsyncPing::MESSAGE_ID {
                debug_println!("LADYBIRDIPC|FAIL|async-message-id");
                continue;
            }
            let message = match decoder.decode::<AsyncPing>() {
                Ok(message) if decoder.is_at_end() => message,
                _ => {
                    debug_println!("LADYBIRDIPC|FAIL|typed-async-decode");
                    continue;
                }
            };
            debug_println!("LADYBIRDIPC|PASS|typed-async-delivery");
            match poster.post_response(
                header.request_id,
                Pong {
                    nonce: message.nonce,
                    value: message.nonce.wrapping_add(1),
                },
            ) {
                Ok(()) => debug_println!("LADYBIRDIPC|PASS|typed-async-reply-posted"),
                Err(_) => debug_println!("LADYBIRDIPC|FAIL|typed-async-reply-post"),
            }
        }
        Ok(())
    }

    fn protected(
        &mut self,
        channel: Channel,
        request: MessageInfo,
    ) -> Result<MessageInfo, Self::Error> {
        if channel != Channel::new(0) {
            debug_println!("LADYBIRDIPC|FAIL|wrong-channel");
            return Ok(MessageInfo::new(0, 0));
        }
        let shared = unsafe { self.shared.as_mut() };
        let reply = serve_one(shared, request, |bytes, output| {
            let mut decoder = Decoder::new(bytes, core::iter::empty());
            let header = decoder.decode::<MessageHeader>().map_err(|_| 1u32)?;
            if header.endpoint_magic != Ping::ENDPOINT_MAGIC
                || header.message_id != Ping::MESSAGE_ID
            {
                return Err(CallError::ProtocolMismatch as u32);
            }
            let ping = decoder.decode::<Ping>().map_err(|_| 1u32)?;
            if !decoder.is_at_end() {
                return Err(CallError::ProtocolMismatch as u32);
            }
            let encoded = Pong {
                nonce: ping.nonce,
                value: ping.nonce.wrapping_add(1),
            }
            .encode_message_bounded(MAX_PAYLOAD, 0)
            .map_err(|_| 2u32)?;
            let (bytes, attachments) = encoded;
            if !attachments.is_empty() || bytes.len() > output.len() {
                return Err(CallError::ReplyTooLarge as u32);
            }
            output[..bytes.len()].copy_from_slice(&bytes);
            Ok(bytes.len())
        });
        debug_println!("LADYBIRDIPC|SERVER|REPLIED");
        Ok(reply)
    }
}
