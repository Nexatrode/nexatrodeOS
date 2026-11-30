//! Render the exact registry target and every retained TX4 control header.
//! No new observation, clock, transport check or scheduling decision.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_tx4_publication_chain(&self,d:&Display,owner:&ModemOwner){
/* TX4_REUSE_ACK_BEGIN */
  #[cfg(feature="sunfish-tx4-reuse-ack-turn")]
  d.replace_line(1,"TX4 REUSE ACK TURN");
  #[cfg(not(feature="sunfish-tx4-reuse-ack-turn"))]
/* TX4_REUSE_ACK_END */
  d.replace_line(1,"TX4 PUBLICATION CHAIN");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);let delta=|a,b|self.time_from_us(a,b);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let s=owner.service_registry_trace();let e=s.elf;let t=s.txn4;let target=owner.registry_window_trace().target;let p=target.and_then(|t|t.publication);let pre=target.map(|t|t.prearm);let window=owner.elf_window_trace();let work=owner.registry_control_work();let reserve=owner.elf_bounded_reserve_status();
  row(2,"ERROR RES_USED MATCH FLAGS TRY L_OMIT",&[self.error,reserve[2],u32::from(owner.elf_bounded_trace_matches()),window.map_or(0,|w|w.flags),window.map_or(0,|w|w.attempts),window.map_or(0,|w|w.ledger_omitted)]);
  row(3,"TX4 RX Q PUB DONE RX_Q Q_PUB",&[age(t.and_then(|t|t.received)),age(t.and_then(|t|t.queued)),age(t.and_then(|t|t.published)),age(t.and_then(|t|t.done)),delta(t.and_then(|t|t.received),t.and_then(|t|t.queued)),delta(t.and_then(|t|t.queued),t.and_then(|t|t.published))]);
  row(4,"ELF RX Q PUB DONE RX_Q Q_PUB",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done)),delta(e.and_then(|e|e.received),e.and_then(|e|e.queued)),delta(e.and_then(|e|e.queued),e.and_then(|e|e.published))]);
  row(5,"TARGET OLD NEW NODE PORT Q OWN_DONE",&[target.map_or(u32::MAX,|t|u32::from(t.older_transaction)),target.map_or(u32::MAX,|t|u32::from(t.newer_transaction)),target.map_or(u32::MAX,|t|t.peer.node),target.map_or(u32::MAX,|t|t.peer.port),age(target.and_then(|t|t.queued_at)),age(pre.and_then(|p|p.own_done_at))]);
  for i in 0..8{let a=window.and_then(|w|w.ledger[i]);let left=a.and_then(|a|a.entries[0]);let right=a.and_then(|a|a.entries[1]);let v=[age(a.and_then(|a|a.at)),a.map_or(u32::MAX,|a|a.sequence),a.map_or(u32::MAX,|a|u32::from(a.reason)),a.map_or(u32::MAX,|a|u32::from(a.count)),a.map_or(u32::MAX,|a|u32::from(a.gates)),left.map_or(u32::MAX,|v|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind)),left.map_or(u32::MAX,|v|v.remote_intent),right.map_or(u32::MAX,|v|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind)),right.map_or(u32::MAX,|v|v.remote_intent)];d.wire_row(6+i/4,i%4,&v.map(|v|(v,8)));}

  row(8,"TX4 CALL MASK TXN BYTES FROZEN ACK_AGE",&[p.map_or(u32::MAX,|p|p.calls),p.map_or(u32::MAX,|p|p.mask),p.map_or(u32::MAX,|p|u32::from(p.transaction)),p.map_or(u32::MAX,|p|u32::from(p.bytes)),target.map_or(u32::MAX,|t|u32::from(t.publication_frozen)),span(p.and_then(|p|p.ack.max_age))]);
  let gates=p.map_or([u32::MAX;8],|p|p.turn_gates);let g=p.map_or([u32::MAX;12],|p|p.grant_gates);
  row(9,"ORDINARY GATES 0 1 2 3 4 5",&gates[..6]);
  row(10,"ORD 6 7 BORROWED 0 1 2 3",&[gates[6],gates[7],g[0],g[1],g[2],g[3]]);
  row(11,"BORROWED GATES 4 5 6 7 8 9",&g[4..10]);
  row(12,"BORROW A B ACKS BLOCK RET AD",&[g[10],g[11],p.map_or(u32::MAX,|p|p.ack.sent),p.map_or(u32::MAX,|p|p.ack.blocked),p.map_or(u32::MAX,|p|p.ack.done_ahead),p.map_or(u32::MAX,|p|p.ack.ads_ahead)]);
  row(13,"WORK START END RX TX OMIT SHOWN",&[age(work.and_then(|w|w.start)),age(work.and_then(|w|w.end)),work.map_or(0,|w|w.rx),work.map_or(0,|w|w.tx),work.map_or(0,|w|w.omitted),work.map_or(0,|w|w.headers.iter().flatten().count()as u32)]);
  row(14,"WORK FIN BAD NOCLK OTHER NODE PORT",&[work.map_or(0,|w|u32::from(w.finished)),work.map_or(0,|w|w.unparsed),work.map_or(0,|w|w.unknown_times),work.map_or(0,|w|w.other_commands),work.map_or(u32::MAX,|w|w.peer.node),work.map_or(u32::MAX,|w|w.peer.port)]);
  // All40 retained slots, first16/latest24 if the producer overflows. No view trim.
  for i in 0..40{let h=work.and_then(|w|w.headers[i]);let q=h.and_then(|h|h.qrtr);let meta=q.and_then(|q|if q[0]==6{h.and_then(|h|h.del_client)}else{Some([q[1],q[2]])});let v=[age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|u32::from(h.tx)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),h.map_or(u32::MAX,|h|u32::from(h.bytes)),q.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),h.and_then(|h|h.qmi).map_or(u32::MAX,|q|(u32::from(q.1)<<16)|u32::from(q.2))];d.wire_row(15+i/4,i%4,&v.map(|v|(v,8)));}
  row(25,"PREARM FIRST Q_FLAGS FLAGS GATE N DONE",&[age(pre.and_then(|p|p.first_pass_at)),pre.map_or(u32::MAX,|p|p.queued_flags),pre.and_then(|p|p.first_flags).unwrap_or(u32::MAX),pre.and_then(|p|p.first_gate).map_or(u32::MAX,u32::from),pre.map_or(u32::MAX,|p|p.passes),age(pre.and_then(|p|p.own_done_at))]);
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);row(26,"ELF READ ABS VIS AHEAD CORE OWNER",&[age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),age(f.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));row(28,"IPA FLAGS REG DRIVER COMMIT RESP PENDING",&[flags.unwrap_or(u32::MAX),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
 }
}
