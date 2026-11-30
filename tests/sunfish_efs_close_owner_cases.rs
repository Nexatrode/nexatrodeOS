// Real Owner/Adapter close path; the baseline has no close projection.
trait MissingOwnerCloseRead{fn efs_close_visibility(&self)->Option<qcom_glink_fifo::ServerCheckRxDone>{None}}
impl MissingOwnerCloseRead for qcom_glink_fifo::RegistryReplyFifo{}
#[test]
fn efs_close_both_exact_owner_hooks_preserve_published_slots_and_receipts(){
 let(p,mut o,mut i)=mc_owner();o.enable_efs_reply_overlap();let mut server=qcom_tftp_server_check::ServerCheck::new();let req=b"\0\x01/readwrite/modem_efs\0octet\0";
 mc_input(&p,&mut o,&mut i,0x22,0x5000,req);o.service_tftp_server_check_step(&mut server,&mut i).unwrap();o.notified(8,&mut i).unwrap();let first=p.take_tx();
 mc_input(&p,&mut o,&mut i,0x22,0x5000,req);o.service_tftp_server_check_step(&mut server,&mut i).unwrap();o.notified(8,&mut i).unwrap();let second=p.take_tx();
 mc_close(&p,&mut o,&mut i,0x21);for f in [o.first_efs_reply_fifo().unwrap(),o.efs_reply_fifo().unwrap()]{assert_eq!(f.fifo.efs_close_visibility(),None);}
 mc_close(&p,&mut o,&mut i,0x22);let captures=[o.first_efs_reply_fifo().unwrap(),o.efs_reply_fifo().unwrap()];
 for f in captures{let b=f.fifo.efs_close_visibility().expect("exact validated close hook must retain bounds");assert!(b.first_visible.is_some());assert!(!f.fifo.finished);assert!(f.fifo.completion.is_none());assert_eq!(b.bytes_ahead,Some(0));}
 assert_eq!((o.startup_prerequisites().reads[2].unwrap().flags&32,o.startup_prerequisites().reads[3].unwrap().flags&32),(0,0));
 acknowledge_outgoing_glink(&p,&mut o,&mut i,&second);acknowledge_outgoing_glink(&p,&mut o,&mut i,&first);
 for(i,f)in [o.first_efs_reply_fifo().unwrap(),o.efs_reply_fifo().unwrap()].into_iter().enumerate(){assert_eq!(f.fifo.efs_close_visibility(),captures[i].fifo.efs_close_visibility());assert!(f.fifo.finished);assert_eq!(f.fifo.completion.unwrap().visible_at_close,Some(false));}assert!(o.error().is_none());
}
#[test]
fn efs_close_after_real_completion_keeps_frozen_window_unknown(){
 let(p,mut o,mut i)=mc_owner();o.enable_efs_reply_overlap();let mut server=qcom_tftp_server_check::ServerCheck::new();mc_input(&p,&mut o,&mut i,0x22,0x5000,b"\0\x01/readwrite/modem_efs\0octet\0");o.service_tftp_server_check_step(&mut server,&mut i).unwrap();o.notified(8,&mut i).unwrap();let first=p.take_tx();acknowledge_outgoing_glink(&p,&mut o,&mut i,&first);assert!(o.first_efs_reply_fifo().unwrap().fifo.finished);mc_close(&p,&mut o,&mut i,0x22);assert_eq!(o.first_efs_reply_fifo().unwrap().fifo.efs_close_visibility(),None);assert!(o.error().is_none());
}
