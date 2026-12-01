//! Exact first-ELF own-return opportunity; existing checked writer owns commit.
use super::*;
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct ElfOwnReturnTrace{request:RequestHandle,pub intent:u32,pub gates:[u32;8],pub attempts:u32,pub committed:u32,pub result:u32}
impl Session{
 pub fn enable_elf_own_return_turn(&mut self){self.elf_own_return_enabled=true;self.bind_elf_own_return();}
 pub fn elf_own_return_enabled(&self)->bool{self.elf_own_return_enabled}
 pub fn elf_own_return_trace(&self)->Option<&ElfOwnReturnTrace>{self.elf_own_return_trace.as_ref()}
 pub(super)fn bind_elf_own_return(&mut self){
  if !self.elf_own_return_enabled||self.elf_own_return_trace.is_some(){return;}
  if let Some(intent)=self.transmit.iter().find_map(|tx|{
   let TxKind::Reply{receive,..}=tx.kind else{return None;};
   (tx.len!=0&&tx.elf_ready_credit_target).then_some(self.receive[receive].id)
  }){let request=RequestHandle{owner:self.owner,generation:self.generation,intent};self.elf_own_return_trace=Some(ElfOwnReturnTrace{request,intent,gates:[0;8],attempts:0,committed:0,result:0});}
 }
 pub(super)fn elf_own_return_candidate(&mut self,ordinary:bool,protected:bool)->Option<(usize,usize)>{
  if !self.elf_own_return_enabled{return None;}
  let (slot,rx)=self.transmit.iter().enumerate().find_map(|(i,tx)|{
   let TxKind::Reply{receive,..}=tx.kind else{return None;};
   (tx.len!=0&&tx.sent<tx.len&&tx.elf_ready_credit_target).then_some((i,receive))
  })?;
  let request=RequestHandle{owner:self.owner,generation:self.generation,intent:self.receive[rx].id};
  self.bind_elf_own_return();
  let gate=if !ordinary {0}
   else if protected||self.registry_turn_used||self.registry_converted_grant.is_some(){1}
   else if self.intent_request_ack!=Some(false)||!self.retry_full_intent||self.intent_ack_yield{2}
   else if self.intent_ack_backing.is_some()||self.intent_ack_reused.is_some(){3}
   else {
    let t=&self.transmit[slot];let r=&self.receive[rx];
    let TxKind::Reply{route,..}=t.kind else{unreachable!()};
    let own=rx<RX_SLOTS&&t.sent==0&&t.registry_return_turn_due&&!t.registry_own_return_used
     &&!t.registry_grant_turn_used&&!t.registry_credit_turn_used&&!t.elf_ready_credit_committed
     &&r.state==RxState::ReplyQueued&&r.done_pending
     &&route.service==Service::ServiceRegistry&&route.source.port==crate::qcom_servreg::LOCAL_PORT
     &&route.destination==(Address{node:0,port:9})
     &&r.context.is_some_and(|c|c.service==Service::ServiceRegistry)
     &&r.ticket.as_ref().is_some_and(|ticket|self.router.reply_route(ticket).is_ok_and(|actual|actual==route));
    if !own{4}
    else if !(RX_SLOTS..REQUEST_SLOTS).any(|i|self.receive[i].state==RxState::Free)
     ||self.next_local_intent.checked_add(1).is_none(){5}
    else if self.remote_for_transmit(t).is_none()||self.unsent_flow_predecessor(t)
     ||matches!(self.outbound_intent_request,OutboundIntentRequest::Waiting{..}){6}
    else {7}
   };
/* ELF_OWN_STATE_BEGIN */
  #[cfg(feature="sunfish-elf-own-return-state")]
  self.capture_elf_own_state(slot,rx,gate);
/* ELF_OWN_STATE_END */
  if let Some(trace)=self.elf_own_return_trace.as_mut().filter(|t|t.request==request){trace.gates[gate]=trace.gates[gate].saturating_add(1);}
  (gate==7).then_some((slot,rx))
 }
/* ELF_OWN_STATE_BEGIN */
 #[cfg(test)]
 pub(crate)fn test_spend_first_elf_return(&mut self){let t=self.transmit.iter_mut().find(|t|t.elf_ready_credit_target).unwrap();t.registry_own_return_used=true;}
/* ELF_OWN_STATE_END */
 pub(super)fn begin_elf_own_return(&mut self,slot:usize){
  self.transmit[slot].registry_own_return_used=true;
  if let Some(t)=self.elf_own_return_trace.as_mut(){t.attempts=t.attempts.saturating_add(1);t.result=0;}
 }
 pub(super)fn end_elf_own_return(&mut self,result:Result<(),WriteError>){
  if let Some(t)=self.elf_own_return_trace.as_mut(){t.result=match result{Ok(())=>1,Err(WriteError::WouldBlock)=>2,Err(WriteError::Uncertain)=>3};t.committed=t.committed.saturating_add(u32::from(result.is_ok()));}
 }
}
#[cfg(test)]
include!("../../tests/sunfish_elf_own_return_core_cases.rs");

const _:()={assert!(::core::mem::size_of::<ElfOwnReturnTrace>()<=128);};
