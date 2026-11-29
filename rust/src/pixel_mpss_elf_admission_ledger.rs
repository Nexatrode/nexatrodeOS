//! Every retained normal admission attempt, plus phase and predecessor clocks.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_elf_admission_ledger(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_release_fifo(d,owner);d.replace_line(1,"ELF ADMISSION LEDGER");
  let s=owner.service_registry_trace();let e=s.elf;let w=owner.elf_window_trace();let c=owner.elf_tx_slots();let free=c.and_then(|c|c.first_free);let age=|t|self.time_from_us(Some(self.runtime_started),t);let delta=|a,b|self.time_from_us(a,b);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut fields=[(0,8);6];for(i,v)in v.iter().enumerate(){fields[i]=(*v,8);}d.header_row(n,true,&fields[..v.len()]);};
  row(4,"RXEND REG_ENTER SELECT PHASE US",&[age(e.and_then(|e|e.dispatch.receive_pass_end)),age(e.and_then(|e|e.dispatch.registry_entered)),age(e.and_then(|e|e.dispatch.selected)),delta(e.and_then(|e|e.received),e.and_then(|e|e.dispatch.receive_pass_end)),delta(e.and_then(|e|e.dispatch.receive_pass_end),e.and_then(|e|e.dispatch.registry_entered)),delta(e.and_then(|e|e.dispatch.registry_entered),e.and_then(|e|e.dispatch.selected))]);
  let prior=owner.registry_window_trace().predecessor;let fifo=owner.registry_reply_fifo();
  row(5,"TX3 PUB TAIL VIS DONE TX4 PUB DONE",&[age(prior.and_then(|p|p.published_at)),age(fifo.and_then(|f|f.peer_tail_at)),age(fifo.and_then(|f|f.completion).and_then(|b|b.first_visible)),age(prior.and_then(|p|p.done_at)),age(s.txn4.and_then(|t|t.published)),age(s.txn4.and_then(|t|t.done))]);
  let reads=owner.startup_prerequisites();row(6,"EFS1 PUB DONE CLOSE EFS2 PUB DONE CLOSE",&[age(reads.reads[2].and_then(|r|r.published)),age(reads.reads[2].and_then(|r|r.done)),age(reads.reads[2].and_then(|r|r.close)),age(reads.reads[3].and_then(|r|r.published)),age(reads.reads[3].and_then(|r|r.done)),age(reads.reads[3].and_then(|r|r.close))]);
  row(7,"FULL FIRST LAST N FREE SLOT CAUSE",&[age(c.and_then(|c|c.first.at)),age(c.and_then(|c|c.latest.at)),c.map_or(0,|c|c.failures),age(free.and_then(|f|f.at)),free.map_or(u32::MAX,|f|u32::from(f.slot)),free.map_or(u32::MAX,|f|u32::from(f.cause))]);
  row(8,"FREE META LEN_SENT SRC DST INTENT",&free.map_or([u32::MAX;5],|f|{let r=f.original;[(u32::from(r.kind)<<24)|(u32::from(r.flags)<<16)|u32::from(r.op),(u32::from(r.len)<<16)|u32::from(r.sent),r.source.port,r.destination.port,r.remote]}));
  row(9,"ATTEMPTS OMIT RECEIPTS OMIT LAST FLAGS",&[w.map_or(0,|w|w.attempts),w.map_or(0,|w|w.ledger_omitted),w.map_or(0,|w|w.receipt_count),w.map_or(0,|w|w.receipt_omitted),w.and_then(|w|w.last_before_admission).map_or(u32::MAX,u32::from),w.map_or(0,|w|w.flags)]);
  for i in 0..8{let a=w.and_then(|w|w.ledger[i]);row(10+i*2,"TRY AT SEQUENCE REASON COUNT GATES",&[age(a.and_then(|a|a.at)),a.map_or(u32::MAX,|a|a.sequence),a.map_or(u32::MAX,|a|u32::from(a.reason)),a.map_or(u32::MAX,|a|u32::from(a.count)),a.map_or(u32::MAX,|a|u32::from(a.gates))]);
   let pack=|v:personal_os_rust_server::qcom_glink_qmi::ElfWindowEntry|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind);
   let left=a.and_then(|a|a.entries[0]);let right=a.and_then(|a|a.entries[1]);row(11+i*2,"OWNER A TXN_FLAGS_KIND ID OWNER B ID",&[left.map_or(u32::MAX,pack),left.map_or(u32::MAX,|v|v.remote_intent),right.map_or(u32::MAX,pack),right.map_or(u32::MAX,|v|v.remote_intent)]);
  }
  let r=owner.elf_capacity_turn_trace();row(26,"RETRY ARM ENTER END FLAGS SLOT RESULT",&[age(r.armed),age(r.entered),age(r.ended),r.flags,r.free_slot.map_or(u32::MAX,u32::from),u32::from(r.result)]);
  let f=owner.elf_reply_fifo();row(28,"ACK_DONE FREE_Q Q_PUB WRITER TAIL VIS",&[age(owner.original_tftp_write_trace().and_then(|w|w.ack.done_at)),delta(free.and_then(|f|f.at),e.and_then(|e|e.queued)),delta(e.and_then(|e|e.queued),e.and_then(|e|e.published)),w.map_or(0,|w|w.writer.passes),age(f.and_then(|f|f.fifo.peer_tail_at)),age(f.and_then(|f|f.fifo.completion).and_then(|b|b.first_visible))]);
 }
}
