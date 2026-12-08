/* ZERO_TABLE_GROUPS_BEGIN */
use super::{PreparedPage, verify_pairs};
use super::super::table_bursts as baseline;

fn words(kind: usize) -> [u64; 512] {
    core::array::from_fn(|i| {
        let group = i / 8;
        let selected = match kind { 0 => false, 1 => (group % 16) & (1 << ((i % 8) / 2)) != 0, _ => true };
        if selected { (i as u64 + 1).wrapping_mul(0x9187350b647ac2e9) } else { 0 }
    })
}
fn oracle(words: &[u64; 512], pair: usize) -> u128 {
    assert!(pair < 256, "attempted live pair {pair}");
    let mut bytes = [0u8; 16];
    bytes[..8].copy_from_slice(&words[pair * 2].to_ne_bytes());
    bytes[8..].copy_from_slice(&words[pair * 2 + 1].to_ne_bytes());
    u128::from_ne_bytes(bytes)
}
#[test]
fn zero_groups_private_classification_matches_independent_word_oracle() {
    for kind in 0..3 {
        let words = words(kind); let prepared = PreparedPage::new(words);
        let mut expected = 0u64;
        for g in 0..64 { if words[g*8..g*8+8].iter().all(|w| *w == 0) { expected |= 1 << g; } }
        assert_eq!(prepared.zero_groups(), expected);
        assert_eq!(core::mem::size_of::<PreparedPage>(), 4104);
    }
}
#[test]
fn zero_groups_success_reads_each_pair_once_in_ascending_order() {
    for kind in 0..3 {
        let words = words(kind); let prepared = PreparedPage::new(words); let mut seen = Vec::new();
        assert!(verify_pairs(&prepared, |pair| { seen.push(pair); oracle(&words, pair) }));
        assert_eq!(seen, (0..256).collect::<Vec<_>>());
    }
}
#[test]
fn zero_groups_checks_every_bit_of_zero_and_mixed_pages() {
    for kind in 0..2 {
        let words = words(kind); let prepared = PreparedPage::new(words);
        for bit in 0..32768 {
            assert!(!verify_pairs(&prepared, |pair| oracle(&words, pair) ^ if pair == bit / 128 { 1u128 << (bit % 128) } else { 0 }), "kind{kind} bit{bit}");
        }
    }
}
#[test]
fn zero_groups_corruption_never_reads_past_existing_current_group() {
    for kind in 0..3 {
        let words = words(kind); let prepared = PreparedPage::new(words);
        for bad in 0..256 {
            let mut seen = Vec::new();
            assert!(!verify_pairs(&prepared, |pair| { seen.push(pair); oracle(&words, pair) ^ u128::from(pair == bad) }));
            assert_eq!(seen, (0..((bad/4+1)*4)).collect::<Vec<_>>(), "kind{kind} bad{bad}");
        }
    }
}
#[test]
fn zero_groups_reader_panic_stops_without_any_later_read() {
    for kind in 0..2 {
        let words = words(kind); let prepared = PreparedPage::new(words);
        for stop in 0..256 {
            let mut seen = Vec::new();
            let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| verify_pairs(&prepared, |pair| {
                seen.push(pair); if pair == stop { panic!("injected RAM read panic"); } oracle(&words, pair)
            })));
            assert!(result.is_err()); assert_eq!(seen, (0..=stop).collect::<Vec<_>>());
        }
    }
}
#[test]
fn zero_groups_results_and_read_sequences_match_existing_comparator() {
    for kind in 0..3 {
        let words = words(kind); let prepared = PreparedPage::new(words);
        for bad in 0..=256 {
            let mut before = Vec::new(); let mut after = Vec::new();
            let a = baseline::verify_pairs(&words, |pair| { before.push(pair); oracle(&words, pair) ^ u128::from(pair == bad) });
            let b = verify_pairs(&prepared, |pair| { after.push(pair); oracle(&words, pair) ^ u128::from(pair == bad) });
            assert_eq!((b, after), (a, before), "kind{kind} bad{bad}");
        }
    }
}
/* ZERO_TABLE_GROUPS_END */
