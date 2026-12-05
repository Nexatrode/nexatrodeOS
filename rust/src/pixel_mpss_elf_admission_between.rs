/* ELF_ADMISSION_BETWEEN_BEGIN */
//! Projection of retained admission owners and checked physical receive/pass records.
use super::*;
impl RuntimeDomain {
 pub(super) fn show_elf_admission_between(&self,d:&Display,owner:&ModemOwner){
  for n in 2..=28 {d.replace_line(n,"");}d.replace_line(1,"ELF ADMISSION AND RX");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let delta=|a,b|self.time_from_us(a,b);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut fields=[(0,8);6];for(i,v)in v.iter().enumerate(){fields[i]=(*v,8);}d.header_row(n,true,&fields[..v.len()]);};
  let wire=|n,lane,v:&[u32]|{let mut fields=[(0,8);9];for(i,v)in v.iter().enumerate(){fields[i]=(*v,8);}d.wire_row(n,lane,&fields[..v.len()]);};
  let s=owner.service_registry_trace();let e=s.elf;let w=owner.elf_window_trace();let history=owner.registry_window_trace();
  row(2,"ERROR TRIES OMIT RECEIPTS OMIT FLAGS",&[self.error,w.map_or(u32::MAX,|w|w.attempts),w.map_or(u32::MAX,|w|w.ledger_omitted),w.map_or(u32::MAX,|w|w.receipt_count),w.map_or(u32::MAX,|w|w.receipt_omitted),w.map_or(u32::MAX,|w|w.flags)]);
  row(3,"ELF RX Q PUB DONE RX_Q Q_PUB",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done)),delta(e.and_then(|e|e.received),e.and_then(|e|e.queued)),delta(e.and_then(|e|e.queued),e.and_then(|e|e.published))]);
  row(4,"RX_END ENTER SELECT TRY1 LAST ADMIT",&[age(e.and_then(|e|e.dispatch.receive_pass_end)),age(e.and_then(|e|e.dispatch.registry_entered)),age(e.and_then(|e|e.dispatch.selected)),age(w.and_then(|w|w.ledger[0]).and_then(|a|a.at)),age(w.and_then(|w|w.last_failure).and_then(|a|a.at)),age(w.and_then(|w|w.admitted).and_then(|a|a.at))]);
  row(5,"RETAINED TX4 RX Q PUB DONE TX3 PUB DONE",&[age(s.txn4.and_then(|t|t.received)),age(s.txn4.and_then(|t|t.queued)),age(s.txn4.and_then(|t|t.published)),age(s.txn4.and_then(|t|t.done)),age(history.predecessor.and_then(|t|t.published_at)),age(history.predecessor.and_then(|t|t.done_at))]);
  row(6,"ELF WAITS NONE PEER TXCAP FLOW CREDIT CAP",&e.map_or([u32::MAX;6],|e|e.waits_by_reason));
  d.header_label(7,"TRY AT SEQ REASON N GATES A_TXFLAGS ID B_TXFLAGS ID");
  for i in 0..8 {let a=w.and_then(|w|w.ledger[i]);let left=a.and_then(|a|a.entries[0]);let right=a.and_then(|a|a.entries[1]);let pack=|v:personal_os_rust_server::qcom_glink_qmi::ElfWindowEntry|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind);
   wire(8+i/4,i%4,&[age(a.and_then(|a|a.at)),a.map_or(u32::MAX,|a|a.sequence),a.map_or(u32::MAX,|a|u32::from(a.reason)),a.map_or(u32::MAX,|a|u32::from(a.count)),a.map_or(u32::MAX,|a|u32::from(a.gates)),left.map_or(u32::MAX,pack),left.map_or(u32::MAX,|v|v.remote_intent),right.map_or(u32::MAX,pack),right.map_or(u32::MAX,|v|v.remote_intent)]);
  }
  let blocker=e.and_then(|e|e.blocker);row(10,"EXACT BLOCKER TX FLAGS WAIT TURN PUB DONE",&[blocker.map_or(u32::MAX,|b|u32::from(b.transaction)),blocker.map_or(u32::MAX,|b|u32::from(b.flags_at_wait)),age(blocker.and_then(|b|b.wait)),age(blocker.and_then(|b|b.first_turn)),age(blocker.and_then(|b|b.published)),age(blocker.and_then(|b|b.done))]);
  let pair=history.target.filter(|p|p.older_transaction==3&&p.newer_transaction==4&&p.peer.node==0&&p.peer.port==9&&p.publication.is_none_or(|v|v.transaction==4));let pressure=pair.and_then(|p|p.publication);
  row(11,"PAIR3_4 N0P9 STATE CALLS MASK TXN BYTES",&[u32::from(pair.is_some()),pair.map_or(u32::MAX,|p|if p.publication_frozen{2}else{1}),pressure.map_or(u32::MAX,|p|p.calls),pressure.map_or(u32::MAX,|p|p.mask),pressure.map_or(u32::MAX,|p|u32::from(p.transaction)),pressure.map_or(u32::MAX,|p|u32::from(p.bytes))]);
  d.header_label(12,"PAIR PRIORITY GATES0_7");wire(12,2,&pressure.map_or([u32::MAX;8],|p|p.turn_gates));
  d.header_label(13,"PAIR GRANT GATES0_5 / 6_B");let gates=pressure.map_or([u32::MAX;12],|p|p.grant_gates);wire(13,2,&gates[..6]);wire(13,3,&gates[6..]);
  let t=owner.elf_between_trace();row(14,"BETWEEN PRESENT FIN INVALID FAIL OVER LOST",&[u32::from(t.is_some()),t.map_or(u32::MAX,|t|u32::from(t.finished)),t.map_or(u32::MAX,|t|u32::from(t.invalidated)),t.map_or(u32::MAX,|t|u32::from(t.failed)),t.map_or(u32::MAX,|t|u32::from(t.overflow)),t.map_or(u32::MAX,|t|t.lost_passes)]);
  d.header_label(15,"BETWEEN WR N OMIT RX N OMIT LAST / IO ST CUR READ CTRL");wire(15,2,&[t.map_or(u32::MAX,|t|t.writer_count),t.map_or(u32::MAX,|t|t.writer_omitted),t.map_or(u32::MAX,|t|t.rx_count),t.map_or(u32::MAX,|t|t.rx_omitted),t.map_or(u32::MAX,|t|t.last_pass)]);
  let io=core::array::from_fn::<_,4,_>(|i|t.and_then(|t|t.io_arm.zip(t.io_end)).and_then(|(a,b)|(a[i]!=u32::MAX&&b[i]!=u32::MAX).then(||b[i].checked_sub(a[i])).flatten()).unwrap_or(u32::MAX));wire(15,3,&io);
  d.header_label(16,"WR PASS START END CMD KIND FLAGS TXN P R");
  for i in 0..16{let r=t.and_then(|t|t.writers.get(i)).filter(|r|r.pass!=0);wire(17+i/4,i%4,&r.map_or([u32::MAX;9],|r|[r.pass,age((r.start!=u64::MAX).then_some(r.start)),age((r.end!=u64::MAX).then_some(r.end)),if r.result==0{u32::MAX}else{u32::from(r.command)},u32::from(r.kind),u32::from(r.flags),u32::from(r.transaction),if r.result==0{u32::MAX}else{r.parameter},u32::from(r.result)]));}
  d.header_label(21,"RX TAIL COMMIT ORD PREV_PASS TAIL H0 H1 H2 H3 H4 H5");
  for i in 0..16{let r=t.and_then(|t|t.rx.get(i)).filter(|r|r.ordinal!=0);wire(22+i/4,i%4,&r.map_or([u32::MAX;9],|r|[r.ordinal,r.pass,r.position,r.head[0],r.head[1],r.head[2],r.head[3],r.head[4],r.head[5]]));}
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);row(26,"ELF READ ABS VIS AHEAD CORE OWNER",&[age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),age(f.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  d.header_label(28,"OUTER ROUTER SERVICE GAP TOTAL / CALLS R S BAD");wire(28,2,&core::array::from_fn::<_,4,_>(|i|self.time_from_us(Some(0),self.elf_runtime_phases.summary().map(|t|t[i]))));wire(28,3,&[self.elf_runtime_phases.calls[0],self.elf_runtime_phases.calls[1],u32::from(self.elf_runtime_phases.invalid)]);
 }
}
/* ELF_ADMISSION_BETWEEN_END */
