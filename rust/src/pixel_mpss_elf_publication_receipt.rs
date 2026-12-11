/* ELF_PUBLICATION_RECEIPT_BEGIN */
//! Existing checked journals only. Interval costs include intervening writes.
use super::*;
impl RuntimeDomain{
 pub(super)fn show_elf_publication_receipt(&self,d:&Display,owner:&ModemOwner){
  d.replace_line(1,"ELF PUBLISH AND RECEIPT");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let wire=|n,lane,v:&[u32]|{let mut f=[(0,8);9];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.wire_row(n,lane,&f[..v.len()]);};
  let journal=owner.elf_between_trace();let rx=owner.elf_receive_work();let tx=owner.elf_transmit_work();let s=owner.service_registry_trace();let e=s.elf;let q=owner.elf_queued_work();
  row(2,"ERROR FIN INVALID FAIL OVER LOST",&[self.error,journal.map_or(u32::MAX,|j|u32::from(j.finished)),journal.map_or(u32::MAX,|j|u32::from(j.invalidated)),journal.map_or(u32::MAX,|j|u32::from(j.failed)),journal.map_or(u32::MAX,|j|u32::from(j.overflow)),journal.map_or(u32::MAX,|j|j.lost_passes)]);
  row(3,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
  let summary=q.and_then(|q|q.summary()).filter(|p|p.iter().all(|v|span(Some(*v))!=u32::MAX));row(4,"QUEUE TOTAL IO OTHER FIN COVER VALID",&[span(summary.map(|p|p[0])),span(summary.map(|p|p[1])),span(summary.map(|p|p[2])),q.map_or(u32::MAX,|q|u32::from(q.finished)),q.map_or(u32::MAX,|q|u32::from(q.covered())),if q.is_some(){u32::from(summary.is_some())}else{u32::MAX}]);
  row(5,"WR N OMIT RX N OMIT POST N OMIT",&[journal.map_or(u32::MAX,|j|j.writer_count),journal.map_or(u32::MAX,|j|j.writer_omitted),journal.map_or(u32::MAX,|j|j.rx_count),journal.map_or(u32::MAX,|j|j.rx_omitted),rx.map_or(u32::MAX,|r|r.count),rx.map_or(u32::MAX,|r|r.omitted)]);
  for i in 0..16{let r=journal.and_then(|j|j.writers.get(i)).filter(|r|r.pass!=0);wire(6+i/4,i%4,&r.map_or([u32::MAX;9],|r|[r.pass,age((r.start!=u64::MAX).then_some(r.start)),age((r.end!=u64::MAX).then_some(r.end)),u32::from(r.command),u32::from(r.kind),u32::from(r.flags),u32::from(r.transaction),r.parameter,u32::from(r.result)]));}
  for i in 0..16{let r=journal.and_then(|j|j.rx.get(i)).filter(|r|r.ordinal!=0);wire(10+i/4,i%4,&r.map_or([u32::MAX;9],|r|[r.ordinal,r.pass,r.position,r.head[0],r.head[1],r.head[2],r.head[3],r.head[4],r.head[5]]));}
  let domain=owner.elf_domain_costs();let calls=tx.and_then(|t|t.window_call_delta());let total=calls.and_then(|c|c.into_iter().try_fold(0u32,u32::checked_add));
  let sums=domain.and_then(|d|{let sum=d.phases.into_iter().try_fold(0u64,u64::checked_add)?;let env=d.spans[0].checked_add(d.spans[2])?;Some([sum,env,env.checked_sub(sum)?])});
  let profile_gap=tx.and_then(|t|t.unprofiled_call_delta());
  let valid=profile_gap==Some([0;4])&&rx.is_some_and(|r|r.finished&&!r.overflow&&r.count!=u32::MAX&&r.omitted!=u32::MAX)&&domain.is_some_and(|d|d.valid()&&d.operations!=u32::MAX&&total==Some(d.operations)&&d.phases.into_iter().chain(d.spans).all(|n|span(Some(n))!=u32::MAX))&&sums.is_some_and(|v|v.into_iter().all(|n|span(Some(n))!=u32::MAX));
  let delta=|a:Option<[u64;4]>,b:Option<[u64;4]>,i:usize|if valid{span(a.zip(b).and_then(|(a,b)|(a[i]!=u64::MAX&&b[i]!=u64::MAX).then(||b[i].checked_sub(a[i])).flatten()))}else{u32::MAX};
  let arm=rx.and_then(|w|w.arm_io);let mut observed=arm.map(|a|a.map(Some)).unwrap_or([None;4]);let mut cumulative_valid=[true;4];
  for i in 0..24{let r=rx.and_then(|w|w.records.iter().flatten().nth(i));let h=r.and_then(|r|r.header);let qr=h.and_then(|h|h.qrtr);let meta=qr.and_then(|q|if q[0]==6{h.and_then(|h|h.del_client)}else{Some([q[1],q[2]])});let ord=r.map_or(u32::MAX,|r|r.ordinal);
   wire(14+i/2,i%2*2,&[ord,age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),r.map_or(u32::MAX,|r|r.size),qr.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),r.and_then(|r|r.bytes_end).and_then(|n|u32::try_from(n).ok()).unwrap_or(u32::MAX)]);
   if let Some(now)=r.and_then(|r|r.io){for j in 0..4{if now[j]==u64::MAX||observed[j].is_some_and(|old|old==u64::MAX||now[j]<old){cumulative_valid[j]=false;}observed[j]=Some(now[j]);}}
   let before=if ord==1{arm}else{i.checked_sub(1).and_then(|j|rx.and_then(|w|w.records.iter().flatten().nth(j))).filter(|p|p.ordinal!=u32::MAX&&ord!=u32::MAX&&p.ordinal.checked_add(1)==Some(ord)).and_then(|p|p.io)};let mut fields=[u32::MAX;9];fields[0]=ord;for j in 0..4{fields[1+j]=delta(before,r.and_then(|r|r.io),j);fields[5+j]=if cumulative_valid[j]{delta(arm,r.and_then(|r|r.io),j)}else{u32::MAX};}wire(14+i/2,i%2*2+1,&fields);
  }
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);row(26,"READ ABS VIS AHEAD CORE OWNER / VALID8",&[age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),age(f.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
  let gap=profile_gap.unwrap_or([u32::MAX;4]);wire(26,3,&[u32::from(valid),rx.map_or(u32::MAX,|r|u32::from(r.finished)),rx.map_or(u32::MAX,|r|u32::from(r.overflow)),domain.map_or(u32::MAX,|d|d.operations),gap[0],gap[1],gap[2],gap[3]]);
  let query=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),query[1],owner.tftp_wire_counts()[2],query[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let x=s.elf_exchange;let credit=x.and_then(|x|x.host_credit);let post=x.and_then(|x|x.first_tftp_request);let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
  row(28,"BODY HOST IPA PENDING RESP POST",&[x.map_or(u32::MAX,|x|u32::from(x.qmi_matches_reference)),credit.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2)),flags.unwrap_or(u32::MAX),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from),ipa.map_or(u32::MAX,|r|r.responses_accepted),post.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7})]);d.wire_row(28,3,&[(post.map_or(u32::MAX,|p|u32::from(p.opcode)),8),(post.map_or(u32::MAX,|p|p.source_port),8),(post.map_or(u32::MAX,|p|p.body_bytes),8)]);

 }
}
/* ELF_PUBLICATION_RECEIPT_END */
