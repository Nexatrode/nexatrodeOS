fn denied_setup()->(Session,RequestHandle,u32){denied_setup_size(108)}
// Actual Session transitions. Synthetic schedules prove predicates, not Pixel deadlines.
fn denied_setup_size(size:u32)->(Session,RequestHandle,u32){
 let(mut s,_,_,elf,_,_)=third_control_setup();
 let id=offer(&mut s);
 while let Ok(id)=s.offer_receive(1){
  let mut sent=false;for _ in 0..32{if publish(&mut s).is_some_and(|(e,_)|e==Published::ReceiveIntent(id)){sent=true;break;}}assert!(sent);
 }
 let p=qrtr_control(4,[0x777,1,0,0x123]);assert!(matches!(s.ingest(1,&data(9,id,&p,0)),Ok(Event::QrtrControl(_))));
 assert_eq!(s.ingest(1,&control(7,size)),Ok(Event::ReceiveIntentRequest{granted:false}));
 third(&mut s,&elf).unwrap();(s,elf,id)
}
fn denied_return(s:&mut Session,id:u32){let(e,b)=publish(s).unwrap();assert_eq!(e,Published::ReceiveDone(id));assert_eq!(u16::from_le_bytes([b[0],b[1]]),14);}
#[test]
fn elf_denied_return_promotes_committed_announcement_and_logs_consumption_before_ack(){
 let(mut s,elf,id)=denied_setup();s.set_registry_ack_clock(||123);
 denied_return(&mut s,id);let t=s.elf_window_trace().unwrap().denied;assert_eq!(t.count,1);let r=t.records[0].unwrap();
 assert_eq!((r.intent,r.requested,r.promotion,r.free,r.eligible),(id,Some(108),1,0,0));assert_eq!(r.before&0x2f,0x2b);assert_eq!(r.returned.unwrap()&15,11);assert_eq!(r.after&15,12);assert_eq!(r.reused_after,Some(id));assert_eq!(r.start,Some(123));
 let p=qrtr_control(4,[0x777,1,0,0x123]);assert_eq!(s.ingest(1,&data(9,id,&p[..8],p.len()-8)),Ok(Event::Fragment));
 let t=s.elf_window_trace().unwrap().denied;assert_eq!(t.revokes,1);let v=t.last_revoke.unwrap();assert_eq!((v.intent,v.command,v.chunk,v.remaining,v.after_pass),(id,9,8,(p.len()-8)as u32,r.pass));
 assert!(matches!(s.ingest(1,&data(12,id,&p[8..],0)),Ok(Event::QrtrControl(_))));denied_return(&mut s,id);let t=s.elf_window_trace().unwrap().denied;assert_eq!(t.count,2);assert_eq!(t.records[1].unwrap().revokes,1);assert_eq!(t.records[1].unwrap().promotion,1);
 assert_eq!(publish(&mut s).unwrap().0,Published::IntentRequestAck{granted:true});let _=tx(&mut s);assert!(s.reply_fully_published(&elf));let frozen=s.elf_window_trace().unwrap().denied;
 assert_eq!(s.ingest(1,&control(7,108)),Ok(Event::ReceiveIntentRequest{granted:true}));assert!(matches!(s.ingest(1,&data(9,id,&p,0)),Ok(Event::QrtrControl(_))));let _=publish(&mut s);assert_eq!(s.elf_window_trace().unwrap().denied,frozen,"publication freezes grant observations");s.reset_after_transport_reset(2).unwrap();assert!(s.elf_window_trace().is_none());
}
#[test]
fn elf_denied_return_blocked_and_uncertain_writes_never_commit_trace(){
 for failure in [WriteError::WouldBlock,WriteError::Uncertain]{let(mut s,_,id)=denied_setup();let r=s.publish_next(1,|b|{assert_eq!((word(b,0)&0xffff,word(b,4)),(14,id));Err(failure)});assert_eq!(r,Err(if failure==WriteError::WouldBlock{Error::WouldBlock}else{Error::PublicationUncertain}));assert_eq!(s.elf_window_trace().unwrap().denied.count,0);
 if failure==WriteError::WouldBlock{assert_eq!(publish(&mut s).unwrap().0,Published::IntentRequestAck{granted:false});denied_return(&mut s,id);let t=s.elf_window_trace().unwrap().denied;assert_eq!(t.count,1);assert_eq!(t.records[0].unwrap().promotion,0,"committed negative ACK ended that retry");assert_eq!(t.records[0].unwrap().requested,None);}else{assert_eq!(s.publish_next(1,|_|panic!("quarantined")),Err(Error::Quarantined));}
 }
}
#[test]
fn elf_denied_return_nonreuse_retirement_reserves_fresh_backing_before_ack(){
 let(mut s,_,_,elf,_,_)=third_control_setup();let id=offer(&mut s);while let Ok(id)=s.offer_receive(1){for _ in 0..32{if publish(&mut s).is_some_and(|(e,_)|e==Published::ReceiveIntent(id)){break;}}}
 // A HELLO control retires without announcement reuse; its exact returned slot
 // can supply fresh backing, which must be advertised before its positive ACK.
 s.ingest(1,&data(9,id,&qrtr_control(2,[0;4]),0)).unwrap();assert_eq!(s.ingest(1,&control(7,108)),Ok(Event::ReceiveIntentRequest{granted:false}));third(&mut s,&elf).unwrap();
 let(e,b)=publish(&mut s).unwrap();assert_eq!(e,Published::ReceiveDone(id));assert_eq!(b[0],6);let r=s.elf_window_trace().unwrap().denied.records[0].unwrap();assert_eq!(r.promotion,2);assert_eq!(r.returned.unwrap()&8,0);assert_eq!(r.state_returned,Some(0));assert!(r.backing_after.is_some());assert_eq!(r.reused_after,None);
 let advertised=publish(&mut s).unwrap();assert!(matches!(advertised.0,Published::ReceiveIntent(_)));assert_eq!(advertised.1[0],5);assert_eq!(publish(&mut s).unwrap().0,Published::IntentRequestAck{granted:true});
}

#[test]
fn elf_denied_return_invalid_sizes_do_not_convert_reusable_backing(){
 for size in [0,4097]{let(mut s,_,id)=denied_setup_size(size);assert_eq!(publish(&mut s).unwrap().0,Published::IntentRequestAck{granted:false});denied_return(&mut s,id);let r=s.elf_window_trace().unwrap().denied.records[0].unwrap();assert_eq!(r.requested,None);assert_eq!(r.before&1,0);assert_eq!(r.promotion,0);assert_eq!(r.after&7,0);}
}
#[test]
fn elf_denied_return_first_wrq_reuse_is_not_announcement_eligible(){
 use crate::qcom_tftp_server_check as check;
 let mut s=session();s.register(1,Service::ServiceRegistry,qcom_servreg::LOCAL_PORT).unwrap();s.prepare_service_available(1,Service::ServiceRegistry).unwrap();s.prepare_tftp_server(1,check::SERVICE_PORT).unwrap();s.start_control(1).unwrap();s.ingest(1,&intents(&[(0x66,4096),(0x67,4096),(0x68,4096)])).unwrap();
 let hello=offer(&mut s);s.ingest(1,&data(9,hello,&qrtr_control(2,[0;4]),0)).unwrap();for _ in 0..32{let Some((e,_))=publish(&mut s)else{break;};if let Published::Data{remote_intent,..}=e{s.ingest(1,&control(14,remote_intent)).unwrap();}}
 let request_id=offer(&mut s);let older=request(&mut s,request_id,3,b"avs/audio");queue(&mut s,&older,b"avs/audio").unwrap();let _=tx(&mut s);let id=offer(&mut s);let elf_id=offer(&mut s);
 while let Ok(id)=s.offer_receive(1){for _ in 0..32{if publish(&mut s).is_some_and(|(e,_)|e==Published::ReceiveIntent(id)){break;}}}
 // A previously committed negative ACK lends the next ordinary turn.
 assert_eq!(s.ingest(1,&control(7,0)),Ok(Event::ReceiveIntentRequest{granted:false}));assert_eq!(publish(&mut s).unwrap().0,Published::IntentRequestAck{granted:false});
 let packet=qrtr(1,0x1f,check::SERVICE_PORT,false,check::REQUEST);let Event::TftpRequest(h)=s.ingest(1,&data(9,id,&packet,0)).unwrap()else{panic!("WRQ")};
 let mut server=check::ServerCheck::new();let mut bytes=[0;64];let result=server.receive(check::Route{source:check::Address{node:0,port:0x1f},destination:check::Address{node:1,port:check::SERVICE_PORT}},check::REQUEST,&mut bytes);let reply=result.unwrap();
 s.observe_elf_server_check_dispatch(&h,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:check::SERVICE_PORT},destination:qcom_qmi_router::Address{node:0,port:0x1f}},true,result,&bytes);
 s.finish_tftp_request(&h).unwrap();s.queue_traced_tftp_response(1,&h,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:reply.route.source.node,port:reply.route.source.port},destination:qcom_qmi_router::Address{node:0,port:0x1f}},check::OACK,false).unwrap();
 
 assert_eq!(s.ingest(1,&control(7,108)),Ok(Event::ReceiveIntentRequest{granted:false}));let elf=request(&mut s,elf_id,5,b"kernel/elf_loader");queue(&mut s,&elf,b"kernel/elf_loader").unwrap();assert!(s.first_server_check().is_some_and(|w|w.before_elf&&w.exact_wrq&&w.wrq_result==Some(0)&&w.oack.phase>=1&&w.timing.closes==0));denied_return(&mut s,id);
 let r=s.elf_window_trace().unwrap().denied.records[0].unwrap();assert_eq!(r.before&0x3f,0x33);assert_eq!(r.returned.unwrap()&15,3);assert_eq!(r.after&15,3);assert_eq!(r.promotion,0);assert_eq!(r.state_returned,Some(2));assert_eq!(r.free,0);assert_eq!(r.eligible,0);
}
