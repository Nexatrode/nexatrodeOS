/* RECEIPT_OPERATIONS_BEGIN */
//! Pure reconciliation of existing receipt counters. Never transport authority.
#![forbid(unsafe_code)]
/// Returns total, sampled, reads, other barriers, other controls, sample count,
/// sampled status/cursor/control. Nested barrier-domain counters (6,7) overlap.
pub fn reconcile(
    coarse: Option<[u32; 4]>, details: Option<[u32; 8]>,
    bins: impl IntoIterator<Item = ([u32; 3], u32, u32, u16)>,
    expected_samples: u32, complete: bool,
) -> Option<[u32; 9]> {
    if !complete || expected_samples == u32::MAX { return None; }
    let coarse = coarse?;
    let details = details?;
    if coarse.contains(&u32::MAX) || details[..6].contains(&u32::MAX) { return None; }
    let add = |a: u32, b: u32| a.checked_add(b).filter(|n| *n != u32::MAX);
    let mut sampled = [0u32; 3];
    let mut attempts = 0;
    for (calls, count, failures, flags) in bins {
        // Unknown time alone does not invalidate known operation counts.
        if failures != 0 || flags & !7 != 0 || count == u32::MAX || calls.contains(&u32::MAX) { return None; }
        attempts = add(attempts, count)?;
        for i in 0..3 { sampled[i] = add(sampled[i], calls[i])?; }
    }
    if attempts != expected_samples || sampled[..2] != coarse[..2] { return None; }
    if details[..6].iter().try_fold(0u32, |n, v| add(n, *v))? != coarse[3] { return None; }
    let other_barriers = details[4].checked_sub(sampled[2])?;
    let other_controls = coarse[3].checked_sub(details[4])?;
    let samples = sampled.into_iter().try_fold(0u32, add)?;
    let total = coarse.into_iter().try_fold(0u32, add)?;
    if [samples, coarse[2], other_barriers, other_controls].into_iter().try_fold(0u32, add)? != total { return None; }
    Some([total, samples, coarse[2], other_barriers, other_controls, attempts, sampled[0], sampled[1], sampled[2]])
}
/* RECEIPT_OPERATIONS_END */
