//! Read-only admission phases and exact ordinary arbiter observations.
use super::*;
impl RuntimeDomain {
 pub(super) fn show_ruleset_schedule(&self,d:&Display,owner:&ModemOwner){
  for n in 2..=28{d.replace_line(n,"");}d.replace_line(1,"RULESET REPLY SCHEDULING");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let us=|t|self.time_from_us(Some(0),Some(t));
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let early=owner.startup_prerequisites();let t=owner.ruleset_control_trace();
  row(2,"ERROR RULE N OMIT RX TX RECEIPTS",&[self.error,early.total[0],early.omitted[0],t.rx,t.tx,u32::from(t.done_mask)]);
  for(n,index)in [1,6].iter().enumerate(){let base=3+n*9;let r=early.reads[*index];let seq=r.and_then(|r|r.record_sequence());
   // No numeric peer/intent join can substitute for the original reservation.
   let q=owner.ruleset_schedule(n).filter(|q|r.is_some_and(|r|q.matches_read(&r)));
   let f=owner.ruleset_reply_fifo(n).filter(|f|Some(f.record)==seq);
   row(base,if n==0{"R2 PEER SEQ LO HI INTENT FLAGS TMO"}else{"R3 PEER SEQ LO HI INTENT FLAGS TMO"},&[r.map_or(u32::MAX,|r|r.peer.port),seq.map_or(u32::MAX,|v|v as u32),seq.map_or(u32::MAX,|v|(v>>32)as u32),r.map_or(u32::MAX,|r|r.remote_intent),r.map_or(0,|r|r.flags),r.map_or(u32::MAX,|r|r.timeout_ms)]);
   row(base+1,"ACCEPT DISPATCH QUEUE PUB READ CLOSE",&[age(r.and_then(|r|r.received)),age(r.and_then(|r|r.dispatched)),age(r.and_then(|r|r.queued)),age(r.and_then(|r|r.published)),age(f.and_then(|f|f.fifo.peer_tail_at)),age(r.and_then(|r|r.close))]);
   row(base+2,"TRIES FLOW CAP PASSES FIT READY",&[r.map_or(u32::MAX,|r|r.attempts),r.map_or(u32::MAX,|r|r.waits[0]),r.map_or(u32::MAX,|r|r.waits[1]),q.map_or(0,|q|q.passes),q.map_or(0,|q|q.fit),q.map_or(0,|q|q.ready)]);
   row(base+3,"FIRST READY LAST MASK OMIT INCOMPLETE",&[age(q.and_then(|q|q.first)),age(q.and_then(|q|q.first_ready)),age(q.and_then(|q|q.last)),q.map_or(0,|q|q.first_mask),q.map_or(0,|q|q.omitted),q.map_or(0,|q|q.incomplete)]);
   row(base+4,"AD ACK RXDONE CREDIT OTHER EXACT",&q.map_or([u32::MAX;6],|q|q.commands));
   row(base+5,"COMMIT BLOCK UNCERT YIELD IDLE REQ",&q.map_or([u32::MAX;6],|q|q.results));
   d.header_label(base+6,"US MASK CMD RESULT KIND PEER SEQ LO HI");
   if let Some(q)=q{for(i,e)in q.turns.iter().enumerate(){if let Some(e)=e{d.wire_row(base+7+i/4,i%4,&[(age(e.at),8),(e.flags,4),(e.command,4),(e.result,1),(e.kind,2),(e.peer,8),(e.sequence.map_or(u32::MAX,|v|v as u32),8),(e.sequence.map_or(u32::MAX,|v|(v>>32)as u32),8)]);}}}
  }
  let wait=|n|owner.ruleset_ingress_report(n).filter(|q|q.record.is_some()&&q.record==early.reads[[1,6][n]].and_then(|r|r.record_sequence())).and_then(|q|q.bounds.and_then(|b|b.first_visible).zip(q.accepted)).and_then(|(a,z)|z.checked_sub(a)).map_or(u32::MAX,us);
  row(21,"REQ WAIT R2 R3 R2 DONE R3 DONE",&[wait(0),wait(1),age(early.reads[1].and_then(|r|r.done)),age(early.reads[6].and_then(|r|r.done))]);
  let c=|i:usize,done:bool|age(early.reads[i].and_then(|r|if done{r.done}else{r.close}));row(22,"R1 DONE CLOSE EFS1 DONE CLOSE EFS2",&[c(0,true),c(0,false),c(2,true),c(2,false),c(3,true),c(3,false)]);
  let s=owner.service_registry_trace();let e=s.elf;let f=owner.elf_reply_fifo().map(|f|f.fifo);let credit=s.elf_exchange.and_then(|e|e.host_credit);
  row(23,"ELF QUEUE PUB READ DONE MATCH CREDIT",&[age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(f.and_then(|f|f.peer_tail_at)),age(e.and_then(|e|e.done)),s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.qmi_matches_reference)),credit.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2))]);
  let ipa=owner.linux_ipa_report();row(24,"IPA COMPLETE REG DRIVER PUB RESP PEND",&[u32::from(self.ipa_complete_seen),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
  let o=owner.original_tftp_write_trace();let(writes,file,_)=self.server_check.mcfg_progress();row(25,"ORIG DATA ACK DONE CLOSE MCFG W FILE",&[age(o.and_then(|w|w.data.and_then(|d|d.received_at))),age(o.and_then(|w|w.ack.done_at)),age(o.and_then(|w|w.timing.first_close_at)),writes,file.map_or(u32::MAX,|v|v as u32)]);
  let query=self.wlan_query.snapshot(owner);row(26,"PD WLAN WLFW UNPARSED",&[query[1],owner.tftp_wire_counts()[2],query[7],t.unparsed]);
  row(27,"R2 RXVIS R3 RXVIS",&[age(owner.ruleset_reply_fifo(0).and_then(|f|f.fifo.completion).and_then(|b|b.first_visible)),age(owner.ruleset_reply_fifo(1).and_then(|f|f.fifo.completion).and_then(|b|b.first_visible))]);
  let first=early.reads[0];let first_seq=first.and_then(|r|r.record_sequence());row(28,"BOUND R2 R3 R1 PEER PORT SEQ LO HI",&[u32::from(owner.ruleset_schedule(0).is_some_and(|q|early.reads[1].is_some_and(|r|q.matches_read(&r)))),u32::from(owner.ruleset_schedule(1).is_some_and(|q|early.reads[6].is_some_and(|r|q.matches_read(&r)))),first.map_or(u32::MAX,|r|r.peer.port),first.map_or(u32::MAX,|r|r.local_port),first_seq.map_or(u32::MAX,|v|v as u32),first_seq.map_or(u32::MAX,|v|(v>>32)as u32)]);
 }
}
