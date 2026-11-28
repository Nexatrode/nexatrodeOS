//! Fresh, exact request bounds and successful checked work before acceptance.
use super::*;
impl RuntimeDomain {
 pub(super) fn show_ruleset_ingress(&self,d:&Display,owner:&ModemOwner){
  for n in 2..=28{d.replace_line(n,"");}d.replace_line(1,"RULESET INGRESS COSTS");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let us=|t|self.time_from_us(Some(0),Some(t));let narrow=|v:u64|v.min(u64::from(u32::MAX))as u32;
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let early=owner.startup_prerequisites();let t=owner.ruleset_control_trace();
  let reports=[0,1].map(|n|owner.ruleset_ingress_report(n).filter(|q|q.record.is_some()&&q.record==early.reads[[1,6][n]].and_then(|r|r.record_sequence())));
  let mask=reports.iter().enumerate().fold(0,|m,(n,q)|m|(u32::from(q.is_some())<<n));
  row(2,"ERROR REPORT MASK TOTAL OMIT RX TX",&[self.error,mask,t.total,t.omitted,t.rx,t.tx]);
  for(n,index)in [1,6].iter().enumerate(){let r=early.reads[*index];let seq=r.and_then(|r|r.record_sequence());let q=reports[n].filter(|q|q.record.is_some()&&q.record==seq);let b=q.and_then(|q|q.bounds);let w=q.and_then(|q|q.work);let span=q.and_then(|q|b.and_then(|b|b.first_visible.zip(q.accepted))).and_then(|(a,z)|z.checked_sub(a));
   let ticks=w.and_then(|w|w.ticks.iter().try_fold(0u64,|a,b|a.checked_add(*b)));let other=span.zip(ticks).filter(|_|w.is_some_and(|w|w.missing==0&&!w.overflow)).and_then(|(s,k)|s.checked_sub(k));
   let f=owner.ruleset_reply_fifo(n).filter(|w|Some(w.record)==seq).map(|w|w.fifo);let receipt=f.and_then(|f|f.completion);let base=3+n*7;
   let flags=q.map_or(0,|q|1|(u32::from(q.cached)<<1)|(u32::from(q.bounds.is_some())<<2)|(u32::from(q.work.is_some())<<3));
   row(base,if n==0{"R2 PEER SEQ LO HI INTENT FLAGS HEAD"}else{"R3 PEER SEQ LO HI INTENT FLAGS HEAD"},&[r.map_or(u32::MAX,|r|r.peer.port),seq.map_or(u32::MAX,|v|v as u32),seq.map_or(u32::MAX,|v|(v>>32)as u32),r.map_or(u32::MAX,|r|r.remote_intent),flags,q.and_then(|q|q.checked_head).unwrap_or(u32::MAX)]);
   row(base+1,"REQ ABS VIS ACCEPT PUB READ CLOSE",&[age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),age(q.and_then(|q|q.accepted)),age(r.and_then(|r|r.published)),age(f.and_then(|f|f.peer_tail_at)),age(r.and_then(|r|r.close))]);
   row(base+2,"RXDONE VIS DONE WAIT US CHECK US N MISS",&[age(receipt.and_then(|b|b.first_visible)),age(r.and_then(|r|r.done)),span.map_or(u32::MAX,us),ticks.map_or(u32::MAX,us),w.map_or(u32::MAX,|w|narrow(w.checks)),w.map_or(u32::MAX,|w|narrow(w.missing))]);
   row(base+3,"STATUS CURSOR ACQUIRE OTHER MISS BREAK",&[w.map_or(u32::MAX,|w|us(w.ticks[0])),w.map_or(u32::MAX,|w|us(w.ticks[1])),w.map_or(u32::MAX,|w|us(w.ticks[2])),other.map_or(u32::MAX,us),w.map_or(u32::MAX,|w|narrow(w.missing)),q.map_or(u32::MAX,|q|q.breaks)]);
   row(base+4,"RX DATA DONE GRANT AD OTHER N",&w.map_or([u32::MAX;6],|w|[narrow(w.rx[0]),narrow(w.rx[1]),narrow(w.rx[2]),narrow(w.rx[3]),narrow(w.rx[4]),narrow(w.rx.iter().fold(0u64,|a,b|a.saturating_add(*b)))]));
   row(base+5,"TX DATA AD ACK DONE OTHER N",&w.map_or([u32::MAX;6],|w|[narrow(w.tx[0]),narrow(w.tx[1]),narrow(w.tx[2]),narrow(w.tx[3]),narrow(w.tx[4]),narrow(w.tx.iter().fold(0u64,|a,b|a.saturating_add(*b)))]));
   row(base+6,"POSITION END LO HI HEAD AHEAD EVICT",&[q.and_then(|q|q.end).map_or(u32::MAX,|v|v as u32),q.and_then(|q|q.end).map_or(u32::MAX,|v|(v>>32)as u32),q.and_then(|q|q.checked_head).unwrap_or(u32::MAX),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),q.map_or(u32::MAX,|q|q.evictions),u32::from(q.is_some_and(|q|q.bounds.is_none()))]);
   d.replace_line(if n==0{17}else{20},if n==0{"R2 PRE ACCEPT CONTEXT"}else{"R3 PRE ACCEPT CONTEXT"});
   if let Some(q)=q{for(i,h)in q.context.iter().enumerate(){if let Some(h)=h{d.wire_row((if n==0{18}else{21})+i/4,i%4,&[(age(h.at),8),(u32::from(h.flags),1),(u32::from(h.command),4),(u32::from(h.channel),4),(h.parameter,8),(u32::from(h.bytes),4),(h.kind,2),(h.a,8),(h.b,8),(u32::from(h.tag),1),(h.c,8),(h.d,8)]);}}}
  }
  let c=|i:usize,done:bool|age(early.reads[i].and_then(|r|if done{r.done}else{r.close}));row(23,"R1 DONE CLOSE EFS1 DONE CLOSE EFS2",&[c(0,true),c(0,false),c(2,true),c(2,false),c(3,true),c(3,false)]);
  let ipa=owner.linux_ipa_report();row(24,"IPA COMPLETE REG DRIVER PUB RESP PEND",&[u32::from(self.ipa_complete_seen),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
  let s=owner.service_registry_trace();let e=s.elf;let f=owner.elf_reply_fifo().map(|f|f.fifo);let b=f.and_then(|f|f.completion);let credit=s.elf_exchange.and_then(|e|e.host_credit);row(25,"ELF PUB READ VIS DONE MATCH CREDIT",&[age(e.and_then(|e|e.published)),age(f.and_then(|f|f.peer_tail_at)),age(b.and_then(|b|b.first_visible)),age(e.and_then(|e|e.done)),s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.qmi_matches_reference)),credit.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2))]);
  let o=owner.original_tftp_write_trace();let(writes,file,_)=self.server_check.mcfg_progress();row(26,"ORIG ACK DONE CLOSE RULE N MCFG W FILE",&[age(o.and_then(|w|w.ack.done_at)),age(o.and_then(|w|w.timing.first_close_at)),early.total[0],writes,file.map_or(u32::MAX,|v|v as u32),t.unparsed]);
  let query=self.wlan_query.snapshot(owner);row(27,"PD WLAN WLFW RULE OMIT RECEIPT MASK",&[query[1],owner.tftp_wire_counts()[2],query[7],early.omitted[0],u32::from(t.done_mask)]);
  row(28,"R2 LOSS R3 LOSS BREAKS LEGACY DISABLED",&[u32::from(reports[0].is_some_and(|q|q.bounds.is_none())),u32::from(reports[1].is_some_and(|q|q.bounds.is_none())),reports[0].map_or(0,|q|q.breaks),reports[1].map_or(0,|q|q.breaks),1]);
 }
}
