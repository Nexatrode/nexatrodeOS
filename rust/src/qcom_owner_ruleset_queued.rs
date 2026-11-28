//! One ordinary checked publication group at each later ruleset admission.
use super::*;
#[derive(Clone,Copy,Debug,Default)]
pub struct QueuedRulesetTrace{pub flags:u32,pub writer:fifo::RulesetWriterTrace}
#[derive(Clone,Copy)]
struct Target{handle:TftpHandle,peer:crate::qcom_qmi_router::Address,closed:bool,spent:bool,writer:fifo::RulesetWriterTrace}
#[derive(Default)]
pub(super) struct QueuedRuleset{enabled:bool,targets:[Option<Target>;3]}
impl QueuedRuleset{
 pub(super) fn capture(&mut self,handle:TftpHandle,peer:crate::qcom_qmi_router::Address){
  if !self.enabled||self.targets.iter().flatten().any(|t|t.handle==handle){return;}
  if let Some(empty)=self.targets.iter_mut().find(|t|t.is_none()){*empty=Some(Target{handle,peer,closed:false,spent:false,writer:Default::default()});}
 }
 pub(super) fn observe_close(&mut self,rx:Receive){
  for t in self.targets.iter_mut().flatten(){t.closed|=match rx{
   Receive::Session(Event::QrtrControl(crate::qcom_qrtr_control::Event::ClientRemoved(port)))=>t.peer.port==port,
   #[cfg(feature="sunfish-mcfg-close-cleanup")]
   Receive::Session(Event::McfgClosePending{peer})=>t.peer==peer,
   #[cfg(feature="sunfish-tftp-wlan-close-handoff")]
   Receive::Session(Event::FirmwareClosePending{peer})=>t.peer==peer,
   #[cfg(feature="sunfish-tftp-close-handoff-prototype")]
   Receive::Session(Event::TftpClosePending{peer})=>t.peer==peer,
   _=>false,
  };}
 }
}
impl<I:Io> Owner<I>{
/* RULESET_RX_BEGIN */
#[cfg(feature="sunfish-ruleset-queued-rx")]
 pub fn ruleset_queued_rx_window(&self,n:usize)->Option<&fifo::RulesetRxWindow>{
  self.ruleset_queued_turn_trace(n)?;self.adapter.ruleset_queued_rx_window(n)
 }
/* RULESET_RX_END */
 pub fn enable_ruleset_queued_turn(&mut self){self.ruleset_queued.enabled=true;}
 /// Observation join only. Policy never consults StartupRead or these flags.
 pub fn ruleset_queued_turn_trace(&self,n:usize)->Option<QueuedRulesetTrace>{
  let t=self.ruleset_queued.targets.get(n.checked_add(1)?)?.as_ref()?;
  let r=self.adapter.startup_prerequisites().reads.get(*[1,6].get(n)?)?.as_ref()?;
  if r.observation_handle()!=t.handle{return None;}
  Some(QueuedRulesetTrace{flags:u32::from(self.ruleset_queued.enabled)|2|(u32::from(t.spent)<<2)|(u32::from(t.closed)<<3)|(u32::from(t.writer.calls!=0)<<4),writer:t.writer})
 }
 // Called only after normal queue admission consumed the exact immutable
 // retained reply. Never runs on FlowBusy/NoCapacity or selects around a peer.
 pub(super) fn publish_later_ruleset_turn(&mut self,(handle,peer,missing):(TftpHandle,crate::qcom_qmi_router::Address,bool))->Result<(),Error>{
  self.check()?;if !self.ruleset_queued.enabled||!missing{return Ok(());}
  #[cfg(feature="sunfish-mcfg-close-cleanup")]
  if self.pending_mcfg_close.is_some(){return Ok(());}
  #[cfg(feature="sunfish-tftp-wlan-close-handoff")]
  if self.pending_firmware_close.is_some(){return Ok(());}
/* RULESET_RX_BEGIN */
#[cfg(feature="sunfish-ruleset-queued-rx")]
  let rx_index=self.ruleset_queued.targets[1..].iter().position(|t|t.is_some_and(|t|t.handle==handle&&t.peer==peer));
/* RULESET_RX_END */
  let Some(t)=self.ruleset_queued.targets[1..].iter_mut().flatten().find(|t|t.handle==handle&&t.peer==peer&&!t.closed&&!t.spent)else{return Ok(());};
  t.spent=true;
  // The existing bounded writer revalidates before every ordinary attempt,
  // stops on fresh RX/backpressure/idle, and ends at the first DATA (including
  // a QRTR credit). No target packet or receive buffer is forced.
/* RULESET_RX_BEGIN */
#[cfg(feature="sunfish-ruleset-queued-rx")]
  self.adapter.arm_ruleset_queued_rx(rx_index);
/* RULESET_RX_END */
  let result=self.adapter.publish_ruleset_error_turn(self.generation,&mut t.writer);
/* RULESET_RX_BEGIN */
#[cfg(feature="sunfish-ruleset-queued-rx")]
  self.adapter.arm_ruleset_queued_rx(None);
/* RULESET_RX_END */
  if let Err(error)=result{return Err(self.stop(error.into()));}
  Ok(())
 }
}
const _:()={assert!(::core::mem::size_of::<QueuedRuleset>()<=384);};
