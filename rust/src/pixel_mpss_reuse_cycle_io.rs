//! Pure borrowed view of existing counter snapshots and retained RX identities.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_reuse_cycle_io(&self,d:&Display,owner:&ModemOwner){
  d.replace_line(1,"REUSE CYCLE IO COSTS");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let delta=|a,b|self.time_from_us(a,b);let span=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let s=owner.service_registry_trace();let t=s.txn4;let e=s.elf;let target=owner.registry_window_trace().target;let p=target.and_then(|t|t.publication);let work=owner.registry_control_work();let trace=owner.reuse_ack_rx_trace();let cycles=owner.reuse_cycle_costs();
  row(2,"ERROR N OMIT CACHE HEAD CONSUMED",&[self.error,cycles.total,cycles.omitted,trace.cached_veto,cycles.records.iter().flatten().filter(|r|r.accepted).count()as u32,cycles.records.iter().flatten().filter(|r|r.consumed).count()as u32]);
  row(3,"TX4 RX Q PUB DONE RX_Q Q_PUB",&[age(t.and_then(|t|t.received)),age(t.and_then(|t|t.queued)),age(t.and_then(|t|t.published)),age(t.and_then(|t|t.done)),delta(t.and_then(|t|t.received),t.and_then(|t|t.queued)),delta(t.and_then(|t|t.queued),t.and_then(|t|t.published))]);
  row(4,"ELF RX Q PUB DONE RX_Q Q_PUB",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done)),delta(e.and_then(|e|e.received),e.and_then(|e|e.queued)),delta(e.and_then(|e|e.queued),e.and_then(|e|e.published))]);
  row(5,"PHASE STATUS CURSOR READ CONTROL US N",&[]);
  for phase in 0..4{let(sum,_)=cycles.aggregate(phase);let v=[phase as u32,span(sum.map(|d|d.time[0])),span(sum.map(|d|d.time[1])),span(sum.map(|d|d.time[2])),span(sum.map(|d|d.time[3])),sum.map_or(u32::MAX,|d|d.calls[0]),sum.map_or(u32::MAX,|d|d.calls[1]),sum.map_or(u32::MAX,|d|d.calls[2]),sum.map_or(u32::MAX,|d|d.calls[3])];d.wire_row(6,phase,&v.map(|v|(v,8)));}
  row(7,"A ORD ID RET RX CHCMD PARAM BYTES QMI C",&[]);
  for i in 0..12{let r=trace.records[i];let c=cycles.records[i].filter(|c|r.is_some_and(|r|r.ordinal==c.ordinal));let h=r.and_then(|r|r.head).filter(|_|c.is_some_and(|c|c.accepted));
   let a=r.map(|r|[r.ordinal,r.returned,age(r.return_at),age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|h.channel_command),h.map_or(u32::MAX,|h|h.parameter),h.map_or(u32::MAX,|h|h.bytes),h.and_then(|h|h.qmi).unwrap_or(u32::MAX),c.map_or(u32::MAX,|c|u32::from(c.consumed))]).unwrap_or([u32::MAX;9]);
   let mut b=[u32::MAX;9];if let Some(c)=c{b[0]=c.ordinal;for phase in 0..4{let d=cycles.phase(i,phase);b[1+phase*2]=span(d.and_then(|d|d.time.into_iter().try_fold(0u64,u64::checked_add)));b[2+phase*2]=d.and_then(|d|d.calls.into_iter().try_fold(0u32,u32::checked_add)).filter(|n|*n!=u32::MAX).unwrap_or(u32::MAX);}}
   d.wire_row(8+i/2,i%2*2,&a.map(|v|(v,8)));d.wire_row(8+i/2,i%2*2+1,&b.map(|v|(v,8)));
  }
  row(14,"WORK START END RX TX OMIT SHOWN",&[age(work.and_then(|w|w.start)),age(work.and_then(|w|w.end)),work.map_or(0,|w|w.rx),work.map_or(0,|w|w.tx),work.map_or(0,|w|w.omitted),work.map_or(0,|w|w.headers.iter().flatten().count()as u32)]);
  for i in 0..40{let h=work.and_then(|w|w.headers[i]);let q=h.and_then(|h|h.qrtr);let meta=q.and_then(|q|if q[0]==6{h.and_then(|h|h.del_client)}else{Some([q[1],q[2]])});let v=[age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|u32::from(h.tx)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),h.map_or(u32::MAX,|h|u32::from(h.bytes)),q.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),h.and_then(|h|h.qmi).map_or(u32::MAX,|q|(u32::from(q.1)<<16)|u32::from(q.2))];d.wire_row(15+i/4,i%4,&v.map(|v|(v,8)));}
  row(25,"VALID PHASE 0 1 2 3 RETAIN OMIT",&[cycles.aggregate(0).1,cycles.aggregate(1).1,cycles.aggregate(2).1,cycles.aggregate(3).1,cycles.records.iter().flatten().count()as u32,cycles.omitted]);
  row(26,"CALL MASK ACK BLOCK FRESH_RX SPACE",&[p.map_or(u32::MAX,|p|p.calls),p.map_or(u32::MAX,|p|p.mask),p.map_or(u32::MAX,|p|p.ack.sent),p.map_or(u32::MAX,|p|p.ack.blocked),trace.rx_veto,trace.space]);
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));row(28,"IPA FLAGS REG DRIVER COMMIT RESP PENDING",&[flags.unwrap_or(u32::MAX),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
 }
}
