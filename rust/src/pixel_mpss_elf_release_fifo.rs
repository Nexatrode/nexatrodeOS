//! Both EFS windows, correlated to the original full-pool reservation.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_elf_release_fifo(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_queued_writer(d,owner);d.replace_line(1,"ELF RELEASE FIFO");
  let e=owner.service_registry_trace().elf;let c=owner.elf_tx_slots();let free=c.and_then(|c|c.first_free);let token=free.and_then(|f|f.reservation);let matched=owner.elf_freed_read_index();
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut fields=[(0,8);6];for(i,v)in v.iter().enumerate(){fields[i]=(*v,8);}d.header_row(n,true,&fields[..v.len()]);};
  row(4,"FULL FIRST LAST N FREE SLOT CAUSE",&[age(c.and_then(|c|c.first.at)),age(c.and_then(|c|c.latest.at)),c.map_or(0,|c|c.failures),age(free.and_then(|f|f.at)),free.map_or(u32::MAX,|f|u32::from(f.slot)),free.map_or(u32::MAX,|f|u32::from(f.cause))]);
  row(5,"FREED META LEN_SENT SRC DST INTENT",&free.map_or([u32::MAX;5],|f|{let r=f.original;[(u32::from(r.kind)<<24)|(u32::from(r.flags)<<16)|u32::from(r.op),(u32::from(r.len)<<16)|u32::from(r.sent),r.source.port,r.destination.port,r.remote]}));
  row(6,"TOKEN LO HI SRCNODE DSTNODE READIDX",&[token.map_or(u32::MAX,|t|t.sequence()as u32),token.map_or(u32::MAX,|t|(t.sequence()>>32)as u32),free.map_or(u32::MAX,|f|f.original.source.node),free.map_or(u32::MAX,|f|f.original.destination.node),matched.map_or(u32::MAX,|i|i as u32)]);
  for (n,index,fifo) in [(7,2,owner.first_efs_reply_fifo()),(13,3,owner.efs_reply_fifo())]{
   let r=owner.startup_prerequisites().reads[index];
   // A sequence, route or intent match alone is insufficient for correlation.
   let fifo=fifo.filter(|f|r.is_some_and(|r|r.diagnostic_reservation()==f.reservation));
   let exact=token.is_some()&&fifo.is_some_and(|f|f.reservation==token)&&matched==Some(index);
   row(n,if index==2{"EFS1 PEER FLAGS RECORD LO HI EXACT"}else{"EFS2 PEER FLAGS RECORD LO HI EXACT"},&[r.map_or(u32::MAX,|r|r.peer.port),r.map_or(0,|r|r.flags),fifo.map_or(u32::MAX,|f|f.record as u32),fifo.map_or(u32::MAX,|f|(f.record>>32)as u32),u32::from(exact)]);
   row(n+1,"RX DISPATCH QUEUE PUB DONE CLOSE",&[age(r.and_then(|r|r.received)),age(r.and_then(|r|r.dispatched)),age(r.and_then(|r|r.queued)),age(r.and_then(|r|r.published)),age(r.and_then(|r|r.done)),age(r.and_then(|r|r.close))]);
   row(n+2,"INTENT BASE UNREAD CLOSE FIN EVICT",&[fifo.map_or(u32::MAX,|f|f.intent),age(fifo.and_then(|f|f.armed)),fifo.map_or(u32::MAX,|f|f.unread_at_arm),fifo.and_then(|f|f.unread_at_close).unwrap_or(u32::MAX),fifo.map_or(0,|f|u32::from(f.fifo.finished)),fifo.map_or(0,|f|f.fifo.history_evictions)]);
   let bounds=fifo.and_then(|f|f.fifo.completion);
   row(n+3,"TAIL ABSENT VISIBLE AHEAD VIS_CLOSE",&[age(fifo.and_then(|f|f.fifo.peer_tail_at)),age(bounds.and_then(|b|b.last_absent)),age(bounds.and_then(|b|b.first_visible)),bounds.and_then(|b|b.bytes_ahead).map_or(u32::MAX,|n|n as u32),bounds.and_then(|b|b.visible_at_close).map_or(u32::MAX,u32::from)]);
   row(n+4,"OP CODE BYTES PORT ATTEMPTS",&[r.map_or(u32::MAX,|r|r.opcode),r.map_or(u32::MAX,|r|r.number),r.map_or(u32::MAX,|r|r.reply_bytes as u32),r.map_or(u32::MAX,|r|r.local_port),r.map_or(0,|r|r.attempts)]);
   row(n+5,"PUB_TAIL DONE_TAIL CLOSE_TAIL",&[self.time_from_us(r.and_then(|r|r.published),fifo.and_then(|f|f.fifo.peer_tail_at)),self.time_from_us(fifo.and_then(|f|f.fifo.peer_tail_at),r.and_then(|r|r.done)),self.time_from_us(fifo.and_then(|f|f.fifo.peer_tail_at),r.and_then(|r|r.close))]);
  }
  let target=matched.and_then(|i|owner.startup_prerequisites().reads[i]);
  row(19,"TARGET KIND PEER FLAGS RECORD LO HI",&[target.map_or(u32::MAX,|r|u32::from(r.kind)),target.map_or(u32::MAX,|r|r.peer.port),target.map_or(0,|r|r.flags),target.and_then(|r|r.record_sequence()).map_or(u32::MAX,|s|s as u32),target.and_then(|r|r.record_sequence()).map_or(u32::MAX,|s|(s>>32)as u32)]);
  row(20,"TARGET RX DISPATCH Q PUB DONE CLOSE",&[age(target.and_then(|r|r.received)),age(target.and_then(|r|r.dispatched)),age(target.and_then(|r|r.queued)),age(target.and_then(|r|r.published)),age(target.and_then(|r|r.done)),age(target.and_then(|r|r.close))]);
  let retry=owner.elf_capacity_turn_trace();row(21,"RETRY ARM ENTRY END FLAGS SLOT RESULT",&[age(retry.armed),age(retry.entered),age(retry.ended),retry.flags,retry.free_slot.map_or(u32::MAX,u32::from),u32::from(retry.result)]);
  let w=owner.elf_window_trace();let writer=w.map(|w|&w.writer);row(22,"WRITER FIRST LAST N MASK US GAP",&[age(writer.and_then(|w|w.first)),age(writer.and_then(|w|w.last)),writer.map_or(0,|w|w.passes),writer.and_then(|w|w.publication).map_or(0,|p|p.mask),span(writer.and_then(|w|w.total)),span(writer.and_then(|w|w.max_gap))]);
  row(23,"FREE_EMPTY ADMIT SLOT EMPTY TRIES",&[free.map_or(u32::MAX,|f|u32::from(f.empty_mask)),age(c.and_then(|c|c.admitted)),c.and_then(|c|c.admitted_slot).map_or(u32::MAX,u32::from),c.map_or(u32::MAX,|c|u32::from(c.admitted_empty)),w.map_or(0,|w|w.attempts)]);
  row(24,"ORIG ACKDONE ELF DONE",&[age(owner.original_tftp_write_trace().and_then(|w|w.ack.done_at)),age(e.and_then(|e|e.done))]);
  let fifo=owner.elf_reply_fifo();row(25,"ELF TAIL ABSENT VISIBLE AHEAD CORE",&[age(fifo.and_then(|f|f.fifo.peer_tail_at)),age(fifo.and_then(|f|f.fifo.completion).and_then(|b|b.last_absent)),age(fifo.and_then(|f|f.fifo.completion).and_then(|b|b.first_visible)),fifo.and_then(|f|f.fifo.completion).and_then(|b|b.bytes_ahead).map_or(u32::MAX,|n|n as u32),age(e.and_then(|e|e.done))]);
  let rx=self.router.elf_full_rx_trace();row(26,"EARLY FULLRX RX RETRY TX FULLSKIPS",&[owner.elf_receive_handoff_trace()[0],rx.flags,rx.received,rx.retry,rx.published,retry.full_skips]);
  row(28,"MATCH EFS1 EFS2 UNKNOWN FINISHED",&[u32::from(matched==Some(2)),u32::from(matched==Some(3)),u32::from(matched.is_none()),c.map_or(0,|c|u32::from(c.finished))]);
 }
}
