//! Passive per-copy identity; never transport authority.
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]pub struct OrdinaryInput{pub position:u32,pub bytes:u32,pub head:Option<[u32;7]>,pub data:Option<(u32,bool)>}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]pub struct OrdinaryRecord{/* RETURN_CALLERS_BEGIN */
#[cfg(feature="sunfish-return-sample-callers")]
pub sample_calls:ReturnSampleHist,
/* RETURN_CALLERS_END */
/* ORDINARY_WORK_BEGIN */
#[cfg(feature="sunfish-ordinary-return-work")]
pub work:[Option<[u32;4]>;4],
/* ORDINARY_WORK_END */
pub ordinal:u32,pub position:u32,pub bytes:u32,pub head:Option<[u32;7]>,pub intent:Option<u32>,pub flags:u32,pub return_command:Option<u32>}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]pub struct OrdinaryRx{pub total:u32,pub omitted:u32,pub polls:u32,pub idle:u32,pub pending:u32,pub early:u32,pub deferred:u32,pub tail_total:u32,pub return_total:u32,pub invalidated:u32,pub unmatched_return:u32,pub tail_mismatch:u32,pub records:[Option<OrdinaryRecord>;12],current:Option<(u32,u32,u32)>}
impl OrdinaryRx{
 pub(crate)fn begin_poll(&mut self){self.polls=self.polls.saturating_add(1);self.current=None;}
 pub(crate)fn copied(&mut self,i:OrdinaryInput)->u32{
  if let Some((id,_))=i.data{for r in self.records.iter_mut().flatten().filter(|r|r.intent==Some(id)&&r.flags&6==6&&r.flags&24==0){r.flags|=16;self.invalidated=self.invalidated.saturating_add(1);}}
  self.total=self.total.saturating_add(1);let ordinal=self.total;
  let flags=1|if i.data.is_some_and(|(_,f)|f){2}else{0}|if i.head.is_none(){32}else{0}|if ordinal==u32::MAX{64}else{0};
  let r=OrdinaryRecord{/* RETURN_CALLERS_BEGIN */
#[cfg(feature="sunfish-return-sample-callers")]
sample_calls:ReturnSampleHist::default(),
/* RETURN_CALLERS_END */
/* ORDINARY_WORK_BEGIN */
#[cfg(feature="sunfish-ordinary-return-work")]
work:[None;4],
/* ORDINARY_WORK_END */
ordinal,position:i.position,bytes:i.bytes,head:i.head,intent:i.data.map(|d|d.0),flags,return_command:None};
  if let Some(slot)=self.records.iter_mut().find(|r|r.is_none()){*slot=Some(r);}else{self.records[4..].rotate_left(1);self.records[11]=Some(r);self.omitted=self.omitted.saturating_add(1);}
  self.current=(ordinal!=u32::MAX).then_some((ordinal,i.position,i.bytes));ordinal
 }
 pub(crate)fn tail(&mut self,p:u32,n:u32)->Option<u32>{
  let Some((ordinal,position,bytes))=self.current.take()else{return None;};
  if p!=position||n!=bytes{self.tail_mismatch=self.tail_mismatch.saturating_add(1);return None;}
  let r=self.records.iter_mut().flatten().find(|r|r.ordinal==ordinal)?;r.flags|=4;self.tail_total=self.tail_total.saturating_add(1);Some(ordinal)
 }
 pub(crate)fn returned(&mut self,id:u32,cmd:u32)->Option<u32>{
  if !matches!(cmd,6|14){return None;}
  if let Some(r)=self.records.iter_mut().flatten().find(|r|r.ordinal!=u32::MAX&&r.intent==Some(id)&&r.flags&6==6&&r.flags&24==0){r.flags|=8;r.return_command=Some(cmd);self.return_total=self.return_total.saturating_add(1);Some(r.ordinal)}else{self.unmatched_return=self.unmatched_return.saturating_add(1);None}
 }
}
/* RETURN_CALLERS_BEGIN */
#[cfg(feature="sunfish-return-sample-callers")]
const _:()={assert!(::core::mem::size_of::<OrdinaryRx>()<=3072);};
#[cfg(not(feature="sunfish-return-sample-callers"))]
/* RETURN_CALLERS_END */
const _:()={assert!(::core::mem::size_of::<OrdinaryRx>()<=2048);};
/* ORDINARY_WORK_BEGIN */
#[cfg(feature="sunfish-ordinary-return-work")]
#[path="qcom_ordinary_return_work.rs"]
mod return_work;
/* ORDINARY_WORK_END */
/* RETURN_CALLERS_BEGIN */
#[cfg(feature="sunfish-return-sample-callers")]
#[path="qcom_return_sample_callers.rs"]mod return_samples;
#[cfg(feature="sunfish-return-sample-callers")]
pub use return_samples::{ReturnSampleSites,ReturnSampleHist};
/* RETURN_CALLERS_END */
