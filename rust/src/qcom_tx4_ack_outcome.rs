/* TX4_ACK_OUTCOME_BEGIN */
//! CPU-only evidence for the existing one-shot. Never an eligibility input.
use super::*;
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct AckFollowupOutcome{
 pub started:bool,pub finished:bool,pub result:u8,pub command:Option<u16>,pub parameter:u32,
 pub published_before:Option<bool>,pub published_after:Option<bool>,pub rx_veto:bool,
 pub fresh_rx:Option<(u32,u32)>,pub work_before:Option<u32>,pub work_after:Option<u32>,
}
impl Default for AckFollowupOutcome{fn default()->Self{Self{started:false,finished:false,result:0,command:None,parameter:u32::MAX,published_before:None,published_after:None,rx_veto:false,fresh_rx:None,work_before:None,work_after:None}}}
impl Session{
 pub(crate) fn tx4_ack_observation_target(&self)->Option<RequestHandle>{
  let p=self.registry_window.target.as_ref()?;
  if p.older_transaction!=3||p.newer_transaction!=4||p.peer!=(Address{node:0,port:9})||p.publication_frozen{return None;}
  self.transmit.iter().any(|t|t.len!=0&&t.sent<t.len&&t.registry_publication.mask&(1<<23)!=0&&matches!(t.kind,TxKind::Reply{receive,..}if p.newer==(RequestHandle{owner:self.owner,generation:self.generation,intent:self.receive[receive].id}))).then_some(p.newer)
 }
 pub(crate) fn begin_tx4_ack_outcome(&mut self,target:Option<RequestHandle>,work:Option<u32>){
  let Some(h)=target.filter(|h|Some(*h)==self.tx4_ack_observation_target())else{return;};
  let published=self.reply_fully_published(&h);
  if let Some(p)=self.registry_window.target.as_mut().filter(|p|p.newer==h&&!p.ack_followup.started){p.ack_followup=AckFollowupOutcome{started:true,published_before:Some(published),work_before:work,..Default::default()};}
 }
 pub(crate) fn observe_tx4_ack_veto(&mut self,rx:Option<(u32,u32)>){
  if let Some(p)=self.registry_window.target.as_mut().filter(|p|p.ack_followup.started&&!p.ack_followup.finished){p.ack_followup.rx_veto=true;p.ack_followup.fresh_rx=rx;}
 }
 pub(crate) fn end_tx4_ack_outcome(&mut self,target:Option<RequestHandle>,result:u8,command:Option<u16>,parameter:u32,work:Option<u32>){
  let Some(h)=target else{return;};let after=if result==6{None}else{Some(self.reply_fully_published(&h))};
  if let Some(p)=self.registry_window.target.as_mut().filter(|p|p.newer==h&&p.ack_followup.started&&!p.ack_followup.finished){let t=&mut p.ack_followup;t.finished=true;t.result=result;t.command=command;t.parameter=parameter;t.published_after=after;t.work_after=work;}
 }
}
/* TX4_VETO_FALLBACK_BEGIN */
#[cfg(feature="sunfish-tx4-veto-fallback")]
impl Session{
 pub(crate) fn tx4_veto_fallback_state(&self,h:RequestHandle)->Option<(AckFollowupOutcome,bool,[u32;8],[u32;12])>{
  let p=self.registry_window.target.as_ref().filter(|p|p.newer==h&&h.owner==self.owner&&h.generation==self.generation&&p.older_transaction==3&&p.newer_transaction==4&&p.peer==(Address{node:0,port:9}))?;
  let t=self.transmit.iter().find(|t|t.len!=0&&matches!(t.kind,TxKind::Reply{receive,..}if self.receive[receive].id==h.intent))?;
  Some((p.ack_followup,self.reply_fully_published(&h),t.registry_publication.turn_gates,t.registry_publication.grant_gates))
 }
}
/* TX4_VETO_FALLBACK_END */
const _:()=assert!(::core::mem::size_of::<AckFollowupOutcome>()<=64);
/* TX4_ACK_OUTCOME_END */
