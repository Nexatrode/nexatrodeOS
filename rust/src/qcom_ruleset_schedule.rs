//! Bounded observations at the ordinary arbiter; never authorizes a writer.
use super::*;
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct RulesetScheduleTurn {pub at:Option<u64>,pub flags:u32,pub command:u32,pub result:u32,pub kind:u32,pub peer:u32,pub sequence:Option<u64>}
#[derive(Debug,Default,Eq,PartialEq)]
pub struct RulesetSchedule {
 handle:Option<TftpHandle>,pub record:Option<u64>,pub passes:u32,pub fit:u32,pub ready:u32,
 pub first:Option<u64>,pub first_ready:Option<u64>,pub last:Option<u64>,pub first_mask:u32,
 pub commands:[u32;6],pub results:[u32;6],pub turns:[Option<RulesetScheduleTurn>;8],pub omitted:u32,
 pending:Option<usize>,pub incomplete:u32,
}
impl RulesetSchedule {
 pub fn matches_read(&self,r:&StartupRead)->bool{self.handle==Some(r.handle)&&self.record.is_none_or(|v|Some(v)==r.record_sequence())}
 fn push(&mut self,t:RulesetScheduleTurn){
  if self.pending.take().is_some(){self.incomplete=self.incomplete.saturating_add(1);}
  let n=if self.passes<8{self.passes as usize}else{self.turns[4..].rotate_left(1);self.omitted=self.omitted.saturating_add(1);7};
  self.passes=self.passes.saturating_add(1);if self.passes==1{self.first=t.at;self.first_mask=t.flags;}
  self.last=t.at;if t.flags&8!=0{self.fit=self.fit.saturating_add(1);}if t.flags&16!=0{if self.ready==0{self.first_ready=t.at;}self.ready=self.ready.saturating_add(1);}
  self.turns[n]=Some(t);self.pending=Some(n);
 }
}
impl Session {
 pub fn ruleset_schedule(&self,n:usize)->Option<&RulesetSchedule>{self.ruleset_schedule.get(n).filter(|w|w.handle.is_some())}
 pub(crate) fn begin_ruleset_schedule(&mut self,followup:bool){
  let active=[1,6].map(|i|self.startup_prerequisites.reads[i].filter(|r|r.flags&16==0));
  if active.iter().all(Option::is_none){return;}let at=self.intent_ack_clock.map(|c|c());
  for(n,r)in active.into_iter().enumerate(){let Some(r)=r else{continue;};
   if self.ruleset_schedule[n].handle.is_some_and(|h|h!=r.handle){continue;}
   let tx=r.slot.and_then(|i|self.transmit.get(i)).filter(|t|matches_tx(&r,t,self.config.local_node));
   let valid=tx.is_some_and(|t|t.len!=0&&t.sent<t.len);
   let fit=tx.is_some_and(|t|self.remote_for_transmit(t).is_some());let ready=tx.is_some_and(|t|self.ready_remote_for_transmit(t).is_some());
   let flags=u32::from(tx.is_some())|(u32::from(r.flags&8!=0)<<1)|(u32::from(valid)<<2)|(u32::from(fit)<<3)|(u32::from(ready)<<4)
    |(u32::from(self.intent_request_ack.is_some())<<5)|(u32::from(self.next_transmit_in_order([1]).is_some())<<6)
    |(u32::from(matches!(self.outbound_intent_request,OutboundIntentRequest::Waiting{..}))<<7)
    |(u32::from(tx.is_some_and(|t|self.unsent_flow_predecessor(t)))<<8)|(u32::from(followup)<<9)|(u32::from(r.flags&128!=0)<<10);
   let w=&mut self.ruleset_schedule[n];w.handle=Some(r.handle);w.record=r.record_sequence();w.push(RulesetScheduleTurn{at,flags,command:u32::MAX,result:0,kind:u32::MAX,peer:u32::MAX,sequence:None});
  }
 }
 pub(crate) fn finish_ruleset_schedule(&mut self,data:Option<usize>,bytes:&[u8],result:u32){
  let command=if bytes.len()>=2{u32::from(u16::from_le_bytes([bytes[0],bytes[1]]))}else{u32::MAX};
  let kind=data.map_or(u32::MAX,|i|u32::from(self.transmit[i].kind.diagnostic_kind()));
  let peer=data.and_then(|i|self.transmit[i].kind.qrtr_addresses().map(|(_,p)|p.port)).unwrap_or(u32::MAX);
  let sequence=data.and_then(|i|self.transmit[i].reference_flow.map(|f|f.sequence()));
  for(n,index)in [1,6].iter().enumerate(){
   let Some(r)=self.startup_prerequisites.reads[*index]else{continue;};
   let exact=data.is_some_and(|i|r.slot==Some(i)&&matches_tx(&r,&self.transmit[i],self.config.local_node));
   let credit=data.is_some_and(|i|matches!(self.transmit[i].kind,TxKind::Resume));
   let w=&mut self.ruleset_schedule[n];if w.handle!=Some(r.handle){continue;}let Some(i)=w.pending.take()else{continue;};
   let Some(t)=w.turns[i].as_mut()else{continue;};t.command=command;t.result=result;t.kind=kind;t.peer=peer;t.sequence=sequence;t.flags|=u32::from(exact)<<11;
   let category=match command{5=>0,8=>1,6|14=>2,9|12 if credit=>3,9|12 if exact=>5,_=>4};
   // Only successful callbacks count as committed commands. Uncertain and
   // blocked writes remain results, never successful target publications.
   if result==1{w.commands[category]=w.commands[category].saturating_add(1);}
   let j=match result{1=>0,2=>1,3=>2,4=>3,_=>4};w.results[j]=w.results[j].saturating_add(1);if command==7{w.results[5]=w.results[5].saturating_add(1);}
  }
 }
}
const _:()={assert!(::core::mem::size_of::<RulesetSchedule>()<=768);};
#[cfg(test)]mod tests{
 use super::*;
 #[test]fn schedule_keeps_first_four_last_four_and_incomplete_explicit(){let mut w=RulesetSchedule::default();for n in 0..12{w.push(RulesetScheduleTurn{at:Some(n),flags:24,..Default::default()});w.pending=None;}assert_eq!((w.passes,w.fit,w.ready,w.omitted),(12,12,12,4));assert_eq!(w.turns.map(|v|v.unwrap().at.unwrap()),[0,1,2,3,8,9,10,11]);w.push(Default::default());w.push(Default::default());assert_eq!(w.incomplete,1);}
 fn prepared()->Session{
  let mut s=Session::new(Config{local_node:1,peer_node:0,local_channel:1,remote_channel:2},1).unwrap();
  let body=b"\0\x01/readwrite/ota_firewall/ruleset\0octet\0";
  for intent in [1,2]{let r=&mut s.receive[0];r.bytes[..32].fill(0);for(at,v)in[(0,1u32),(4,1),(8,0),(12,0x21),(20,body.len()as u32),(24,1),(28,0x5000)]{r.bytes[at..at+4].copy_from_slice(&v.to_le_bytes());}r.bytes[32..32+body.len()].copy_from_slice(body);r.used=32+body.len();s.observe_startup_read(0,TftpHandle{owner:1,generation:1,intent});}
  let mut table=crate::qcom_qrtr_flow::Table::<8>::new(1).unwrap();let token=table.reserve(crate::qcom_qrtr_flow::Destination{node:0,port:0x21}).unwrap();
  let r=s.startup_prerequisites.reads[1].as_mut().unwrap();r.record=Some(token);r.slot=Some(0);r.flags=15;r.local_port=0x5002;r.reply_bytes=19;
  let t=&mut s.transmit[0];t.kind=TxKind::TftpReply{source:Address{node:1,port:0x5002},destination:Address{node:0,port:0x21}};t.len=51;t.reference_flow=Some(token);t.bytes[4..8].copy_from_slice(&1u32.to_le_bytes());t.bytes[20..24].copy_from_slice(&19u32.to_le_bytes());
  s.remote[0]=Some(RemoteIntent{id:7,capacity:4096,busy:false});s
 }
 #[test]fn schedule_full_handle_and_reservation_reject_reused_slot(){
  let mut s=prepared();s.begin_ruleset_schedule(false);s.finish_ruleset_schedule(Some(0),&[9,0],1);let r=s.startup_prerequisites.reads[1].unwrap();assert!(s.ruleset_schedule(0).unwrap().matches_read(&r));let mut wrong=r;wrong.handle.generation+=1;assert!(!s.ruleset_schedule(0).unwrap().matches_read(&wrong));assert_eq!(s.ruleset_schedule(0).unwrap().commands[5],1);
  let mut table=crate::qcom_qrtr_flow::Table::<8>::new(1).unwrap();let other=table.reserve(crate::qcom_qrtr_flow::Destination{node:0,port:0x21}).unwrap();s.transmit[0].reference_flow=Some(other);s.begin_ruleset_schedule(false);s.finish_ruleset_schedule(Some(0),&[9,0],1);let q=s.ruleset_schedule(0).unwrap();assert_eq!(q.commands[5],1);assert_eq!(q.turns[1].unwrap().flags&1,0);
 }
 #[test]fn schedule_buffer_pressure_blocked_clockless_and_reset_are_explicit(){
  let mut s=prepared();s.remote[0].as_mut().unwrap().busy=true;s.begin_ruleset_schedule(false);s.finish_ruleset_schedule(None,&[],5);let q=s.ruleset_schedule(0).unwrap();assert_eq!((q.fit,q.ready,q.first,q.results[4]),(0,0,None,1));
  s.remote[0].as_mut().unwrap().busy=false;s.begin_ruleset_schedule(false);s.finish_ruleset_schedule(Some(0),&[9,0],2);let q=s.ruleset_schedule(0).unwrap();assert_eq!((q.fit,q.ready,q.commands[5],q.results[1]),(1,1,0,1));assert!(q.first_ready.is_none());assert!(s.reset_after_transport_reset(2).is_ok());assert!(s.ruleset_schedule(0).is_none());
 }

}
