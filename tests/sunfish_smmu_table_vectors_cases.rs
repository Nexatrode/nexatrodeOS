/* TABLE_VECTORS_BEGIN */
use super::*;
use super::super::{PreparedPage, verify_pairs as scalar};
fn words(kind:usize)->[u64;512]{core::array::from_fn(|i|match kind{0=>0,1=>if i/8%3==0{0}else{(i as u64+1).wrapping_mul(0x9187350b647ac2e9)},_=>!(i as u64*97)})}
fn vector(words:&[u64;512],pair:usize)->uint64x2_t{
 assert!(pair<256);let lanes=[words[pair*2],words[pair*2+1]];
 // SAFETY: local array has exactlytwo initialized lanes.
 unsafe{vld1q_u64(lanes.as_ptr())}
}
fn bits(words:&[u64;512],pair:usize)->u128{let mut bytes=[0;16];bytes[..8].copy_from_slice(&words[pair*2].to_ne_bytes());bytes[8..].copy_from_slice(&words[pair*2+1].to_ne_bytes());u128::from_ne_bytes(bytes)}
#[test]fn table_vectors_success_reads_all_pairs_once_in_order(){
 for kind in 0..3{let w=words(kind);let p=PreparedPage::new(w);let mut reads=Vec::new();assert!(verify_pairs(&p,|i|{reads.push(i);vector(&w,i)}));assert_eq!(reads,(0..256).collect::<Vec<_>>());}
}
#[test]fn table_vectors_every_word_bit_is_checked(){
 for kind in 0..3{let w=words(kind);let p=PreparedPage::new(w);for bit in 0..32768{let mut corrupt=w;corrupt[bit/64]^=1<<(bit%64);assert!(!verify_pairs(&p,|i|vector(&corrupt,i)),"kind{kind} bit{bit}");}}
}
#[test]fn table_vectors_corruption_stops_at_same_group_as_scalar(){
 for kind in 0..3{let w=words(kind);let p=PreparedPage::new(w);for bad in 0..=256{let mut corrupt=w;if bad<256{corrupt[bad*2]^=1;}let(mut a,mut b)=(Vec::new(),Vec::new());let x=verify_pairs(&p,|i|{a.push(i);vector(&corrupt,i)});let y=scalar(&p,|i|{b.push(i);bits(&corrupt,i)});assert_eq!((x,a.clone()),(y,b));assert_eq!(a,(0..if bad==256{256}else{(bad/4+1)*4}).collect::<Vec<_>>());}}
}
#[test]fn table_vectors_reader_panic_prevents_later_reads(){
 let w=words(1);let p=PreparedPage::new(w);for stop in 0..256{let mut seen=Vec::new();let z=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||verify_pairs(&p,|i|{seen.push(i);if i==stop{panic!("read fault");}vector(&w,i)})));assert!(z.is_err());assert_eq!(seen,(0..=stop).collect::<Vec<_>>());}
}
#[test]fn table_vectors_multiple_lane_errors_cannot_cancel(){
 for kind in 0..3{let w=words(kind);let p=PreparedPage::new(w);for group in 0..64{for lanes in [[1,u64::MAX,0,0,0,0,0,0],[1,1,1,1,1,1,1,1],[0,0,0,0,1<<32,0,0,0],[0,0,0,0,0,0,0,1<<63]]{let mut corrupt=w;for i in 0..8{corrupt[group*8+i]^=lanes[i];}assert!(!verify_pairs(&p,|i|vector(&corrupt,i)));}}}
}
#[test]fn table_vectors_expected_page_is_owned_and_not_live_alias(){
 let mut source=words(1);let p=PreparedPage::new(source);let original=source;source.fill(0);assert!(verify_pairs(&p,|i|vector(&original,i)));assert!(!verify_pairs(&p,|i|vector(&source,i)));
}
/* TABLE_VECTORS_END */
