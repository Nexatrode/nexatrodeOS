// Software-only observations after QRTR length validation and before routing.
// Counts are observations, including replays. They never authorize a request.
pub(super) fn observe(counts: &mut [u32; 3], body: &[u8], local_tftp: bool) {
    let Some(rest) = body.strip_prefix(&[0, 1]) else { return };
    if local_tftp {
        counts[0] = counts[0].saturating_add(1);
    }
    let Some(end) = rest.iter().position(|b| *b == 0) else { return };
    let name = &rest[..end];
    if name == b"wlanmdsp.mbn" || name.ends_with(b"/wlanmdsp.mbn") {
        counts[1] = counts[1].saturating_add(1);
        if local_tftp {
            counts[2] = counts[2].saturating_add(1);
        }
    }
}
