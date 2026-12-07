/* TX4_POST_BURST_GATES_BEGIN */
//! CPU-only all-writer snapshots after an exact return-burst RX yield.
use super::*;
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct Tx4PostBurstRecord{/* TX4_CREDIT_PREDECESSORS_BEGIN */
#[cfg(feature="sunfish-tx4-credit-predecessors")]pub wire_qrtr:Option<[u32;3]>,
/* TX4_CREDIT_PREDECESSORS_END */
pub before:Option<u32>,pub after:Option<u32>,pub state:Option<core::Tx4PostBurstState>,pub guarded:bool,pub followup:Option<u8>,pub priority:Option<u8>,pub grant:Option<u8>,pub result:u8,pub header:Option<Tx4FallbackHeader>,pub published_after:Option<bool>,pub rx:Option<(u32,u32)>}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct Tx4PostBurstTrace{pub calls:u32,pub omitted:u32,pub active:bool,pub finished:bool,pub records:[Option<Tx4PostBurstRecord>;8]}

pub(super) struct Bracket{handle:RequestHandle,slot:usize,total:Option<u32>,tx:u32,bad:u32,priority:[u32;8],grant:[u32;12]}
fn delta<const N:usize>(a:[u32;N],b:[u32;N])->Option<u8>{let mut found=None;for i in 0..N{if a[i]==u32::MAX||b[i]==u32::MAX{return None;}if a[i]!=b[i]{if found.is_some()||a[i].checked_add(1)!=Some(b[i]){return None;}found=Some(i as u8);}}found}
impl<I:Io> Adapter<I>{
 #[inline(never)]
 pub(super) fn finish_tx4_post_burst(&mut self){
  let Some(w)=self.ring.control_work.as_ref().filter(|w|w.trace.finished&&!w.trace.post_burst.finished)else{return;};
  if self.session.tx4_post_burst_scope(w.handle){if let Some(w)=self.ring.control_work.as_mut(){w.trace.post_burst.finished=true;}}
 }

 #[inline(never)]
 pub(super) fn begin_tx4_post_burst(&mut self,guarded:bool,followup:Option<u8>)->Option<Bracket>{
  let w=self.ring.control_work.as_ref()?;let h=w.handle;let state=self.session.tx4_post_burst_state(h)?;
  if w.trace.post_burst.active||w.trace.post_burst.finished{return None;}
  if self.session.reply_fully_published(&h){if let Some(w)=self.ring.control_work.as_mut(){w.trace.post_burst.finished=true;}return None;}
  let(_,_,priority,grant)=self.session.tx4_veto_fallback_state(h)?;let total=w.trace.rx.checked_add(w.trace.tx).filter(|n|*n!=u32::MAX);let tx=w.trace.tx;let bad=w.trace.unparsed;
  let t=&mut self.ring.control_work.as_mut()?.trace.post_burst;let n=t.calls;let slot=if n<8{n as usize}else{t.records[4..].rotate_left(1);t.omitted=t.omitted.saturating_add(1);7};t.calls=t.calls.saturating_add(1);t.active=true;t.records[slot]=Some(Tx4PostBurstRecord{before:total,state:Some(state),guarded,followup,..Default::default()});Some(Bracket{handle:h,slot,total,tx,bad,priority,grant})
 }
 #[inline(never)]
 pub(super) fn end_tx4_post_burst(&mut self,b:Option<Bracket>,result:&Result<Transmit,Error>){
  let Some(b)=b else{return;};let state=if result.is_ok(){self.session.tx4_veto_fallback_state(b.handle)}else{None};let published=if state.is_some(){Some(self.session.reply_fully_published(&b.handle))}else{None};let rx=if result.is_ok(){self.tftp_rx_snapshot()}else{None};
  let Some(w)=self.ring.control_work.as_mut().filter(|w|w.handle==b.handle)else{return;};let after=w.trace.rx.checked_add(w.trace.tx).filter(|n|*n!=u32::MAX);
  let header=if result.is_ok()&&b.total.zip(after).is_some_and(|(a,z)|a.checked_add(1)==Some(z))&&b.tx!=u32::MAX&&b.tx.checked_add(1)==Some(w.trace.tx)&&b.bad!=u32::MAX&&b.bad==w.trace.unparsed{w.trace.headers.iter().rev().flatten().next().filter(|h|h.tx).map(|h|Tx4FallbackHeader{at:h.at,command:h.command,parameter:h.parameter})}else{None};
/* TX4_CREDIT_PREDECESSORS_BEGIN */
  #[cfg(feature="sunfish-tx4-credit-predecessors")]
  let wire_qrtr=header.and_then(|_|w.trace.headers.iter().rev().flatten().next().and_then(|h|h.qrtr));
/* TX4_CREDIT_PREDECESSORS_END */
  let t=&mut w.trace.post_burst;let Some(r)=t.records[b.slot].as_mut()else{return;};/* TX4_CREDIT_PREDECESSORS_BEGIN */
  #[cfg(feature="sunfish-tx4-credit-predecessors")]{r.wire_qrtr=wire_qrtr;}
/* TX4_CREDIT_PREDECESSORS_END */
r.after=after;r.result=match result{Ok(Transmit::Idle)=>1,Ok(Transmit::AwaitingIntent)=>2,Ok(Transmit::Blocked{read_notification_sent:false})=>3,Ok(Transmit::Blocked{read_notification_sent:true})=>4,Ok(Transmit::Session(_))=>5,Err(_)=>6};r.header=header;r.published_after=published;r.rx=rx;if let Some((_,_,p,g))=state{r.priority=delta(b.priority,p);r.grant=delta(b.grant,g);}t.active=false;if published==Some(true){t.finished=true;}
 }
}
/* TX4_CREDIT_PREDECESSORS_BEGIN */
#[cfg(feature="sunfish-tx4-credit-predecessors")]
const _:()=assert!(::core::mem::size_of::<Tx4PostBurstTrace>()<=1536);
#[cfg(not(feature="sunfish-tx4-credit-predecessors"))]
/* TX4_CREDIT_PREDECESSORS_END */
const _:()=assert!(::core::mem::size_of::<Tx4PostBurstTrace>()<=1024);
/* TX4_POST_BURST_GATES_END */
/* TX4_POST_BURST_GATES_BEGIN */
#[cfg(test)]#[test]fn tx4_post_burst_gate_delta_rejects_ambiguous_and_saturated_counts(){assert_eq!(delta([1,2,3],[1,3,3]),Some(1));assert_eq!(delta([1,2,3],[1,2,3]),None);assert_eq!(delta([1,2,3],[2,3,3]),None);assert_eq!(delta([1,2,3],[1,1,3]),None);assert_eq!(delta([1,u32::MAX],[1,u32::MAX]),None);}
/* TX4_POST_BURST_GATES_END */
