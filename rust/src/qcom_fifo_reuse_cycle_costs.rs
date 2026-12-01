//! Passive CPU-side counter copies at existing protocol boundaries.
use super::*;
impl<I:Io> Adapter<I>{pub fn reuse_cycle_costs(&self)->&CycleCosts{&self.ring.reuse_cycles}}

impl<I:Io> Ring<I>{
 pub(super) fn reuse_cycle_snapshot(&self)->CostSnapshot{CostSnapshot{/* ORDINARY_RX_BEGIN */
#[cfg(feature="sunfish-ordinary-rx-return")]epoch:self.io.ordinary_io_epoch(),
/* ORDINARY_RX_END */
totals:self.io.elf_io_totals().map(|t|[t[0],t[1],t[2],t[3]]),calls:self.io.elf_io_calls()}}
 pub(super) fn capture_reuse_cycle_header(&mut self){
  let needed=self.reuse_ack_rx.records.iter().flatten().any(|r|r.head_state==1&&self.reuse_cycles.records.iter().flatten().any(|c|c.ordinal==r.ordinal&&!c.accepted));
  if !needed{return;}let s=self.reuse_cycle_snapshot();
  for r in self.reuse_ack_rx.records.iter().flatten().filter(|r|r.head_state==1){self.reuse_cycles.accept(r.ordinal,s);}
 }
 pub(super) fn capture_reuse_cycle_consume(&mut self,start:u32){
  let needed=self.reuse_ack_rx.records.iter().flatten().any(|r|r.head_state==1&&r.post[0]==start&&self.reuse_cycles.records.iter().flatten().any(|c|c.ordinal==r.ordinal&&c.accepted&&!c.consumed));
  if !needed{return;}let s=self.reuse_cycle_snapshot();
  for r in self.reuse_ack_rx.records.iter().flatten().filter(|r|r.head_state==1&&r.post[0]==start){self.reuse_cycles.consume(r.ordinal,s);}
 }
}
