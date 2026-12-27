#![no_std]
#![no_main]

extern crate alloc;

#[path = "protocol.rs"]
mod protocol;

use ladybird_nexatrode_runtime_adapter::async_mailbox::{
    AsyncPoster, MAILBOX_CAPACITY, MailboxError, PopError, SharedAsyncMailbox,
};
use ladybird_nexatrode_runtime_adapter::bounded_ipc::{CallError, Client, MAX_PAYLOAD, SharedCall};
use libipc_rust::attachment::Attachment;
use libipc_rust::microkit_async_poster::{
    AsyncConnectionError, DispatchResult, MicrokitAsyncConnection, UpstreamPostError,
};
use libipc_rust::microkit_connection::{MicrokitConnection, UpstreamCallError};
use libipc_rust::wire::File;
use protocol::{AsyncPing, AttachedPing, LargePing, Ping};
use sel4_microkit::{
    Channel, ChannelSet, Handler, Infallible, MessageInfo, debug_println, memory_region_symbol,
    protection_domain,
};

const HEAP_BYTES: usize = 0x20_0000;

#[global_allocator]
static HEAP: sel4_dlmalloc::DeferredStaticDlmalloc<sel4_microkit::_private::heap::RawOneShotMutex> =
    sel4_dlmalloc::DeferredStaticDlmalloc::new();

struct ClientPd {
    async_connection: Option<MicrokitAsyncConnection<'static>>,
}

#[protection_domain]
fn init() -> ClientPd {
    let heap = memory_region_symbol!(ladybird_client_heap: *mut u8);
    HEAP.set_bounds(sel4_dlmalloc::StaticHeapBounds::new(
        heap.as_ptr(),
        HEAP_BYTES,
    ))
    .unwrap();

    let mut shared_ptr = memory_region_symbol!(ladybird_ipc_shared: *mut SharedCall);
    let shared = unsafe { shared_ptr.as_mut() };
    unsafe { core::ptr::write(shared, SharedCall::new()) };
    let mailbox_ptr = memory_region_symbol!(ladybird_async_mailbox: *mut SharedAsyncMailbox);
    // The shared region starts zeroed by the loader, but each ring slot needs
    // its sequence initialized to its index before either PD touches it.
    unsafe { mailbox_ptr.as_ptr().write(SharedAsyncMailbox::new()) };
    let mailbox = unsafe { mailbox_ptr.as_ref() };
    let reply_mailbox_ptr =
        memory_region_symbol!(ladybird_async_reply_mailbox: *mut SharedAsyncMailbox);
    unsafe { reply_mailbox_ptr.as_ptr().write(SharedAsyncMailbox::new()) };
    let reply_mailbox = unsafe { reply_mailbox_ptr.as_ref() };
    let mut async_connection =
        MicrokitAsyncConnection::new(AsyncPoster::new(Channel::new(1), mailbox), reply_mailbox);
    let transport = match Client::new(Channel::new(0), shared) {
        Ok(client) => client,
        Err(_) => {
            debug_println!("LADYBIRDIPC|FAIL|client-init");
            return ClientPd {
                async_connection: Some(async_connection),
            };
        }
    };
    let mut connection = MicrokitConnection::new(transport);
    match connection.send_sync(Ping { nonce: 0x4e58_2026 }) {
        Ok(reply) if reply.nonce == 0x4e58_2026 && reply.value == 0x4e58_2027 => {
            debug_println!("LADYBIRDIPC|PASS|typed-protected-call");
        }
        Ok(_) => debug_println!("LADYBIRDIPC|FAIL|wrong-reply"),
        Err(UpstreamCallError::Transport(_)) => debug_println!("LADYBIRDIPC|FAIL|transport"),
        Err(_) => debug_println!("LADYBIRDIPC|FAIL|wire"),
    }
    let large = LargePing {
        payload: alloc::vec![0x5a; MAX_PAYLOAD],
    };
    match connection.send_sync(large) {
        Err(UpstreamCallError::Transport(CallError::RequestTooLarge)) => {
            debug_println!("LADYBIRDIPC|PASS|bounded-serialization");
        }
        _ => debug_println!("LADYBIRDIPC|FAIL|oversize-not-rejected"),
    }
    match connection.send_sync(AttachedPing {
        file: File(Attachment(7)),
    }) {
        Err(UpstreamCallError::AttachmentsUnsupported) => {
            debug_println!("LADYBIRDIPC|PASS|attachment-rejected");
        }
        _ => debug_println!("LADYBIRDIPC|FAIL|attachment-not-rejected"),
    }
    let mut bounded_ok = true;
    for value in 0..MAILBOX_CAPACITY as u8 {
        bounded_ok &= mailbox.push(&[value]).is_ok();
    }
    bounded_ok &= mailbox.push(&[0xff]) == Err(MailboxError::Full);
    for value in 0..MAILBOX_CAPACITY as u8 {
        let mut output = [0u8; 1];
        bounded_ok &= mailbox.pop(&mut output) == Ok(Some(1)) && output[0] == value;
    }
    bounded_ok &= mailbox.push(&[1, 2, 3]) == Ok(());
    bounded_ok &= mailbox.pop(&mut [0u8; 2]) == Err(PopError::OutputTooSmall);
    bounded_ok &= mailbox.pop(&mut [0u8; 4]) == Ok(None);
    bounded_ok &= mailbox.push(&[7]) == Ok(());
    let mut output = [0u8; 1];
    bounded_ok &= mailbox.pop(&mut output) == Ok(Some(1)) && output == [7];
    bounded_ok &= mailbox.push(&[0; MAX_PAYLOAD + 1]) == Err(MailboxError::PayloadTooLarge);
    if bounded_ok {
        debug_println!("LADYBIRDIPC|PASS|bounded-async-mailbox");
    } else {
        debug_println!("LADYBIRDIPC|FAIL|bounded-async-mailbox");
    }
    match async_connection.call(AsyncPing { nonce: 0x4e58_5155 }, |result| match result {
        Ok(reply) if reply.nonce == 0x4e58_5155 && reply.value == 0x4e58_5156 => {
            debug_println!("LADYBIRDIPC|PASS|typed-async-response-correlated");
        }
        Ok(_) | Err(_) => debug_println!("LADYBIRDIPC|FAIL|typed-async-callback"),
    }) {
        Ok(_) => debug_println!("LADYBIRDIPC|PASS|typed-async-post-enqueued"),
        Err(AsyncConnectionError::PendingTableFull) => {
            debug_println!("LADYBIRDIPC|FAIL|async-pending-full")
        }
        Err(_) => debug_println!("LADYBIRDIPC|FAIL|async-request-post"),
    }
    let cancelled_id = match async_connection.call(AsyncPing { nonce: 0x4e58_6161 }, |_| {
        debug_println!("LADYBIRDIPC|FAIL|cancelled-async-callback-ran")
    }) {
        Ok(request_id) => request_id,
        Err(_) => {
            debug_println!("LADYBIRDIPC|FAIL|cancel-request-post");
            0
        }
    };
    match async_connection.cancel(cancelled_id) {
        Ok(true) => debug_println!("LADYBIRDIPC|PASS|async-cancel-local"),
        _ => debug_println!("LADYBIRDIPC|FAIL|async-cancel-local"),
    }

    // Exercise cancellation-table exhaustion independently of the live
    // request/reply mailbox above. The local mailbox is drained after every
    // post so this tests the table bound without taking messages away from
    // the peer-side QEMU round trip.
    let cancellation_mailbox = alloc::boxed::Box::new(SharedAsyncMailbox::new());
    let mut cancellation_stress = MicrokitAsyncConnection::new(
        AsyncPoster::new(Channel::new(1), &cancellation_mailbox),
        reply_mailbox,
    );
    let mut cancellation_bound_ok = true;
    for nonce in 0..64u64 {
        let request_id = match cancellation_stress.call(AsyncPing { nonce }, |_| {}) {
            Ok(request_id) => request_id,
            Err(_) => {
                cancellation_bound_ok = false;
                break;
            }
        };
        cancellation_bound_ok &= cancellation_stress.cancel(request_id) == Ok(true);
        let mut message = [0u8; 64];
        cancellation_bound_ok &= cancellation_mailbox.pop(&mut message) == Ok(Some(24));
        cancellation_bound_ok &= cancellation_mailbox.pop(&mut message) == Ok(Some(16));
        cancellation_bound_ok &= cancellation_mailbox.pop(&mut message) == Ok(None);
    }
    let overflow_id = cancellation_stress
        .call(AsyncPing { nonce: 65 }, |_| {})
        .unwrap_or(0);
    cancellation_bound_ok &= overflow_id != 0;
    cancellation_bound_ok &= cancellation_stress.cancel(overflow_id)
        == Err(AsyncConnectionError::CancelledTableFull);
    cancellation_bound_ok &= cancellation_stress.pending_count() == 1;
    let mut message = [0u8; 64];
    cancellation_bound_ok &= cancellation_mailbox.pop(&mut message) == Ok(Some(24));
    cancellation_bound_ok &= cancellation_mailbox.pop(&mut message) == Ok(None);
    if cancellation_bound_ok {
        debug_println!("LADYBIRDIPC|PASS|cancel-table-bounded-no-overwrite");
    } else {
        debug_println!("LADYBIRDIPC|FAIL|cancel-table-bounded-no-overwrite");
    }

    let retry_mailbox = alloc::boxed::Box::new(SharedAsyncMailbox::new());
    let mut cancellation_retry = MicrokitAsyncConnection::new(
        AsyncPoster::new(Channel::new(1), &retry_mailbox),
        reply_mailbox,
    );
    let retry_id = cancellation_retry
        .call(AsyncPing { nonce: 66 }, |_| {})
        .unwrap_or(0);
    let mut cancel_retry_ok = retry_id != 0;
    for _ in 0..MAILBOX_CAPACITY - 1 {
        cancel_retry_ok &= retry_mailbox.push(&[0xee]) == Ok(());
    }
    cancel_retry_ok &= cancellation_retry.cancel(retry_id)
        == Err(AsyncConnectionError::Transport(UpstreamPostError::MailboxFull));
    cancel_retry_ok &= cancellation_retry.pending_count() == 1;
    let mut message = [0u8; 64];
    for _ in 0..MAILBOX_CAPACITY {
        cancel_retry_ok &= retry_mailbox.pop(&mut message).is_ok_and(|length| length.is_some());
    }
    cancel_retry_ok &= cancellation_retry.cancel(retry_id) == Ok(true);
    cancel_retry_ok &= cancellation_retry.pending_count() == 0;
    cancel_retry_ok &= retry_mailbox.pop(&mut message) == Ok(Some(16));
    if cancel_retry_ok {
        debug_println!("LADYBIRDIPC|PASS|cancel-post-failure-preserves-pending");
    } else {
        debug_println!("LADYBIRDIPC|FAIL|cancel-post-failure-preserves-pending");
    }
    ClientPd {
        async_connection: Some(async_connection),
    }
}

impl Handler for ClientPd {
    type Error = Infallible;

    fn notified(&mut self, channels: ChannelSet) -> Result<(), Self::Error> {
        if !channels.contains(Channel::new(1)) {
            debug_println!("LADYBIRDIPC|FAIL|client-wrong-notification");
            return Ok(());
        }
        if let Some(connection) = self.async_connection.as_mut() {
            loop {
                match connection.dispatch_one() {
                    Ok(DispatchResult::ResponseDispatched) => {}
                    Ok(DispatchResult::CancelledResponseDiscarded) => {
                        debug_println!("LADYBIRDIPC|PASS|late-cancelled-response-discarded");
                    }
                    Ok(DispatchResult::NoMessage) => break,
                    Err(_) => {
                        debug_println!("LADYBIRDIPC|FAIL|async-response-dispatch");
                        break;
                    }
                }
            }
        } else {
            debug_println!("LADYBIRDIPC|FAIL|async-connection-missing");
        }
        Ok(())
    }

    fn protected(
        &mut self,
        _channel: Channel,
        _request: MessageInfo,
    ) -> Result<MessageInfo, Self::Error> {
        debug_println!("LADYBIRDIPC|FAIL|unexpected-call");
        Ok(MessageInfo::new(0, 0))
    }
}
