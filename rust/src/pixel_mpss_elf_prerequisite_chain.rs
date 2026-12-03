//! Existing exact admission owners, registry grant gates and receipts; no producer changes.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_elf_prerequisite_chain(&self,d:&Display,owner:&ModemOwner){
  for n in 2..=28{d.replace_line(n,"");}/* TX4_CREDIT_ACK_BEGIN */
#[cfg(feature="sunfish-tx4-credit-ack-turn")]
d.replace_line(1,"TX4 CREDIT ACK TURN");
#[cfg(not(feature="sunfish-tx4-credit-ack-turn"))]
/* TX4_CREDIT_ACK_END */
d.replace_line(1,"ELF PREREQUISITE CHAIN");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);let delta=|a,b|self.time_from_us(a,b);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let s=owner.service_registry_trace();let e=s.elf;let w=owner.elf_window_trace();let c=owner.elf_tx_slots();let free=c.and_then(|c|c.first_free);
  row(2,"ERROR TRIES OMIT RECEIPTS OMIT FLAGS",&[self.error,w.map_or(0,|w|w.attempts),w.map_or(0,|w|w.ledger_omitted),w.map_or(0,|w|w.receipt_count),w.map_or(0,|w|w.receipt_omitted),w.map_or(0,|w|w.flags)]);
  row(3,"ELF RX Q PUB DONE RX_Q Q_PUB",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done)),delta(e.and_then(|e|e.received),e.and_then(|e|e.queued)),delta(e.and_then(|e|e.queued),e.and_then(|e|e.published))]);
  row(4,"RX_END ENTER SELECT TRY1 LAST ADMIT",&[age(e.and_then(|e|e.dispatch.receive_pass_end)),age(e.and_then(|e|e.dispatch.registry_entered)),age(e.and_then(|e|e.dispatch.selected)),age(w.and_then(|w|w.ledger[0]).and_then(|a|a.at)),age(w.and_then(|w|w.last_failure).and_then(|a|a.at)),age(w.and_then(|w|w.admitted).and_then(|a|a.at))]);
  let history=owner.registry_window_trace();
  let pair=history.target.filter(|p|p.older_transaction==3&&p.newer_transaction==4&&p.peer.node==0&&p.peer.port==9&&p.publication.is_none_or(|v|v.transaction==4));
  let pressure=pair.and_then(|p|p.publication);let converted=pair.and_then(|p|p.conversion.first);let pre=pair.map(|p|p.prearm);let grant=history.predecessor.and_then(|p|p.grant);
  row(5,"TX4 RX Q PUB DONE Q_ELF PUB_ELF",&[age(s.txn4.and_then(|t|t.received)),age(s.txn4.and_then(|t|t.queued)),age(s.txn4.and_then(|t|t.published)),age(s.txn4.and_then(|t|t.done)),delta(s.txn4.and_then(|t|t.queued),e.and_then(|e|e.queued)),delta(s.txn4.and_then(|t|t.published),e.and_then(|e|e.queued))]);
  row(6,"PAIR STATE CALLS MASK TXN BYTES",&[u32::from(pair.is_some()),pair.map_or(u32::MAX,|p|if p.publication_frozen{2}else{1}),pressure.map_or(u32::MAX,|p|p.calls),pressure.map_or(u32::MAX,|p|p.mask),pressure.map_or(u32::MAX,|p|u32::from(p.transaction)),pressure.map_or(u32::MAX,|p|u32::from(p.bytes))]);
  let wire=|n,lane,v:&[u32]|{let mut f=[(0,8);8];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.wire_row(n,lane,&f[..v.len()]);};
  d.header_label(7,"TX4 PRIORITY GATES0_7");wire(7,2,&pressure.map_or([u32::MAX;8],|p|p.turn_gates));
  d.header_label(8,"TX4 GRANT GATES0_5 / 6_B");let gates=pressure.map_or([u32::MAX;12],|p|p.grant_gates);wire(8,2,&gates[..6]);wire(8,3,&gates[6..]);
  row(9,"TX4 ARM AD ACK BACKING REQUEST ARMS",&[age(converted.and_then(|g|g.armed_at)),age(converted.and_then(|g|g.advertised_at)),age(converted.and_then(|g|g.ack_at)),converted.map_or(u32::MAX,|g|g.intent),converted.map_or(u32::MAX,|g|g.request_intent),pair.map_or(u32::MAX,|p|p.conversion.arms)]);
  row(10,"TX4 FIRST OWN_RETURN PASSES QFLAGS FFLAGS GATE",&[age(pre.and_then(|p|p.first_pass_at)),age(pre.and_then(|p|p.own_done_at)),pre.map_or(u32::MAX,|p|p.passes),pre.map_or(u32::MAX,|p|p.queued_flags),pre.and_then(|p|p.first_flags).unwrap_or(u32::MAX),pre.and_then(|p|p.first_gate).map_or(u32::MAX,u32::from)]);
  row(11,"TX3 RESERVED AD ACK INT TX4_EXIT AT",&[age(grant.and_then(|g|g.converted_at)),age(grant.and_then(|g|g.advertised_at)),age(grant.and_then(|g|g.ack_at)),grant.map_or(u32::MAX,|g|g.intent),converted.and_then(|g|g.exit).map_or(u32::MAX,|v|u32::from(v.0)),age(converted.and_then(|g|g.exit).and_then(|v|v.1))]);
  row(12,"TX4 ACK_SENT BLOCK DONE_AHEAD ADS AGE PRIOR_DONE",&[pressure.map_or(u32::MAX,|p|p.ack.sent),pressure.map_or(u32::MAX,|p|p.ack.blocked),pressure.map_or(u32::MAX,|p|p.ack.done_ahead),pressure.map_or(u32::MAX,|p|p.ack.ads_ahead),span(pressure.and_then(|p|p.ack.max_age)),owner.registry_reply_fifo().map_or(u32::MAX,|f|u32::from(f.finished))]);
  row(13,"ELF WAITS NONE PEER TXCAP FLOW CREDIT CAP",&e.map_or([u32::MAX;6],|e|e.waits_by_reason));
  row(14,"FULL FIRST LAST N FREE SLOT_CAUSE_EMPTY ADMIT",&[age(c.and_then(|c|c.first.at)),age(c.and_then(|c|c.latest.at)),c.map_or(0,|c|c.failures),age(free.and_then(|f|f.at)),free.map_or(u32::MAX,|f|(u32::from(f.slot)<<16)|(u32::from(f.cause)<<8)|u32::from(f.empty_mask)),c.and_then(|c|c.admitted_slot.map(|i|(u32::from(i)<<8)|u32::from(c.admitted_empty))).unwrap_or(u32::MAX)]);
  d.header_label(15,"TRY AT SEQ REASON N GATES A_TXFLAGS ID B_TXFLAGS ID");
  for i in 0..8{let a=w.and_then(|w|w.ledger[i]);let left=a.and_then(|a|a.entries[0]);let right=a.and_then(|a|a.entries[1]);let pack=|v:personal_os_rust_server::qcom_glink_qmi::ElfWindowEntry|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind);
   d.wire_row(16+i/4,i%4,&[(age(a.and_then(|a|a.at)),8),(a.map_or(u32::MAX,|a|a.sequence),8),(a.map_or(u32::MAX,|a|u32::from(a.reason)),8),(a.map_or(u32::MAX,|a|u32::from(a.count)),8),(a.map_or(u32::MAX,|a|u32::from(a.gates)),8),(left.map_or(u32::MAX,pack),8),(left.map_or(u32::MAX,|v|v.remote_intent),8),(right.map_or(u32::MAX,pack),8),(right.map_or(u32::MAX,|v|v.remote_intent),8)]);
  }
  d.header_label(20,"I PEER REC_LO HI INT AHEAD ARM_RX CLOSE_RX VIS_FIN EVICT");
  let reads=owner.startup_prerequisites();
  for(i,fifo)in [owner.first_efs_reply_fifo(),owner.efs_reply_fifo()].into_iter().enumerate(){let r=reads.reads[2+i];let fifo=fifo.filter(|f|f.reservation.is_some()&&r.is_some_and(|r|r.diagnostic_reservation()==f.reservation));let b=fifo.and_then(|f|f.fifo.completion);
   row(18+i,if i==0{"EFS1 PUB TAIL ABS VIS DONE CLOSE"}else{"EFS2 PUB TAIL ABS VIS DONE CLOSE"},&[age(r.and_then(|r|r.published)),age(fifo.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),age(r.and_then(|r|r.done)),age(r.and_then(|r|r.close))]);
   d.wire_row(21,i,&[(i as u32+1,1),(r.map_or(u32::MAX,|r|r.peer.port),8),(fifo.map_or(u32::MAX,|f|f.record as u32),8),(fifo.map_or(u32::MAX,|f|(f.record>>32)as u32),8),(fifo.map_or(u32::MAX,|f|f.intent),8),(b.and_then(|b|b.bytes_ahead).map_or(u32::MAX,|n|n as u32),8),(fifo.map_or(u32::MAX,|f|f.unread_at_arm),8),(fifo.and_then(|f|f.unread_at_close).unwrap_or(u32::MAX),8),(fifo.map_or(u32::MAX,|f|(b.and_then(|b|b.visible_at_close).map_or(0xFF,u32::from)<<8)|u32::from(f.fifo.finished)),8),(fifo.map_or(u32::MAX,|f|f.fifo.history_evictions),8)]);
  }
  let prior=owner.registry_window_trace().predecessor;let f=owner.registry_reply_fifo();row(22,"TX3 PUB TAIL VIS DONE TX4 PUB DONE",&[age(prior.and_then(|p|p.published_at)),age(f.and_then(|f|f.peer_tail_at)),age(f.and_then(|f|f.completion).and_then(|b|b.first_visible)),age(prior.and_then(|p|p.done_at)),age(s.txn4.and_then(|t|t.published)),age(s.txn4.and_then(|t|t.done))]);
  let writer=w.map(|w|&w.writer);row(23,"WRITER FIRST LAST N MASK US MAXGAP",&[age(writer.and_then(|w|w.first)),age(writer.and_then(|w|w.last)),writer.map_or(0,|w|w.passes),writer.and_then(|w|w.publication).map_or(u32::MAX,|p|p.mask),span(writer.and_then(|w|w.total)),span(writer.and_then(|w|w.max_gap))]);
  d.header_label(24,"RECEIPT AT SEQ TXN INT REMAIN MATCH TARGET");
  for i in 0..4{let r=w.and_then(|w|w.receipts[i]);d.wire_row(25,i,&[(age(r.and_then(|r|r.at)),8),(r.map_or(u32::MAX,|r|r.sequence),8),(r.map_or(u32::MAX,|r|u32::from(r.transaction)),8),(r.map_or(u32::MAX,|r|r.remote_intent),8),(r.map_or(u32::MAX,|r|u32::from(r.remaining)),8),(r.map_or(u32::MAX,|r|u32::from(r.matched_last_failure)),8),(r.map_or(u32::MAX,|r|u32::from(r.target)),8)]);}
  let fifo=owner.elf_reply_fifo();row(26,"ELF TAIL VIS AHEAD CORE ACK_DONE FREE_Q",&[age(fifo.and_then(|f|f.fifo.peer_tail_at)),age(fifo.and_then(|f|f.fifo.completion).and_then(|b|b.first_visible)),fifo.and_then(|f|f.fifo.completion).and_then(|b|b.bytes_ahead).map_or(u32::MAX,|n|n as u32),age(e.and_then(|e|e.done)),age(owner.original_tftp_write_trace().and_then(|w|w.ack.done_at)),delta(free.and_then(|f|f.at),e.and_then(|e|e.queued))]);
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let work=owner.registry_control_work();row(28,"WIN_FIN POOL_FIN WRITER_FLAGS LAST_RCPT WORK_N OMIT",&[w.map_or(0,|w|u32::from(w.finished)),c.map_or(0,|c|u32::from(c.finished)),writer.map_or(0,|w|u32::from(w.finished)|(u32::from(w.active)<<1)|(u32::from(w.regressed)<<2)),w.and_then(|w|w.last_before_admission).map_or(u32::MAX,u32::from),work.map_or(u32::MAX,|w|w.headers.iter().flatten().count()as u32),work.map_or(u32::MAX,|w|w.omitted)]);
 }
}
