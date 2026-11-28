//! Bounded observation of the ordinary RX path following a queued-reply veto.
use super::*;
#[derive(Clone,Copy)]
pub struct RulesetRxEvent{pub at:Option<u64>,pub tag:u32,pub tail:u32,pub unread:u32,pub early:u32,pub header:Option<RegistrationHeader>}
pub struct RulesetRxWindow{pub veto:Option<RulesetRxEvent>,pub head:u32,pub total:u32,pub omitted:u32,pub stop:u32,pub events:[Option<RulesetRxEvent>;12],active:bool}
impl Default for RulesetRxWindow{fn default()->Self{Self{veto:None,head:u32::MAX,total:0,omitted:0,stop:0,events:[None;12],active:false}}}
impl RulesetRxWindow{
 fn push(&mut self,e:RulesetRxEvent){
  let i=if self.total<12{self.total as usize}else{self.events.copy_within(5..12,4);self.omitted+=1;11};
  self.events[i]=Some(e);self.total+=1;
  if e.tag==5{self.active=false;self.stop=1;}else if self.total>=64{self.active=false;self.stop=2;}
 }
}
#[cfg(all(test,mpss_glink_transport_tests))]
mod tests{
 use super::*;
 fn event(n:u32,tag:u32)->RulesetRxEvent{RulesetRxEvent{at:None,tag,tail:n,unread:8,early:0,header:None}}
 #[test]fn queued_rx_window_retains_opening_tail_and_stops_at_bound(){
  let mut w=RulesetRxWindow::default();w.active=true;for n in 0..64{if w.active{w.push(event(n,6));}}
  assert_eq!((w.total,w.omitted,w.stop,w.active),(64,52,2,false));assert_eq!(w.events.iter().flatten().map(|e|e.tail).collect::<Vec<_>>(),[0,1,2,3,56,57,58,59,60,61,62,63]);assert!(w.events.iter().flatten().all(|e|e.at.is_none()&&e.header.is_none()));
 }
 #[test]fn queued_rx_early_partial_and_exact_close_are_distinct(){
  let b=crate::data(7,&crate::owner_control_frame(6,[0,0x21,0,0]));let mut e=event(8,4);e.early=1;e.header=Some(RegistrationHeader::read(&b,false,None));let mut w=RulesetRxWindow::default();w.active=true;w.push(e);w.push(event(8,6));w.push(event(8,5));assert_eq!(w.events[0].unwrap().header.unwrap().del_client,Some([0,0x21]));assert_eq!(w.events[0].unwrap().early,1);assert!(w.events[1].unwrap().header.is_none());assert_eq!((w.stop,w.active),(1,false));
 }
}
#[derive(Default)]
pub struct RulesetQueuedRx{armed:Option<usize>,windows:[RulesetRxWindow;2]}
impl<I:Io> Adapter<I>{
 pub(crate) fn arm_ruleset_queued_rx(&mut self,n:Option<usize>){self.ruleset_rx.armed=n.filter(|n|*n<2);}
 pub(crate) fn ruleset_queued_rx_window(&self,n:usize)->Option<&RulesetRxWindow>{self.ruleset_rx.windows.get(n)}
 pub(super) fn observe_ruleset_queued_rx(&mut self,tag:u32,header:Option<RegistrationHeader>){
  let opening=if tag<=2{self.ruleset_rx.armed.filter(|n|self.ruleset_rx.windows[*n].veto.is_none())}else{None};
  if opening.is_none()&&!self.ruleset_rx.windows.iter().any(|w|w.active){return;}
  // Snapshot is the existing validated cursor cache. Header is from ordinary
  // peek/early staging, before normal ingestion; no additional FIFO reads.
  let(unread,early)=self.tftp_rx_snapshot().unwrap_or((u32::MAX,u32::MAX));
  let e=RulesetRxEvent{at:self.ring.first_server_check_clock.map(|c|c()),tag,tail:self.ring.words[2],unread,early,header};
  if let Some(n)=opening{let w=&mut self.ruleset_rx.windows[n];w.veto=Some(e);w.head=self.ring.words[3];w.active=true;}
  if tag>2{for w in &mut self.ruleset_rx.windows{if w.active{w.push(e);}}}
 }
}
