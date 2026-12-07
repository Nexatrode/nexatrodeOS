/* TX4_POST_BURST_GATES_BEGIN */
//! Pure live state; no diagnostic authorizes a writer.
use super::*;
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct Tx4PostBurstState{/* TX4_CREDIT_PREDECESSORS_BEGIN */
#[cfg(feature="sunfish-tx4-credit-predecessors")]pub credit:Option<Tx4CreditCandidate>,
/* TX4_CREDIT_PREDECESSORS_END */
pub flags:u32,pub backing:Option<u32>,pub requested:u32,pub fitting:Option<u32>}
impl Session{
 pub(crate) fn tx4_post_burst_scope(&self,h:RequestHandle)->bool{
  let Some(p)=self.registry_window.target.as_ref()else{return false;};let b=p.return_burst;
  !self.quarantined&&h.owner==self.owner&&h.generation==self.generation&&p.newer==h&&p.older_transaction==3&&p.newer_transaction==4&&p.peer==(Address{node:0,port:9})&&b.started&&b.finished&&b.end_reason==2&&b.published==Some(false)&&b.rx.is_some_and(|r|r!=(0,0))
 }
 #[inline(never)]
 pub(crate) fn tx4_post_burst_state(&self,h:RequestHandle)->Option<Tx4PostBurstState>{
  if !self.tx4_post_burst_scope(h){return None;}let p=self.registry_window.target.as_ref()?;
  let(_,tx)=self.transmit.iter().enumerate().find(|(_,t)|matches!(t.kind,TxKind::Reply{receive,route,..}if self.receive[receive].id==h.intent&&route.service==Service::ServiceRegistry&&route.transaction==4&&route.source==(Address{node:self.config.local_node,port:crate::qcom_servreg::LOCAL_PORT})&&route.destination==p.peer))?;
  let TxKind::Reply{receive,..}=tx.kind else{return None;};let raw=self.remote_for_transmit(tx);let ready=self.ready_remote_for_transmit(tx);let(wrq,tftp)=self.registry_conversion_protected_work();
  let mut flags=1u32;for(bit,value)in[(1,tx.sent<tx.len),(2,!self.receive[receive].done_pending),(3,raw.is_some()),(4,ready.is_some()),(5,self.unsent_flow_predecessor(tx)),(6,self.next_transmit_in_order([1]).is_some()),(7,self.intent_request_ack==Some(true)),(8,self.intent_request_ack==Some(false)),(9,self.intent_ack_backing.is_some()),(10,self.intent_ack_yield),(11,self.registry_turn_used),(12,tftp),(13,wrq),(14,tx.registry_credit_turn_used),(15,tx.registry_grant_turn_used),(16,tx.tx4_return_burst_used)]{flags|=u32::from(value)<<bit;}
  let backing=if let Some(id)=self.intent_ack_backing{flags|=1<<18;Some(id)}else if let Some(id)=self.intent_ack_reused{flags|=1<<19;Some(id)}else if let Some(id)=self.grant_backing.intent{flags|=1<<20;Some(id)}else{None};
  Some(Tx4PostBurstState{/* TX4_CREDIT_PREDECESSORS_BEGIN */
#[cfg(feature="sunfish-tx4-credit-predecessors")]credit:self.tx4_credit_candidate(),
/* TX4_CREDIT_PREDECESSORS_END */
flags,backing,requested:self.grant_backing.requested,fitting:raw.and_then(|r|self.remote[r].map(|i|i.id))})
 }
}
/* TX4_POST_BURST_GATES_END */
