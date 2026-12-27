#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum FreshBrowserActivation {
    Initialize,
    CommitStagedBootstrap { slot: usize },
    DenyOccupied,
    CorruptMetadata,
}

pub const fn decide_fresh_browser_activation(
    unrecognized_metadata: bool,
    staged_bootstrap_slot: Option<usize>,
    reserved_extent_clear: bool,
) -> FreshBrowserActivation {
    if unrecognized_metadata {
        return FreshBrowserActivation::CorruptMetadata;
    }
    if !reserved_extent_clear {
        return FreshBrowserActivation::DenyOccupied;
    }
    match staged_bootstrap_slot {
        Some(slot) => FreshBrowserActivation::CommitStagedBootstrap { slot },
        None => FreshBrowserActivation::Initialize,
    }
}

pub const fn legacy_layout_is_writable(extra_bank_clear: bool, history_sequence_clear: bool) -> bool {
    extra_bank_clear && history_sequence_clear
}

#[cfg(test)]
mod tests {
    use super::{FreshBrowserActivation, decide_fresh_browser_activation, legacy_layout_is_writable};

    #[test]
    fn blank_clear_layout_is_initialized() {
        assert_eq!(
            decide_fresh_browser_activation(false, None, true),
            FreshBrowserActivation::Initialize
        );
    }

    #[test]
    fn interrupted_empty_bootstrap_is_resumed() {
        assert_eq!(
            decide_fresh_browser_activation(false, Some(1), true),
            FreshBrowserActivation::CommitStagedBootstrap { slot: 1 }
        );
    }

    #[test]
    fn fresh_layout_with_nonzero_reserved_extent_is_denied() {
        assert_eq!(
            decide_fresh_browser_activation(false, None, false),
            FreshBrowserActivation::DenyOccupied
        );
    }

    #[test]
    fn unrecognized_fresh_metadata_is_reported_corrupt() {
        assert_eq!(
            decide_fresh_browser_activation(true, None, true),
            FreshBrowserActivation::CorruptMetadata
        );
    }

    #[test]
    fn legacy_profile_requires_both_new_bank_and_history_sequence_clear() {
        assert!(legacy_layout_is_writable(true, true));
        assert!(!legacy_layout_is_writable(false, true));
        assert!(!legacy_layout_is_writable(true, false));
        assert!(!legacy_layout_is_writable(false, false));
    }
}
