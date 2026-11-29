//! Existing exact ELF writer evidence; this overlay adds no observations or policy.
use super::*;
impl RuntimeDomain {
 pub(super) fn show_elf_queued_writer(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_early_service(d,owner);d.replace_line(1,"ELF QUEUED WRITER");
  let s=owner.service_registry_trace();let e=s.elf;let window=owner.elf_window_trace();let writer=window.map(|w|&w.writer);let p=writer.and_then(|w|w.publication);let turn=owner.elf_queued_turn_trace();
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);let delta=|a,b|self.time_from_us(a,b);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let early=owner.elf_receive_handoff_trace();row(4,"EARLY FLAGS RX TX TRIES FULLRX",&[early[0],early[1],early[2],window.map_or(0,|w|w.attempts),self.router.elf_full_rx_trace().flags]);
  row(5,"TURN ARM ENTRY END FLAGS RX TX",&[age(turn.armed_at),age(turn.entry),age(turn.end),turn.flags,turn.received,turn.published]);
  row(6,"WRITER FIRST LAST N TIMED OMIT FLAGS",&[age(writer.and_then(|w|w.first)),age(writer.and_then(|w|w.last)),writer.map_or(0,|w|w.passes),writer.map_or(0,|w|w.timed),writer.map_or(0,|w|w.omitted),writer.map_or(0,|w|u32::from(w.finished)|(u32::from(w.active)<<1)|(u32::from(w.regressed)<<2))]);
  row(7,"WRITER US MAXGAP QFIRST LASTPUB",&[span(writer.and_then(|w|w.total)),span(writer.and_then(|w|w.max_gap)),delta(e.and_then(|e|e.queued),writer.and_then(|w|w.first)),delta(writer.and_then(|w|w.last),e.and_then(|e|e.published))]);
  row(8,"PUB CALLS MASK TXN BYTES",&[p.map_or(0,|p|p.calls),p.map_or(0,|p|p.mask),p.map_or(u32::MAX,|p|u32::from(p.transaction)),p.map_or(u32::MAX,|p|u32::from(p.bytes))]);
  let g=p.map_or([0;8],|p|p.turn_gates);row(9,"TURN GATES 0 1 2 3",&g[..4]);row(10,"TURN GATES 4 5 6 7",&g[4..]);
  let g=p.map_or([0;12],|p|p.grant_gates);row(11,"GRANT GATES 0 1 2 3",&g[..4]);row(12,"GRANT GATES 4 5 6 7",&g[4..8]);row(13,"GRANT GATES 8 9 A B",&g[8..]);
  row(14,"ACK SENT BLOCKED DONE ADS MAXAGE",&[p.map_or(0,|p|p.ack.sent),p.map_or(0,|p|p.ack.blocked),p.map_or(0,|p|p.ack.done_ahead),p.map_or(0,|p|p.ack.ads_ahead),span(p.and_then(|p|p.ack.max_age))]);
  for i in 0..8{let r=writer.and_then(|w|w.records[i]);row(15+i,"START END CMDKFTXN PARAM RESULT",&[age(r.and_then(|r|r.start)),age(r.and_then(|r|r.end)),r.map_or(u32::MAX,|r|(u32::from(r.command.min(255))<<24)|(u32::from(r.kind.min(15))<<20)|(u32::from(r.flags&15)<<16)|u32::from(r.transaction)),r.map_or(u32::MAX,|r|r.parameter),r.map_or(u32::MAX,|r|u32::from(r.result))]);}
  row(26,"PHASE US RX REG SELECT Q",&[delta(e.and_then(|e|e.received),e.and_then(|e|e.dispatch.receive_pass_end)),delta(e.and_then(|e|e.dispatch.receive_pass_end),e.and_then(|e|e.dispatch.registry_entered)),delta(e.and_then(|e|e.dispatch.registry_entered),e.and_then(|e|e.dispatch.selected)),delta(e.and_then(|e|e.dispatch.selected),e.and_then(|e|e.queued))]);
 }
}
