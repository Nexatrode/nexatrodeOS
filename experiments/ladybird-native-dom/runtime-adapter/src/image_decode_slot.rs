// SPDX-License-Identifier: BSD-2-Clause

//! Single-client, fixed-capacity shared-memory slot for the isolated image
//! decoder PD. It transfers encoded bytes and RGBA pixels in a statically
//! mapped region; no file descriptor, pointer, or capability crosses IPC.

use core::cell::UnsafeCell;
use core::hint::spin_loop;
use core::sync::atomic::{AtomicBool, AtomicU32, Ordering};

use sel4_microkit::Channel;

pub const MAX_ENCODED_BYTES: usize = 64 * 1024;
pub const MAX_IMAGE_DIMENSION: usize = 512;
pub const MAX_RGBA_BYTES: usize = MAX_IMAGE_DIMENSION * MAX_IMAGE_DIMENSION * 4;
pub const REGION_ALIGNMENT: usize = 4096;

const MAGIC: u32 = 0x3144_494e; // "NID1"
const IDLE: u32 = 0;
const WRITING: u32 = 1;
const REQUEST_READY: u32 = 2;
const DECODING: u32 = 3;
const RESPONSE_READY: u32 = 4;

#[repr(u32)]
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum DecodeStatus {
    Ok = 0,
    UnsupportedInput = 1,
    InvalidImage = 2,
    TooLarge = 3,
    Cancelled = 4,
    DecoderFailure = 5,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SubmitError {
    Busy,
    InvalidDimensions,
    InputTooLarge,
    BadSharedRegion,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PollError {
    StaleRequest,
    ProtocolMismatch,
    Decoder(DecodeStatus),
    OutputTooSmall { required: usize },
    InvalidFrame,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct FrameInfo {
    pub request_id: u32,
    pub width: u16,
    pub height: u16,
    pub pitch: u32,
    pub pixel_bytes: usize,
    pub has_pixels: bool,
}

#[repr(C)]
struct Request {
    id: u32,
    encoded_len: u32,
    mime: u32,
    ideal_width: u16,
    ideal_height: u16,
    still_frame_byte_limit: u64,
    encoded: [u8; MAX_ENCODED_BYTES],
}

#[repr(C)]
struct Response {
    id: u32,
    status: u32,
    width: u16,
    height: u16,
    pitch: u32,
    pixel_bytes: u32,
    has_pixels: u32,
    rgba: [u8; MAX_RGBA_BYTES],
}

/// One statically mapped slot shared only by the browser and decoder PDs.
/// Mapping and notification channels must be declared by the Microkit system
/// description. The gate serializes control transitions; the state word
/// publishes request and response contents to their respective owner.
#[repr(C, align(4096))]
pub struct SharedImageDecodeSlot {
    magic: u32,
    state: AtomicU32,
    gate: AtomicBool,
    cancelled: AtomicBool,
    next_id: AtomicU32,
    current_id: AtomicU32,
    request: UnsafeCell<Request>,
    response: UnsafeCell<Response>,
}

// SAFETY: The gate serializes slot control transitions and protects the
// UnsafeCell accesses while a response is consumed. A decoder owns request and
// response bytes exclusively while DECODING; cancellation touches only an
// atomic flag during that state.
unsafe impl Sync for SharedImageDecodeSlot {}

/// `size_of` includes the struct's page alignment and rounds the region up to
/// a page boundary for use as one Microkit memory region.
pub const SHARED_IMAGE_DECODE_SLOT_BYTES: usize = core::mem::size_of::<SharedImageDecodeSlot>();
const _: () = assert!(SHARED_IMAGE_DECODE_SLOT_BYTES % REGION_ALIGNMENT == 0);
const _: () = assert!(SHARED_IMAGE_DECODE_SLOT_BYTES == 0x111000);
const _: () = assert!(core::mem::offset_of!(SharedImageDecodeSlot, request) == 24);
const _: () = assert!(core::mem::offset_of!(SharedImageDecodeSlot, response) == 65584);

impl SharedImageDecodeSlot {
    fn lock(&self) -> SlotGuard<'_> {
        while self
            .gate
            .compare_exchange_weak(false, true, Ordering::Acquire, Ordering::Relaxed)
            .is_err()
        {
            spin_loop();
        }
        SlotGuard(&self.gate)
    }

    pub const fn new() -> Self {
        Self {
            magic: MAGIC,
            state: AtomicU32::new(IDLE),
            gate: AtomicBool::new(false),
            cancelled: AtomicBool::new(false),
            next_id: AtomicU32::new(0),
            current_id: AtomicU32::new(0),
            request: UnsafeCell::new(Request {
                id: 0,
                encoded_len: 0,
                mime: 0,
                ideal_width: 0,
                ideal_height: 0,
                still_frame_byte_limit: 0,
                encoded: [0; MAX_ENCODED_BYTES],
            }),
            response: UnsafeCell::new(Response {
                id: 0,
                status: DecodeStatus::DecoderFailure as u32,
                width: 0,
                height: 0,
                pitch: 0,
                pixel_bytes: 0,
                has_pixels: 0,
                rgba: [0; MAX_RGBA_BYTES],
            }),
        }
    }

    pub fn submit(
        &self,
        input: &[u8],
        mime: u32,
        ideal_size: Option<(u16, u16)>,
        still_frame_byte_limit: Option<u64>,
        request_channel: Channel,
    ) -> Result<u32, SubmitError> {
        let _guard = self.lock();
        if self.magic != MAGIC {
            return Err(SubmitError::BadSharedRegion);
        }
        if input.len() > MAX_ENCODED_BYTES {
            return Err(SubmitError::InputTooLarge);
        }
        let (ideal_width, ideal_height) = ideal_size.unwrap_or((0, 0));
        if ideal_width as usize > MAX_IMAGE_DIMENSION || ideal_height as usize > MAX_IMAGE_DIMENSION
        {
            return Err(SubmitError::InvalidDimensions);
        }
        if self.state.load(Ordering::Relaxed) != IDLE {
            return Err(SubmitError::Busy);
        }
        self.state.store(WRITING, Ordering::Relaxed);

        let mut id = self.next_id.fetch_add(1, Ordering::Relaxed).wrapping_add(1);
        if id == 0 {
            id = self.next_id.fetch_add(1, Ordering::Relaxed).wrapping_add(1);
        }
        self.cancelled.store(false, Ordering::Relaxed);
        // SAFETY: WRITING gives this producer exclusive access until it
        // release-publishes REQUEST_READY.
        let request = unsafe { &mut *self.request.get() };
        request.id = id;
        request.encoded_len = input.len() as u32;
        request.mime = mime;
        request.ideal_width = ideal_width;
        request.ideal_height = ideal_height;
        request.still_frame_byte_limit = still_frame_byte_limit.unwrap_or(0);
        request.encoded[..input.len()].copy_from_slice(input);
        self.current_id.store(id, Ordering::Relaxed);
        self.state.store(REQUEST_READY, Ordering::Release);
        request_channel.notify();
        Ok(id)
    }

    /// Cancel an in-flight request. Once a response is published, cancellation
    /// returns false and the client must poll it to scrub and release the slot.
    pub fn cancel(&self, request_id: u32) -> bool {
        let _guard = self.lock();
        if self.magic != MAGIC {
            return false;
        }
        if self.current_id.load(Ordering::Relaxed) != request_id
            || !matches!(self.state.load(Ordering::Relaxed), REQUEST_READY | DECODING)
        {
            return false;
        }
        self.cancelled.store(true, Ordering::Release);
        true
    }

    /// Poll completion. `pixels` must hold the full validated RGBA frame; an
    /// undersized output leaves the completed response available for retry.
    pub fn poll(&self, request_id: u32, pixels: &mut [u8]) -> Result<Option<FrameInfo>, PollError> {
        let _guard = self.lock();
        if self.magic != MAGIC {
            return Err(PollError::ProtocolMismatch);
        }
        let state = self.state.load(Ordering::Acquire);
        if state != RESPONSE_READY {
            if state == IDLE {
                return Err(PollError::StaleRequest);
            }
            return Ok(None);
        }
        // SAFETY: RESPONSE_READY gives the client exclusive access until it
        // scrubs the response and release-publishes IDLE.
        let response = unsafe { &mut *self.response.get() };
        if response.id != request_id {
            return Err(PollError::ProtocolMismatch);
        }
        let status = match response.status {
            0 => DecodeStatus::Ok,
            1 => DecodeStatus::UnsupportedInput,
            2 => DecodeStatus::InvalidImage,
            3 => DecodeStatus::TooLarge,
            4 => DecodeStatus::Cancelled,
            _ => DecodeStatus::DecoderFailure,
        };
        if status != DecodeStatus::Ok {
            self.release_response();
            return Err(PollError::Decoder(status));
        }
        let width = response.width as usize;
        let height = response.height as usize;
        let pixel_bytes = response.pixel_bytes as usize;
        let has_pixels = response.has_pixels != 0;
        let expected_pitch = width.checked_mul(4).ok_or(PollError::InvalidFrame)?;
        let expected_bytes = expected_pitch
            .checked_mul(height)
            .ok_or(PollError::InvalidFrame)?;
        if width == 0
            || height == 0
            || width > MAX_IMAGE_DIMENSION
            || height > MAX_IMAGE_DIMENSION
            || response.has_pixels > 1
            || (has_pixels
                && (response.pitch as usize != expected_pitch || pixel_bytes != expected_bytes))
            || (!has_pixels && (response.pitch != 0 || pixel_bytes != 0))
            || pixel_bytes > MAX_RGBA_BYTES
        {
            self.release_response();
            return Err(PollError::InvalidFrame);
        }
        if pixels.len() < pixel_bytes {
            return Err(PollError::OutputTooSmall {
                required: pixel_bytes,
            });
        }
        if has_pixels {
            pixels[..pixel_bytes].copy_from_slice(&response.rgba[..pixel_bytes]);
        }
        let info = FrameInfo {
            request_id,
            width: response.width,
            height: response.height,
            pitch: response.pitch,
            pixel_bytes,
            has_pixels,
        };
        self.release_response();
        Ok(Some(info))
    }

    /// Handle one notification in the decoder PD. The closure must decode
    /// only into `rgba`, return exact frame metadata, and never retain the
    /// borrowed encoded bytes. A malformed result is rejected and scrubbed.
    pub fn serve_one(
        &self,
        response_channel: Channel,
        mut decode: impl FnMut(
            u32,
            &[u8],
            u32,
            (u16, u16),
            Option<u64>,
            &mut [u8],
        ) -> Result<FrameInfo, DecodeStatus>,
    ) -> bool {
        let id = {
            let _guard = self.lock();
            if self.magic != MAGIC || self.state.load(Ordering::Acquire) != REQUEST_READY {
                return false;
            }
            self.state.store(DECODING, Ordering::Release);
            // SAFETY: DECODING gives the service exclusive request access;
            // cancellation changes only the separate atomic flag.
            self.current_id.load(Ordering::Acquire)
        };
        if id == 0 {
            let _guard = self.lock();
            // A corrupt request must not strand the single slot or leave its
            // encoded bytes resident. The caller will observe StaleRequest.
            let request = unsafe { &mut *self.request.get() };
            wipe(&mut request.encoded);
            request.encoded_len = 0;
            self.current_id.store(0, Ordering::Relaxed);
            self.state.store(IDLE, Ordering::Release);
            return false;
        }
        // SAFETY: DECODING gives the service exclusive access to request and
        // response storage until it publishes RESPONSE_READY.
        let request = unsafe { &*self.request.get() };
        let response = unsafe { &mut *self.response.get() };
        let request_id = request.id;
        let encoded_len = request.encoded_len as usize;
        let input_is_valid = encoded_len <= MAX_ENCODED_BYTES && id != 0 && request_id == id;
        let result = if self.cancelled.load(Ordering::Acquire) {
            Err(DecodeStatus::Cancelled)
        } else if !input_is_valid {
            Err(DecodeStatus::InvalidImage)
        } else {
            decode(
                id,
                &request.encoded[..encoded_len],
                request.mime,
                (request.ideal_width, request.ideal_height),
                (request.still_frame_byte_limit != 0).then_some(request.still_frame_byte_limit),
                &mut response.rgba,
            )
        };
        let _guard = self.lock();
        let status = if self.cancelled.load(Ordering::Acquire) {
            DecodeStatus::Cancelled
        } else {
            match result {
                Ok(info)
                    if info.request_id == id
                        && info.width != 0
                        && info.height != 0
                        && info.width as usize <= MAX_IMAGE_DIMENSION
                        && info.height as usize <= MAX_IMAGE_DIMENSION
                        && ((!info.has_pixels && info.pitch == 0 && info.pixel_bytes == 0)
                            || (info.has_pixels
                                && info.pitch as usize == info.width as usize * 4
                                && info.pixel_bytes
                                    == info.width as usize * info.height as usize * 4))
                        && info.pixel_bytes <= MAX_RGBA_BYTES =>
                {
                    response.width = info.width;
                    response.height = info.height;
                    response.pitch = info.pitch;
                    response.pixel_bytes = info.pixel_bytes as u32;
                    response.has_pixels = u32::from(info.has_pixels);
                    DecodeStatus::Ok
                }
                Ok(_) => DecodeStatus::InvalidImage,
                Err(status) => status,
            }
        };
        if status != DecodeStatus::Ok {
            wipe(&mut response.rgba);
            response.width = 0;
            response.height = 0;
            response.pitch = 0;
            response.pixel_bytes = 0;
            response.has_pixels = 0;
        }
        // The encoded input is no longer needed once the decode returns.
        let request = unsafe { &mut *self.request.get() };
        wipe(&mut request.encoded);
        request.encoded_len = 0;
        response.id = request_id;
        response.status = status as u32;
        self.state.store(RESPONSE_READY, Ordering::Release);
        response_channel.notify();
        true
    }

    fn release_response(&self) {
        // SAFETY: Called only by the client while RESPONSE_READY is owned.
        let response = unsafe { &mut *self.response.get() };
        wipe(&mut response.rgba);
        response.id = 0;
        response.width = 0;
        response.height = 0;
        response.pitch = 0;
        response.pixel_bytes = 0;
        response.has_pixels = 0;
        response.status = DecodeStatus::DecoderFailure as u32;
        self.cancelled.store(false, Ordering::Relaxed);
        self.current_id.store(0, Ordering::Relaxed);
        self.state.store(IDLE, Ordering::Release);
    }
}

impl Default for SharedImageDecodeSlot {
    fn default() -> Self {
        Self::new()
    }
}

struct SlotGuard<'a>(&'a AtomicBool);

impl Drop for SlotGuard<'_> {
    fn drop(&mut self) {
        self.0.store(false, Ordering::Release);
    }
}

fn wipe(bytes: &mut [u8]) {
    for byte in bytes {
        // Keep the clear observable to the compiler for shared/private image
        // buffers, including error and cancellation paths.
        unsafe { core::ptr::write_volatile(byte, 0) };
    }
}
