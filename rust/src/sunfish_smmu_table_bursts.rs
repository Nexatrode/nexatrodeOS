//! Comparison kernel for one retained, stable Normal-NC table page.
//! The caller supplies RAM reads; this module has no device or validation authority.
#[inline(always)]
pub(super) fn verify_pairs(expected: &[u64; 512], mut read: impl FnMut(usize) -> u128) -> bool {
    for group in 0..64 {
        let pair = group * 4;
        // All four ordered reads finish before any comparison. On mismatch,
        // read-ahead ends at this 64-byte group; never enter the next group.
        let a = read(pair);
        let b = read(pair + 1);
        let c = read(pair + 2);
        let d = read(pair + 3);
        if a != packed(expected, pair)
            || b != packed(expected, pair + 1)
            || c != packed(expected, pair + 2)
            || d != packed(expected, pair + 3)
        { return false; }
    }
    true
}
#[inline(always)]
fn packed(words: &[u64; 512], pair: usize) -> u128 {
    #[cfg(target_endian = "little")]
    { words[pair * 2] as u128 | ((words[pair * 2 + 1] as u128) << 64) }
    #[cfg(target_endian = "big")]
    { ((words[pair * 2] as u128) << 64) | words[pair * 2 + 1] as u128 }
}
#[cfg(test)]
mod tests {
    use super::*;
    fn image() -> [u64; 512] { core::array::from_fn(|i| (i as u64).wrapping_mul(0x9187_350b_647a_c2e9)) }
    fn oracle(words: &[u64; 512], pair: usize) -> u128 {
        let mut bytes = [0; 16];
        bytes[..8].copy_from_slice(&words[2 * pair].to_ne_bytes());
        bytes[8..].copy_from_slice(&words[2 * pair + 1].to_ne_bytes());
        u128::from_ne_bytes(bytes)
    }
    #[test]
    fn table_bursts_success_reads_all_pairs_once_in_order() {
        let words=image(); let mut seen=Vec::new();
        assert!(verify_pairs(&words, |pair| { seen.push(pair); oracle(&words,pair) }));
        assert_eq!(seen,(0..256).collect::<Vec<_>>());
    }
    #[test]
    fn table_bursts_every_corrupt_pair_stops_after_current_group() {
        let words=image();
        for bad in 0..256 {
            let mut seen=Vec::new();
            assert!(!verify_pairs(&words,|pair| {seen.push(pair);oracle(&words,pair)^u128::from(pair==bad)}));
            assert_eq!(seen,(0..((bad/4+1)*4)).collect::<Vec<_>>(),"bad pair {bad}");
        }
    }
    #[test]
    fn table_bursts_every_bit_is_checked() {
        let words=image();
        for bit in 0..32768 { assert!(!verify_pairs(&words,|pair|oracle(&words,pair)^if pair==bit/128{1u128<<(bit%128)}else{0}),"bit {bit}"); }
    }
    #[test]
    fn table_bursts_reader_panic_stops_without_later_access() {
        let words=image();
        for stop in 0..256 {
            let mut seen=Vec::new();
            let result=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||verify_pairs(&words,|pair|{
                seen.push(pair);if pair==stop {panic!("injected RAM read panic");} oracle(&words,pair)
            })));
            assert!(result.is_err());assert_eq!(seen,(0..=stop).collect::<Vec<_>>());
        }
    }
}
