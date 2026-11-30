//! Bounded scalar evidence; no I/O, clocks or publication decisions.
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct AckRxHead{pub at:Option<u64>,pub channel_command:u32,pub parameter:u32,pub bytes:u32,pub qrtr:Option<u32>,pub meta:Option<[u32;2]>,pub qmi:Option<u32>}
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct AckRxRecord{
 pub ordinal:u32,pub returned:u32,pub return_at:Option<u64>,pub result:u32,
 pub pre:[u32;4],pub post:[u32;4],pub extra:u32,pub selected:Option<[u32;3]>,
 pub io:u32,pub cached:bool,pub head_state:u32,pub head:Option<AckRxHead>,
}
impl Default for AckRxRecord{fn default()->Self{Self{ordinal:0,returned:u32::MAX,return_at:None,result:0,pre:[u32::MAX;4],post:[u32::MAX;4],extra:0,selected:None,io:0,cached:false,head_state:0,head:None}}}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub(crate) struct AckRxProbe{pub active:bool,pub selected:Option<[u32;3]>,pub io:u32,pub cached:bool}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct ReuseAckRxTrace{
 pub total:u32,pub omitted:u32,pub cached_veto:u32,pub rx_veto:u32,pub space:u32,
 pub records:[Option<AckRxRecord>;12],pub(crate) probe:AckRxProbe,
}
impl ReuseAckRxTrace{
 pub(crate) fn begin(&mut self){self.probe=AckRxProbe{active:true,..Default::default()};}
 /// Called only for the actual Core-selected record. Unknown/empty cache never vetoes.
 pub(crate) fn select(&mut self,b:&[u8],reused:bool,pending:Option<u32>)->bool{
  if !self.probe.active{return false;}
  self.probe.selected=(b.len()>=8).then(||[u32::from_le_bytes(b[..4].try_into().unwrap()),u32::from_le_bytes(b[4..8].try_into().unwrap()),b.len()as u32]);
  self.probe.cached=reused&&b.len()==8&&u16::from_le_bytes([b[0],b[1]])==8&&u32::from_le_bytes(b[4..8].try_into().unwrap())==1&&pending.is_some_and(|n|n!=0);
  self.probe.cached
 }
 pub(crate) fn note_io(&mut self,status:u32){if self.probe.active{self.probe.io=status;}}
 pub(crate) fn take_probe(&mut self)->AckRxProbe{::core::mem::take(&mut self.probe)}
 pub(crate) fn push(&mut self,mut r:AckRxRecord){
  self.total=self.total.saturating_add(1);r.ordinal=self.total;
  if r.post[2]==u32::MAX{r.head_state=4;}
  if r.io==2{if r.cached{self.cached_veto=self.cached_veto.saturating_add(1);}else{self.rx_veto=self.rx_veto.saturating_add(1);}}
  if r.io==3{self.space=self.space.saturating_add(1);}
  if let Some(slot)=self.records.iter_mut().find(|r|r.is_none()){*slot=Some(r);}else{self.records[4..].rotate_left(1);self.records[11]=Some(r);self.omitted=self.omitted.saturating_add(1);}
 }
 /// Bind once to the first later physical FIFO acceptance. A mismatch cannot rebind after wrap.
 pub(crate) fn accepted(&mut self,position:u32,head:Option<AckRxHead>){
  if self.total==0{return;}
  for r in self.records.iter_mut().flatten().filter(|r|r.head_state==0){
   if r.post[0]!=position{r.head_state=2;}else{r.head_state=if head.is_some(){1}else{3};r.head=head;}
  }
 }
}
const _:()={assert!(::core::mem::size_of::<ReuseAckRxTrace>()<=4096);};
#[cfg(test)]mod tests{
 use super::*;
 #[test]fn selected_ack_only_and_unknown_cache_cannot_cancel_other_obligations(){
  let mut t=ReuseAckRxTrace::default();let ack=[8,0,1,128,1,0,0,0];assert!(!t.select(&ack,true,Some(8)));assert_eq!(t.probe,AckRxProbe::default());t.begin();assert!(t.select(&ack,true,Some(8)));assert_eq!(t.probe.selected,Some([0x80010008,1,8]));
  for (b,reuse,pending)in [(&ack[..],true,None),(&ack[..],true,Some(0)),(&ack[..],false,Some(8)),(&[8,0,1,0,0,0,0,0][..],true,Some(8)),(&[9,0,1,0,1,0,0,0][..],true,Some(8)),(&ack[..7],true,Some(8))]{assert!(!t.select(b,reuse,pending));}t.note_io(2);let p=t.take_probe();assert!(p.active);assert_eq!(t.probe,AckRxProbe::default());
 }
 #[test]fn retention_counts_first_four_latest_eight_and_never_wraps(){let mut t=ReuseAckRxTrace::default();for n in 0..20{t.push(AckRxRecord{returned:n,post:[0,8,8,0],io:2,cached:n%2==0,..Default::default()});}assert_eq!((t.total,t.omitted,t.cached_veto,t.rx_veto),(20,8,10,10));let ids:std::vec::Vec<_>=t.records.iter().flatten().map(|r|r.ordinal).collect();assert_eq!(ids,(1..=4).chain(13..=20).collect::<std::vec::Vec<_>>());t.total=u32::MAX;t.omitted=u32::MAX;t.space=u32::MAX;t.push(AckRxRecord{io:3,..Default::default()});assert_eq!((t.total,t.omitted,t.space),(u32::MAX,u32::MAX,u32::MAX));}
 #[test]fn exact_cursor_match_unknowns_and_mismatch_do_not_rebind_after_wrap(){let mut t=ReuseAckRxTrace::default();t.push(AckRxRecord{post:[0x3ff8,8,16,0],..Default::default()});t.accepted(0,None);assert_eq!(t.records[0].unwrap().head_state,2);let h=AckRxHead{channel_command:0x80010009,parameter:77,..Default::default()};t.accepted(0x3ff8,Some(h));assert_eq!(t.records[0].unwrap().head,None);t.push(AckRxRecord{post:[0,8,8,0],..Default::default()});t.accepted(0,Some(h));assert_eq!(t.records[1].unwrap().head,Some(h));t.push(AckRxRecord::default());t.accepted(0,Some(h));assert_eq!(t.records[2].unwrap().head_state,4);t=Default::default();assert_eq!(t,ReuseAckRxTrace::default());}
}
