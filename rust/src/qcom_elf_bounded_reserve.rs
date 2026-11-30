//! One separately bounded first-ELF record; every transport/credit check remains normal.
use super::*;
pub(super) struct State{pub enabled:bool,pub spent:bool,pub used:bool,pub target:Option<RequestHandle>}
impl State{pub(super) const EMPTY:Self=Self{enabled:false,spent:false,used:false,target:None};}
impl Session{
 pub fn enable_elf_bounded_reserve(&mut self){self.elf_bounded_reserve.enabled=true;}
 pub fn elf_bounded_reserve_status(&self)->[u32;4]{let s=&self.elf_bounded_reserve;[u32::from(s.enabled),u32::from(s.spent),u32::from(s.used),ELF_BOUNDED_SLOT as u32]}
 /// Pure checked host metadata, used after Owner's existing revalidation.
 pub(crate) fn elf_bounded_request(&self,h:&RequestHandle)->bool{
  if !self.elf_bounded_reserve.enabled||self.elf_bounded_reserve.spent{return false;}
  let Ok(i)=self.request_index(h)else{return false;};let Some(ticket)=self.receive[i].ticket.as_ref()else{return false;};
  let Ok(route)=self.router.reply_route(ticket)else{return false;};self.elf_bounded_candidate(h,route,true)
 }
 /// Observation only. The retained older ELF window may belong to an earlier ineligible lookup.
 pub fn elf_bounded_trace_matches(&self)->bool{self.elf_bounded_reserve.target.is_some_and(|h|self.elf_window_request_matches(h))}
 pub(super) fn elf_bounded_candidate(&self,h:&RequestHandle,route:routing::ReplyRoute,success:bool)->bool{
  self.elf_bounded_reserve.enabled && !self.elf_bounded_reserve.spent && success
   && route.service==Service::ServiceRegistry && route.source.port==crate::qcom_servreg::LOCAL_PORT
   && route.destination==(Address{node:0,port:9})
   && self.request_qmi(h).ok().is_some_and(|(_,b)|Message::decode(b).ok().is_some_and(|m|
    crate::qcom_servreg::decode(&m).is_ok_and(|q|q.service_name==b"kernel/elf_loader"&&q.domain_offset==0)))
 }
}
