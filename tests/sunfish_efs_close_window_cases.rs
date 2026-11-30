//! The pre-feature fallback makes missing capture fail behaviorally, not at compile time.
use super::*;
use crate::qcom_qrtr_flow::{Table,Destination,Reservation};
trait MissingCloseRead{fn efs_close_visibility(&self)->Option<ServerCheckRxDone>{None}}
impl MissingCloseRead for RegistryReplyFifo{}
trait MissingCloseRecord{fn record_efs_close(&mut self,_expected:Option<Reservation>,_actual:Option<Reservation>,_unread:usize,_size:usize){}}
impl MissingCloseRecord for RegistryReplyWindow{}
fn key()->Reservation{Table::<2>::new(1).unwrap().reserve(Destination{node:0,port:0x22}).unwrap()}
#[test]
fn efs_close_initial_unread_retains_arm_boundary_without_finishing_receipt(){
 let k=key();let mut w=RegistryReplyWindow::new(52,72,Some(100));let before=(w.remaining,w.rx.head,w.rx.next_advance,w.trace);
 w.record_efs_close(Some(k),Some(k),72,72);let b=w.trace.efs_close_visibility().expect("matching close must be retained");
 assert_eq!((b.last_absent,b.first_visible,b.bytes_ahead),(None,Some(100),Some(0)));assert_eq!((w.remaining,w.rx.head,w.rx.next_advance),(before.0,before.1,before.2));assert_eq!(w.trace.completion,before.3.completion);assert!(!w.trace.finished);
}
#[test]
fn efs_close_requires_visibility_of_the_whole_close_record_not_its_header(){
 let k=key();let mut w=RegistryReplyWindow::new(52,8,Some(100));w.sample(0,0,8,Some(150),Some(160));w.sample(0,64,72,Some(200),Some(210));w.record_efs_close(Some(k),Some(k),72,72);let b=w.trace.efs_close_visibility().expect("complete close must be retained");assert_eq!((b.last_absent,b.first_visible,b.bytes_ahead),(Some(150),Some(210),Some(0)));
}
#[test]
fn efs_close_later_prefix_and_first_only_preserve_independent_receipt(){
 let k=key();let mut w=RegistryReplyWindow::new(52,0,Some(100));w.sample(0,0,0,Some(150),Some(160));w.sample(52,88,88,Some(200),Some(210));w.record_efs_close(Some(k),Some(k),72,72);
 let b=w.trace.efs_close_visibility().expect("later close must be retained");assert_eq!((b.last_absent,b.first_visible,b.bytes_ahead),(Some(150),Some(210),Some(16)));assert_eq!(w.trace.peer_tail_at,Some(210));
 w.rx.close_head=Some(w.rx.head);w.sample(0,8,8,Some(220),Some(230));w.record_efs_close(Some(k),Some(k),8,8);assert_eq!(w.trace.efs_close_visibility(),Some(b));w.finish(8,8);assert_eq!(w.trace.efs_close_visibility(),Some(b));let done=w.trace.completion.unwrap();assert_eq!((done.first_visible,done.bytes_ahead,done.visible_at_close),(Some(230),Some(0),Some(false)));
}
#[test]
fn efs_close_requires_present_exact_owner_complete_record_and_live_window(){
 let a=key();let b=key();assert_eq!(a.sequence(),b.sequence());assert_ne!(a,b);let mut w=RegistryReplyWindow::new(52,72,Some(100));
 for(e,a,n,size)in [(None,None,72,72),(Some(a),None,72,72),(Some(a),Some(b),72,72),(Some(a),Some(a),72,0),(Some(a),Some(a),8,72)]{w.record_efs_close(e,a,n,size);assert_eq!(w.trace.efs_close_visibility(),None);}
 w.finish(72,72);w.record_efs_close(Some(a),Some(a),72,72);assert_eq!(w.trace.efs_close_visibility(),None);
}
#[test]
fn efs_close_clockless_or_evicted_history_does_not_invent_arrival_time(){
 let k=key();let mut w=RegistryReplyWindow::new(52,72,None);w.record_efs_close(Some(k),Some(k),72,72);let b=w.trace.efs_close_visibility().expect("clockless position still exists");assert_eq!((b.last_absent,b.first_visible,b.bytes_ahead),(None,None,Some(0)));
 let mut w=RegistryReplyWindow::new(52,72,Some(100));for i in 0..40{w.sample(0,8,80+i*8,Some(200+i as u64*2),Some(201+i as u64*2));}w.record_efs_close(Some(k),Some(k),392,72);let b=w.trace.efs_close_visibility().expect("evicted close remains an unknown observation");assert_eq!((b.last_absent,b.first_visible,b.bytes_ahead),(None,None,None));assert!(w.trace.history_evictions>0);
}
