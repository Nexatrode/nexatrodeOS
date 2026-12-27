#![forbid(unsafe_op_in_unsafe_fn)]

use sha1::Sha1;
use sha2::{Digest, Sha256, Sha384, Sha512};

#[repr(C)]
pub struct NativeByteSpan {
    pub data: *const u8,
    pub length: usize,
}

/// Hash a bounded list of byte spans with a browser-required digest.
///
/// Algorithm IDs: 1 = SHA-1, 256 = SHA-256, 384 = SHA-384, 512 = SHA-512.
/// Returns the digest length, or 0 for an unsupported algorithm, invalid
/// pointers, or insufficient output capacity.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nexatrode_ladybird_hash_segments(
    algorithm: u32,
    segments: *const NativeByteSpan,
    segment_count: usize,
    output: *mut u8,
    output_capacity: usize,
) -> usize {
    if (segment_count != 0 && segments.is_null()) || output.is_null() {
        return 0;
    }

    let input = if segment_count == 0 {
        &[][..]
    } else {
        // SAFETY: The C caller owns a readable array of segment_count spans
        // for the duration of this synchronous call.
        unsafe { core::slice::from_raw_parts(segments, segment_count) }
    };

    macro_rules! digest {
        ($ty:ty, $length:expr) => {{
            if output_capacity < $length {
                return 0;
            }
            let mut state = <$ty>::new();
            for span in input {
                if span.length != 0 && span.data.is_null() {
                    return 0;
                }
                let bytes = if span.length == 0 {
                    &[][..]
                } else {
                    // SAFETY: Each C span is readable for its declared length
                    // until this synchronous call returns.
                    unsafe { core::slice::from_raw_parts(span.data, span.length) }
                };
                state.update(bytes);
            }
            let result = state.finalize();
            // SAFETY: output is non-null and output_capacity was checked above.
            unsafe { core::ptr::copy_nonoverlapping(result.as_ptr(), output, $length) };
            $length
        }};
    }

    match algorithm {
        1 => digest!(Sha1, 20),
        256 => digest!(Sha256, 32),
        384 => digest!(Sha384, 48),
        512 => digest!(Sha512, 64),
        _ => 0,
    }
}

