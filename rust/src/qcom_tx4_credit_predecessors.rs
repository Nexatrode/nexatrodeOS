/* TX4_CREDIT_PREDECESSORS_BEGIN */
//! Read-only normally ready Resume metadata, never an admission token.
use super::*;
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct Tx4CreditCandidate{pub slot:u32,pub ready_count:u32,pub source:Address,pub destination:Address,pub len:u32,pub sent:u32,pub remote:u32}
impl Session{
 #[inline(never)]
 pub(crate) fn tx4_credit_candidate(&self)->Option<Tx4CreditCandidate>{
  let mut first=None;let mut count=0u32;
  for (slot,tx) in self.transmit.iter().enumerate(){
   if tx.len==0||tx.sent==tx.len||!matches!(tx.kind,TxKind::Resume){continue;}
   let Some(remote)=self.ready_remote_for_transmit(tx)else{continue;};count+=1;
   if first.is_none(){first=Some(Tx4CreditCandidate{slot:slot as u32,ready_count:0,
    source:Address{node:word(&tx.bytes,8),port:word(&tx.bytes,12)},
    destination:Address{node:word(&tx.bytes,24),port:word(&tx.bytes,28)},
    len:tx.len as u32,sent:tx.sent as u32,remote:self.remote[remote]?.id});}
  }
  first.map(|mut c|{c.ready_count=count;c})
 }
}
/* TX4_CREDIT_PREDECESSORS_END */
