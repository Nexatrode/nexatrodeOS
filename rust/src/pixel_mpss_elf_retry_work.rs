/* ELF_RETRY_WORK_BEGIN */
//! Passive retry boundaries and revalidation attribution, separate from authority.
use super::*;
/* ELF_ADMISSION_CONTROL_BEGIN */
#[cfg(feature="sunfish-elf-admission-control")]
#[path="pixel_mpss_elf_admission_control.rs"]
mod admission_control;
/* ELF_ADMISSION_CONTROL_END */
/* ELF_PUBLICATION_RECEIPT_BEGIN */
#[cfg(feature="sunfish-elf-publication-receipt")]
#[path="pixel_mpss_elf_publication_receipt.rs"]mod publication_receipt_view;
/* ELF_PUBLICATION_RECEIPT_END */
impl RuntimeDomain{
 pub(super)fn show_elf_retry_work(&self,d:&Display,owner:&ModemOwner){
/* REGISTRY_GRANT_HEADERS_BEGIN */
  #[cfg(feature="sunfish-registry-grant-headers")]
  {self.show_registry_grant_headers(d,owner);return;}
/* REGISTRY_GRANT_HEADERS_END */
/* ELF_WAIT_STARTUP_BEGIN */
  #[cfg(feature="sunfish-elf-wait-startup")]
  {self.show_elf_wait_startup(d,owner);return;}
/* ELF_WAIT_STARTUP_END */
/* STORAGE_REPLY_FOLLOWUP_BEGIN */
  #[cfg(feature="sunfish-storage-reply-followup")]
  {self.show_storage_reply_followup(d,owner);return;}
/* STORAGE_REPLY_FOLLOWUP_END */
/* STORAGE_REPLY_TURN_BEGIN */
  #[cfg(feature="sunfish-storage-reply-turn")]
  {self.show_storage_reply_turn(d,owner);return;}
/* STORAGE_REPLY_TURN_END */
/* STORAGE_STEP_BOUNDARIES_BEGIN */
  #[cfg(feature="sunfish-storage-step-boundaries")]
  {self.show_storage_step_boundaries(d,owner);return;}
/* STORAGE_STEP_BOUNDARIES_END */
/* STARTUP_STORAGE_WORK_BEGIN */
  #[cfg(feature="sunfish-startup-storage-work")]
  {self.show_storage_costs(d,owner);d.replace_line(1,"STARTUP STORAGE COSTS");return;}
/* STARTUP_STORAGE_WORK_END */
/* STARTUP_PREQUEUE_BEGIN */
  #[cfg(feature="sunfish-startup-prequeue")]
  {self.show_startup_prequeue(d,owner);return;}
/* STARTUP_PREQUEUE_END */
/* AUTH_STARTUP_GAP_BEGIN */
  #[cfg(feature="sunfish-auth-startup-gap")]
  {self.show_auth_startup_gap(d,owner);return;}
/* AUTH_STARTUP_GAP_END */
/* INLINE_ADMISSION_BEGIN */
  #[cfg(feature="sunfish-elf-inline-admission")]
/* ADMISSION_COST_VIEW_BEGIN */
  #[cfg(not(feature="sunfish-elf-admission-costs"))]
/* ADMISSION_COST_VIEW_END */
  {
   self.show_elf_admission_control(d,owner);
   d.replace_line(1,"ELF INLINE ADMISSION");
   return;
  }
/* INLINE_ADMISSION_END */
/* ELF_STARTUP_RECEIPT_BEGIN */
  #[cfg(feature="sunfish-elf-startup-receipt")]
/* ADMISSION_COST_VIEW_BEGIN */
  #[cfg(not(feature="sunfish-elf-admission-costs"))]
/* ADMISSION_COST_VIEW_END */
  {self.show_elf_publication_receipt(d,owner);return;}
/* ELF_STARTUP_RECEIPT_END */
/* ELF_ADMISSION_CONTROL_BEGIN */
  #[cfg(feature="sunfish-elf-admission-control")]
/* ADMISSION_COST_VIEW_BEGIN */
  #[cfg(not(feature="sunfish-elf-admission-costs"))]
/* ADMISSION_COST_VIEW_END */
  {self.show_elf_admission_control(d,owner);return;}
/* ELF_ADMISSION_CONTROL_END */
/* ELF_ADMISSION_RECEIPT_BEGIN */
#[cfg(not(feature="sunfish-elf-admission-receipt"))]
/* ELF_ADMISSION_RECEIPT_END */
/* ELF_PUBLICATION_RECEIPT_BEGIN */
#[cfg(feature="sunfish-elf-publication-receipt")]
/* ADMISSION_COST_VIEW_BEGIN */
#[cfg(not(feature="sunfish-elf-admission-costs"))]
/* ADMISSION_COST_VIEW_END */
  {self.show_elf_publication_receipt(d,owner);return;}
/* ELF_PUBLICATION_RECEIPT_END */
/* ELF_ADMISSION_RECEIPT_BEGIN */
  #[cfg(feature="sunfish-elf-admission-receipt")]
  d.replace_line(1,"ELF ADMIT AND CHECKS");
  #[cfg(not(feature="sunfish-elf-admission-receipt"))]
/* ELF_ADMISSION_RECEIPT_END */
  d.replace_line(1,"ELF RETRY AND REVALIDATE");
/* ADMISSION_COST_VIEW_BEGIN */
  #[cfg(feature="sunfish-elf-admission-costs")]
  d.replace_line(1,"ELF ADMISSION COSTS");
/* ADMISSION_COST_VIEW_END */
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let wire=|n,lane,v:&[u32]|{let mut f=[(0,8);8];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.wire_row(n,lane,&f[..v.len()]);};
  let work=owner.elf_retry_work();let early=owner.elf_admission_domain_summary();let domain=early.and_then(|s|s.domain);let parts=early.and_then(|s|s.window());
  let numeric=early.is_some_and(|s|s.valid())&&parts.is_some_and(|p|p.into_iter().all(|n|span(Some(n))!=u32::MAX));
  let s=owner.service_registry_trace();let e=s.elf;let window=owner.elf_window_trace();let tx=owner.elf_transmit_work();
  row(2,"ERROR FIN CLOCK CAP BAD FAULT",&[self.error,early.map_or(u32::MAX,|s|u32::from(s.finished)),early.map_or(u32::MAX,|s|u32::from(s.clock_compatible)),early.map_or(u32::MAX,|s|u32::from(s.saturated)),domain.map_or(u32::MAX,|d|u32::from(d.bad)),domain.map_or(u32::MAX,|d|u32::from(d.faults))]);
  row(3,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
  let total=|c:Option<[u32;4]>|c.and_then(|v|v.into_iter().try_fold(0u32,u32::checked_add)).filter(|n|*n!=u32::MAX).unwrap_or(u32::MAX);
  let p=parts.filter(|_|numeric).map_or([u32::MAX;3],|p|p.map(|v|span(Some(v))));row(4,"ADMIT TOTAL IO OTHER OPS TRIES OMIT",&[p[0],p[1],p[2],domain.map_or(u32::MAX,|d|d.operations),work.map_or(u32::MAX,|w|w.count),work.map_or(u32::MAX,|w|w.omitted)]);
  d.header_label(5,"ADMIT FAULT ASID ROUTE REGS SETUP TABLE");wire(5,2,&core::array::from_fn::<_,6,_>(|i|if numeric{span(domain.map(|d|d.phases[i]))}else{u32::MAX}));wire(5,3,&early.and_then(|s|s.call_delta()).unwrap_or([u32::MAX;4]));
  for stage in 0..2{let r=work.map(|w|w.revalidation[stage]);row(6+stage,if stage==0{"ADMIT REVAL N ERR ALL PROFILE GAP"}else{"QUEUE REVAL N ERR ALL PROFILE GAP"},&[r.map_or(u32::MAX,|r|r.groups),r.map_or(u32::MAX,|r|r.failed),total(r.and_then(|r|r.all)),total(r.and_then(|r|r.profile)),total(r.and_then(|r|r.gap()))]);let a=r.and_then(|r|r.first_site).unwrap_or([u32::MAX;2]);let b=r.and_then(|r|r.last_site).unwrap_or([u32::MAX;2]);let gap=r.and_then(|r|r.gap()).unwrap_or([u32::MAX;4]);wire(6+stage,3,&[a[0],a[1],b[0],b[1],gap[0],gap[1],gap[2],gap[3]]);}
  let last=work.and_then(|w|w.rows.iter().rev().flatten().next());let timed=numeric&&last.is_some_and(|r|r.reason==0&&r.calls==early.and_then(|s|s.call_delta())&&r.checked==parts.map(|p|p[1]));
  for i in 0..8{d.header_label(8+i,"TRY SEQ US WHY GATE IO OPS ST CUR");let a=work.and_then(|w|w.rows[i]);let delta=work.and_then(|w|w.delta(i,timed));let c=delta.map(|d|d.0).unwrap_or([u32::MAX;4]);let old=a.and_then(|a|window.and_then(|w|w.ledger.iter().flatten().find(|s|s.sequence==a.sequence)));let left=old.and_then(|a|a.entries[0]);let right=old.and_then(|a|a.entries[1]);let pack=|transaction:u16,flags:u8,kind:u8|(u32::from(transaction)<<16)|(u32::from(flags)<<8)|u32::from(kind);wire(8+i,2,&[a.map_or(u32::MAX,|a|a.sequence),age(a.and_then(|a|a.at)),a.map_or(u32::MAX,|a|u32::from(a.reason)),a.map_or(u32::MAX,|a|u32::from(a.gates)),span(delta.and_then(|d|d.1)),total(delta.map(|d|d.0)),c[0],c[1]]);wire(8+i,3,&[c[2],c[3],total(a.and_then(|a|a.calls)),span(a.and_then(|a|a.checked).filter(|_|timed)),left.map_or(u32::MAX,|v|pack(v.transaction,v.flags,v.kind)),left.map_or(u32::MAX,|v|v.remote_intent),right.map_or(u32::MAX,|v|pack(v.transaction,v.flags,v.kind)),right.map_or(u32::MAX,|v|v.remote_intent)]);}
  let q=owner.elf_queued_work();let all=q.and_then(|q|q.calls());let profile=q.and_then(|q|q.profile_calls());let gap=q.and_then(|q|q.gap());row(16,"QUEUE CALLS ALL / PROFILE GAP",&all.unwrap_or([u32::MAX;4]));let a=profile.unwrap_or([u32::MAX;4]);let b=gap.unwrap_or([u32::MAX;4]);wire(16,3,&[a[0],a[1],a[2],a[3],b[0],b[1],b[2],b[3]]);
  let summary=q.and_then(|q|q.summary()).filter(|p|p.iter().all(|v|span(Some(*v))!=u32::MAX));row(17,"QUEUE BEGIN END FIN CLOCK COVER VALID",&[age(q.and_then(|q|q.start)),age(q.and_then(|q|q.end)),q.map_or(u32::MAX,|q|u32::from(q.finished)),q.map_or(u32::MAX,|q|u32::from(q.compatible)),q.map_or(u32::MAX,|q|u32::from(q.covered())),u32::from(summary.is_some())]);row(18,"QUEUE US TOTAL IO OTHER",&summary.map_or([u32::MAX;3],|p|p.map(|v|span(Some(v)))));
  let reval=work.map(|w|w.revalidation[1]);let matching=reval.filter(|r|r.groups!=0).and_then(|r|r.gap()).zip(gap).map(|(a,b)|u32::from(a==b));row(19,"QUEUE GAP REVAL MATCH ALL PROFILE GAP",&[matching.unwrap_or(u32::MAX),total(all),total(profile),total(gap)]);wire(19,3,&reval.and_then(|r|r.gap()).unwrap_or([u32::MAX;4]));
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);row(20,"ELF READ ABS VIS AHEAD CORE OWNER",&[age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),age(f.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
/* ELF_ADMISSION_RECEIPT_BEGIN */
  #[cfg(feature="sunfish-elf-admission-receipt")]
  {
      let checks = tx.map(|trace| &trace.receipt_checks);
      let gap = tx.and_then(|trace| trace.unprofiled_call_delta());
      let attributed = checks.filter(|record| !record.invalid).map(|record| record.missing);
      let finished = f.is_some_and(|fifo| fifo.fifo.finished);
      let matched = gap.zip(attributed)
          .filter(|_| finished && checks.is_some_and(|record| record.failures == 0))
          .map(|(observed, recorded)| u32::from(observed == recorded));
      row(21, "RX CHECKS ERR MISS BAD FIN MATCH", &[
          checks.map_or(u32::MAX, |record| record.groups),
          checks.map_or(u32::MAX, |record| record.failures),
          checks.map_or(u32::MAX, |record| record.missing_groups),
          checks.map_or(u32::MAX, |record| u32::from(record.invalid)),
          u32::from(finished), matched.unwrap_or(u32::MAX),
      ]);
      let first = checks.and_then(|record| record.first_missing).unwrap_or([u32::MAX; 2]);
      let last = checks.and_then(|record| record.last_missing).unwrap_or([u32::MAX; 2]);
      wire(21, 3, &[first[0], first[1], last[0], last[1]]);
      row(22, "RX GAP ST CUR READ CTL OPS ALL", &[
          gap.map_or(u32::MAX, |counts| counts[0]),
          gap.map_or(u32::MAX, |counts| counts[1]),
          gap.map_or(u32::MAX, |counts| counts[2]),
          gap.map_or(u32::MAX, |counts| counts[3]),
          owner.elf_domain_costs().map_or(u32::MAX, |domain| domain.operations),
          total(tx.and_then(|trace| trace.window_call_delta())),
      ]);
      wire(22, 3, &attributed.unwrap_or([u32::MAX; 4]));
  }
  #[cfg(not(feature="sunfish-elf-admission-receipt"))]
  {
/* ELF_ADMISSION_RECEIPT_END */
  let receipt=owner.elf_domain_costs();let calls=tx.and_then(|t|t.window_call_delta());let covered=receipt.is_some_and(|d|d.operations!=u32::MAX&&total(calls)==d.operations);let sums=receipt.and_then(|d|{let sum=d.phases.into_iter().try_fold(0u64,u64::checked_add)?;let env=d.spans[0].checked_add(d.spans[2])?;Some([sum,env,env.checked_sub(sum)?])});let valid=covered&&receipt.is_some_and(|d|d.valid()&&d.phases.into_iter().chain(d.spans).all(|n|span(Some(n))!=u32::MAX))&&sums.is_some_and(|v|v.into_iter().all(|n|span(Some(n))!=u32::MAX));d.header_label(21,"RCPT FAULT ASID ROUTE REGS SETUP TABLE");wire(21,2,&core::array::from_fn::<_,6,_>(|i|if valid{span(receipt.map(|d|d.phases[i]))}else{u32::MAX}));d.header_label(22,"RECEIPT CALLS STATUS CUR READ CTL");wire(22,2,&calls.unwrap_or([u32::MAX;4]));
/* ELF_ADMISSION_RECEIPT_BEGIN */
  }
/* ELF_ADMISSION_RECEIPT_END */
  row(23,"LAST RETRY RECEIPT SEQ OMIT TIMED",&[window.and_then(|w|w.last_before_admission).map_or(u32::MAX,u32::from),window.map_or(u32::MAX,|w|w.receipt_count),last.map_or(u32::MAX,|r|r.sequence),work.map_or(u32::MAX,|w|w.omitted),u32::from(timed)]);
/* ELF_ADMISSION_RECEIPT_BEGIN */
  #[cfg(feature="sunfish-elf-admission-receipt")]
  {
      d.header_label(24, "DONE SEQ US TXN ID LEFT HIT ELF OMIT");
      d.header_label(25, "DONE SEQ US TXN ID LEFT HIT ELF OMIT");
  }
  #[cfg(feature="sunfish-elf-admission-receipt")]
  for index in 0..4 {
      let receipt = window.and_then(|trace| trace.receipts[index]);
      let fields = receipt.map_or([u32::MAX; 8], |entry| [
          entry.sequence, age(entry.at), u32::from(entry.transaction), entry.remote_intent,
          u32::from(entry.remaining), u32::from(entry.matched_last_failure),
          u32::from(entry.target), window.map_or(u32::MAX, |trace| trace.receipt_omitted),
      ]);
      wire(24 + index / 2, 2 + index % 2, &fields);
  }
  #[cfg(not(feature="sunfish-elf-admission-receipt"))]
  {
/* ELF_ADMISSION_RECEIPT_END */
  d.header_label(24,"OUTER ROUTER SERVICE GAP TOTAL / N BAD");let phases=self.elf_runtime_phases.summary();wire(24,2,&core::array::from_fn::<_,4,_>(|i|span(phases.map(|p|p[i]))));wire(24,3,&[self.elf_runtime_phases.calls[0],self.elf_runtime_phases.calls[1],u32::from(self.elf_runtime_phases.invalid)]);
  let costs=owner.elf_checked_costs();d.header_label(25,"POST ELF IO US0-7 / CALLS0-7");wire(25,2,&core::array::from_fn::<_,8,_>(|i|span(costs.and_then(|c|c.time_delta(i)))));wire(25,3,&core::array::from_fn::<_,8,_>(|i|costs.and_then(|c|c.call_delta(i)).unwrap_or(u32::MAX)));
/* ELF_ADMISSION_RECEIPT_BEGIN */
  }
/* ELF_ADMISSION_RECEIPT_END */
  let query=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),query[1],owner.tftp_wire_counts()[2],query[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let x=s.elf_exchange;let credit=x.and_then(|x|x.host_credit);let post=x.and_then(|x|x.first_tftp_request);let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
  row(28,"BODY HOST IPA PENDING RESP POST",&[x.map_or(u32::MAX,|x|u32::from(x.qmi_matches_reference)),credit.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2)),flags.unwrap_or(u32::MAX),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from),ipa.map_or(u32::MAX,|r|r.responses_accepted),post.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7})]);d.wire_row(28,3,&[(post.map_or(u32::MAX,|p|u32::from(p.opcode)),8),(post.map_or(u32::MAX,|p|p.source_port),8),(post.map_or(u32::MAX,|p|p.body_bytes),8)]);

  row(26,"EARLY RX Q / Q PUB / PUB DONE",&[self.time_from_us(e.and_then(|e|e.received),e.and_then(|e|e.queued)),self.time_from_us(e.and_then(|e|e.queued),e.and_then(|e|e.published)),self.time_from_us(e.and_then(|e|e.published),e.and_then(|e|e.done))]);
 }
}
/* ELF_RETRY_WORK_END */
