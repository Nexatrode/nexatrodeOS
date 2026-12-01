//! Observe the one ordinary Owner opportunity; never select protocol records.
use super::*;
impl<I:Io> Adapter<I>{
 pub fn reuse_ack_rx_trace(&self)->&ReuseAckRxTrace{&self.ring.reuse_ack_rx}
 fn reuse_ack_snapshot(&self)->[u32;4]{let s=self.tftp_rx_snapshot();[self.ring.words[2],self.ring.words[3],s.map_or(u32::MAX,|s|s.0),s.map_or(u32::MAX,|s|s.1)]}
 pub(super) fn publish_reuse_ack_rx_turn(&mut self,g:u64,id:u32)->Result<Transmit,Error>{
  let at=self.ring.control_work.as_ref().and_then(|w|w.trace.headers.iter().flatten().last()).filter(|h|h.tx&&h.command==14&&h.parameter==id).and_then(|h|h.at);
/* REUSE_CYCLE_IO_BEGIN */
/* ORDINARY_RX_BEGIN */
#[cfg(not(feature="sunfish-ordinary-rx-return"))]
/* ORDINARY_RX_END */
#[cfg(feature="sunfish-reuse-cycle-io")]
  let cycle_start=self.ring.reuse_cycle_snapshot();
/* REUSE_CYCLE_IO_END */
  let pre=self.reuse_ack_snapshot();self.ring.reuse_ack_rx.begin();
  let result=self.publish_next(g);let p=self.ring.reuse_ack_rx.take_probe();
  let post=if result.is_err(){[u32::MAX;4]}else{self.reuse_ack_snapshot()};let code=match &result{Ok(Transmit::Session(_))=>1,Ok(Transmit::Idle)=>2,Ok(Transmit::Blocked{read_notification_sent:false})=>3,Ok(Transmit::Blocked{read_notification_sent:true})=>4,Ok(Transmit::AwaitingIntent)=>5,Err(_)=>0x80};
  let extra=u32::from(matches!(&result,Ok(Transmit::Session(_)|Transmit::Blocked{read_notification_sent:true})));
  self.ring.reuse_ack_rx.push(AckRxRecord{returned:id,return_at:at,result:code,pre,post,extra,selected:p.selected,io:p.io,cached:p.cached,..Default::default()});
/* REUSE_CYCLE_IO_BEGIN */
/* ORDINARY_RX_BEGIN */
#[cfg(not(feature="sunfish-ordinary-rx-return"))]
/* ORDINARY_RX_END */
#[cfg(feature="sunfish-reuse-cycle-io")]
  {let end=self.ring.reuse_cycle_snapshot();self.ring.reuse_cycles.record(self.ring.reuse_ack_rx.total,cycle_start,end);}
/* REUSE_CYCLE_IO_END */
  result
 }
}
impl<I:Io> Ring<I>{
 pub(super) fn observe_reuse_ack_head(&mut self,h:Option<RegistryWireHeader>){
  let head=h.map(|h|{let q=h.qrtr;let meta=q.and_then(|q|if q[0]==6{h.del_client}else{Some([q[1],q[2]])});AckRxHead{at:h.at,channel_command:(u32::from(h.channel)<<16)|u32::from(h.command),parameter:h.parameter,bytes:u32::from(h.bytes),qrtr:q.map(|q|q[0]),meta,qmi:h.qmi.map(|q|(u32::from(q.1)<<16)|u32::from(q.2))}});
  self.reuse_ack_rx.accepted(self.words[2],head);
/* REUSE_CYCLE_IO_BEGIN */
/* ORDINARY_RX_BEGIN */
#[cfg(not(feature="sunfish-ordinary-rx-return"))]
/* ORDINARY_RX_END */
#[cfg(feature="sunfish-reuse-cycle-io")]
  self.capture_reuse_cycle_header();
/* REUSE_CYCLE_IO_END */
 }
}
