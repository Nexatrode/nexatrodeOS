//! Pure scoped bookkeeping outcomes; never physical validation authority.
use super::*;
impl RuntimeDomain{
 pub(super)fn show_elf_peer_snapshot(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_sample_callers(d,owner);d.replace_line(1,"ELF PEER SNAPSHOT SKIP");
  d.header_label(14,"OTHER / PEER TRY SKIP REF BAD OVER");
  let w=owner.elf_sample_costs();let open=w.is_some_and(|w|w.pending==Some(32));
  let other=w.map_or([u32::MAX;7],|w|{let b=w.other;[b.attempts,b.failures,b.calls[0],b.calls[1],b.calls[2],self.time_from_us(Some(0),(!open).then(||b.total_ticks()).flatten()),u32::from(b.flags)|(u32::from(open)<<8)]});
  d.wire_row(14,2,&other.map(|v|(v,8)));
  let fields=owner.elf_sample_costs().map_or([u32::MAX;5],|w|[w.peer_snapshot[0],w.peer_snapshot[1],w.peer_snapshot[2],w.peer_snapshot[3],u32::from(w.overflow)]);
  d.wire_row(14,3,&fields.map(|v|(v,8)));
 }
}
