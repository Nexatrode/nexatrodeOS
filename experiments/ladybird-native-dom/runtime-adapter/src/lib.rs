// SPDX-License-Identifier: BSD-2-Clause
#![no_std]

//! Runtime hooks for upstream crates that use `getrandom` 0.4 on NexatrodeOS.
//!
//! The browser protection domain forwards entropy and realtime clock requests
//! to its protected HTTPS worker. That worker owns the direct entropy and RTC
//! capabilities; this adapter does not manufacture entropy or read the RTC.

use core::slice;
use sel4_microkit::{Channel, MessageInfo, MessageLabel, get_mr};

pub mod bounded_ipc;
pub mod async_mailbox;
pub mod image_decode_slot;

const ENTROPY: Channel = Channel::new(5);
const REQUEST_BYTES: MessageLabel = 0x402;
const REPLY_OK: MessageLabel = 0x400;
const SAMPLE_BYTES: usize = 16;
#[cfg(feature = "mobile")]
const CLOCK_CHANNEL: usize = 4;
#[cfg(not(feature = "mobile"))]
const CLOCK_CHANNEL: usize = 6;
const CLOCK: Channel = Channel::new(CLOCK_CHANNEL);
const REQUEST_UNIX_TIME: MessageLabel = 0x205;
const REPLY_CLOCK_OK: MessageLabel = 0x100;

/// Lowest address of the statically configured 1 MiB browser protection-domain
/// stack. Microkit places the IPC buffer at the highest user page and leaves a
/// guard page below it before mapping the configured stack.
#[cfg(feature = "browser-stack")]
#[unsafe(no_mangle)]
pub extern "C" fn ladybird_nexatrode_stack_lowest_address() -> usize {
    let page_size = 1usize << sel4::sys::seL4_PageBits;
    let ipc_buffer = (sel4::sys::seL4_UserVSpaceTop as usize) & !(page_size - 1);
    let stack_top = ipc_buffer - page_size;
    stack_top - 0x10_0000
}

/// Fill a byte slice by calling the protected NexatrodeOS entropy service.
pub fn fill_random(output: &mut [u8]) -> Result<(), getrandom::Error> {
    getrandom::fill(output)
}

/// Backend symbol required by getrandom 0.4's documented custom backend.
///
/// # Safety
/// `destination` must be writable for `length` bytes, as required by
/// getrandom's custom backend ABI.
#[unsafe(no_mangle)]
pub unsafe extern "Rust" fn __getrandom_v03_custom(
    destination: *mut u8,
    length: usize,
) -> Result<(), getrandom::Error> {
    if length == 0 {
        return Ok(());
    }
    if destination.is_null() {
        return Err(custom_error());
    }

    // SAFETY: The caller promises a writable allocation of `length` bytes.
    let output = unsafe { slice::from_raw_parts_mut(destination, length) };
    for chunk in output.chunks_mut(SAMPLE_BYTES) {
        let reply = ENTROPY.pp_call(MessageInfo::new(REQUEST_BYTES, 0));
        if reply.label() != REPLY_OK || reply.count() != 2 {
            output.fill(0);
            return Err(custom_error());
        }

        let mut sample = [0u8; SAMPLE_BYTES];
        sample[..8].copy_from_slice(&get_mr(0).to_le_bytes());
        sample[8..].copy_from_slice(&get_mr(1).to_le_bytes());
        chunk.copy_from_slice(&sample[..chunk.len()]);
        sample.fill(0);
    }
    Ok(())
}

fn custom_error() -> getrandom::Error {
    getrandom::Error::UNEXPECTED
}

/// Monotonic time for AK and LibCore, read from the ARM generic counter.
#[unsafe(no_mangle)]
pub extern "C" fn ladybird_nexatrode_monotonic_time_ns() -> i64 {
    let ticks: u64;
    let frequency: u64;
    // SAFETY: These architectural counter registers are read-only at EL1 and
    // are already used by the Nexatrode HTTPS worker for deadlines.
    unsafe {
        core::arch::asm!("mrs {}, cntpct_el0", out(reg) ticks, options(nomem, nostack, preserves_flags));
        core::arch::asm!("mrs {}, cntfrq_el0", out(reg) frequency, options(nomem, nostack, preserves_flags));
    }
    if frequency == 0 {
        return 0;
    }
    let whole_seconds = ticks / frequency;
    let remainder = ticks % frequency;
    whole_seconds
        .saturating_mul(1_000_000_000)
        .saturating_add(remainder.saturating_mul(1_000_000_000) / frequency)
        .min(i64::MAX as u64) as i64
}

/// Unix time in nanoseconds from the existing protected HTTPS worker.
///
/// The worker serves this protocol on endpoint 4 and reads its own read-only
/// RTC mapping. The desktop browser reaches it through endpoint 6 because
/// desktop endpoint 4 is reserved for encrypted storage; mobile reaches it
/// through endpoint 4 because mobile endpoint 6 is reserved for storage. An
/// unavailable endpoint returns zero, matching AK's existing clock wrapper
/// behavior after `clock_gettime` fails; no time is fabricated.
#[unsafe(no_mangle)]
pub extern "C" fn ladybird_nexatrode_realtime_time_ns() -> i64 {
    let reply = CLOCK.pp_call(MessageInfo::new(REQUEST_UNIX_TIME, 0));
    if reply.label() != REPLY_CLOCK_OK || reply.count() != 1 {
        return 0;
    }
    get_mr(0).saturating_mul(1_000_000_000).min(i64::MAX as u64) as i64
}
