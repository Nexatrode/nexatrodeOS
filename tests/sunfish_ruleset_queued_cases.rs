// Actual Owner/FIFO replays. These are modeled schedules, not handset packets.
fn queued_seed(enabled:bool,clocked:bool)->(Fake,Owner<Fake>,Irqs,qcom_tftp_server_check::ServerCheck){
 let(p,mut o,mut i)=rf_owner(clocked);if enabled{o.enable_ruleset_queued_turn();}let mut s=qcom_tftp_server_check::ServerCheck::new();mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);o.service_tftp_server_check_step(&mut s,&mut i).unwrap();assert_eq!(o.startup_prerequisites().reads[0].unwrap().flags&16,0,"first ruleset gets no later-reply group");o.notified(8,&mut i).unwrap();let first=p.take_tx();acknowledge_outgoing_glink(&p,&mut o,&mut i,&first);p.take_tx();(p,o,i,s)
}
#[test]fn queued_ruleset_second_and_third_publish_once_at_normal_admission(){
 let(p,mut o,mut i,mut s)=queued_seed(true,true);
 for(n,peer,index)in [(0,0x21,1),(1,0x23,6)]{mc_input(&p,&mut o,&mut i,peer,0x5000,RF_RULE);assert_eq!(o.ruleset_queued_turn_trace(n).unwrap().writer.calls,0);o.service_tftp_server_check_step(&mut s,&mut i).unwrap();let r=o.startup_prerequisites().reads[index].unwrap();assert_ne!(r.flags&16,0);let t=o.ruleset_queued_turn_trace(n).unwrap();assert_eq!(t.flags&0x17,0x17);assert_eq!((t.writer.calls,t.writer.stop),(1,1));assert!(t.writer.writes<=4);let w=p.take_tx();assert!(owner_datagrams(&w).iter().any(|b|owner_word(b,28)==peer&&&b[32..32+owner_word(b,20)as usize]==qcom_tftp_server_check::MISSING_REPLY));acknowledge_outgoing_glink(&p,&mut o,&mut i,&w);assert_eq!(o.startup_prerequisites().reads[index].unwrap().flags&48,48);o.service_tftp_server_check_step(&mut s,&mut i).unwrap();assert_eq!(o.ruleset_queued_turn_trace(n).unwrap().writer.calls,1);}
 mc_input(&p,&mut o,&mut i,0x24,0x5000,RF_RULE);o.service_tftp_server_check_step(&mut s,&mut i).unwrap();assert_eq!(o.startup_prerequisites().reads[7].unwrap().flags&16,0);assert!(o.ruleset_queued_turn_trace(2).is_none());o.notified(8,&mut i).unwrap();assert_ne!(o.startup_prerequisites().reads[7].unwrap().flags&16,0);
}
#[test]fn queued_ruleset_default_off_and_clockless_policy(){
 let(p,mut o,mut i,mut s)=queued_seed(false,true);mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);o.service_tftp_server_check_step(&mut s,&mut i).unwrap();assert!(o.ruleset_queued_turn_trace(0).is_none());assert_eq!(o.startup_prerequisites().reads[1].unwrap().flags&16,0);
 let(p,mut o,mut i,mut s)=queued_seed(true,false);mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);o.service_tftp_server_check_step(&mut s,&mut i).unwrap();assert_ne!(o.startup_prerequisites().reads[1].unwrap().flags&16,0);assert!(o.startup_prerequisites().reads[1].unwrap().published.is_none());assert_eq!(o.ruleset_queued_turn_trace(0).unwrap().writer.calls,1);
}
#[test]fn queued_ruleset_flowbusy_cannot_spend_before_real_predecessor_return(){
 let(p,mut o,mut i)=rf_owner(true);o.enable_ruleset_queued_turn();let mut s=qcom_tftp_server_check::ServerCheck::new();let first=rf_send(&p,&mut o,&mut i,&mut s,0x21);mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);o.service_tftp_server_check_step(&mut s,&mut i).unwrap();let r=o.startup_prerequisites().reads[1].unwrap();assert!(r.queued.is_none()&&r.waits[0]>0);assert_eq!(o.ruleset_queued_turn_trace(0).unwrap().flags&0x14,0);acknowledge_outgoing_glink(&p,&mut o,&mut i,&first);o.service_tftp_server_check_step(&mut s,&mut i).unwrap();assert_ne!(o.startup_prerequisites().reads[1].unwrap().flags&16,0);assert_eq!(o.ruleset_queued_turn_trace(0).unwrap().writer.calls,1);
}
#[test]fn queued_ruleset_fresh_rx_veto_spends_once_and_normal_path_continues(){
 let(p,mut o,mut i,mut s)=queued_seed(true,true);mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);p.push(&control(13,0,0));o.service_tftp_server_check_step(&mut s,&mut i).unwrap();let t=o.ruleset_queued_turn_trace(0).unwrap();assert_eq!((t.writer.calls,t.writer.writes,t.writer.rx_veto,t.writer.stop),(1,0,1,2));assert_eq!(o.startup_prerequisites().reads[1].unwrap().flags&16,0);o.notified(8,&mut i).unwrap();assert_ne!(o.startup_prerequisites().reads[1].unwrap().flags&16,0);assert_eq!(o.ruleset_queued_turn_trace(0).unwrap().writer.calls,1);
}
#[test]fn queued_ruleset_other_data_keeps_first_turn_and_ends_group(){
 let(p,mut o,mut i,mut s)=queued_seed(true,true);mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);o.queue_tftp_response(qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:0x5009},destination:qcom_qmi_router::Address{node:0,port:0x50}},qcom_tftp_server_check::MISSING_REPLY,&mut i).unwrap();o.service_tftp_server_check_step(&mut s,&mut i).unwrap();assert_eq!(o.ruleset_queued_turn_trace(0).unwrap().writer.stop,1);let w=p.take_tx();assert!(owner_datagrams(&w).iter().any(|p|owner_word(p,28)==0x50));assert_eq!(o.startup_prerequisites().reads[1].unwrap().flags&16,0);o.notified(8,&mut i).unwrap();assert_ne!(o.startup_prerequisites().reads[1].unwrap().flags&16,0);
}
#[test]fn queued_ruleset_known_close_and_validation_fault_do_not_publish_extra(){
 let(p,mut o,mut i,mut s)=queued_seed(true,true);mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);mc_close(&p,&mut o,&mut i,0x24);assert_eq!(o.ruleset_queued_turn_trace(0).unwrap().flags&8,0);mc_close(&p,&mut o,&mut i,0x21);assert_ne!(o.ruleset_queued_turn_trace(0).unwrap().flags&8,0);let _=o.service_tftp_server_check_step(&mut s,&mut i);assert_eq!(o.ruleset_queued_turn_trace(0).unwrap().writer.calls,0);
 let(p,mut o,mut i,mut s)=queued_seed(true,true);mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);p.0.borrow_mut().observation.ready=false;assert!(o.service_tftp_server_check_step(&mut s,&mut i).is_err());assert_eq!(o.ruleset_queued_turn_trace(0).unwrap().writer.calls,0);assert!(o.error().is_some());
}
#[test]fn queued_ruleset_uncertain_publication_is_terminal_and_uncompleted(){
 let(p,mut o,mut i,mut s)=queued_seed(true,true);mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);p.0.borrow_mut().fail_after_store=true;assert!(o.service_tftp_server_check_step(&mut s,&mut i).is_err());let t=o.ruleset_queued_turn_trace(0).unwrap();assert_eq!((t.writer.calls,t.writer.stop),(1,6));assert_eq!(o.startup_prerequisites().reads[1].unwrap().flags&48,0);assert!(o.service_tftp_server_check_step(&mut s,&mut i).is_err());assert_eq!(o.ruleset_queued_turn_trace(0).unwrap().writer.calls,1);
}
#[cfg(feature="sunfish-tftp-wlan-mux")]
#[test]fn queued_ruleset_combined_server_uses_same_admitted_error(){
 use crate::qcom_qrtr_tftp::{AuthorizedWlanImage,Server};let(p,mut o,mut i,mut s)=queued_seed(true,true);let mut fw=Server::new_bounded(1,0,0x5000,0x5100,0x51ff,&[],AuthorizedWlanImage::test_fixture(b"fw")).unwrap();mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);o.service_combined_tftp_step(&mut s,&mut fw,&mut i).unwrap();assert_ne!(o.startup_prerequisites().reads[1].unwrap().flags&16,0);assert_eq!(o.ruleset_queued_turn_trace(0).unwrap().writer.calls,1);
}

#[cfg(feature="sunfish-ruleset-queued-rx")]
include!("sunfish_ruleset_queued_rx_cases.rs");

#[test]fn queued_rx_enabled_policy_complete_wire_and_io_pair(){
 let(p,mut o,mut i,mut s)=queued_seed(true,true);let mut wire=Vec::new();
 for peer in [0x21,0x23]{mc_input(&p,&mut o,&mut i,peer,0x5000,RF_RULE);p.push(&control(13,0,0));o.service_tftp_server_check_step(&mut s,&mut i).unwrap();o.notified(8,&mut i).unwrap();let w=p.take_tx();wire.extend(&w);acknowledge_outgoing_glink(&p,&mut o,&mut i,&w);wire.extend(p.take_tx());}
 println!("QUEUED_RX_WIRE {:?}",wire);println!("QUEUED_RX_IO {:?}",p.log());assert!(o.error().is_none());
}
