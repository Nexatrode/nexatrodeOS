/* TX4_ORDINARY_CREDIT_BEGIN */
use super::*;
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct Tx4OrdinaryCreditTrace{pub armed:bool,pub attempts:u32,pub result:u8,pub slot:u32,pub remote:u32,pub source:u32,pub destination:u32}
impl Default for Tx4OrdinaryCreditTrace{fn default()->Self{Self{armed:false,attempts:0,result:0,slot:u32::MAX,remote:u32::MAX,source:u32::MAX,destination:u32::MAX}}}
impl Session{
 fn ordinary_credit_target(&self,h:RequestHandle)->Option<usize>{
  if h.owner!=self.owner||h.generation!=self.generation||self.quarantined{return None;}
  self.transmit.iter().position(|t|matches!(t.kind,TxKind::Reply{receive,route,..}
   if self.receive[receive].id==h.intent&&self.receive[receive].state==RxState::ReplyQueued&&!self.receive[receive].done_pending
    &&route.service==Service::ServiceRegistry&&route.transaction==4&&route.source==(Address{node:self.config.local_node,port:crate::qcom_servreg::LOCAL_PORT})&&route.destination==(Address{node:0,port:9}))
   &&t.len!=0&&t.sent==0&&!t.glink_done&&t.reference_flow.is_some()&&t.registry_credit_turn_used&&t.registry_grant_turn_used&&t.tx4_return_burst_used)
 }
 #[inline(never)]
 pub(crate) fn arm_tx4_ordinary_credit(&mut self,h:RequestHandle)->bool{
  let Some(i)=self.ordinary_credit_target(h)else{return false;};if self.transmit[i].tx4_ordinary_credit_state!=0{return false;}
  self.transmit[i].tx4_ordinary_credit_state=1;
  if let Some(p)=self.registry_window.target.as_mut().filter(|p|p.newer==h){p.ordinary_credit.armed=true;}true
 }
 #[inline(never)]
 pub(crate) fn tx4_ordinary_credit_candidate(&self,ordinary:bool,protected:bool)->Option<(usize,usize,usize)>{
  if !ordinary||protected||self.quarantined||!self.intent_ack_yield||self.intent_request_ack.is_some()||self.intent_ack_backing.is_some()||self.registry_turn_used||!self.receive_done_since_data
   ||!self.receive[..RX_SLOTS].iter().any(|r|r.state==RxState::Advertising){return None;}
  let(target,_)=self.next_transmit_in_order([3])?;let t=&self.transmit[target];let TxKind::Reply{receive,..}=t.kind else{return None;};let h=RequestHandle{owner:self.owner,generation:self.generation,intent:self.receive[receive].id};
  if self.ordinary_credit_target(h)!=Some(target)||t.tx4_ordinary_credit_state!=1{return None;}
  let(credit,remote)=self.next_transmit_in_order([1])?;let c=&self.transmit[credit];
  (matches!(c.kind,TxKind::Resume)&&c.sent==0&&c.len==52&&self.next_transmit()==Some((credit,remote))).then_some((target,credit,remote))
 }
 #[inline(never)]
 pub(crate) fn begin_tx4_ordinary_credit(&mut self,(target,credit,remote):(usize,usize,usize)){
  // Pure candidate was checked before Core quarantined the callback. Spend
  // only the actual final DATA choice; no user callback occurred in between.
  self.transmit[target].tx4_ordinary_credit_state=2;
  let TxKind::Reply{receive,..}=self.transmit[target].kind else{return;};let h=RequestHandle{owner:self.owner,generation:self.generation,intent:self.receive[receive].id};
  let c=&self.transmit[credit];let values=(word(&c.bytes,12),word(&c.bytes,28));let id=self.remote[remote].map(|r|r.id).unwrap_or(u32::MAX);
  if let Some(p)=self.registry_window.target.as_mut().filter(|p|p.newer==h){let n=p.ordinary_credit.attempts.saturating_add(1);p.ordinary_credit=Tx4OrdinaryCreditTrace{armed:true,attempts:n,result:0,slot:credit as u32,remote:id,source:values.0,destination:values.1};}
 }
 #[inline(never)]
 pub(crate) fn finish_tx4_ordinary_credit(&mut self,target:usize,result:Result<(),WriteError>){
  let TxKind::Reply{receive,..}=self.transmit[target].kind else{return;};let h=RequestHandle{owner:self.owner,generation:self.generation,intent:self.receive[receive].id};
  if let Some(p)=self.registry_window.target.as_mut().filter(|p|p.newer==h&&p.ordinary_credit.attempts!=0){p.ordinary_credit.result=match result{Ok(())=>1,Err(WriteError::WouldBlock)=>2,Err(WriteError::Uncertain)=>3};}
 }
}
/* TX4_ORDINARY_CREDIT_END */
