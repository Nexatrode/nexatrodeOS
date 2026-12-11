/* ELF_ADMISSION_DOMAIN_BEGIN */
//! Read-only early admission and independent receipt costs. No transport decisions.
use super::*;
/* ELF_RETRY_WORK_BEGIN */
#[cfg(feature="sunfish-elf-retry-work")]
#[path="pixel_mpss_elf_retry_work.rs"]mod retry_view;
/* ELF_RETRY_WORK_END */
impl RuntimeDomain{
 pub(super)fn show_elf_admission_domain(&self,d:&Display,owner:&ModemOwner){
/* ELF_RETRY_WORK_BEGIN */
#[cfg(feature="sunfish-elf-retry-work")]
  {self.show_elf_retry_work(d,owner);return;}
/* ELF_RETRY_WORK_END */
/* ELF_WINDOW_COVERAGE_BEGIN */
  #[cfg(feature="sunfish-elf-window-coverage")]
/* ELF_QUEUED_WORK_BEGIN */
  {
   #[cfg(feature="sunfish-elf-queued-work")]
   d.replace_line(1,"ELF QUEUE WORK");
   #[cfg(not(feature="sunfish-elf-queued-work"))]
/* ELF_QUEUED_WORK_END */
  d.replace_line(1,"ELF WINDOW AND ADMISSION");
/* ELF_QUEUED_WORK_BEGIN */
  }
/* ELF_QUEUED_WORK_END */
  #[cfg(not(feature="sunfish-elf-window-coverage"))]
/* ELF_WINDOW_COVERAGE_END */
  d.replace_line(1,"ELF ADMISSION PHASES");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let wire=|n,lane,v:&[u32]|{let mut f=[(0,8);8];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.wire_row(n,lane,&f[..v.len()]);};
  let early=owner.elf_admission_domain_summary();let domain=early.and_then(|s|s.domain);
  let numeric=early.is_some_and(|s|s.valid()&&s.window().is_some_and(|w|w.into_iter().all(|v|span(Some(v))!=u32::MAX))&&s.domain.is_some_and(|d|d.phases.into_iter().chain(d.spans).all(|v|span(Some(v))!=u32::MAX)));
  row(2,"ERROR FIN CLOCK CAP BAD FAULT",&[self.error,early.map_or(u32::MAX,|s|u32::from(s.finished)),early.map_or(u32::MAX,|s|u32::from(s.clock_compatible)),early.map_or(u32::MAX,|s|u32::from(s.saturated)),domain.map_or(u32::MAX,|d|u32::from(d.bad)),domain.map_or(u32::MAX,|d|u32::from(d.faults))]);
  let s=owner.service_registry_trace();let e=s.elf;let rx=owner.elf_receive_work();let tx=owner.elf_transmit_work();let window=owner.elf_window_trace();let publication=window.and_then(|w|w.writer.publication);
  row(3,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
  let mut times=[u32::MAX;6];if numeric{let w=early.unwrap().window().unwrap();let d=domain.unwrap();for i in 0..3{times[i]=span(Some(w[i]));times[i+3]=span(Some(d.spans[i]));}}
  row(4,"ELAPSED CHECKED OTHER PRE BODY POST",&times);
  let mut counts=[u32::MAX;6];if let Some(s)=early{if let Some(c)=s.call_delta(){counts[..4].copy_from_slice(&c);}counts[4]=domain.map_or(u32::MAX,|d|d.operations);counts[5]=u32::from(numeric);}
  row(5,"CALLS STATUS CUR READ CTL OPS VALID",&counts);
  d.header_label(6,"EARLY FAULT ASID ROUTE REGS SETUP TABLE");wire(6,2,&core::array::from_fn::<_,6,_>(|i|if numeric{span(Some(domain.unwrap().phases[i]))}else{u32::MAX}));
  let sums=domain.and_then(|d|{let sum=d.phases.into_iter().try_fold(0u64,u64::checked_add)?;let env=d.spans[0].checked_add(d.spans[2])?;Some([sum,env,env.checked_sub(sum)?])});
  let mut parts=[u32::MAX;6];if let Some(s)=early{parts[3]=u32::from(s.coverage());if let Some(d)=domain{parts[4]=u32::from(d.bad);parts[5]=u32::from(d.faults);}if numeric&&let Some(v)=sums{for i in 0..3{parts[i]=span(Some(v[i]));}}}
  row(7,"EARLY SUM ENV GAP COVER BAD FAULT",&parts);
  row(8,"EARLY BEGIN END CAP SEEN FIN",&[age(early.and_then(|s|s.start)),age(early.and_then(|s|s.end)),8192,domain.map_or(u32::MAX,|d|u32::from(d.seen)),domain.map_or(u32::MAX,|d|u32::from(d.finished))]);
  row(9,"TRIES OMIT RECEIPTS OMIT LAST FLAGS",&[window.map_or(u32::MAX,|w|w.attempts),window.map_or(u32::MAX,|w|w.ledger_omitted),window.map_or(u32::MAX,|w|w.receipt_count),window.map_or(u32::MAX,|w|w.receipt_omitted),window.and_then(|w|w.last_before_admission).map_or(u32::MAX,u32::from),window.map_or(u32::MAX,|w|w.flags)]);
  for i in 0..8{/* ELF_QUEUED_WORK_BEGIN */
  #[cfg(feature="sunfish-elf-queued-work")]
  if i>0&&i<7{continue;}
/* ELF_QUEUED_WORK_END */
let a=window.and_then(|w|w.ledger[i]);/* ELF_QUEUED_WORK_BEGIN */
#[cfg(feature="sunfish-elf-queued-work")]
let a=if i==7{window.and_then(|w|w.ledger.iter().rev().flatten().next()).copied()}else{a};
/* ELF_QUEUED_WORK_END */
d.header_label(10+i,"TRY AT SEQ WHY COUNT GATES / OWNERS");wire(10+i,2,&[age(a.and_then(|a|a.at)),a.map_or(u32::MAX,|a|a.sequence),a.map_or(u32::MAX,|a|u32::from(a.reason)),a.map_or(u32::MAX,|a|u32::from(a.count)),a.map_or(u32::MAX,|a|u32::from(a.gates))]);let left=a.and_then(|a|a.entries[0]);let right=a.and_then(|a|a.entries[1]);wire(10+i,3,&[left.map_or(u32::MAX,|v|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind)),left.map_or(u32::MAX,|v|v.remote_intent),right.map_or(u32::MAX,|v|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind)),right.map_or(u32::MAX,|v|v.remote_intent)]);}
  let receipt=owner.elf_domain_costs();let calls=|i:usize|tx.and_then(|t|t.arm_calls.zip(t.last_rx_calls)).and_then(|(a,b)|(a[i]!=u32::MAX&&b[i]!=u32::MAX).then(||b[i].checked_sub(a[i])).flatten());
/* ELF_WINDOW_COVERAGE_BEGIN */
  #[cfg(feature="sunfish-elf-window-coverage")]
  let calls=|i:usize|tx.and_then(|t|t.window_call_delta()).map(|v|v[i]);
/* ELF_WINDOW_COVERAGE_END */
  let coverage=receipt.is_some_and(|d|(0..4).try_fold(0u32,|n,i|n.checked_add(calls(i)?))==Some(d.operations));
/* ELF_WINDOW_COVERAGE_BEGIN */
  #[cfg(feature="sunfish-elf-window-coverage")]
  let coverage=coverage && receipt.is_some_and(|d|d.operations!=u32::MAX);
/* ELF_WINDOW_COVERAGE_END */
  let sums=receipt.and_then(|d|{let sum=d.phases.into_iter().try_fold(0u64,u64::checked_add)?;let env=d.spans[0].checked_add(d.spans[2])?;Some([sum,env,env.checked_sub(sum)?])});
  let valid=coverage&&receipt.is_some_and(|d|d.valid()&&d.phases.into_iter().chain(d.spans).all(|n|span(Some(n))!=u32::MAX))&&sums.is_some_and(|s|s.into_iter().all(|n|span(Some(n))!=u32::MAX));
  d.header_label(18,"RCPT FAULT ASID ROUTE REGS SETUP TABLE");wire(18,2,&core::array::from_fn::<_,6,_>(|i|if valid{span(Some(receipt.unwrap().phases[i]))}else{u32::MAX}));wire(18,3,&receipt.map_or([u32::MAX;7],|d|[d.operations,u32::from(d.bad),u32::from(d.faults),u32::from(d.finished),u32::from(d.seen),u32::from(coverage),u32::from(valid)]));
  d.header_label(19,"RECEIPT PRE BODY POST SUM ENV GAP");let mut v=[u32::MAX;6];if valid{let d=receipt.unwrap();let sum=sums.unwrap();for i in 0..3{v[i]=span(Some(d.spans[i]));v[i+3]=span(Some(sum[i]));}}wire(19,2,&v);wire(19,3,&core::array::from_fn::<_,4,_>(|i|calls(i).unwrap_or(u32::MAX)));
/* ELF_WINDOW_COVERAGE_BEGIN */
  #[cfg(feature="sunfish-elf-window-coverage")]
  {let raw=tx.and_then(|t|t.arm_calls.zip(t.last_rx_calls)).and_then(|(a,b)|{let mut n=0u32;for i in 0..4{if a[i]==u32::MAX||b[i]==u32::MAX{return None;}n=n.checked_add(b[i].checked_sub(a[i])?)?;}Some(n)});let aligned=tx.and_then(|t|t.window_call_delta()).and_then(|v|v.into_iter().try_fold(0u32,u32::checked_add));let gap=tx.and_then(|t|t.unprofiled_call_delta());wire(19,3,&[calls(0).unwrap_or(u32::MAX),calls(1).unwrap_or(u32::MAX),calls(2).unwrap_or(u32::MAX),calls(3).unwrap_or(u32::MAX),raw.unwrap_or(u32::MAX),aligned.unwrap_or(u32::MAX),gap.and_then(|v|v.into_iter().try_fold(0u32,u32::checked_add)).unwrap_or(u32::MAX),u32::from(coverage)]);}
/* ELF_WINDOW_COVERAGE_END */
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);
  row(20,"ELF READ ABS VIS AHEAD CORE OWNER",&[age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),age(f.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
  row(21,"POST PUB RX N OMIT FIN BAD NOCLK OVER",&[rx.map_or(u32::MAX,|w|w.count),rx.map_or(u32::MAX,|w|w.omitted),rx.map_or(u32::MAX,|w|u32::from(w.finished)),rx.map_or(u32::MAX,|w|w.unparsed),rx.map_or(u32::MAX,|w|w.unknown_samples),rx.map_or(u32::MAX,|w|u32::from(w.overflow))]);

  let time=|i:usize|rx.and_then(|r|r.arm_io).zip(rx.and_then(|r|r.records.iter().flatten().last()).and_then(|r|r.io)).and_then(|(a,b)|(a[i]!=u64::MAX&&b[i]!=u64::MAX).then(||b[i].checked_sub(a[i])).flatten());
  row(22,"RX IO STATUS CUR READ CTL / TX N OMIT",&[span(time(0)),span(time(1)),span(time(2)),span(time(3)),tx.map_or(u32::MAX,|t|t.count),tx.map_or(u32::MAX,|t|t.omitted)]);
/* ELF_WINDOW_COVERAGE_BEGIN */
  #[cfg(feature="sunfish-elf-window-coverage")]
  wire(22,3,&tx.and_then(|t|t.unprofiled_call_delta()).unwrap_or([u32::MAX;4]));
/* ELF_WINDOW_COVERAGE_END */
  d.header_label(23,"ELF GRANT6 TO B NORMAL RXDONE");let grants=publication.map_or([u32::MAX;12],|p|p.grant_gates);d.wire_row(23,2,&grants[6..].try_into().map(|v:[u32;6]|v.map(|v|(v,8))).unwrap());let normal=owner.elf_normal_announcement_trace();d.wire_row(23,3,&[u32::from(owner.elf_normal_announcement_enabled()),normal.map_or(u32::MAX,|t|t.control),normal.map_or(u32::MAX,|t|t.elf),normal.map_or(0,|t|t.attempts),normal.map_or(0,|t|t.committed),normal.map_or(0,|t|t.result),normal.map_or(u32::MAX,|t|u32::from(t.own_done))].map(|v|(v,8)));

/* ELF_QUEUED_WORK_BEGIN */
  #[cfg(feature="sunfish-elf-queued-work")]
  d.header_label(24,"OUTER ROUTER SERVICE GAP TOTAL / N BAD");
  #[cfg(not(feature="sunfish-elf-queued-work"))]
/* ELF_QUEUED_WORK_END */
  d.header_label(24,"RUNTIME RX ROUTER SERVICE GAP / CALLS");let phases=self.elf_runtime_phases.summary();wire(24,2,&core::array::from_fn::<_,4,_>(|i|span(phases.map(|p|p[i]))));wire(24,3,&[self.elf_runtime_phases.calls[0],self.elf_runtime_phases.calls[1],u32::from(self.elf_runtime_phases.invalid)]);
  let costs=owner.elf_checked_costs();d.header_label(25,"POST ELF IO US0-7 / CALLS0-7");d.wire_row(25,2,&core::array::from_fn::<_,8,_>(|i|(span(costs.and_then(|c|c.time_delta(i))),8)));d.wire_row(25,3,&core::array::from_fn::<_,8,_>(|i|(costs.and_then(|c|c.call_delta(i)).unwrap_or(u32::MAX),8)));
  let query=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),query[1],owner.tftp_wire_counts()[2],query[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let x=s.elf_exchange;let credit=x.and_then(|x|x.host_credit);let post=x.and_then(|x|x.first_tftp_request);let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
  row(28,"BODY HOST IPA PENDING RESP POST",&[x.map_or(u32::MAX,|x|u32::from(x.qmi_matches_reference)),credit.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2)),flags.unwrap_or(u32::MAX),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from),ipa.map_or(u32::MAX,|r|r.responses_accepted),post.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7})]);d.wire_row(28,3,&[(post.map_or(u32::MAX,|p|u32::from(p.opcode)),8),(post.map_or(u32::MAX,|p|p.source_port),8),(post.map_or(u32::MAX,|p|p.body_bytes),8)]);

  row(26,"EARLY RX Q / Q PUB / PUB DONE",&[self.time_from_us(e.and_then(|e|e.received),e.and_then(|e|e.queued)),self.time_from_us(e.and_then(|e|e.queued),e.and_then(|e|e.published)),self.time_from_us(e.and_then(|e|e.published),e.and_then(|e|e.done))]);
/* ELF_QUEUED_WORK_BEGIN */
  #[cfg(feature="sunfish-elf-queued-work")]
  {
   let q=owner.elf_queued_work();let calls=q.and_then(|q|q.calls());let profile=q.and_then(|q|q.profile_calls());let gap=q.and_then(|q|q.gap());let times=q.and_then(|q|q.times());let summary=q.and_then(|q|q.summary());
   let summary=summary.filter(|v|v.iter().all(|n|span(Some(*n))!=u32::MAX)&&times.is_some_and(|v|v.into_iter().all(|n|span(Some(n))!=u32::MAX)));
   let times=times.filter(|_|summary.is_some());
   row(11,"QUEUED BEGIN END FIN CLOCK COVER VALID",&[age(q.and_then(|q|q.start)),age(q.and_then(|q|q.end)),q.map_or(u32::MAX,|q|u32::from(q.finished)),q.map_or(u32::MAX,|q|u32::from(q.compatible)),q.map_or(u32::MAX,|q|u32::from(q.covered())),u32::from(summary.is_some())]);
   row(12,"QUEUED CALLS STATUS CUR READ CTL",&calls.unwrap_or([u32::MAX;4]));
   row(13,"QUEUED PROFILE ST CUR READ CTL / GAP",&profile.unwrap_or([u32::MAX;4]));wire(13,3,&gap.unwrap_or([u32::MAX;4]));
   row(14,"QUEUED US TOTAL IO OTHER",&summary.map_or([u32::MAX;3],|v|v.map(|n|span(Some(n)))));
   row(15,"QUEUED IO US STATUS CUR READ CTL",&times.map_or([u32::MAX;4],|v|v.map(|n|span(Some(n)))));
   let total=|v:Option<[u32;4]>|v.and_then(|v|v.into_iter().try_fold(0u32,u32::checked_add)).filter(|n|*n!=u32::MAX).unwrap_or(u32::MAX);
   row(16,"QUEUED COUNTS ALL PROFILE GAP",&[total(calls),total(profile),total(gap)]);
  }
/* ELF_QUEUED_WORK_END */
 }
}
/* ELF_ADMISSION_DOMAIN_END */
