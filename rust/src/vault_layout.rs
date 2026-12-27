//! Versioned physical layout planning for the encrypted app vault.
//!
//! The legacy layout places SimpleX history at the end of the partition. A
//! browser-owned store therefore cannot be added to that tail without moving
//! existing records. This module describes the geometry for a *new* layout and
//! exposes the old/new address mapping needed by an offline migration tool.
//! It does not change the active vault format or migrate a disk in place.

pub const BROWSER_STORAGE_BLOCKS: usize = 1280;
pub const BROWSER_BANK_COUNT: usize = 2;
pub const BROWSER_METADATA_BLOCKS: usize = 2;
pub const HISTORY_SEQUENCE_BLOCKS: usize = 2;
pub const BROWSER_DATA_BLOCKS: usize = BROWSER_STORAGE_BLOCKS * BROWSER_BANK_COUNT;
pub const BROWSER_RESERVED_BLOCKS: usize = BROWSER_DATA_BLOCKS + BROWSER_METADATA_BLOCKS;
pub const NEW_LAYOUT_TAIL_BLOCKS: usize = BROWSER_RESERVED_BLOCKS + HISTORY_SEQUENCE_BLOCKS;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BrowserVaultLayout {
    partition_blocks: usize,
    fixed_media_end: usize,
    browser_bank_zero_first: usize,
    browser_bank_one_first: usize,
    browser_metadata_first: usize,
    history_sequence_first: usize,
}

impl BrowserVaultLayout {
    /// Plan two 5 MiB browser extents at the partition tail.
    ///
    /// `fixed_media_end` is the first block after the existing fixed vault and
    /// photo headers. Dynamic SimpleX media grows upward from that boundary;
    /// history grows downward from the new sequence blocks. The planner
    /// requires at least one history block between those regions.
    pub const fn new(partition_blocks: usize, fixed_media_end: usize) -> Option<Self> {
        let Some(browser_bank_zero_first) = partition_blocks.checked_sub(BROWSER_RESERVED_BLOCKS)
        else {
            return None;
        };
        let Some(history_sequence_first) =
            browser_bank_zero_first.checked_sub(HISTORY_SEQUENCE_BLOCKS)
        else {
            return None;
        };
        if history_sequence_first <= fixed_media_end {
            return None;
        }
        Some(Self {
            partition_blocks,
            fixed_media_end,
            browser_bank_zero_first,
            browser_bank_one_first: browser_bank_zero_first + BROWSER_STORAGE_BLOCKS,
            browser_metadata_first: browser_bank_zero_first + BROWSER_DATA_BLOCKS,
            history_sequence_first,
        })
    }

    pub const fn partition_blocks(self) -> usize {
        self.partition_blocks
    }

    pub const fn browser_data_range(self) -> (usize, usize) {
        match self.browser_bank_range(1) {
            Some(range) => range,
            None => (0, 0),
        }
    }

    /// Return a bank's half-open physical range. Bank one occupies the old
    /// single-bank tail extent so existing browser snapshots remain readable.
    pub const fn browser_bank_range(self, bank: usize) -> Option<(usize, usize)> {
        match bank {
            0 => Some((self.browser_bank_zero_first, self.browser_bank_one_first)),
            1 => Some((self.browser_bank_one_first, self.browser_metadata_first)),
            _ => None,
        }
    }

    pub const fn legacy_browser_bank_range(self) -> Option<(usize, usize)> {
        self.browser_bank_range(1)
    }

    pub const fn browser_metadata_block(self, slot: usize) -> Option<usize> {
        if slot >= BROWSER_METADATA_BLOCKS {
            return None;
        }
        Some(self.browser_metadata_first + slot)
    }

    pub const fn history_sequence_block(self, slot: usize) -> Option<usize> {
        if slot >= HISTORY_SEQUENCE_BLOCKS {
            return None;
        }
        Some(self.history_sequence_first + slot)
    }

    /// Return the physical block for a history record in the new layout.
    pub const fn history_record_block(self, id: u64) -> Option<usize> {
        if id == 0 || id > usize::MAX as u64 {
            return None;
        }
        let Some(block) = self.history_sequence_first.checked_sub(id as usize) else {
            return None;
        };
        if block < self.fixed_media_end {
            return None;
        }
        Some(block)
    }

    /// Translate an existing end-anchored record into the new layout.
    ///
    /// This is an address calculation only. It is not safe to copy all such
    /// records in place: old source blocks may overlap the new browser extent,
    /// and a reset during an overlapping move can destroy the source layout.
    /// Migration must use a separate destination disk or a separately
    /// journaled scratch region while leaving the source intact.
    pub const fn legacy_history_record_block(partition_blocks: usize, id: u64) -> Option<usize> {
        if id == 0 || id > usize::MAX as u64 {
            return None;
        }
        let Some(sequence) = partition_blocks.checked_sub(2) else {
            return None;
        };
        sequence.checked_sub(id as usize)
    }

    pub const fn history_record_count_capacity(self) -> usize {
        self.history_sequence_first - self.fixed_media_end
    }

    pub const fn legacy_history_conflicts_with_browser_extent(
        self,
        existing_history_end: u64,
    ) -> bool {
        // Even the first legacy history record is stored immediately below
        // the partition-end sequence blocks, inside the proposed browser
        // extent. Longer histories continue below it but still include that
        // overlapping prefix.
        existing_history_end > 0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn new_browser_storage_layout_has_disjoint_regions() {
        let layout = BrowserVaultLayout::new(8192, 2090).unwrap();
        let (browser_start, browser_end) = layout.browser_bank_range(0).unwrap();
        assert_eq!(browser_end - browser_start, BROWSER_STORAGE_BLOCKS);
        assert_eq!(layout.browser_metadata_block(0), Some(8190));
        assert_eq!(layout.browser_metadata_block(1), Some(8191));
        assert_eq!(layout.history_sequence_block(0), Some(5628));
        assert_eq!(layout.history_sequence_block(1), Some(5629));
        assert_eq!(layout.history_record_block(1), Some(5627));
        assert_eq!(layout.history_record_block(3538), Some(2090));
        assert_eq!(layout.history_record_block(3539), None);
        assert!(browser_start > layout.history_sequence_block(1).unwrap());
        assert!(
            layout.history_record_block(1).unwrap() < layout.history_sequence_block(0).unwrap()
        );
    }

    #[test]
    fn too_small_partition_fails_without_wrapping_geometry() {
        assert_eq!(BrowserVaultLayout::new(1283, 10), None);
        assert_eq!(BrowserVaultLayout::new(3000, 1716), None);
    }

    #[test]
    fn legacy_history_addresses_remain_end_anchored_and_migration_is_explicit() {
        let layout = BrowserVaultLayout::new(15_872, 2090).unwrap();
        assert_eq!(
            BrowserVaultLayout::legacy_history_record_block(15_872, 1),
            Some(15_869)
        );
        assert_eq!(layout.history_record_block(1), Some(13_307));
        assert!(layout.legacy_history_conflicts_with_browser_extent(1));
        assert!(layout.legacy_history_conflicts_with_browser_extent(1280));
        assert!(layout.legacy_history_conflicts_with_browser_extent(1281));
        assert!(layout.legacy_history_conflicts_with_browser_extent(16_384));
        assert!(!layout.legacy_history_conflicts_with_browser_extent(0));
    }

    #[test]
    fn storage_layout_does_not_overlap_the_legacy_fixed_media_prefix() {
        let layout = BrowserVaultLayout::new(15_872, 2090).unwrap();
        assert!(layout.browser_data_range().0 >= 2090);
        assert!(layout.history_record_block(1).unwrap() >= 2090);
        assert!(layout.history_record_count_capacity() > 10_000);
    }

    #[test]
    fn browser_storage_banks_are_disjoint_and_legacy_tail_maps_to_bank_one() {
        let layout = BrowserVaultLayout::new(15_872, 2090).unwrap();
        assert_eq!(layout.browser_bank_range(0), Some((13_310, 14_590)));
        assert_eq!(layout.browser_bank_range(1), Some((14_590, 15_870)));
        assert_eq!(layout.browser_bank_range(2), None);
        assert_eq!(layout.browser_metadata_block(0), Some(15_870));
        assert_eq!(layout.browser_metadata_block(1), Some(15_871));
        assert_eq!(layout.history_sequence_block(0), Some(13_308));
        assert_eq!(layout.history_record_block(1), Some(13_307));
        assert_eq!(layout.legacy_browser_bank_range(), Some((14_590, 15_870)));
    }

    #[test]
    fn two_bank_browser_layout_rejects_extents_that_overlap_fixed_media() {
        assert_eq!(BrowserVaultLayout::new(2_563, 2_090), None);
        assert_eq!(BrowserVaultLayout::new(4_000, 2_091), None);
    }
}
