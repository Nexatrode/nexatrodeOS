/* ELF_SECOND_BEGIN */
//! One further normal announcement return after the first normal grant succeeds.
use super::*;
#[derive(Clone,Copy,Default)]
pub(super) struct State { first_committed:bool, positive_ack:bool, second_spent:bool }
impl State { pub(super) const fn empty()->Self{Self{first_committed:false,positive_ack:false,second_spent:false}} }
impl Session {
 pub fn enable_elf_second_grant_return(&mut self){self.elf_second_grant_enabled=true;}
 pub(super)fn second_normal_allowed(&self,slot:usize)->bool{
  let t=&self.transmit[slot];let s=t.elf_second_grant;
  self.elf_second_grant_enabled&&s.first_committed&&s.positive_ack&&!s.second_spent
 }
 pub(super)fn begin_second_normal(&mut self,slot:usize){
  // Spend before invoking the checked writer, including WouldBlock or unwind.
  self.transmit[slot].elf_second_grant.second_spent=true;
  if let Some(t)=self.elf_normal_announcement_trace.as_mut(){t.attempts=2;}
 }
 pub(super)fn finish_second_normal(&mut self,slot:usize,second:bool,result:Result<(),WriteError>){
  if !second&&result.is_ok(){self.transmit[slot].elf_second_grant.first_committed=true;}
 }
 pub(super)fn commit_second_grant_ack(&mut self){
  if self.intent_request_ack!=Some(true){return;}
  for t in &mut self.transmit {
   if t.len!=0&&t.sent==0&&t.elf_ready_credit_target&&t.elf_second_grant.first_committed {
    t.elf_second_grant.positive_ack=true;
   }
  }
 }
}

#[cfg(test)]
pub(crate)fn guard_matrix(make:fn()->(Session,u32)){
 // A blocked first callback never creates success authority.
 {let(mut s,_)=make();let slot=s.transmit.iter().position(|t|t.elf_ready_credit_target).unwrap();s.finish_second_normal(slot,false,Err(WriteError::WouldBlock));assert!(!s.transmit[slot].elf_second_grant.first_committed);}
 // Negative ACK and WouldBlock never satisfy the second success prerequisite.
 {let(mut s,_)=make();s.enable_elf_normal_announcement_return();s.enable_elf_second_grant_return();let t=s.transmit.iter_mut().find(|t|t.elf_ready_credit_target).unwrap();t.elf_second_grant.first_committed=true;s.commit_second_grant_ack();assert!(s.transmit.iter().all(|t|!t.elf_second_grant.positive_ack));
 s.intent_request_ack=Some(true);s.intent_ack_backing=None;s.intent_ack_reused=None;
 assert_eq!(s.publish_next(1,|_|Err(WriteError::WouldBlock)),Err(Error::WouldBlock));assert!(s.transmit.iter().all(|t|!t.elf_second_grant.positive_ack));
 s.publish_next(1,|_|Ok(())).unwrap();assert!(s.transmit.iter().any(|t|t.elf_second_grant.positive_ack));}
 for mode in 0..5{let(mut s,id)=make();s.enable_elf_normal_announcement_return();s.enable_elf_second_grant_return();let i=s.receive.iter().position(|r|r.id==id).unwrap();let t=s.transmit.iter_mut().find(|t|t.elf_ready_credit_target).unwrap();t.elf_normal_announcement_used=true;t.elf_second_grant=State{first_committed:true,positive_ack:true,second_spent:false};
 match mode{0=>s.elf_second_grant_enabled=false,1=>t.elf_second_grant.first_committed=false,2=>t.elf_second_grant.positive_ack=false,3=>t.elf_second_grant.second_spent=true,_=>{}}
 assert_eq!(s.normal_elf_announcement_candidate(true,i,false).is_some(),mode==4,"secondsuccess guard{mode}");
 if mode==4{let before=s.normal_elf_announcement_candidate(true,i,false);s.elf_normal_announcement_trace=None;assert_eq!(s.normal_elf_announcement_candidate(true,i,false),before,"passive trace never authorizes");assert!(s.reset_after_transport_reset(1).is_err());s.reset_after_transport_reset(2).unwrap();assert!(!s.elf_second_grant_enabled);assert!(s.transmit.iter().all(|t|!t.elf_second_grant.first_committed&&!t.elf_second_grant.positive_ack&&!t.elf_second_grant.second_spent));}
 }
}
/* ELF_SECOND_END */
