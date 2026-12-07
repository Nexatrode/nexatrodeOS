//! One optional normal completion of an already selected announcement buffer.
use super::*;
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct ElfNormalAnnouncementTrace {
 request:RequestHandle,pub control:u32,pub elf:u32,pub attempts:u32,pub committed:u32,pub result:u32,pub own_done:bool,
}
impl Session {
 pub fn enable_elf_normal_announcement_return(&mut self){self.elf_normal_announcement_enabled=true;}
 pub fn elf_normal_announcement_enabled(&self)->bool{self.elf_normal_announcement_enabled}
 pub fn elf_normal_announcement_trace(&self)->Option<&ElfNormalAnnouncementTrace>{self.elf_normal_announcement_trace.as_ref()}
 pub(super)fn normal_elf_announcement_candidate(&self,ordinary:bool,index:usize,protected:bool)->Option<(usize,usize)>{
  if !self.elf_normal_announcement_enabled||!ordinary||protected||index>=RX_SLOTS
   ||self.registry_turn_used||self.registry_converted_grant.is_some()
   ||self.intent_request_ack!=Some(false)||!self.retry_full_intent||self.intent_ack_yield
   ||self.intent_ack_backing.is_some()||self.intent_ack_reused.is_some()
   ||self.next_local_intent.checked_add(1).is_none()
   ||self.receive[..RX_SLOTS].iter().any(|r|r.state==RxState::Free){return None;}
  let r=&self.receive[index];
  if r.state!=RxState::Control||!r.done_pending||!r.announcement_reuse||r.context.is_some()||r.ticket.is_some(){return None;}
  self.transmit.iter().enumerate().find_map(|(slot,t)|{
/* ELF_SECOND_BEGIN */
   #[cfg(feature="sunfish-elf-second-grant-return")]
   let second=self.second_normal_allowed(slot);
/* ELF_SECOND_END */
   let TxKind::Reply{receive,route,..}=t.kind else{return None;};let owner=&self.receive[receive];
   let unused=!t.elf_normal_announcement_used;
/* ELF_SECOND_BEGIN */
   #[cfg(feature="sunfish-elf-second-grant-return")]
   let unused=unused||second;
/* ELF_SECOND_END */
   (t.elf_ready_credit_target&&unused&&t.len==88&&t.sent==0
    &&!t.registry_grant_turn_used&&!t.elf_ready_credit_committed
    &&owner.state==RxState::ReplyQueued
    &&route.service==Service::ServiceRegistry&&route.source.port==crate::qcom_servreg::LOCAL_PORT
    &&route.destination==(Address{node:0,port:9})
    &&owner.context.is_some_and(|c|c.service==Service::ServiceRegistry)
    &&owner.ticket.as_ref().is_some_and(|ticket|self.router.reply_route(ticket).is_ok_and(|actual|actual==route))
    &&self.remote_for_transmit(t).is_some()&&!self.unsent_flow_predecessor(t)
    &&!matches!(self.outbound_intent_request,OutboundIntentRequest::Waiting{..}))
    .then_some((slot,index))
  })
 }
 // Reply retirement and physical incoming-buffer completion are independent.
 pub(super)fn pending_normal_elf_return(&self,slot:usize,receive:usize)->Option<u32>{
  (self.elf_normal_announcement_enabled&&self.transmit[slot].elf_ready_credit_target
   &&receive<RX_SLOTS&&self.receive[receive].done_pending).then(||self.receive[receive].id)
 }
 pub(super)fn note_normal_elf_receive_done(&mut self,index:usize){
  let id=self.receive[index].id;
  if let Some(t)=self.elf_normal_announcement_trace.as_mut().filter(|t|
   t.request.owner==self.owner&&t.request.generation==self.generation&&t.request.intent==id&&t.elf==id){t.own_done=true;}
 }
 pub(super)fn begin_normal_elf_announcement(&mut self,slot:usize,index:usize){
  self.transmit[slot].elf_normal_announcement_used=true;
  let TxKind::Reply{receive,..}=self.transmit[slot].kind else{unreachable!()};let elf=self.receive[receive].id;
  self.elf_normal_announcement_trace=Some(ElfNormalAnnouncementTrace{request:RequestHandle{owner:self.owner,generation:self.generation,intent:elf},control:self.receive[index].id,elf,attempts:1,committed:0,result:0,own_done:!self.receive[receive].done_pending});
 }
 pub(super)fn finish_normal_elf_announcement(&mut self,result:Result<(),WriteError>){
  if let Some(t)=self.elf_normal_announcement_trace.as_mut(){t.result=match result{Ok(())=>1,Err(WriteError::WouldBlock)=>2,Err(WriteError::Uncertain)=>3};t.committed=u32::from(result.is_ok());}
 }
}
const _:()={assert!(::core::mem::size_of::<ElfNormalAnnouncementTrace>()<=64);};
#[cfg(test)]
pub(crate) fn guard_matrix(make:fn()->(Session,u32)){
 for mode in 0..36 {
  let(mut s,id)=make();s.enable_elf_normal_announcement_return();let index=s.receive.iter().position(|r|r.id==id).unwrap();let slot=s.transmit.iter().position(|t|t.elf_ready_credit_target).unwrap();let TxKind::Reply{receive:owner,..}=s.transmit[slot].kind else{unreachable!()};let older=s.transmit.iter().position(|t|t.len!=0&&!t.elf_ready_credit_target&&matches!(t.kind,TxKind::Reply{..})).unwrap();
  match mode {
   0=>s.elf_normal_announcement_enabled=false,
   1|2|3=>{},
   4=>s.registry_turn_used=true,
   5=>s.registry_converted_grant=Some((id,RequestHandle{owner:s.owner,generation:s.generation,intent:s.receive[owner].id})),
   6=>s.intent_request_ack=None,7=>s.intent_request_ack=Some(true),8=>s.retry_full_intent=false,9=>s.intent_ack_yield=true,
   10=>s.intent_ack_backing=Some(id),11=>s.intent_ack_reused=Some(id),12=>s.next_local_intent=u32::MAX,
   13=>{let i=(0..RX_SLOTS).find(|i|*i!=index&&*i!=owner).unwrap();s.receive[i].state=RxState::Free;},
   14=>s.receive[index].state=RxState::Available,15=>s.receive[index].done_pending=false,16=>s.receive[index].announcement_reuse=false,
   17=>s.receive[index].context=s.receive[owner].context,
   18=>{let TxKind::Reply{receive:old,..}=s.transmit[older].kind else{unreachable!()};s.receive[index].ticket=s.receive[old].ticket.take();},
   19=>s.transmit[slot].elf_ready_credit_target=false,20=>s.transmit[slot].elf_normal_announcement_used=true,
   21=>s.transmit[slot].len=87,22=>s.transmit[slot].sent=1,23=>s.transmit[slot].registry_grant_turn_used=true,24=>s.transmit[slot].elf_ready_credit_committed=true,
   25=>s.receive[owner].state=RxState::Request,
   26=>{if let TxKind::Reply{route,..}=&mut s.transmit[slot].kind{route.service=Service::RemoteStorage;}},
   27=>{if let TxKind::Reply{route,..}=&mut s.transmit[slot].kind{route.source.port+=1;}},
   28=>{if let TxKind::Reply{route,..}=&mut s.transmit[slot].kind{route.destination.node=1;}},
   29=>s.receive[owner].context=None,30=>s.receive[owner].ticket=None,
   31=>s.remote.fill(None),32=>s.transmit[older].sent=0,
   33=>s.outbound_intent_request=OutboundIntentRequest::Waiting{size:88,granted:false},
   34=>{let TxKind::Reply{receive:old,..}=s.transmit[older].kind else{unreachable!()};let a=s.receive[old].ticket.take();s.receive[old].ticket=s.receive[owner].ticket.take();s.receive[owner].ticket=a;},
   35=>{if let TxKind::Reply{route,..}=&mut s.transmit[slot].kind{route.destination.port=10;}},
   _=>unreachable!()
  }
  assert_eq!(s.normal_elf_announcement_candidate(mode!=1,if mode==3{RX_SLOTS}else{index},mode==2),None,"normal announcement guard{mode}");
 }
 let(mut s,id)=make();s.enable_elf_normal_announcement_return();let index=s.receive.iter().position(|r|r.id==id).unwrap();let candidate=s.normal_elf_announcement_candidate(true,index,false);assert!(candidate.is_some());
 s.elf_normal_announcement_trace=Some(ElfNormalAnnouncementTrace{request:RequestHandle{owner:0,generation:0,intent:0},control:u32::MAX,elf:u32::MAX,attempts:u32::MAX,committed:u32::MAX,result:u32::MAX,own_done:false});assert_eq!(s.normal_elf_announcement_candidate(true,index,false),candidate,"passive status never authorizes/vetoes the live policy");let trace=s.elf_normal_announcement_trace;assert!(s.reset_after_transport_reset(1).is_err());assert_eq!(s.elf_normal_announcement_trace,trace);s.reset_after_transport_reset(2).unwrap();assert!(!s.elf_normal_announcement_enabled);assert!(s.elf_normal_announcement_trace.is_none());assert!(s.transmit.iter().all(|t|!t.elf_normal_announcement_used));
}
