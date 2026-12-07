/* ELF_RECEIPT_LEDGER_BEGIN */
//! Read-only existing receipt-window costs. Never used by transport decisions.
use super::*;
impl RuntimeDomain {
 pub(super)fn show_elf_receipt_cost_ledger(&self,d:&Display,owner:&ModemOwner){
/* ELF_CHECKED_SAMPLES_BEGIN */
  #[cfg(feature="sunfish-elf-checked-sample-costs")]
  {self.show_elf_checked_sample_costs(d,owner);return;}
/* ELF_CHECKED_SAMPLES_END */
/* ELF_FULL_SERVICE_BEGIN */
  #[cfg(feature="sunfish-elf-full-service-costs")]
  d.replace_line(1,"ELF FULL SERVICE COSTS");
  #[cfg(not(feature="sunfish-elf-full-service-costs"))]
/* ELF_FULL_SERVICE_END */
  d.replace_line(1,"ELF RECEIPT COST LEDGER");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let span=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let time=|a:Option<[u64;4]>,b:Option<[u64;4]>,i:usize|span(a.zip(b).and_then(|(a,b)|(a[i]!=u64::MAX&&b[i]!=u64::MAX).then(||b[i].checked_sub(a[i])).flatten()));
  let calls=|a:Option<[u32;4]>,b:Option<[u32;4]>,i:usize|a.zip(b).and_then(|(a,b)|(a[i]!=u32::MAX&&b[i]!=u32::MAX).then(||b[i].checked_sub(a[i])).flatten()).unwrap_or(u32::MAX);
  let s=owner.service_registry_trace();let e=s.elf;let journal=owner.elf_between_trace();let rx=owner.elf_receive_work();let tx=owner.elf_transmit_work();let window=owner.elf_window_trace();let publication=window.and_then(|w|w.writer.publication);
  row(2,"ERROR FIN INVALID FAIL OVER LOST",&[self.error,journal.map_or(u32::MAX,|t|u32::from(t.finished)),journal.map_or(u32::MAX,|t|u32::from(t.invalidated)),journal.map_or(u32::MAX,|t|u32::from(t.failed)),journal.map_or(u32::MAX,|t|u32::from(t.overflow)),journal.map_or(u32::MAX,|t|t.lost_passes)]);
  row(3,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
  row(4,"WR RX COUNTS / ROUTER SERVICE GAP TOTAL",&[journal.map_or(u32::MAX,|t|t.writer_count),journal.map_or(u32::MAX,|t|t.writer_omitted),journal.map_or(u32::MAX,|t|t.rx_count),journal.map_or(u32::MAX,|t|t.rx_omitted),journal.map_or(u32::MAX,|t|t.last_pass),publication.map_or(u32::MAX,|p|p.mask)]);
  let phases=self.elf_runtime_phases.summary();let mut phase=[u32::MAX;7];for i in 0..4{phase[i]=span(phases.map(|p|p[i]));}phase[4..].copy_from_slice(&[self.elf_runtime_phases.calls[0],self.elf_runtime_phases.calls[1],u32::from(self.elf_runtime_phases.invalid)]);d.wire_row(4,3,&phase.map(|v|(v,8)));
  d.header_label(5,"RX IO CUM4 DELTA4 / TX / CALLS4 SVC4");
  d.wire_row(5,2,&[tx.map_or(u32::MAX,|t|t.count),tx.map_or(u32::MAX,|t|t.omitted),tx.map_or(u32::MAX,|t|t.unparsed),tx.map_or(u32::MAX,|t|t.unknown_samples),tx.map_or(u32::MAX,|t|u32::from(t.overflow)),tx.and_then(|t|t.bytes).map_or(u32::MAX,|v|v as u32),tx.and_then(|t|t.bytes).map_or(u32::MAX,|v|(v>>32)as u32)].map(|v|(v,8)));
  let mut final_calls=[u32::MAX;8];for j in 0..4{final_calls[j]=calls(tx.and_then(|t|t.arm_calls),tx.and_then(|t|t.last_rx_calls),j);}final_calls[4..].copy_from_slice(&self.elf_service_io);d.wire_row(5,3,&final_calls.map(|v|(v,8)));
  for i in 0..24 {
   let r=rx.and_then(|w|w.records.iter().flatten().nth(i));let mut v=[u32::MAX;9];
   if let Some(r)=r {
    v[0]=r.ordinal;
    let prior=if r.ordinal==1{rx.and_then(|w|w.arm_io)}else{i.checked_sub(1).and_then(|j|rx.and_then(|w|w.records.iter().flatten().nth(j))).filter(|p|p.ordinal!=u32::MAX&&r.ordinal!=u32::MAX&&p.ordinal.checked_add(1)==Some(r.ordinal)).and_then(|p|p.io)};
    for j in 0..4{v[1+j]=time(rx.and_then(|w|w.arm_io),r.io,j);v[5+j]=time(prior,r.io,j);}
   }
   d.wire_row(6+i/4,i%4,&v.map(|v|(v,8)));
  }
  for i in 0..8 {
   let r=tx.and_then(|w|w.records[i]);let h=r.and_then(|r|r.header);let q=h.and_then(|h|h.qrtr);
   let meta=h.and_then(|h|if q.is_some_and(|q|q[0]==6){h.del_client}else{q.map(|q|[q[1],q[2]])});
   let(kind,op)=h.map_or((u32::MAX,u32::MAX),|h|match(h.qmi,h.tftp){(Some(q),None)=>(1,(u32::from(q.1)<<16)|u32::from(q.2)),(None,Some(t))=>(2,t[0]),(None,None)=>(0,u32::MAX),_=>(3,u32::MAX)});
   let v=[r.map_or(u32::MAX,|r|r.ordinal),age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),r.map_or(u32::MAX,|r|r.size),q.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),op];d.wire_row(12+i/2,i%2*2,&v.map(|v|(v,8)));
   let mut v=[u32::MAX;9];for j in 0..4{v[j]=time(rx.and_then(|w|w.arm_io),r.and_then(|r|r.io),j);v[4+j]=calls(tx.and_then(|w|w.arm_calls),r.and_then(|r|r.calls),j);}v[8]=kind;d.wire_row(12+i/2,i%2*2+1,&v.map(|v|(v,8)));
  }
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);
  row(16,"ELF READ ABS VIS AHEAD CORE OWNER",&[age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),age(f.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
  row(17,"POST PUB RX N OMIT FIN BAD NOCLK OVER",&[rx.map_or(u32::MAX,|w|w.count),rx.map_or(u32::MAX,|w|w.omitted),rx.map_or(u32::MAX,|w|u32::from(w.finished)),rx.map_or(u32::MAX,|w|w.unparsed),rx.map_or(u32::MAX,|w|w.unknown_samples),rx.map_or(u32::MAX,|w|u32::from(w.overflow))]);
  row(18,"POST RX ORD US CMD P LEN QT M0 M1 END",&[]);
  for i in 0..24{let r=rx.and_then(|w|w.records.iter().flatten().nth(i));let h=r.and_then(|r|r.header);let q=h.and_then(|h|h.qrtr);let meta=q.and_then(|q|if q[0]==6{h.and_then(|h|h.del_client)}else{Some([q[1],q[2]])});let v=[r.map_or(u32::MAX,|r|r.ordinal),age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),r.map_or(u32::MAX,|r|r.size),q.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),r.and_then(|r|r.bytes_end).and_then(|n|u32::try_from(n).ok()).unwrap_or(u32::MAX)];d.wire_row(19+i/4,i%4,&v.map(|v|(v,8)));}
  d.header_label(25,"ELF GRANT6 TO B NORMAL RXDONE");let grants=publication.map_or([u32::MAX;12],|p|p.grant_gates);d.wire_row(25,2,&grants[6..].try_into().map(|v:[u32;6]|v.map(|v|(v,8))).unwrap());let normal=owner.elf_normal_announcement_trace();d.wire_row(25,3,&[u32::from(owner.elf_normal_announcement_enabled()),normal.map_or(u32::MAX,|t|t.control),normal.map_or(u32::MAX,|t|t.elf),normal.map_or(0,|t|t.attempts),normal.map_or(0,|t|t.committed),normal.map_or(0,|t|t.result),normal.map_or(u32::MAX,|t|u32::from(t.own_done))].map(|v|(v,8)));
  let costs=owner.elf_checked_costs();d.header_label(26,"POST ELF IO US0-7 / CALLS0-7");d.wire_row(26,2,&core::array::from_fn::<_,8,_>(|i|(span(costs.and_then(|c|c.time_delta(i))),8)));d.wire_row(26,3,&core::array::from_fn::<_,8,_>(|i|(costs.and_then(|c|c.call_delta(i)).unwrap_or(u32::MAX),8)));
  let query=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),query[1],owner.tftp_wire_counts()[2],query[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let x=s.elf_exchange;let credit=x.and_then(|x|x.host_credit);let post=x.and_then(|x|x.first_tftp_request);let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
  row(28,"BODY HOST IPA PENDING RESP POST",&[x.map_or(u32::MAX,|x|u32::from(x.qmi_matches_reference)),credit.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2)),flags.unwrap_or(u32::MAX),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from),ipa.map_or(u32::MAX,|r|r.responses_accepted),post.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7})]);d.wire_row(28,3,&[(post.map_or(u32::MAX,|p|u32::from(p.opcode)),8),(post.map_or(u32::MAX,|p|p.source_port),8),(post.map_or(u32::MAX,|p|p.body_bytes),8)]);
 }
}
/* ELF_RECEIPT_LEDGER_END */
