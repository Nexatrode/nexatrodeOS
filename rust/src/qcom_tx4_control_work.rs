//! Bounded scalar headers from normal RX acceptance and committed FIFO writes.
use super::*;
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct RegistryControlWork{
 pub peer:crate::qcom_qmi_router::Address,pub start:Option<u64>,pub end:Option<u64>,pub finished:bool,
 pub headers:[Option<RegistryWireHeader>;40],pub rx:u32,pub tx:u32,pub omitted:u32,
 pub unparsed:u32,pub unknown_times:u32,pub other_commands:u32,
 pub rx_commands:[u32;16],pub tx_commands:[u32;16],
}
pub(super) struct RegistryWorkWindow{pub(super) handle:core::RequestHandle,pub(super) trace:RegistryControlWork}
impl RegistryControlWork{
 fn new(peer:crate::qcom_qmi_router::Address,start:Option<u64>)->Self{Self{peer,start,end:None,finished:false,headers:[None;40],rx:0,tx:0,omitted:0,unparsed:0,unknown_times:0,other_commands:0,rx_commands:[0;16],tx_commands:[0;16]}}
 fn record(&mut self,header:Option<RegistryWireHeader>,tx:bool){
  if self.finished{return;}
  let n=if tx{&mut self.tx}else{&mut self.rx};*n=n.saturating_add(1);
  let Some(h)=header else{self.unparsed=self.unparsed.saturating_add(1);return;};
  if h.at.is_none(){self.unknown_times=self.unknown_times.saturating_add(1);}
  if let Some(n)=(if tx{&mut self.tx_commands}else{&mut self.rx_commands}).get_mut(h.command as usize){*n=n.saturating_add(1);}else{self.other_commands=self.other_commands.saturating_add(1);}
  if let Some(slot)=self.headers.iter_mut().find(|h|h.is_none()){*slot=Some(h);}else{let tail=&mut self.headers[16..];tail.rotate_left(1);tail[23]=Some(h);self.omitted=self.omitted.saturating_add(1);}
 }
 fn finish(&mut self,end:Option<u64>){if !self.finished{self.finished=true;self.end=end;}}
}
impl<I:Io> Ring<I>{
 pub(super) fn registry_work_active(&self)->bool{self.control_work.as_ref().is_some_and(|w|!w.trace.finished)}
 pub(super) fn record_registry_work(&mut self,h:Option<RegistryWireHeader>,tx:bool){if let Some(w)=self.control_work.as_mut(){w.trace.record(h,tx);}}
}
impl<I:Io> Adapter<I>{
 pub fn registry_control_work(&self)->Option<&RegistryControlWork>{self.ring.control_work.as_ref().map(|w|&w.trace)}
 pub(super) fn arm_registry_work(&mut self,handle:core::RequestHandle){
  if self.ring.control_work.is_some()||!self.session.registry_prearm_queue_matches(&handle){return;}
  let Some(pair)=self.session.registry_window_trace().target else{return;};
  let start=self.ring.prearm_io.and_then(|t|t.queued_at);
  self.ring.control_work=Some(RegistryWorkWindow{handle,trace:RegistryControlWork::new(pair.peer,start)});
 }
 pub(super) fn finish_registry_work(&mut self){
  if let Some(w)=self.ring.control_work.as_mut().filter(|w|!w.trace.finished)
   && let Some((true,end))=self.session.registry_control_work_state(&w.handle){w.trace.finish(end);}
 }
}
const _:()={assert!(::core::mem::size_of::<RegistryControlWork>()<=6144);};
#[cfg(test)]mod tests{
 use super::*;
 #[test]fn work_window_retains_exact_opening_tail_and_clockless_end(){
  let mut w=RegistryControlWork::new(crate::qcom_qmi_router::Address{node:0,port:9},None);
  let h=RegistryWireHeader::read(&[6,0,2,0,0,0,0,0],false,None).unwrap();
  for p in 0..60{w.record(Some(RegistryWireHeader{parameter:p,tx:p%2!=0,..h}),p%2!=0);}
  assert_eq!((w.rx,w.tx,w.omitted,w.unknown_times),(30,30,20,60));
  let kept:std::vec::Vec<_>=w.headers.iter().flatten().map(|h|h.parameter).collect();assert_eq!(kept,(0..16).chain(36..60).collect::<std::vec::Vec<_>>());assert_eq!((w.rx_commands[6],w.tx_commands[6]),(30,30));
  w.finish(None);let frozen=w;w.record(Some(h),false);w.finish(Some(99));assert_eq!(w,frozen);assert!(w.finished);assert_eq!(w.end,None);
 }
 #[test]fn work_window_unparsed_and_unknown_command_counts_never_wrap(){
  let mut w=RegistryControlWork::new(crate::qcom_qmi_router::Address{node:0,port:9},Some(1));w.record(None,true);assert_eq!((w.tx,w.unparsed),(1,1));
  let h=RegistryWireHeader::read(&[6,0,2,0,0,0,0,0],false,Some(2)).unwrap();w.record(Some(RegistryWireHeader{command:99,..h}),false);assert_eq!(w.other_commands,1);assert_eq!(w.rx_commands,[0;16]);w.rx=u32::MAX;w.record(Some(h),false);assert_eq!(w.rx,u32::MAX);
 }
}
