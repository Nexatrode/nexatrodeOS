//! Existing full-pool ownership, first release and writer outcome in one panel.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_elf_admission_pool(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_queued_writer(d,owner);d.replace_line(1,"ELF ADMISSION POOL");
  let e=owner.service_registry_trace().elf;let c=owner.elf_tx_slots();let w=owner.elf_window_trace();let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut fields=[(0,8);6];for(i,v)in v.iter().enumerate(){fields[i]=(*v,8);}d.header_row(n,true,&fields[..v.len()]);};
  let retry=owner.elf_capacity_turn_trace();let rx=self.router.elf_full_rx_trace();
  row(4,"FULL FIRST LAST N END_RX RX SKIPS",&[age(c.and_then(|c|c.first.at)),age(c.and_then(|c|c.latest.at)),c.map_or(0,|c|c.failures),c.map_or(0,|c|u32::from(c.finished))|(rx.flags<<8),rx.received,retry.full_skips]);
  let f=c.and_then(|c|c.first_free);row(5,"FREE AT SLOT CAUSE EMPTY RETRY TX",&[age(f.and_then(|f|f.at)),f.map_or(u32::MAX,|f|u32::from(f.slot)),f.map_or(u32::MAX,|f|u32::from(f.cause)),f.map_or(u32::MAX,|f|u32::from(f.empty_mask)),rx.retry,rx.published]);
  let meta=|r:personal_os_rust_server::qcom_glink_qmi::ElfTxSlot| (u32::from(r.kind)<<24)|(u32::from(r.flags)<<16)|u32::from(r.op);
  let packet=|r:personal_os_rust_server::qcom_glink_qmi::ElfTxSlot| [meta(r),r.source.port,r.destination.port,r.remote];
  let extra=|r:personal_os_rust_server::qcom_glink_qmi::ElfTxSlot| [(u32::from(r.len)<<16)|u32::from(r.sent),(u32::from(r.transaction)<<16)|u32::from(r.message),r.source.node,r.destination.node];
  row(6,"FREED OPENING META SRC DST INTENT",&f.map_or([u32::MAX;4],|f|packet(f.original)));
  row(7,"FREED OPENING LEN SENT QMI NODES",&f.map_or([u32::MAX;4],|f|extra(f.original)));
  for i in 0..8{let r=c.map(|c|c.latest.slots[i]);row(8+i*2,"LAST SLOT META SRC DST INTENT",&r.map_or([u32::MAX;4],packet));row(9+i*2,"LEN SENT QMI SRCNODE DSTNODE",&r.map_or([u32::MAX;4],extra));}
  let changed=c.map_or(u32::MAX,|c|c.first.slots.iter().zip(c.latest.slots.iter()).enumerate().fold(0,|mask,(i,(a,b))|mask|(u32::from(a!=b)<<i)));
  row(24,"CHANGED ADMIT SLOT EMPTY TRIES EARLY",&[changed,age(c.and_then(|c|c.admitted)),c.and_then(|c|c.admitted_slot).map_or(u32::MAX,u32::from),c.map_or(u32::MAX,|c|u32::from(c.admitted_empty)),w.map_or(0,|w|w.attempts),owner.elf_receive_handoff_trace()[0]]);
  row(25,"RETRY ARM ENTRY END FLAGS SLOT RESULT",&[age(retry.armed),age(retry.entered),age(retry.ended),retry.flags,retry.free_slot.map_or(u32::MAX,u32::from),u32::from(retry.result)]);
  let writer=w.map(|w|&w.writer);let publication=writer.and_then(|w|w.publication);
  row(26,"WRITER FIRST LAST N MASK US GAP",&[age(writer.and_then(|w|w.first)),age(writer.and_then(|w|w.last)),writer.map_or(0,|w|w.passes),publication.map_or(0,|p|p.mask),span(writer.and_then(|w|w.total)),span(writer.and_then(|w|w.max_gap))]);
  let fifo=owner.elf_reply_fifo();row(28,"ELF READ VIS ACK RXEND ENTER SELECT",&[age(fifo.and_then(|f|f.fifo.peer_tail_at)),age(fifo.and_then(|f|f.fifo.completion).and_then(|r|r.first_visible)),age(owner.original_tftp_write_trace().and_then(|w|w.ack.done_at)),age(e.and_then(|e|e.dispatch.receive_pass_end)),age(e.and_then(|e|e.dispatch.registry_entered)),age(e.and_then(|e|e.dispatch.selected))]);
 }
}
