// Structural CPU FIFO schedules; the photographed104 bytes were not decoded.
fn full_rx_backlog(p:&Fake,id:Option<u32>){
 let mut b=control(7,2,108);for _ in 0..12{b.extend(control(13,0,0));}assert_eq!(b.len(),104);
 if let Some(id)=id{b.extend(control(6,2,id));}p.push(&b);
}
fn full_rx_commands(bytes:&[u8])->Vec<u16>{
 let mut at=0;let mut commands=Vec::new();while at<bytes.len(){let cmd=u16::from_le_bytes(bytes[at..at+2].try_into().unwrap());commands.push(cmd);let w=|o|u32::from_le_bytes(bytes[at+o..at+o+4].try_into().unwrap())as usize;at+=match cmd{5=>8+w(4)*8,9|12=>(16+w(8)+7)&!7,6|8|13|14=>8,_=>panic!("unexpected {cmd}")};}assert_eq!(at,bytes.len());commands
}
#[test]
fn full_rx_turn_drains_control_backlog_and_uses_real_free_slot_once(){
 for clock in [false,true]{for confirm in [false,true]{let(p,mut o,mut r,id)=capacity_setup(confirm,clock,16);r.schedule().unwrap();full_rx_backlog(&p,Some(id));r.capture(1<<4).unwrap();
 assert!(o.elf_tx_slots().unwrap().first_free.is_none());assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(true));
 let t=r.elf_full_rx_trace();assert_eq!((t.flags,t.received,t.retry),(15,14,1));assert_eq!(o.elf_capacity_turn_trace().result,1);
 let c=full_rx_commands(&p.take_tx());let ad=c.iter().position(|c|*c==5).expect("grant advertisement");let ack=c.iter().position(|c|*c==8).expect("grant ACK");assert!(ad<ack);
 assert_eq!(o.elf_tx_slots().unwrap().admitted_slot,o.elf_tx_slots().unwrap().first_free.map(|f|f.slot));
 p.clear();assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(false));assert!(p.log().is_empty());assert_eq!(r.elf_full_rx_trace(),t);
 assert!(r.dispatch_queued_elf_reply(&mut o).unwrap());assert!(o.elf_window_trace().unwrap().writer.finished);assert!(o.service_registry_trace().elf_exchange.unwrap().qmi_matches_reference);
 }}
}
#[test]
fn full_rx_turn_does_not_treat_backlog_or_idle_as_completion(){
 let(p,mut o,mut r,id)=capacity_setup(false,false,16);r.schedule().unwrap();full_rx_backlog(&p,None);r.capture(1<<4).unwrap();assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(true));assert_eq!(r.elf_full_rx_trace().retry,5);assert_eq!(r.elf_full_rx_trace().flags,7);assert!(o.elf_tx_slots().unwrap().first_free.is_none());assert!(o.elf_tx_slots().unwrap().admitted_slot.is_none());
 p.push(&control(6,2,id));r.capture(1<<4).unwrap();p.clear();assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(false));assert!(p.log().is_empty());
 r.dispatch(&mut o).unwrap();assert_eq!(r.service_elf_capacity_retry(&mut o),Ok(Some(qcom_modem_owner::ServiceProgress::ReplyQueued)));
}
#[test]
fn full_rx_turn_other_owner_defers_without_consuming_opportunity(){
 let(p,mut o,mut r,id)=capacity_setup(false,false,16);r.schedule().unwrap();full_rx_backlog(&p,Some(id));r.capture(4|(1<<4)).unwrap();p.clear();assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(false));assert_eq!(r.elf_full_rx_trace().flags,0);assert!(p.log().is_empty());assert_eq!(r.take_other(),4);assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(true));assert_eq!(r.elf_full_rx_trace().retry,1,"trace {:?} router {:?} cap {:?}",r.elf_full_rx_trace(),r.report(),o.elf_capacity_turn_trace());
}
#[test]
fn full_rx_turn_requires_continuation_and_live_full_target(){
 let(p,mut o,mut r,id)=capacity_setup(false,false,16);r.dispatch(&mut o).unwrap();assert!(!r.report().continuation_pending);p.clear();assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(false));assert!(p.log().is_empty());assert_eq!(r.elf_full_rx_trace().flags,0);
 capacity_free(&p,&mut o,&mut r,id);p.clear();assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(false));assert!(p.log().is_empty());assert_eq!(r.elf_full_rx_trace().flags,0);
 assert_eq!(r.service_elf_capacity_retry(&mut o),Ok(Some(qcom_modem_owner::ServiceProgress::ReplyQueued)));r.schedule().unwrap();p.clear();assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(false));assert!(p.log().is_empty());
}
#[test]
fn full_rx_turn_wrong_generation_stops_before_io(){
 let(p,mut o,_,_)=capacity_setup(false,false,16);let mut wrong=Router::new(K::default(),2);wrong.schedule().unwrap();p.clear();assert_eq!(wrong.service_elf_full_rx_turn(&mut o),Err(Error::Identity));assert!(p.log().is_empty());assert!(o.error().is_some());assert_eq!(wrong.elf_full_rx_trace().flags,0);
}
#[test]
fn full_rx_turn_lifecycle_fault_cannot_retry_or_publish(){
 let(p,mut o,mut r,id)=capacity_setup(false,false,16);r.schedule().unwrap();full_rx_backlog(&p,Some(id));p.0.borrow_mut().observation.ready=false;p.clear();assert!(r.service_elf_full_rx_turn(&mut o).is_err());assert!(writes(&p.log()).is_empty());assert_eq!(r.elf_full_rx_trace().flags,33);assert!(o.elf_tx_slots().unwrap().admitted_slot.is_none());p.clear();assert!(r.service_elf_full_rx_turn(&mut o).is_err());assert!(p.log().is_empty());
}
#[test]
fn full_rx_turn_uncertain_writer_is_terminal_and_never_reused(){
 let(p,mut o,mut r,id)=capacity_setup(false,false,16);r.schedule().unwrap();full_rx_backlog(&p,Some(id));p.0.borrow_mut().fail_after_store=true;p.clear();assert!(r.service_elf_full_rx_turn(&mut o).is_err());assert_eq!(r.elf_full_rx_trace().flags,33);assert!(o.error().is_some());assert!(o.elf_tx_slots().unwrap().admitted_slot.is_none());p.clear();assert!(r.service_elf_full_rx_turn(&mut o).is_err());assert!(p.log().is_empty());
}
#[test]
fn full_rx_turn_defers_new_client_close_to_its_normal_cleanup(){
 use qcom_qrtr_tftp::{AuthorizedWlanImage,IncomingRoute,Peer,Server};
 let(p,mut o,mut r,_)=capacity_setup(false,false,16);
 let mut fw=Server::new_bounded(1,0,0x5000,0x5100,0x51ff,&[],AuthorizedWlanImage::test_fixture(b"firmware")).unwrap();
 let rrq=tftp_rrq(b"/readonly/firmware/image/wlanmdsp.mbn",&[(b"blksize",b"8")]);let mut out=[0;qcom_tftp::MAX_REQUEST_BYTES];
 assert!(matches!(fw.receive(IncomingRoute{destination_node:1,destination_port:0x5000,source:Peer{node:0,port:0x57}},&rrq,&mut out),qcom_qrtr_tftp::Dispatch::Send{..}));o.snapshot_tftp_firmware_peers(&fw).unwrap();
 let close=o.offer_receive().unwrap();r.dispatch(&mut o).unwrap();p.take_tx();p.push(&data(close,&owner_control_frame(6,[0,0x57,0,0])));r.capture(1<<4).unwrap();r.schedule().unwrap();
 assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(true));assert_eq!(r.elf_full_rx_trace().flags,67);assert_eq!(r.elf_full_rx_trace().retry,0);assert_eq!(o.pending_firmware_close(),Some(qcom_qmi_router::Address{node:0,port:0x57}));assert!(o.elf_tx_slots().unwrap().admitted_slot.is_none());assert!(!o.elf_capacity_handoff_pending().unwrap());
 o.resolve_firmware_close(&mut fw).unwrap();assert!(o.pending_firmware_close().is_none());assert!(fw.active_peers().iter().all(Option::is_none));assert!(o.elf_capacity_handoff_pending().unwrap());
}
#[test]
fn full_rx_turn_unwind_consumes_opportunity_without_faking_progress(){
 let(p,mut o,mut r,id)=capacity_setup(false,false,16);r.schedule().unwrap();full_rx_backlog(&p,Some(id));p.0.borrow_mut().panic_on_notify=true;
 assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||r.service_elf_full_rx_turn(&mut o))).is_err());assert_eq!(r.elf_full_rx_trace().flags,1);assert_eq!(r.elf_full_rx_trace().retry,0);p.0.borrow_mut().panic_on_notify=false;p.clear();assert_eq!(r.service_elf_full_rx_turn(&mut o),Ok(false));assert!(p.log().is_empty());assert!(r.dispatch(&mut o).is_err());
}
