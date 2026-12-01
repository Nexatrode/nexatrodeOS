//! Passive exact first gate4 snapshot.
use super::*;
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct ElfOwnState{request:RequestHandle,pub intent:u32,pub slot:u32,pub state:u32,pub passed:u32,pub free:u32,pub len:u32,pub sent:u32}
impl Session{
 pub fn elf_own_state(&self)->Option<&ElfOwnState>{self.elf_own_state.as_ref()}
 pub(super)fn capture_elf_own_state(&mut self,slot:usize,rx:usize,gate:usize){
  if gate!=4||self.elf_own_state.is_some(){return;}
  let t=&self.transmit[slot];let r=&self.receive[rx];
  let TxKind::Reply{route,..}=t.kind else{return;};
  let predicates=[rx<RX_SLOTS,t.sent==0,t.registry_return_turn_due,!t.registry_own_return_used,
   !t.registry_grant_turn_used,!t.registry_credit_turn_used,!t.elf_ready_credit_committed,
   r.state==RxState::ReplyQueued,r.done_pending,route.service==Service::ServiceRegistry,
   route.source.port==crate::qcom_servreg::LOCAL_PORT,route.destination==(Address{node:0,port:9}),
   r.context.is_some_and(|c|c.service==Service::ServiceRegistry),
   r.ticket.as_ref().is_some_and(|ticket|self.router.reply_route(ticket).is_ok_and(|actual|actual==route))];
  let passed=predicates.iter().enumerate().fold(0,|mask,(bit,ok)|mask|(u32::from(*ok)<<bit));
  self.elf_own_state=Some(ElfOwnState{request:RequestHandle{owner:self.owner,generation:self.generation,intent:r.id},intent:r.id,
   slot:rx as u32,state:r.state.diagnostic_code(),passed,
   free:(RX_SLOTS..REQUEST_SLOTS).filter(|i|self.receive[*i].state==RxState::Free).count()as u32,
   len:t.len as u32,sent:t.sent as u32});
 }
}
#[cfg(test)]
include!("../../tests/sunfish_elf_own_state_core_cases.rs");
const _:()={assert!(::core::mem::size_of::<ElfOwnState>()<=96);};
