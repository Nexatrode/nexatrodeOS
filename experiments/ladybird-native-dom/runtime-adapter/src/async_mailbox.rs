// SPDX-License-Identifier: BSD-2-Clause

//! Fixed-capacity MPMC mailbox for bounded one-way messages between Microkit
//! protection domains. A successful push publishes one complete payload and
//! the producer then notifies the statically declared peer channel.

use core::cell::UnsafeCell;
use core::sync::atomic::{AtomicU32, Ordering};

use sel4_microkit::Channel;

use crate::bounded_ipc::{MAX_PAYLOAD, MICROKIT_PAGE_SIZE};

pub const MAILBOX_CAPACITY: usize = 4;
const _: () = assert!(MAILBOX_CAPACITY.is_power_of_two());

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum MailboxError {
    Full,
    PayloadTooLarge,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PopError {
    OutputTooSmall,
}

#[repr(C)]
struct Slot {
    sequence: AtomicU32,
    length: UnsafeCell<u32>,
    bytes: UnsafeCell<[u8; MAX_PAYLOAD]>,
}

impl Slot {
    const fn new(sequence: u32) -> Self {
        Self {
            sequence: AtomicU32::new(sequence),
            length: UnsafeCell::new(0),
            bytes: UnsafeCell::new([0; MAX_PAYLOAD]),
        }
    }
}

// SAFETY: producers and consumers access a slot's non-atomic fields only after
// winning its sequence-number transition. Release/acquire publication makes
// the payload visible, and only the owning consumer clears and releases it.
unsafe impl Sync for Slot {}

/// Statically mapped between one producer PD and one receiver PD. Its queue is
/// MPMC-safe for future in-PD concurrency, though current Microkit scheduling
/// runs each PD on one thread.
#[repr(C)]
pub struct SharedAsyncMailbox {
    enqueue_position: AtomicU32,
    dequeue_position: AtomicU32,
    slots: [Slot; MAILBOX_CAPACITY],
}

pub const SHARED_ASYNC_MAILBOX_BYTES: usize =
    (core::mem::size_of::<SharedAsyncMailbox>() + MICROKIT_PAGE_SIZE - 1) & !(MICROKIT_PAGE_SIZE - 1);

impl SharedAsyncMailbox {
    pub const fn new() -> Self {
        Self {
            enqueue_position: AtomicU32::new(0),
            dequeue_position: AtomicU32::new(0),
            slots: [Slot::new(0), Slot::new(1), Slot::new(2), Slot::new(3)],
        }
    }

    pub fn push(&self, bytes: &[u8]) -> Result<(), MailboxError> {
        if bytes.len() > MAX_PAYLOAD {
            return Err(MailboxError::PayloadTooLarge);
        }
        let mut position = self.enqueue_position.load(Ordering::Relaxed);
        let slot = loop {
            let slot = &self.slots[position as usize & (MAILBOX_CAPACITY - 1)];
            let sequence = slot.sequence.load(Ordering::Acquire);
            let difference = sequence.wrapping_sub(position) as i32;
            if difference == 0 {
                match self.enqueue_position.compare_exchange_weak(
                    position,
                    position.wrapping_add(1),
                    Ordering::Relaxed,
                    Ordering::Relaxed,
                ) {
                    Ok(_) => break slot,
                    Err(next) => position = next,
                }
            } else if difference < 0 {
                return Err(MailboxError::Full);
            } else {
                position = self.enqueue_position.load(Ordering::Relaxed);
            }
        };

        // SAFETY: the sequence/CAS above uniquely reserves this slot for this
        // producer until the release store publishes it to a consumer.
        unsafe {
            *slot.length.get() = bytes.len() as u32;
            (&mut *slot.bytes.get())[..bytes.len()].copy_from_slice(bytes);
        }
        slot.sequence
            .store(position.wrapping_add(1), Ordering::Release);
        Ok(())
    }

    pub fn pop(&self, output: &mut [u8]) -> Result<Option<usize>, PopError> {
        let mut position = self.dequeue_position.load(Ordering::Relaxed);
        let slot = loop {
            let slot = &self.slots[position as usize & (MAILBOX_CAPACITY - 1)];
            let sequence = slot.sequence.load(Ordering::Acquire);
            let difference = sequence.wrapping_sub(position.wrapping_add(1)) as i32;
            if difference == 0 {
                match self.dequeue_position.compare_exchange_weak(
                    position,
                    position.wrapping_add(1),
                    Ordering::Relaxed,
                    Ordering::Relaxed,
                ) {
                    Ok(_) => break slot,
                    Err(next) => position = next,
                }
            } else if difference < 0 {
                return Ok(None);
            } else {
                position = self.dequeue_position.load(Ordering::Relaxed);
            }
        };

        // SAFETY: the dequeue CAS uniquely owns this published slot until it
        // is cleared and its sequence is advanced by the release store.
        let length = unsafe { *slot.length.get() as usize };
        if length > output.len() {
            // The message is consumed even when the receiver's buffer is too
            // small. Clear it before releasing the slot so a later producer
            // cannot observe stale bytes from this failed delivery.
            unsafe {
                (&mut *slot.bytes.get()).fill(0);
                *slot.length.get() = 0;
            }
            slot.sequence.store(position.wrapping_add(MAILBOX_CAPACITY as u32), Ordering::Release);
            return Err(PopError::OutputTooSmall);
        }
        unsafe {
            output[..length].copy_from_slice(&(&*slot.bytes.get())[..length]);
            (&mut *slot.bytes.get())[..length].fill(0);
            *slot.length.get() = 0;
        }
        slot.sequence
            .store(position.wrapping_add(MAILBOX_CAPACITY as u32), Ordering::Release);
        Ok(Some(length))
    }
}

impl Default for SharedAsyncMailbox {
    fn default() -> Self {
        Self::new()
    }
}

/// One-way posting endpoint. It owns no capability: the `Channel` and mailbox
/// mapping must be declared by Microkit and shared only with the intended peer.
pub struct AsyncPoster<'a> {
    channel: Channel,
    mailbox: &'a SharedAsyncMailbox,
}

impl<'a> AsyncPoster<'a> {
    pub const fn new(channel: Channel, mailbox: &'a SharedAsyncMailbox) -> Self {
        Self { channel, mailbox }
    }

    pub fn post(&self, bytes: &[u8]) -> Result<(), MailboxError> {
        self.mailbox.push(bytes)?;
        self.channel.notify();
        Ok(())
    }
}
