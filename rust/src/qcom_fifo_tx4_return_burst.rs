/* TX4_RETURN_BURST_BEGIN */
//! Bounded grouping only; every call uses the existing fresh-emptyRX writer.
use super::*;
impl<I:Io> Adapter<I>{
 #[inline(never)]
 pub(super) fn publish_tx4_return_burst(&mut self,g:u64,target:RequestHandle,returned:u32)->Result<u32,Error>{
  let before=self.tx4_ack_work_state(Some(target)).map(|x|x.0);self.session.begin_tx4_return_burst(target,returned,before);let mut commits=0;
  for _ in 0..4{
   self.session.start_tx4_return_step(target);
   let result=self.publish_tx4_credit_ack_guarded(g);
   let code=match result{Ok(Transmit::Idle)=>1,Ok(Transmit::AwaitingIntent)=>2,Ok(Transmit::Blocked{read_notification_sent:false})=>3,Ok(Transmit::Blocked{read_notification_sent:true})=>4,Ok(Transmit::Session(_))=>5,Err(_)=>6};
   let committed=matches!(result,Ok(Transmit::Session(_)|Transmit::Blocked{read_notification_sent:true}));
   let published=result.is_ok().then(||self.session.reply_fully_published(&target));let rx=if result.is_ok(){self.tftp_rx_snapshot()}else{None};let after=self.tx4_ack_work_state(Some(target)).map(|x|x.0);
   self.session.record_tx4_return_step(target,code,committed,published,rx,after);commits+=u32::from(committed);
   match result{
    Err(e)=>{self.session.finish_tx4_return_burst(target,6);return Err(e);},
    Ok(Transmit::Session(_))=>{if published==Some(true){self.session.finish_tx4_return_burst(target,1);return Ok(commits);}},
    Ok(Transmit::Idle)=>{self.session.finish_tx4_return_burst(target,2);/* TX4_ORDINARY_CREDIT_BEGIN */
    #[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
    if rx.is_some_and(|r|r!=(0,0)){self.session.arm_tx4_ordinary_credit(target);}
/* TX4_ORDINARY_CREDIT_END */
return Ok(commits);},
    Ok(Transmit::AwaitingIntent)=>{self.session.finish_tx4_return_burst(target,4);return Ok(commits);},
    Ok(Transmit::Blocked{..})=>{self.session.finish_tx4_return_burst(target,3);return Ok(commits);},
   }
  }
  self.session.finish_tx4_return_burst(target,5);Ok(commits)
 }
}
/* TX4_RETURN_BURST_END */
