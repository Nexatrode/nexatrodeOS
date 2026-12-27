#![no_std]

extern crate alloc;
#[cfg(test)]
extern crate std;

slint::include_modules!();

pub mod frame;
pub mod frame_copy;
pub mod calculator;
pub mod chat_photo_loader;
pub mod chat_refresh;
pub mod chat_unread;
#[cfg(feature = "utm-transcript-worker")]
pub mod transcript_queue;
pub mod navigation_selection;
pub mod snapshot_refresh;
#[cfg(feature = "utm-transcript-worker")]
pub mod transcript_ipc;
#[cfg(feature = "utm-transcript-worker")]
pub mod live_receive;
pub mod photo_preview;
#[cfg(feature = "utm-photo-worker")]
pub mod photo_cache;
#[cfg(feature = "utm-photo-worker")]
pub mod photo_rows;
#[cfg(feature = "utm-photo-worker")]
pub mod photo_read;
#[cfg(feature = "utm-photo-worker")]
pub mod photo_reader_ipc;
#[cfg(any(feature = "utm-photo-worker", feature = "utm-transcript-worker"))]
#[allow(unexpected_cfgs)]
#[path = "../../../rust/src/wallet_scan_mailbox.rs"]
pub mod photo_mailbox;
#[cfg(feature = "utm-photo-worker")]
pub mod photo_ipc;
pub mod chat_drag;
pub mod frame_clock;
pub mod lock_input;
pub mod wall_clock;
#[cfg(any(feature="desktop-resize-shell",feature="desktop-resize-app"))]
pub mod desktop_resize;
pub mod frame_wake;
#[cfg(target_os = "none")]
pub mod guest_platform;
pub mod pixel_touch;
pub mod qr;
pub mod wallet_status;

#[cfg(feature = "full-suite-ui")]
pub mod suite;
