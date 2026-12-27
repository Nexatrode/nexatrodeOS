//! Read-only cost windows plus the already retained exact ELF admission ledger.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_storage_costs(&self,d:&Display,owner:&ModemOwner){
  d.replace_line(1,"STORAGE COSTS AND ELF");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let us=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let t=owner.storage_startup_trace();row(2,"ERROR DETAIL REQUESTS OMIT VECTORS OMIT",&[self.error,self.detail,t.total,t.omitted,t.vector_total,t.vector_omitted]);
  let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
  row(3,"LIVE IPA FLAGS PENDING FAIL TMO COMMITS RESP",&[flags.unwrap_or(u32::MAX),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from),ipa.map_or(u32::MAX,|r|u32::from(r.failed)),ipa.map_or(u32::MAX,|r|r.timeout_causes),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted)]);
  let s=owner.service_registry_trace();let e=s.elf;row(4,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
  let c=s.elf_exchange.and_then(|e|e.host_credit);row(5,"ELF BODY DONE CREDIT REQ PUB DONE",&[s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.qmi_matches_reference)),s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed)),c.map_or(u32::MAX,|c|u32::from(c.requested)),c.map_or(u32::MAX,|c|u32::from(c.remote_intent.is_some())),c.map_or(u32::MAX,|c|u32::from(c.completed))]);
  let o=owner.original_tftp_write_trace();row(6,"ORIG PEER DATA ACK PUB DONE CLOSE",&[o.map_or(u32::MAX,|o|o.peer.port),age(o.and_then(|o|o.data).and_then(|d|d.received_at)),age(o.and_then(|o|o.ack.published_at)),age(o.and_then(|o|o.ack.done_at)),age(o.and_then(|o|o.timing.first_close_at))]);
  for(i,r)in t.records.iter().enumerate(){let r=r.as_ref();let n=7+i;let costs=r.and_then(|r|r.costs);let native=costs.and_then(|c|c.native());
   d.wire_row(n,0,&[(r.map_or(u32::MAX,|r|r.ordinal),2),(r.map_or(u32::MAX,|r|r.node),8),(r.map_or(u32::MAX,|r|r.port),8),(r.map_or(u32::MAX,|r|u32::from(r.transaction)),4),(r.map_or(u32::MAX,|r|u32::from(r.message)),4),(r.and_then(|r|r.partition).map_or(u32::MAX,|p|p as u32),1),(r.and_then(|r|r.file).unwrap_or(u32::MAX),8),(r.map_or(0,|r|r.flags),4),(costs.map_or(u32::MAX,|c|c.steps),8),(r.map_or(u32::MAX,|r|r.chunks as u32),8),(r.map_or(u32::MAX,|r|(r.chunks>>32)as u32),8)]);
   d.wire_row(n,1,&[(age(costs.and_then(|c|c.first)),8),(age(costs.and_then(|c|c.last)),8),(us(costs.and_then(|c|c.window())),8),(us(costs.and_then(|c|c.ticks)),8),(us(costs.and_then(|c|c.gap())),8)]);
   d.wire_row(n,2,&[(native.map_or(u32::MAX,|c|c.calls[0]),8),(native.map_or(u32::MAX,|c|c.calls[1]),8),(native.map_or(u32::MAX,|c|c.calls[2]),8),(native.map_or(u32::MAX,|c|c.failed[0]),8),(native.map_or(u32::MAX,|c|c.failed[1]),8),(native.map_or(u32::MAX,|c|c.failed[2]),8),(native.map_or(u32::MAX,|c|c.unknown),8)]);
   d.wire_row(n,3,&[(us(native.and_then(|c|c.duration(0))),8),(us(native.and_then(|c|c.duration(1))),8),(us(native.and_then(|c|c.duration(2))),8),(native.map_or(u32::MAX,|c|c.completed[1]as u32),8),(native.map_or(u32::MAX,|c|(c.completed[1]>>32)as u32),8),(native.map_or(u32::MAX,|c|c.completed[2]as u32),8),(native.map_or(u32::MAX,|c|(c.completed[2]>>32)as u32),8)]);
  }
  row(19,"ELF WAITS NONE PEER TXCAP FLOW CREDIT CAP",&e.map_or([u32::MAX;6],|e|e.waits_by_reason));
  let w=owner.elf_window_trace();row(20,"ELF RXEND ENTER SELECT TRIES OMIT FLAGS",&[age(e.and_then(|e|e.dispatch.receive_pass_end)),age(e.and_then(|e|e.dispatch.registry_entered)),age(e.and_then(|e|e.dispatch.selected)),w.map_or(u32::MAX,|w|w.attempts),w.map_or(u32::MAX,|w|w.ledger_omitted),w.map_or(u32::MAX,|w|w.flags)]);
  d.header_label(21,"ADMIT AT SEQ WHY N GATES A TX INT B TX INT");
  for i in 0..8{let a=w.and_then(|w|w.ledger[i]);let left=a.and_then(|a|a.entries[0]);let right=a.and_then(|a|a.entries[1]);
   d.wire_row(22+i/4,i%4,&[(age(a.and_then(|a|a.at)),8),(a.map_or(u32::MAX,|a|a.sequence),8),(a.map_or(u32::MAX,|a|u32::from(a.reason)),4),(a.map_or(u32::MAX,|a|u32::from(a.count)),2),(a.map_or(u32::MAX,|a|u32::from(a.gates)),4),(left.map_or(u32::MAX,|v|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind)),8),(left.map_or(u32::MAX,|v|v.remote_intent),8),(right.map_or(u32::MAX,|v|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind)),8),(right.map_or(u32::MAX,|v|v.remote_intent),8)]);
  }
  let pair=owner.registry_window_trace().target.filter(|p|p.older_transaction==3&&p.newer_transaction==4&&p.peer.node==0&&p.peer.port==9&&p.publication.is_none_or(|v|v.transaction==4));
  row(24,"RAW TX4 RX Q PUB DONE ELF ADMIT PAIR MATCH",&[age(s.txn4.and_then(|t|t.received)),age(s.txn4.and_then(|t|t.queued)),age(s.txn4.and_then(|t|t.published)),age(s.txn4.and_then(|t|t.done)),age(w.and_then(|w|w.admitted).and_then(|a|a.at)),u32::from(pair.is_some())]);
  let r=self.rmtfs_report;row(25,"RMTFS REQS REPLIES HANDLES ACTIVE MSG FAIL",&[r.map_or(u32::MAX,|r|r.requests.min(u64::from(u32::MAX))as u32),r.map_or(u32::MAX,|r|r.replies_queued.min(u64::from(u32::MAX))as u32),r.map_or(u32::MAX,|r|r.open_handles as u32),r.map_or(u32::MAX,|r|u32::from(r.active_request)),r.and_then(|r|r.active_message).map_or(u32::MAX,u32::from),r.map_or(u32::MAX,|r|u32::from(r.failed))]);
  let p=s.elf_exchange.and_then(|e|e.first_tftp_request);row(26,"POST PATH OP PEER BYTES",&[p.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7}),p.map_or(u32::MAX,|p|u32::from(p.opcode)),p.map_or(u32::MAX,|p|p.source_port),p.map_or(u32::MAX,|p|p.body_bytes)]);
  let q=self.wlan_query.snapshot(owner);row(27,"WLAN PD WLFW HIST IPA",&[owner.tftp_wire_counts()[2],q[1],q[7],u32::from(self.ipa_complete_seen)]);row(28,"R LINES META WINDOW CALLS IO US BYTES",&[1,2,3,4]);
 }
}
/* STORAGE_STEP_BOUNDARIES_BEGIN */
#[cfg(feature="sunfish-storage-step-boundaries")]
impl RuntimeDomain {
 #[inline(never)]
 pub(super) fn show_storage_step_boundaries(&self,d:&Display,owner:&ModemOwner){
  self.show_storage_costs(d,owner);
  d.replace_line(1,"STORAGE STEP BOUNDARIES");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let us=|t|self.time_from_us(Some(0),t);
  let span=|a:Option<u64>,b:Option<u64>|self.time_from_us(a.filter(|v|*v!=u64::MAX),b.filter(|v|*v!=u64::MAX));
  let wire=|row,lane,v:&[u32]|{let mut f=[(0,8);9];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.wire_row(row,lane,&f[..v.len()]);};
  for(i,r)in owner.storage_startup_trace().records.iter().enumerate(){
   let r=r.as_ref();let c=r.and_then(|r|r.costs);let n=c.and_then(|c|c.native());
   let rx=r.and_then(|r|r.received);let dispatch=r.and_then(|r|r.dispatched);let ready=r.and_then(|r|r.ready);let queued=r.and_then(|r|r.queued);let published=r.and_then(|r|r.published);let done=r.and_then(|r|r.done);
   d.wire_row(7+i,0,&[(r.map_or(u32::MAX,|r|r.ordinal),2),(r.map_or(u32::MAX,|r|r.node),8),(r.map_or(u32::MAX,|r|r.port),8),(r.map_or(u32::MAX,|r|u32::from(r.transaction)),4),(r.map_or(u32::MAX,|r|u32::from(r.message)),4),(r.and_then(|r|r.partition).map_or(u32::MAX,|p|p as u32),1),(r.and_then(|r|r.file).unwrap_or(u32::MAX),8),(r.map_or(0,|r|r.flags),4),(c.map_or(u32::MAX,|c|c.steps),8),(r.map_or(u32::MAX,|r|r.chunks as u32),8),(r.map_or(u32::MAX,|r|(r.chunks>>32)as u32),8)]);
   wire(7+i,1,&[age(rx),age(dispatch),age(ready),age(queued),age(published),age(done)]);
   wire(7+i,2,&[span(c.and_then(|c|c.first),dispatch),span(dispatch,ready),span(ready,queued),span(queued,published),span(published,done),span(rx,done)]);
   wire(7+i,3,&[age(c.and_then(|c|c.first)),age(c.and_then(|c|c.last)),us(c.and_then(|c|c.window())),us(c.and_then(|c|c.ticks)),us(c.and_then(|c|c.gap())),us(n.and_then(|n|n.duration(0))),us(n.and_then(|n|n.duration(2)))]);
  }
 }
}
/* STORAGE_STEP_BOUNDARIES_END */
/* STORAGE_REPLY_TURN_BEGIN */
#[cfg(feature="sunfish-storage-reply-turn")]
impl RuntimeDomain{
 pub(super)fn show_storage_reply_turn(&self,d:&Display,owner:&ModemOwner){
  self.show_storage_step_boundaries(d,owner);
  d.replace_line(1,"STORAGE REPLY TURN");
  d.header_label(28,"STORAGE TURN TRY RETURNED");
  d.header_row(28,true,&self.storage_reply_turn.map(|v|(v,8)));
 }
}
/* STORAGE_REPLY_TURN_END */
/* STORAGE_REPLY_FOLLOWUP_BEGIN */
#[cfg(feature="sunfish-storage-reply-followup")]
impl RuntimeDomain{
 pub(super)fn show_storage_reply_followup(&self,d:&Display,owner:&ModemOwner){
  self.show_storage_reply_turn(d,owner);
  d.replace_line(1,"STORAGE REPLY FOLLOWUP");
  d.header_label(28,"STORAGE TURN TRY RET FOLLOW NREQ");
  d.header_row(28,true,&[self.storage_reply_turn[0],self.storage_reply_turn[1],self.storage_reply_followup[0],self.storage_reply_followup[1]].map(|v|(v,8)));
 }
}
/* STORAGE_REPLY_FOLLOWUP_END */
