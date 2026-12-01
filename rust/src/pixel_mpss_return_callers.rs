//! Exact pending/returned sample-attempt callers; no new transport observations.
use super::*;
fn caller_sum(values:impl IntoIterator<Item=Option<u32>>)->Option<u32>{let(mut any,mut sum)=(false,0u32);for v in values{any=true;sum=sum.checked_add(v?)?;if sum==u32::MAX{return None;}}any.then_some(sum)}
impl RuntimeDomain{
 pub(super)fn show_return_callers(&self,d:&Display,owner:&ModemOwner){
/* TFTP_QUEUE_GATE_BEGIN */
/* TFTP_SELECT_BATCH_BEGIN */
  #[cfg(feature="sunfish-tftp-select-batch")]
  d.replace_line(1,"TFTP SELECT BATCH");
  #[cfg(not(feature="sunfish-tftp-select-batch"))]
/* TFTP_SELECT_BATCH_END */
  #[cfg(feature="sunfish-tftp-queue-one-gate")]
  d.replace_line(1,"TFTP QUEUE ONE GATE");
  #[cfg(not(feature="sunfish-tftp-queue-one-gate"))]
/* TFTP_QUEUE_GATE_END */
  d.replace_line(1,"RETURN SAMPLE CALLERS");let age=|t|self.time_from_us(Some(self.runtime_started),t);let delta=|a,b|self.time_from_us(a,b);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let trace=owner.ordinary_rx_trace();let sites=owner.return_sample_sites();let(selection,eligible)=trace.return_sample_selection();let chosen=selection.map(|i|i.and_then(|i|trace.records[i].as_ref()));let selected=chosen.iter().flatten().count()as u32;let waiting=trace.records.iter().flatten().filter(|r|r.flags&6==6&&r.flags&24==0).count()as u32;
  row(2,"ERROR COPIES OMIT SELECT WAIT SITES",&[self.error,trace.total,trace.omitted,selected,waiting,u32::from(sites.len)]);
  let s=owner.service_registry_trace();let t=s.txn4;let e=s.elf;
  row(3,"TX4 RX Q PUB DONE RX_Q Q_PUB",&[age(t.and_then(|t|t.received)),age(t.and_then(|t|t.queued)),age(t.and_then(|t|t.published)),age(t.and_then(|t|t.done)),delta(t.and_then(|t|t.received),t.and_then(|t|t.queued)),delta(t.and_then(|t|t.queued),t.and_then(|t|t.published))]);
  row(4,"ELF RX Q PUB DONE RX_Q Q_PUB",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done)),delta(e.and_then(|e|e.received),e.and_then(|e|e.queued)),delta(e.and_then(|e|e.queued),e.and_then(|e|e.published))]);
  row(5,"LAST FIVE CONSUMED FINAL BUFFERS A TO E",&[]);
  row(6,"ORD ID Q M0 M1 FLAGS DONE SAMPLES OTHER",&[]);
  for i in 0..6{let r=chosen.get(i).copied().flatten();let(mut a,mut b)=([u32::MAX;9],[u32::MAX;9]);if let Some(r)=r{let h=r.head.unwrap_or([u32::MAX;7]);let n=r.all_calls(2);let sample=r.sample_calls.total_count();let gap=n.and_then(|n|sample.and_then(|s|n[0].checked_sub(s)));let flags=u32::from(r.sample_calls.saturated)|(u32::from(n.is_some_and(|n|sample.is_some_and(|s|n[0]<s)))<<1)|(u32::from(r.flags&8==0)<<2)|(u32::from(r.sample_calls.other!=0)<<3);a=[r.ordinal,r.intent.unwrap_or(u32::MAX),h[3],h[4],h[5],r.flags,r.return_command.unwrap_or(u32::MAX),sample.unwrap_or(u32::MAX),r.sample_calls.other_count().unwrap_or(u32::MAX)];b=[r.ordinal,n.map_or(u32::MAX,|n|n[0]),n.map_or(u32::MAX,|n|n[1]),n.map_or(u32::MAX,|n|n[2]),n.map_or(u32::MAX,|n|n[3]),gap.unwrap_or(u32::MAX),flags,r.position,n.and_then(|n|n.into_iter().try_fold(0u32,u32::checked_add)).filter(|n|*n!=u32::MAX).unwrap_or(u32::MAX)];}d.wire_row(7+i/2,i%2*2,&a.map(|v|(v,8)));d.wire_row(7+i/2,i%2*2+1,&b.map(|v|(v,8)));}
  row(10,"COLUMNS A B C D E RECORD ORDINAL",&[chosen[0].map_or(u32::MAX,|r|r.ordinal),chosen[1].map_or(u32::MAX,|r|r.ordinal),chosen[2].map_or(u32::MAX,|r|r.ordinal),chosen[3].map_or(u32::MAX,|r|r.ordinal),chosen[4].map_or(u32::MAX,|r|r.ordinal)]);
  row(11,"SITE FILE LINE TOTAL A B C D E",&[]);
  for i in 0..32{let mut v=[u32::MAX;9];if i<usize::from(sites.len){v[0]=i as u32+1;v[1]=sites.entries[i][0];v[2]=sites.entries[i][1];v[3]=caller_sum(chosen.iter().flatten().map(|r|r.sample_calls.cell(i))).unwrap_or(u32::MAX);for j in 0..5{v[4+j]=chosen[j].and_then(|r|r.sample_calls.cell(i)).unwrap_or(u32::MAX);}}d.wire_row(12+i/4,i%4,&v.map(|v|(v,8)));}
  row(20,"ACTIVE SKIP OTHER SITES SELECT UNSEEN",&[sites.active,sites.skipped,sites.other,u32::from(sites.len),selected,eligible.saturating_sub(selected)]);
  let native:[u32;4]=::core::array::from_fn(|k|caller_sum(chosen.iter().flatten().map(|r|r.all_calls(2).map(|n|n[k]))).unwrap_or(u32::MAX));
  row(21,"SELECT STATUS CURSOR READ CTRL SAMP OTH",&[native[0],native[1],native[2],native[3],caller_sum(chosen.iter().flatten().map(|r|r.sample_calls.total_count())).unwrap_or(u32::MAX),caller_sum(chosen.iter().flatten().map(|r|r.sample_calls.other_count())).unwrap_or(u32::MAX)]);
  row(22,"ELIGIBLE SELECT DONE WAIT SAT INVALID",&[eligible,selected,chosen.iter().flatten().filter(|r|r.flags&8!=0).count()as u32,chosen.iter().flatten().filter(|r|r.flags&8==0).count()as u32,chosen.iter().flatten().filter(|r|r.sample_calls.saturated).count()as u32,trace.invalidated]);
  row(23,"ERROR POLLS COPY TAIL RETURN UNMATCHED",&[self.error,trace.polls,trace.total,trace.tail_total,trace.return_total,trace.unmatched_return]);
  row(24,"NATIVE STATUS SAMPLE GAP FLAGS POS TOTAL",&[]);
  row(25,"SAMPLE ATTEMPTS OVERLAP ACROSS RECORDS",&[]);
  let costs=owner.reuse_cycle_costs();row(26,"TIMED VALID 0 1 2 ALL VALID 0 1 2",&[costs.aggregate(0).1,costs.aggregate(1).1,costs.aggregate(2).1,trace.all_call_totals(0).1,trace.all_call_totals(1).1,trace.all_call_totals(2).1]);
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));row(28,"IPA FLAGS REG DRIVER COMMIT RESP PENDING",&[flags.unwrap_or(u32::MAX),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
 }
}
