/* ZERO_TABLE_GROUPS_BEGIN */
//! Immutable expected values; every live table pair is still compared.
#[repr(C)]
pub(super) struct PreparedPage {
    words: [u64; 512],
    zero_groups: u64,
}
impl PreparedPage {
    /// Derive metadata from the owned expectation; neither has a mutable accessor.
    /// This records expected constants, never a successful live validation.
    pub(super) fn new(words: [u64; 512]) -> Self {
        let mut zero_groups = 0;
        for group in 0..64 {
            if words[group*8..group*8+8].iter().all(|word| *word == 0) {
                zero_groups |= 1u64 << group;
            }
        }
        Self { words, zero_groups }
    }
    pub(super) const fn zero_groups(&self) -> u64 { self.zero_groups }
}
#[inline(always)]
pub(super) fn verify_pairs(expected: &PreparedPage, mut read: impl FnMut(usize) -> u128) -> bool {
    for group in 0..64 {
        let pair = group * 4;
        // Preserve the parent's four ordered live reads and its corruption bound.
        let a = read(pair);
        let b = read(pair + 1);
        let c = read(pair + 2);
        let d = read(pair + 3);
        if expected.zero_groups & (1u64 << group) != 0 {
            // All eight corresponding expected words are immutable zeroes.
            if a | b | c | d != 0 { return false; }
        } else if a != packed(&expected.words, pair)
            || b != packed(&expected.words, pair + 1)
            || c != packed(&expected.words, pair + 2)
            || d != packed(&expected.words, pair + 3)
        { return false; }
    }
    true
}
#[inline(always)]
fn packed(words: &[u64; 512], pair: usize) -> u128 {
    #[cfg(target_endian = "little")]
    { words[pair*2] as u128 | ((words[pair*2+1] as u128) << 64) }
    #[cfg(target_endian = "big")]
    { ((words[pair*2] as u128) << 64) | words[pair*2+1] as u128 }
}
#[cfg(test)]
#[path = "../../tests/sunfish_smmu_zero_table_groups_cases.rs"]
mod tests;
/* ZERO_TABLE_GROUPS_END */
/* TABLE_VECTORS_BEGIN */
#[cfg(all(feature="sunfish-smmu-table-vectors",target_arch="aarch64"))]
#[path="sunfish_smmu_table_vectors.rs"]mod vectors;
#[cfg(all(feature="sunfish-smmu-table-vectors",target_arch="aarch64"))]
pub(super)use vectors::verify_pairs as verify_vector_pairs;
/* TABLE_VECTORS_END */
