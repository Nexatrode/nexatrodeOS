/* TX4_RETURN_BURST_BEGIN */
//! One independent normal-writer group after a committed receive return.
use super::*;
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct Tx4ReturnBurstTrace{
 pub started:bool,pub finished:bool,pub returned:u32,pub attempts:u8,pub commits:u8,pub results:u32,pub end_reason:u8,
 pub published:Option<bool>,pub rx:Option<(u32,u32)>,pub before:Option<u32>,pub after:Option<u32>,
}
impl Default for Tx4ReturnBurstTrace{fn default()->Self{Self{started:false,finished:false,returned:u32::MAX,attempts:0,commits:0,results:0,end_reason:0,published:None,rx:None,before:None,after:None}}}
impl Session{
 /// Caller has just committed an ordinary ReceiveDone and checked cached RX.
 /// This never resets either earlier loan or changes the normal selector.
 #[inline(never)]
 pub(crate) fn take_tx4_return_burst(&mut self)->Option<RequestHandle>{
  if self.quarantined||self.registry_turn_used||!self.receive_done_since_data{return None;}
  let(wrq,tftp)=self.registry_conversion_protected_work();if wrq||tftp{return None;}
  let(index,_)=self.next_transmit_in_order([3])?;let tx=&self.transmit[index];
  let TxKind::Reply{receive,route,..}=tx.kind else{return None;};
  if route.service!=Service::ServiceRegistry||route.transaction!=4||route.source!=(Address{node:self.config.local_node,port:crate::qcom_servreg::LOCAL_PORT})||route.destination!=(Address{node:0,port:9})
   ||tx.len==0||tx.sent!=0||tx.glink_done||tx.reference_flow.is_none()||!tx.registry_credit_turn_used||!tx.registry_grant_turn_used||tx.tx4_return_burst_used
   ||self.receive[receive].state!=RxState::ReplyQueued||self.receive[receive].done_pending{return None;}
  let h=RequestHandle{owner:self.owner,generation:self.generation,intent:self.receive[receive].id};
  self.transmit[index].tx4_return_burst_used=true;self.transmit[index].registry_publication.mask|=1<<24;Some(h)
 }
 fn tx4_return_trace(&mut self,h:RequestHandle)->Option<&mut Tx4ReturnBurstTrace>{
  self.registry_window.target.as_mut().filter(|p|p.newer==h&&p.older_transaction==3&&p.newer_transaction==4&&p.peer==(Address{node:0,port:9})).map(|p|&mut p.return_burst)
 }
 pub(crate) fn begin_tx4_return_burst(&mut self,h:RequestHandle,returned:u32,before:Option<u32>){
  if let Some(t)=self.tx4_return_trace(h).filter(|t|!t.started){*t=Tx4ReturnBurstTrace{started:true,returned,before,..Default::default()};}
 }
 pub(crate) fn start_tx4_return_step(&mut self,h:RequestHandle){if let Some(t)=self.tx4_return_trace(h).filter(|t|t.started&&!t.finished){t.attempts=t.attempts.saturating_add(1);t.published=None;t.rx=None;t.after=None;}}
 pub(crate) fn record_tx4_return_step(&mut self,h:RequestHandle,result:u8,commit:bool,published:Option<bool>,rx:Option<(u32,u32)>,after:Option<u32>){
  if let Some(t)=self.tx4_return_trace(h).filter(|t|t.started&&!t.finished){if(1..=4).contains(&t.attempts){t.results|=u32::from(result)<<((t.attempts-1)*8);}t.commits=t.commits.saturating_add(u8::from(commit));t.published=published;t.rx=rx;t.after=after;}
 }
 pub(crate) fn finish_tx4_return_burst(&mut self,h:RequestHandle,reason:u8){if let Some(t)=self.tx4_return_trace(h).filter(|t|t.started&&!t.finished){t.finished=true;t.end_reason=reason;}}
}
const _:()=assert!(::core::mem::size_of::<Tx4ReturnBurstTrace>()<=64);
/* TX4_RETURN_BURST_END */
