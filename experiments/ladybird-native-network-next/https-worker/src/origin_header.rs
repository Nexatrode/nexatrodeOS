// SPDX-License-Identifier: BSD-2-Clause
//! Validated, bounded Origin header for the experimental HTTPS worker.
extern crate alloc;
use alloc::vec::Vec;

pub fn header(origin: &str) -> Option<Vec<u8>> {
    if origin.is_empty() || origin.len() > 1023 { return None; }
    if origin != "null" {
        let authority = origin.strip_prefix("https://")?;
        if authority.is_empty() || authority.bytes().any(|c| !(c.is_ascii_alphanumeric() || matches!(c,b'.'|b'-'|b':'))) {
            return None;
        }
        let mut parts=authority.split(':');
        let host=parts.next()?;
        if host.is_empty() || host.split('.').any(|label| label.is_empty() || label.starts_with('-') || label.ends_with('-')) { return None; }
        if let Some(port)=parts.next() {
            if port.is_empty() || port.parse::<u16>().ok().filter(|n| *n!=0).is_none() { return None; }
        }
        if parts.next().is_some() { return None; }
    }
    let mut out=Vec::with_capacity(origin.len()+10);
    out.extend_from_slice(b"Origin: ");out.extend_from_slice(origin.as_bytes());out.extend_from_slice(b"\r\n");Some(out)
}
