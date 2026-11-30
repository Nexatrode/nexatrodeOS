//! Two independent, passive EFS reply windows fed by the same validated sample.
use super::*;
impl<I:Io> Ring<I>{
 fn efs_pair_active(&self)->bool{self.first_efs_reply.as_ref().is_some_and(|w|!w.window.trace.finished)||self.efs_reply.as_ref().is_some_and(|w|!w.window.trace.finished)}
 pub(crate) fn efs_pair_start(&self)->Option<u64>{self.efs_pair_active().then_some(self.first_server_check_clock).flatten().map(|c|c())}
 pub(crate) fn sample_efs_pair(&mut self,consumed:usize,advance:usize,unread:usize,start:Option<u64>){
  let end=self.efs_pair_active().then_some(self.first_server_check_clock).flatten().map(|c|c());
  for w in [&mut self.first_efs_reply,&mut self.efs_reply].into_iter().filter_map(|w|w.as_mut()).filter(|w|!w.window.trace.finished){w.window.sample(consumed,advance,unread,start,end);}
 }
}
impl<I:Io> Adapter<I>{
 pub fn first_efs_reply_fifo(&self)->Option<EfsReplyFifo>{
  let w=if watched_index(&self.session)==2{self.ring.efs_reply.as_ref()}else{self.ring.first_efs_reply.as_ref()}?;
  self.session.startup_prerequisites().reads[2].filter(|r|r.diagnostic_reservation()==w.reservation)?;
  Some(EfsReplyFifo{reservation:w.reservation,record:w.record,intent:w.intent,armed:w.armed,unread_at_arm:w.unread,unread_at_close:w.close_unread,fifo:w.window.trace})
 }
 pub(crate) fn arm_first_efs_reply_fifo(&mut self){
  if watched_index(&self.session)!=3||self.ring.first_efs_reply.is_some(){return;}
  let Some(r)=self.session.startup_prerequisites().reads[2].filter(|r|r.kind==2&&r.flags&48==16&&r.opcode==5&&r.number==1&&r.reply_bytes==19)else{return;};
  let(Some(reservation),Some(length))=(r.diagnostic_reservation(),self.ring.rx_bytes)else{return;};
  let unread=ring_distance(self.ring.words[2],self.ring.words[3],length);
  // Publication is the baseline; no extra clock or cursor/status observation here.
  self.ring.first_efs_reply=Some(EfsReplyWatch{reservation:Some(reservation),window:RegistryReplyWindow::new(distance(self.ring.words[0],self.ring.words[1]),unread,r.published),record:reservation.sequence(),intent:r.remote_intent,armed:r.published,unread:unread as u32,close_unread:None});
 }
 pub(crate) fn observe_first_efs_reply_rx(&mut self,before:Option<(Option<crate::qcom_qrtr_flow::Reservation>,u32)>,size:usize){
  let Some(w)=self.ring.first_efs_reply.as_mut().filter(|w|!w.window.trace.finished)else{return;};
  let Some(r)=self.session.startup_prerequisites().reads[2].filter(|r|r.diagnostic_reservation()==w.reservation)else{return;};
  let Some((Some(_),flags))=before.filter(|(token,_)|*token==w.reservation)else{return;};
  let Some(length)=self.ring.rx_bytes else{return;};let unread=ring_distance(self.ring.words[2],self.ring.words[3],length);
/* EFS_CLOSE_FIFO_BEGIN */
  #[cfg(feature="sunfish-efs-close-fifo")]
  if flags&128==0&&r.flags&128!=0{w.window.record_efs_close(w.reservation,r.diagnostic_reservation(),unread,size);}
/* EFS_CLOSE_FIFO_END */
  if flags&128==0&&r.flags&128!=0{w.window.rx.close_head=Some(w.window.rx.head);w.close_unread=Some(unread as u32);}
  if flags&32==0&&r.flags&32!=0&&r.remote_intent==w.intent&&size==8&&matches!(self.ring.record[0],6|14)&&word(&self.ring.record,4)==w.intent{w.window.finish(unread,size);}
 }
}
