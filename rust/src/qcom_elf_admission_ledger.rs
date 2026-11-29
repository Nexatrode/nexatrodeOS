//! Passive bounded copy of snapshots already taken at normal admission checks.
use super::ElfWindowSnapshot;
pub(super) fn record(rows:&mut[Option<ElfWindowSnapshot>;8],omitted:&mut u32,attempts:u32,snapshot:ElfWindowSnapshot){
 let n=attempts.saturating_sub(1)as usize;
 if n<8{rows[n]=Some(snapshot);}else{rows.copy_within(5..8,4);rows[7]=Some(snapshot);*omitted=omitted.saturating_add(1);}
}
#[cfg(test)]mod tests{
 use super::*;
 fn snapshot(n:u32)->ElfWindowSnapshot{ElfWindowSnapshot{at:Some(n as u64*19),sequence:n*2,reason:(n%3)as u8,count:2,gates:n as u16,entries:[None;2]}}
 #[test]fn ledger_keeps_all_attempts_and_success_without_changing_snapshot(){let mut rows=[None;8];let mut omitted=0;for n in 1..=8{let s=snapshot(n);record(&mut rows,&mut omitted,n,s);assert_eq!(rows[n as usize-1],Some(s));}assert_eq!(omitted,0);}
 #[test]fn ledger_preserves_opening_four_tail_four_and_saturating_omissions(){let mut rows=[None;8];let mut omitted=0;for n in 1..=14{record(&mut rows,&mut omitted,n,snapshot(n));}assert_eq!(rows.map(|s|s.unwrap().sequence),[2,4,6,8,22,24,26,28]);assert_eq!(omitted,6);omitted=u32::MAX;record(&mut rows,&mut omitted,15,snapshot(15));assert_eq!(omitted,u32::MAX);assert_eq!(rows[7],Some(snapshot(15)));}
}
