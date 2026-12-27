// SPDX-License-Identifier: BSD-2-Clause
//! Cookie header boundary for the experimental HTTPS worker.
extern crate alloc;
use alloc::vec::Vec;

// Together with the existing URL and Origin fields this fits one 4 KiB page.
pub const COOKIE_MAX: usize = 999;

/// Serialize an already selected cookie string. Reject the whole value if it
/// cannot be sent safely; never truncate or turn it into additional headers.
pub fn header(value: &[u8]) -> Option<Vec<u8>> {
    if value.is_empty() || value.len() > COOKIE_MAX
        || value.iter().any(|&b| !(0x20..=0x7e).contains(&b))
    {
        return None;
    }
    let mut result = Vec::with_capacity(8 + value.len());
    result.extend_from_slice(b"Cookie: ");
    result.extend_from_slice(value);
    result.extend_from_slice(b"\r\n");
    Some(result)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn serializes_without_modifying_cookie_pairs() {
        assert_eq!(header(b"a=1; secret=two"), Some(b"Cookie: a=1; secret=two\r\n".to_vec()));
    }

    #[test]
    fn rejects_control_bytes_non_ascii_and_empty() {
        for input in [&b""[..], &b"a=1\r\nX-Injected: yes"[..], &b"a=\n"[..], &b"a=\0"[..], &b"a=\x7f"[..], &b"a=\xc3\xa9"[..]] {
            assert_eq!(header(input), None);
        }
    }

    #[test]
    fn preserves_exact_boundary_and_rejects_overflow() {
        let exact = vec![b'a'; COOKIE_MAX];
        let oversized = vec![b'a'; COOKIE_MAX + 1];
        assert_eq!(header(&exact).unwrap().len(), COOKIE_MAX + 10);
        assert_eq!(header(&oversized), None);
    }
}
