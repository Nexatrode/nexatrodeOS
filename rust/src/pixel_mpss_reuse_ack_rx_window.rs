//! Bounded ACK opportunities and their next normal physical RX acceptance.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_reuse_ack_rx_window(&self,d:&Display,owner:&ModemOwner){
  d.replace_line(1,"REUSE ACK RX WINDOW");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let delta=|a,b|self.time_from_us(a,b);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let s=owner.service_registry_trace();let e=s.elf;let t=s.txn4;let target=owner.registry_window_trace().target;let p=target.and_then(|t|t.publication);let work=owner.registry_control_work();let trace=owner.reuse_ack_rx_trace();
  row(2,"ERROR N OMIT CACHE RX SPACE",&[self.error,trace.total,trace.omitted,trace.cached_veto,trace.rx_veto,trace.space]);
  row(3,"TX4 RX Q PUB DONE RX_Q Q_PUB",&[age(t.and_then(|t|t.received)),age(t.and_then(|t|t.queued)),age(t.and_then(|t|t.published)),age(t.and_then(|t|t.done)),delta(t.and_then(|t|t.received),t.and_then(|t|t.queued)),delta(t.and_then(|t|t.queued),t.and_then(|t|t.published))]);
  row(4,"ELF RX Q PUB DONE RX_Q Q_PUB",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done)),delta(e.and_then(|e|e.received),e.and_then(|e|e.queued)),delta(e.and_then(|e|e.queued),e.and_then(|e|e.published))]);
  row(5,"TXN CALL MASK ACKS BLOCK FROZEN",&[p.map_or(u32::MAX,|p|u32::from(p.transaction)),p.map_or(u32::MAX,|p|p.calls),p.map_or(u32::MAX,|p|p.mask),p.map_or(u32::MAX,|p|p.ack.sent),p.map_or(u32::MAX,|p|p.ack.blocked),target.map_or(u32::MAX,|t|u32::from(t.publication_frozen))]);
  row(6,"A ORD ID US RES PRE_T H RX EARLY EXTRA",&[]);
  for i in 0..12{
   let r=trace.records[i];let selected=r.and_then(|r|r.selected).unwrap_or([u32::MAX;3]);let head=r.and_then(|r|r.head);let meta=head.and_then(|h|h.meta).unwrap_or([u32::MAX;2]);
   let a=r.map(|r|[r.ordinal,r.returned,age(r.return_at),r.result,r.pre[0],r.pre[1],r.pre[2],r.pre[3],r.extra]).unwrap_or([u32::MAX;9]);
   let b=r.map(|r|[selected[0],selected[1],selected[2],r.io,u32::from(r.cached),r.post[0],r.post[1],r.post[2],r.post[3]]).unwrap_or([u32::MAX;9]);
   let c=r.map(|r|[r.head_state,age(head.and_then(|h|h.at)),head.map_or(u32::MAX,|h|h.channel_command),head.map_or(u32::MAX,|h|h.parameter),head.map_or(u32::MAX,|h|h.bytes),head.and_then(|h|h.qrtr).unwrap_or(u32::MAX),meta[0],meta[1],head.and_then(|h|h.qmi).unwrap_or(u32::MAX)]).unwrap_or([u32::MAX;9]);
   for (lane,v)in [a,b,c].iter().enumerate(){d.wire_row(7+(i*3+lane)/4,(i*3+lane)%4,&v.map(|v|(v,8)));}
  }
  row(16,"WORK START END RX TX OMIT SHOWN",&[age(work.and_then(|w|w.start)),age(work.and_then(|w|w.end)),work.map_or(0,|w|w.rx),work.map_or(0,|w|w.tx),work.map_or(0,|w|w.omitted),work.map_or(0,|w|w.headers.iter().flatten().count()as u32)]);
  for i in 0..40{let h=work.and_then(|w|w.headers[i]);let q=h.and_then(|h|h.qrtr);let meta=q.and_then(|q|if q[0]==6{h.and_then(|h|h.del_client)}else{Some([q[1],q[2]])});let v=[age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|u32::from(h.tx)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),h.map_or(u32::MAX,|h|u32::from(h.bytes)),q.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),h.and_then(|h|h.qmi).map_or(u32::MAX,|q|(u32::from(q.1)<<16)|u32::from(q.2))];d.wire_row(17+i/4,i%4,&v.map(|v|(v,8)));}
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));row(28,"IPA FLAGS REG DRIVER COMMIT RESP PENDING",&[flags.unwrap_or(u32::MAX),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
 }
}
