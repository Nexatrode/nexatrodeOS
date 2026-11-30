//! A close-record projection from retained validated cursor history, never I/O authority.
use super::*;
impl RegistryReplyFifo{
 pub fn efs_close_visibility(&self)->Option<ServerCheckRxDone>{self.efs_close}
}
impl RegistryReplyWindow{
 pub(super) fn record_efs_close(&mut self,expected:Option<crate::qcom_qrtr_flow::Reservation>,actual:Option<crate::qcom_qrtr_flow::Reservation>,unread:usize,size:usize){
  if self.trace.finished||self.trace.efs_close.is_some()||expected.is_none()||expected!=actual||size==0||size>unread{return;}
  self.trace.efs_close=self.rx.bounds(unread,size);
 }
}
