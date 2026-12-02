//! Scoped sample counters only; all physical checks remain in the original body.
use super::*;
impl RuntimeDomain{
 pub(super)fn show_elf_sample_callers(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_completion_work(d,owner);d.replace_line(1,"ELF SAMPLE COST CALLERS");
  let w=owner.elf_sample_costs();let span=|v|self.time_from_us(Some(0),v);
  d.header_label(5,"FILE LINE N ERR ST CUR CTL US FLAG");
  d.wire_row(5,2,&w.map_or([u32::MAX;7],|w|[w.count,w.failures,w.entries.iter().flatten().count()as u32,w.other.attempts,w.pending.map_or(u32::MAX,|v|v as u32),u32::from(w.invalid),u32::from(w.overflow)]).map(|v|(v,8)));
  for i in 0..32{
   let b=w.and_then(|w|w.entries[i]);let open=w.is_some_and(|w|w.pending==Some(i));
   let fields=b.map_or([u32::MAX;9],|b|[b.site[0],b.site[1],b.attempts,b.failures,b.calls[0],b.calls[1],b.calls[2],span((!open).then(||b.total_ticks()).flatten()),u32::from(b.flags)|(u32::from(open)<<8)]);
   d.wire_row(6+i/4,i%4,&fields.map(|v|(v,8)));
  }
  d.header_label(14,"OTHER N ERR ST CUR CTL US FLAG");
  let open=w.is_some_and(|w|w.pending==Some(32));
  let fields=w.map_or([u32::MAX;7],|w|{let b=w.other;[b.attempts,b.failures,b.calls[0],b.calls[1],b.calls[2],span((!open).then(||b.total_ticks()).flatten()),u32::from(b.flags)|(u32::from(open)<<8)]});
  d.wire_row(14,2,&fields.map(|v|(v,8)));
 }
}
