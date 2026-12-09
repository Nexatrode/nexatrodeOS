/* ELF_DOMAIN_PHASES_BEGIN */
//! Read-only existing receipt-window costs. Never used by transport decisions.
use super::*;
/* RECEIPT_OPERATIONS_BEGIN */
#[cfg(feature="sunfish-elf-receipt-operations")]
#[path="qcom_elf_receipt_operations.rs"]mod receipt_operations;
/* RECEIPT_OPERATIONS_END */
impl RuntimeDomain {
 pub(super)fn show_elf_validation_phases(&self,d:&Display,owner:&ModemOwner){
/* RECEIPT_OPERATIONS_BEGIN */
  #[cfg(feature="sunfish-elf-receipt-operations")]
/* PREPARED_REGISTERS_BEGIN */
  {
   #[cfg(feature="sunfish-elf-prepared-registers")]
/* TABLE_VECTORS_BEGIN */
   {
    #[cfg(feature="sunfish-elf-table-vectors")]
    d.replace_line(1,"ELF TABLE VECTORS");
    #[cfg(not(feature="sunfish-elf-table-vectors"))]
/* TABLE_VECTORS_END */
   d.replace_line(1,"ELF PREPARED REGISTERS");
/* TABLE_VECTORS_BEGIN */
   }
/* TABLE_VECTORS_END */
   #[cfg(not(feature="sunfish-elf-prepared-registers"))]
/* PREPARED_REGISTERS_END */
  d.replace_line(1,"ELF RECEIPT OPERATIONS");
/* PREPARED_REGISTERS_BEGIN */
  }
/* PREPARED_REGISTERS_END */
  #[cfg(not(feature="sunfish-elf-receipt-operations"))]
  {
/* RECEIPT_OPERATIONS_END */
/* ZERO_TABLE_GROUPS_BEGIN */
  #[cfg(feature="sunfish-elf-zero-table-groups")]
  d.replace_line(1,"ELF ZERO TABLE GROUPS");
  #[cfg(not(feature="sunfish-elf-zero-table-groups"))]
/* ZERO_TABLE_GROUPS_END */
  d.replace_line(1,"ELF VALIDATION PHASES");
/* RECEIPT_OPERATIONS_BEGIN */
  }
/* RECEIPT_OPERATIONS_END */
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let span=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let time=|a:Option<[u64;4]>,b:Option<[u64;4]>,i:usize|span(a.zip(b).and_then(|(a,b)|(a[i]!=u64::MAX&&b[i]!=u64::MAX).then(||b[i].checked_sub(a[i])).flatten()));
  let calls=|a:Option<[u32;4]>,b:Option<[u32;4]>,i:usize|a.zip(b).and_then(|(a,b)|(a[i]!=u32::MAX&&b[i]!=u32::MAX).then(||b[i].checked_sub(a[i])).flatten()).unwrap_or(u32::MAX);
  let s=owner.service_registry_trace();let e=s.elf;let journal=owner.elf_between_trace();let rx=owner.elf_receive_work();let tx=owner.elf_transmit_work();let window=owner.elf_window_trace();let publication=window.and_then(|w|w.writer.publication);
  row(2,"ERROR FIN INVALID FAIL OVER LOST",&[self.error,journal.map_or(u32::MAX,|t|u32::from(t.finished)),journal.map_or(u32::MAX,|t|u32::from(t.invalidated)),journal.map_or(u32::MAX,|t|u32::from(t.failed)),journal.map_or(u32::MAX,|t|u32::from(t.overflow)),journal.map_or(u32::MAX,|t|t.lost_passes)]);
  row(3,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
  row(4,"IO US STATUS CUR READ CTL / TX N OMIT",&[time(rx.and_then(|w|w.arm_io),rx.and_then(|w|w.records.iter().flatten().last()).and_then(|r|r.io),0),time(rx.and_then(|w|w.arm_io),rx.and_then(|w|w.records.iter().flatten().last()).and_then(|r|r.io),1),time(rx.and_then(|w|w.arm_io),rx.and_then(|w|w.records.iter().flatten().last()).and_then(|r|r.io),2),time(rx.and_then(|w|w.arm_io),rx.and_then(|w|w.records.iter().flatten().last()).and_then(|r|r.io),3),tx.map_or(u32::MAX,|t|t.count),tx.map_or(u32::MAX,|t|t.omitted)]);
  let phases=self.elf_runtime_phases.summary();let mut phase=[u32::MAX;7];for i in 0..4{phase[i]=span(phases.map(|p|p[i]));}phase[4..].copy_from_slice(&[self.elf_runtime_phases.calls[0],self.elf_runtime_phases.calls[1],u32::from(self.elf_runtime_phases.invalid)]);d.wire_row(4,3,&phase.map(|v|(v,8)));
  let w=owner.elf_sample_costs();
  d.header_label(5,"SAMPLE N ERR BINS OTHER PEND BAD SAT");
  d.wire_row(5,2,&w.map_or([u32::MAX;7],|w|[w.count,w.failures,w.entries.iter().flatten().count()as u32,w.other.attempts,w.pending.map_or(u32::MAX,|v|v as u32),u32::from(w.invalid),u32::from(w.overflow)]).map(|v|(v,8)));
  let mut final_calls=[u32::MAX;8];for j in 0..4{final_calls[j]=calls(tx.and_then(|t|t.arm_calls),tx.and_then(|t|t.last_rx_calls),j);}final_calls[4..].copy_from_slice(&self.elf_service_io);d.wire_row(5,3,&final_calls.map(|v|(v,8)));
  for i in 0..32 {
   let b=w.and_then(|w|w.entries[i]);let open=w.is_some_and(|w|w.pending==Some(i));
   let fields=b.map_or([u32::MAX;9],|b|[b.site[0],b.site[1],b.attempts,b.failures,b.calls[0],b.calls[1],b.calls[2],span((!open).then(||b.total_ticks()).flatten()),u32::from(b.flags)|(u32::from(open)<<8)]);
   d.wire_row(6+i/4,i%4,&fields.map(|v|(v,8)));
  }
  let domain=owner.elf_domain_costs();
  let count=(0..4).try_fold(0u32,|total,i|{let n=calls(tx.and_then(|t|t.arm_calls),tx.and_then(|t|t.last_rx_calls),i);(n!=u32::MAX).then(||total.checked_add(n)).flatten()});
  let coverage=domain.zip(count).is_some_and(|(d,n)|d.operations==n);
  let sums=domain.and_then(|d|{let phases=d.phases.into_iter().try_fold(0u64,u64::checked_add)?;let envelope=d.spans[0].checked_add(d.spans[2])?;Some([phases,envelope,envelope.checked_sub(phases)?])});
  let numeric=coverage&&domain.is_some_and(|d|d.valid()&&d.phases.into_iter().chain(d.spans).all(|n|span(Some(n))!=u32::MAX))&&sums.is_some_and(|s|s.into_iter().all(|n|span(Some(n))!=u32::MAX));
  d.header_label(14,"DOMAIN FAULT ASID ROUTE REGS SETUP TABLE");
  d.wire_row(14,2,&core::array::from_fn::<_,6,_>(|i|(if numeric{span(domain.map(|d|d.phases[i]))}else{u32::MAX},8)));
  d.wire_row(14,3,&domain.map_or([u32::MAX;7],|d|[d.operations,u32::from(d.bad),u32::from(d.faults),u32::from(d.finished),u32::from(d.seen),u32::from(coverage),u32::from(numeric)]).map(|v|(v,8)));
  d.header_label(15,"PRE BODY POST SUM ENV GAP / OTHER");
  let mut envelope=[u32::MAX;6];if numeric{let d=domain.unwrap();let sum=sums.unwrap();for i in 0..3{envelope[i]=span(Some(d.spans[i]));envelope[i+3]=span(Some(sum[i]));}}
  d.wire_row(15,2,&envelope.map(|v|(v,8)));
  let open=w.is_some_and(|w|w.pending==Some(32));let other=w.map_or([u32::MAX;7],|w|{let b=w.other;[b.attempts,b.failures,b.calls[0],b.calls[1],b.calls[2],span((!open).then(||b.total_ticks()).flatten()),u32::from(b.flags)|(u32::from(open)<<8)]});d.wire_row(15,3,&other.map(|v|(v,8)));
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);
  row(16,"ELF READ ABS VIS AHEAD CORE OWNER",&[age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),age(f.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
  row(17,"POST PUB RX N OMIT FIN BAD NOCLK OVER",&[rx.map_or(u32::MAX,|w|w.count),rx.map_or(u32::MAX,|w|w.omitted),rx.map_or(u32::MAX,|w|u32::from(w.finished)),rx.map_or(u32::MAX,|w|w.unparsed),rx.map_or(u32::MAX,|w|w.unknown_samples),rx.map_or(u32::MAX,|w|u32::from(w.overflow))]);
  row(18,"POST RX ORD US CMD P LEN QT M0 M1 END",&[]);
  for i in 0..24{let r=rx.and_then(|w|w.records.iter().flatten().nth(i));let h=r.and_then(|r|r.header);let q=h.and_then(|h|h.qrtr);let meta=q.and_then(|q|if q[0]==6{h.and_then(|h|h.del_client)}else{Some([q[1],q[2]])});let v=[r.map_or(u32::MAX,|r|r.ordinal),age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),r.map_or(u32::MAX,|r|r.size),q.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),r.and_then(|r|r.bytes_end).and_then(|n|u32::try_from(n).ok()).unwrap_or(u32::MAX)];d.wire_row(19+i/4,i%4,&v.map(|v|(v,8)));}
/* RECEIPT_OPERATIONS_BEGIN */
  #[cfg(feature="sunfish-elf-receipt-operations")]
  {
   let details=owner.elf_checked_costs().map(|c|core::array::from_fn(|i|c.call_delta(i).unwrap_or(u32::MAX)));
   let complete=rx.is_some_and(|r|r.finished)&&w.is_some_and(|w|w.pending.is_none()&&!w.invalid&&!w.overflow&&w.failures==0);
   let ops=w.and_then(|w|receipt_operations::reconcile(Some(core::array::from_fn(|i|final_calls[i])),details,w.entries.iter().flatten().chain(core::iter::once(&w.other)).map(|b|(b.calls,b.attempts,b.failures,b.flags)),w.count,complete));
   d.header_label(25,"OPS TOTAL SAMPLE READ BAR OTHER N S C B");
   d.wire_row(25,2,&ops.unwrap_or([u32::MAX;9]).map(|v|(v,8)));
   d.wire_row(25,3,&[]);
  }
  #[cfg(not(feature="sunfish-elf-receipt-operations"))]
  {
/* RECEIPT_OPERATIONS_END */
  d.header_label(25,"ELF GRANT6 TO B NORMAL RXDONE");let grants=publication.map_or([u32::MAX;12],|p|p.grant_gates);d.wire_row(25,2,&grants[6..].try_into().map(|v:[u32;6]|v.map(|v|(v,8))).unwrap());let normal=owner.elf_normal_announcement_trace();d.wire_row(25,3,&[u32::from(owner.elf_normal_announcement_enabled()),normal.map_or(u32::MAX,|t|t.control),normal.map_or(u32::MAX,|t|t.elf),normal.map_or(0,|t|t.attempts),normal.map_or(0,|t|t.committed),normal.map_or(0,|t|t.result),normal.map_or(u32::MAX,|t|u32::from(t.own_done))].map(|v|(v,8)));
/* RECEIPT_OPERATIONS_BEGIN */
  }
/* RECEIPT_OPERATIONS_END */
  let costs=owner.elf_checked_costs();d.header_label(26,"POST ELF IO US0-7 / CALLS0-7");d.wire_row(26,2,&core::array::from_fn::<_,8,_>(|i|(span(costs.and_then(|c|c.time_delta(i))),8)));d.wire_row(26,3,&core::array::from_fn::<_,8,_>(|i|(costs.and_then(|c|c.call_delta(i)).unwrap_or(u32::MAX),8)));
  let query=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),query[1],owner.tftp_wire_counts()[2],query[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let x=s.elf_exchange;let credit=x.and_then(|x|x.host_credit);let post=x.and_then(|x|x.first_tftp_request);let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
  row(28,"BODY HOST IPA PENDING RESP POST",&[x.map_or(u32::MAX,|x|u32::from(x.qmi_matches_reference)),credit.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2)),flags.unwrap_or(u32::MAX),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from),ipa.map_or(u32::MAX,|r|r.responses_accepted),post.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7})]);d.wire_row(28,3,&[(post.map_or(u32::MAX,|p|u32::from(p.opcode)),8),(post.map_or(u32::MAX,|p|p.source_port),8),(post.map_or(u32::MAX,|p|p.body_bytes),8)]);
 }
}
/* ELF_DOMAIN_PHASES_END */
