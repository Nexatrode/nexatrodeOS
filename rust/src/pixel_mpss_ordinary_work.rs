//! Raw validated copy and trusted consume/return evidence; no new observations.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_ordinary_work(&self,d:&Display,owner:&ModemOwner){
  d.replace_line(1,"ORDINARY RETURN WORK");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let delta=|a,b|self.time_from_us(a,b);let span=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let s=owner.service_registry_trace();let t=s.txn4;let e=s.elf;let trace=owner.ordinary_rx_trace();let costs=owner.reuse_cycle_costs();
  row(2,"ERROR POLL COPY_N OMIT TAILS RETURNS",&[self.error,trace.polls,trace.total,trace.omitted,trace.tail_total,trace.return_total]);
  row(3,"TX4 RX Q PUB DONE RX_Q Q_PUB",&[age(t.and_then(|t|t.received)),age(t.and_then(|t|t.queued)),age(t.and_then(|t|t.published)),age(t.and_then(|t|t.done)),delta(t.and_then(|t|t.received),t.and_then(|t|t.queued)),delta(t.and_then(|t|t.queued),t.and_then(|t|t.published))]);
  row(4,"ELF RX Q PUB DONE RX_Q Q_PUB",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done)),delta(e.and_then(|e|e.received),e.and_then(|e|e.queued)),delta(e.and_then(|e|e.queued),e.and_then(|e|e.published))]);
  row(5,"STATUS CURSOR READ CTRL US TIMED N ALL",&[]);
  for p in 0..3{let(sum,_)=costs.aggregate(p);let calls=trace.all_call_totals(p).0;let v=[p as u32,span(sum.map(|d|d.time[0])),span(sum.map(|d|d.time[1])),span(sum.map(|d|d.time[2])),span(sum.map(|d|d.time[3])),calls.map_or(u32::MAX,|d|d[0]),calls.map_or(u32::MAX,|d|d[1]),calls.map_or(u32::MAX,|d|d[2]),calls.map_or(u32::MAX,|d|d[3])];d.wire_row(6,p,&v.map(|v|(v,8)));}
  d.wire_row(6,3,&[costs.aggregate(0).1,costs.aggregate(1).1,costs.aggregate(2).1,trace.all_call_totals(0).1,trace.all_call_totals(1).1,trace.all_call_totals(2).1,trace.total,trace.omitted,trace.invalidated].map(|v|(v,8)));
  row(7,"IDLE PENDING EARLY DEFER NO_RET BAD_TAIL",&[trace.idle,trace.pending,trace.early,trace.deferred,trace.unmatched_return,trace.tail_mismatch]);
  row(8,"RAW ORD POS CHCMD ID BYTES QRTR META QMI",&[]);
  for i in 0..12{let r=trace.records[i];let c=costs.records[i].filter(|c|r.is_some_and(|r|r.ordinal==c.ordinal));let h=r.and_then(|r|r.head).unwrap_or([u32::MAX;7]);
   let a=r.map(|r|[r.ordinal,r.position,h[0],h[1],r.bytes,h[3],h[4],h[5],h[6]]).unwrap_or([u32::MAX;9]);let mut b=[u32::MAX;9];
   if let Some(r)=r{b[0]=r.ordinal;b[1]=r.flags;b[2]=r.return_command.unwrap_or(u32::MAX);for p in 0..3{let d=c.and_then(|_|costs.phase(i,p));b[3+p*2]=span(d.and_then(|d|d.time.into_iter().try_fold(0u64,u64::checked_add)));b[4+p*2]=r.all_calls(p).and_then(|d|d.into_iter().try_fold(0u32,u32::checked_add)).filter(|n|*n!=u32::MAX).unwrap_or(u32::MAX);}}
   d.wire_row(9+i/2,i%2*2,&a.map(|v|(v,8)));d.wire_row(9+i/2,i%2*2+1,&b.map(|v|(v,8)));
  }
  row(15,"FINAL WAIT INVALID NO_HDR PAIR EXTRA",&[trace.records.iter().flatten().filter(|r|r.flags&2!=0).count()as u32,trace.records.iter().flatten().filter(|r|r.flags&6==6&&r.flags&24==0).count()as u32,trace.invalidated,trace.records.iter().flatten().filter(|r|r.head.is_none()).count()as u32,u32::from(owner.registry_window_trace().target.is_some()),owner.reuse_ack_rx_trace().total]);
  row(16,"DETAIL ORD STATUS CURSOR READ CTRL US N",&[]);
  for i in 0..12{let r=trace.records[i];let aligned=costs.records[i].is_some_and(|c|r.is_some_and(|r|r.ordinal==c.ordinal));for p in 0..3{let v=if let Some(r)=r{let d=aligned.then(||costs.phase(i,p)).flatten();let calls=r.all_calls(p);[r.ordinal,span(d.map(|d|d.time[0])),span(d.map(|d|d.time[1])),span(d.map(|d|d.time[2])),span(d.map(|d|d.time[3])),calls.map_or(u32::MAX,|d|d[0]),calls.map_or(u32::MAX,|d|d[1]),calls.map_or(u32::MAX,|d|d[2]),calls.map_or(u32::MAX,|d|d[3])]}else{[u32::MAX;9]};d.wire_row(17+(i*3+p)/4,(i*3+p)%4,&v.map(|v|(v,8)));}}
  row(26,"TIME VALID 0 1 2 CALL VALID 0 1 2",&[costs.aggregate(0).1,costs.aggregate(1).1,costs.aggregate(2).1,trace.all_call_totals(0).1,trace.all_call_totals(1).1,trace.all_call_totals(2).1]);
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));row(28,"IPA FLAGS REG DRIVER COMMIT RESP PENDING",&[flags.unwrap_or(u32::MAX),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
 }
}
