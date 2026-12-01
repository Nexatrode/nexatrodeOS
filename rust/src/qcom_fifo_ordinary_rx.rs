//! Passive normal RX/return observation; no writer selection.
use super::*;
impl<I:Io> Adapter<I>{pub fn ordinary_rx_trace(&self)->&OrdinaryRx{&self.ring.ordinary_rx}}

impl<I:Io> Ring<I>{
 pub(super) fn capture_ordinary_copy(&mut self,size:usize,start:CostSnapshot,remote:u16){
  let b=&self.record[..size];let command=u16::from_le_bytes([b[0],b[1]]);let channel=u16::from_le_bytes([b[2],b[3]]);
  let h=RegistryWireHeader::read(b,false,None).map(|h|{let q=h.qrtr;let m=q.and_then(|q|if q[0]==6{h.del_client}else{Some([q[1],q[2]])}).unwrap_or([u32::MAX;2]);[(u32::from(h.channel)<<16)|u32::from(h.command),h.parameter,u32::from(h.bytes),q.map_or(u32::MAX,|q|q[0]),m[0],m[1],h.qmi.map_or(u32::MAX,|q|(u32::from(q.1)<<16)|u32::from(q.2))]});
  let input=OrdinaryInput{position:self.words[2],bytes:size as u32,head:h,data:(matches!(command,9|12)&&channel==remote&&size>=16).then(||(word(b,4),word(b,12)==0))};let end=self.reuse_cycle_snapshot();let ordinal=self.ordinary_rx.copied(input);self.reuse_cycles.record(ordinal,start,end);
/* ORDINARY_WORK_BEGIN */
#[cfg(feature="sunfish-ordinary-return-work")]
  {let calls=self.io.ordinary_return_io_calls();if let Some(r)=self.ordinary_rx.records.iter_mut().flatten().find(|r|r.ordinal==ordinal&&ordinal!=u32::MAX){r.work[0]=self.ordinary_work_start;r.work[1]=calls;}}
/* ORDINARY_WORK_END */
 }
 pub(super) fn capture_ordinary_tail(&mut self,start:u32,size:usize){if let Some(n)=self.ordinary_rx.tail(start,size as u32){let end=self.reuse_cycle_snapshot();self.reuse_cycles.accept(n,end);/* ORDINARY_WORK_BEGIN */
#[cfg(feature="sunfish-ordinary-return-work")]
{let calls=self.io.ordinary_return_io_calls();if let Some(r)=self.ordinary_rx.records.iter_mut().flatten().find(|r|r.ordinal==n){r.work[2]=calls;}}
/* ORDINARY_WORK_END */
}}
 pub(super) fn capture_ordinary_return(&mut self,b:&[u8],local:u16){
  if b.len()!=8||u16::from_le_bytes([b[2],b[3]])!=local{return;}let cmd=u32::from(u16::from_le_bytes([b[0],b[1]]));if !matches!(cmd,6|14){return;}
  if let Some(n)=self.ordinary_rx.returned(word(b,4),cmd){let end=self.reuse_cycle_snapshot();self.reuse_cycles.consume(n,end);/* ORDINARY_WORK_BEGIN */
#[cfg(feature="sunfish-ordinary-return-work")]
{let calls=self.io.ordinary_return_io_calls();if let Some(r)=self.ordinary_rx.records.iter_mut().flatten().find(|r|r.ordinal==n){r.work[3]=calls;}}
/* ORDINARY_WORK_END */
}
 }
}
/* RETURN_CALLERS_BEGIN */
#[cfg(feature="sunfish-return-sample-callers")]
impl<I:Io> Adapter<I>{pub fn return_sample_sites(&self)->&ReturnSampleSites{&self.ring.return_sample_sites}}
/* RETURN_CALLERS_END */
