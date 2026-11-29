//! Observation-only identity lookup. Never a retirement or admission authority.
use super::*;
fn exact_read_index(reads:impl Iterator<Item=Option<crate::qcom_qrtr_flow::Reservation>>,token:Option<crate::qcom_qrtr_flow::Reservation>)->Option<usize>{
 let token=token?;let mut matches=reads.enumerate().filter(|(_,r)|*r==Some(token));let(index,_)=matches.next()?;if matches.next().is_some(){return None;}Some(index)
}
impl Session{
 pub fn elf_freed_read_index(&self)->Option<usize>{exact_read_index(self.startup_prerequisites.reads.iter().map(|r|r.and_then(|r|r.diagnostic_reservation())),self.elf_tx_slots.as_ref()?.first_free?.reservation)}
}
#[cfg(test)]mod tests{
 use super::*;use crate::qcom_qrtr_flow::{Table,Destination};
 #[test]fn release_match_rejects_foreign_owner_even_same_sequence_and_route(){let d=Destination{node:0,port:0x22};let a=Table::<2>::new(1).unwrap().reserve(d).unwrap();let b=Table::<2>::new(1).unwrap().reserve(d).unwrap();assert_eq!(a.sequence(),b.sequence());assert_eq!(a.destination(),b.destination());assert_ne!(a,b);assert_eq!(exact_read_index([Some(a),Some(b)].into_iter(),Some(b)),Some(1));assert_eq!(exact_read_index([Some(a)].into_iter(),Some(b)),None);}
 #[test]fn release_match_requires_one_exact_token_and_rejects_missing_or_ambiguous(){let d=Destination{node:0,port:0x22};let mut t=Table::<4>::new(1).unwrap();let a=t.reserve(d).unwrap();let b=t.reserve(d).unwrap();assert_eq!(exact_read_index([None,Some(a),Some(b)].into_iter(),Some(a)),Some(1));assert_eq!(exact_read_index([Some(a),Some(a)].into_iter(),Some(a)),None);assert_eq!(exact_read_index([None].into_iter(),Some(a)),None);assert_eq!(exact_read_index([None].into_iter(),None),None);}
 #[test]fn release_match_rejects_other_generation_and_reused_slot(){let d=Destination{node:0,port:0x22};let a=Table::<2>::new(1).unwrap().reserve(d).unwrap();let b=Table::<2>::new(2).unwrap().reserve(d).unwrap();assert_eq!(a.sequence(),b.sequence());assert_eq!(exact_read_index([Some(b)].into_iter(),Some(a)),None);assert_eq!(exact_read_index([Some(a)].into_iter(),Some(a)),Some(0));}
 #[test]fn release_capture_keeps_opening_reservation_through_refill_and_reset(){
  let mut s=Session::new(Config{local_node:1,peer_node:0,local_channel:1,remote_channel:2},1).unwrap();
  let mut table=Table::<4>::new(1).unwrap();let a=table.reserve(Destination{node:0,port:0x22}).unwrap();let b=table.reserve(Destination{node:0,port:0x22}).unwrap();
  let slots=::core::array::from_fn(|i|s.elf_tx_slot(i));let first=ElfTxFull{at:None,slots};let mut opening=[None;TX_SLOTS];opening[1]=Some(a);
  s.elf_tx_slots=Some(ElfTxSlots{opening_reservations:opening,request:RequestHandle{owner:1,generation:1,intent:1},first,latest:first,failures:1,first_free:None,admitted:None,admitted_slot:None,admitted_empty:0,finished:false});
  s.elf_tx_slots.as_mut().unwrap().latest.slots[1].remote=0xfeed;
  s.observe_elf_tx_freed(1,1);assert_eq!(s.elf_tx_slots().unwrap().first_free.unwrap().reservation,Some(a));
  s.elf_tx_slots.as_mut().unwrap().opening_reservations[1]=Some(b);s.observe_elf_tx_freed(1,1);assert_eq!(s.elf_tx_slots().unwrap().first_free.unwrap().reservation,Some(a));
  s.reset_after_transport_reset(2).unwrap();assert!(s.elf_tx_slots().is_none());
 }
}
