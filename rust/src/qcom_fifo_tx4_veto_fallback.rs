/* TX4_VETO_FALLBACK_BEGIN */
//! CPU-only normal Owner writer evidence after the exact fresh-RX veto.
use super::*;
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct Tx4FallbackHeader{pub at:Option<u64>,pub command:u16,pub parameter:u32}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct Tx4FallbackRecord{
 pub before:Option<u32>,pub after:Option<u32>,pub result:u8,pub header:Option<Tx4FallbackHeader>,
 pub published_before:Option<bool>,pub published_after:Option<bool>,pub rx:Option<(u32,u32)>,
 pub priority:Option<u8>,pub grant:Option<u8>,
}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct Tx4FallbackTrace{pub calls:u32,pub omitted:u32,pub active:bool,pub finished:bool,pub records:[Option<Tx4FallbackRecord>;8]}
struct Bracket{handle:RequestHandle,slot:usize,rx:u32,tx:u32,bad:u32,priority:[u32;8],grant:[u32;12]}
fn total(rx:u32,tx:u32)->Option<u32>{rx.checked_add(tx).filter(|n|*n!=u32::MAX)}
fn gate<const N:usize>(a:[u32;N],b:[u32;N])->Option<u8>{
 let mut found=None;
 for i in 0..N{if a[i]==u32::MAX||b[i]==u32::MAX{return None;}if a[i]!=b[i]{if found.is_some()||a[i].checked_add(1)!=Some(b[i]){return None;}found=Some(i as u8);}}
 found
}
impl<I:Io> Adapter<I>{
 pub(super) fn finish_tx4_veto_fallback(&mut self,confirmed:bool){
  if !confirmed{return;}
  let Some(w)=self.ring.control_work.as_ref().filter(|w|w.trace.finished&&!w.trace.fallback.finished)else{return;};let handle=w.handle;
  if self.session.tx4_veto_fallback_state(handle).is_some_and(|(a,p,_,_)|p&&a.started&&a.finished&&a.result!=6&&a.rx_veto&&a.published_after==Some(false)){
   if let Some(w)=self.ring.control_work.as_mut().filter(|w|w.handle==handle){w.trace.fallback.finished=true;}
  }
 }
 fn begin_tx4_veto_fallback(&mut self)->Option<Bracket>{
  let w=self.ring.control_work.as_ref()?;let h=w.handle;
  let(a,published,priority,grant)=self.session.tx4_veto_fallback_state(h)?;
  if w.trace.finished||w.trace.fallback.finished||w.trace.fallback.active||published||!a.started||!a.finished||a.result==6||!a.rx_veto||a.published_after!=Some(false){return None;}
  let w=self.ring.control_work.as_mut()?;let t=&mut w.trace.fallback;let n=t.calls;t.calls=t.calls.saturating_add(1);t.active=true;
  let slot=if n<8{n as usize}else{t.records[4..].rotate_left(1);t.omitted=t.omitted.saturating_add(1);7};
  t.records[slot]=Some(Tx4FallbackRecord{before:total(w.trace.rx,w.trace.tx),published_before:Some(false),..Default::default()});
  Some(Bracket{handle:h,slot,rx:w.trace.rx,tx:w.trace.tx,bad:w.trace.unparsed,priority,grant})
 }
 fn end_tx4_veto_fallback(&mut self,b:Option<Bracket>,result:&Result<Transmit,Error>){
  let Some(b)=b else{return;};let state=if result.is_ok(){self.session.tx4_veto_fallback_state(b.handle)}else{None};let rx=if result.is_ok(){self.tftp_rx_snapshot()}else{None};
  let Some(w)=self.ring.control_work.as_mut().filter(|w|w.handle==b.handle)else{return;};
  let after=total(w.trace.rx,w.trace.tx);
  let header=if result.is_ok()&&total(b.rx,b.tx).zip(after).is_some_and(|(a,z)|a.checked_add(1)==Some(z))&&b.tx.checked_add(1)==Some(w.trace.tx)&&b.bad==w.trace.unparsed{
   w.trace.headers.iter().rev().flatten().next().filter(|h|h.tx).map(|h|Tx4FallbackHeader{at:h.at,command:h.command,parameter:h.parameter})
  }else{None};
  let t=&mut w.trace.fallback;let Some(x)=t.records[b.slot].as_mut()else{return;};x.after=after;x.result=match result{Ok(Transmit::Idle)=>1,Ok(Transmit::AwaitingIntent)=>2,Ok(Transmit::Blocked{read_notification_sent:false})=>3,Ok(Transmit::Blocked{read_notification_sent:true})=>4,Ok(Transmit::Session(_))=>5,Err(_)=>6};x.header=header;x.rx=rx;
  if let Some((_,published,p,g))=state{x.published_after=Some(published);x.priority=gate(b.priority,p);x.grant=gate(b.grant,g);t.finished=published;}
  t.active=false;
 }
 pub(super) fn publish_tx4_veto_fallback_observed(&mut self,generation:u64)->Result<Transmit,Error>{
  let b=self.begin_tx4_veto_fallback();let result=self.publish_next(generation);self.end_tx4_veto_fallback(b,&result);result
 }
}
#[cfg(test)]
#[test]fn tx4_fallback_gate_delta_never_invents_on_saturation_regression_or_multiple(){
 assert_eq!(gate([0,2,4],[0,3,4]),Some(1));assert_eq!(gate([0,2,4],[0,2,4]),None);assert_eq!(gate([0,2,4],[1,3,4]),None);assert_eq!(gate([0,2,4],[0,1,4]),None);assert_eq!(gate([0,u32::MAX,4],[0,u32::MAX,4]),None);assert_eq!(total(1,u32::MAX),None);assert_eq!(total(1,u32::MAX-1),None);
}
const _:()=assert!(::core::mem::size_of::<Tx4FallbackTrace>()<=1024);
/* TX4_VETO_FALLBACK_END */
