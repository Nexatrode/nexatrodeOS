// Baseline fallback compiles before the real opt-in exists; no admission is fabricated.
trait ReserveBaseline{fn enable_elf_bounded_reserve(&mut self){}fn elf_bounded_reserve_status(&self)->[u32;4]{[0,0,0,9]}}
impl ReserveBaseline for Session{}
fn reserved_full()->(Session,RequestHandle,RequestHandle,RequestHandle,u32,u32){
 let(mut s,a,b,h,ia,ib)=third_control_setup();
 for peer in 10..16{s.queue_tftp_response(1,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:0x5001},destination:qcom_qmi_router::Address{node:0,port:peer}},b"\0\x04\0\x01").unwrap();}
 (s,a,b,h,ia,ib.unwrap())
}
#[test]
fn elf_reserve_full_pool_admits_exact_reply_without_retiring_older_packets(){
 let(mut s,a,b,h,ia,ib)=reserved_full();assert_eq!(third(&mut s,&h),Err(Error::NoCapacity));let opening=s.elf_tx_slots().unwrap().first;
 s.enable_elf_bounded_reserve();third(&mut s,&h).expect("bounded ELF admission must not wait for an unrelated real receipt");
 assert_eq!(s.elf_bounded_reserve_status(),[1,1,1,9]);assert!(s.reply_fully_published(&a)&&s.reply_fully_published(&b));assert!(!s.reply_fully_published(&h));
 assert_eq!(s.elf_tx_slots().unwrap().first.slots,opening.slots);assert!(s.elf_tx_slots().unwrap().first_free.is_none());assert_eq!(s.elf_tx_slots().unwrap().admitted_slot,Some(9));
 s.ingest(1,&intents(&(200..212).map(|id|(id,4096)).collect::<Vec<_>>())).unwrap();
 let mut ie=None;for _ in 0..8{let id=tx(&mut s);if s.reply_fully_published(&h){ie=Some(id);break;}}
 let ie=ie.expect("normal writer must include the separately bounded record");assert_ne!(ie,ia);assert_ne!(ie,ib);done(&mut s,h,ie);assert!(s.reply_fully_published(&a)&&s.reply_fully_published(&b));done(&mut s,a,ia);done(&mut s,b,ib);
}
#[test]
fn elf_reserve_normal_slot_is_preferred_and_first_success_spends_the_opportunity(){
 let(mut s,a,b,h,_,_)=third_control_setup();s.enable_elf_bounded_reserve();third(&mut s,&h).unwrap();assert_eq!(s.elf_bounded_reserve_status(),[1,1,0,9]);let mut ie=tx(&mut s);for _ in 0..8{if s.reply_fully_published(&h){break;}ie=tx(&mut s);}assert!(s.reply_fully_published(&h));done(&mut s,h,ie);
 let id=offer(&mut s);let later=reserve_request(&mut s,id,6,b"kernel/elf_loader");
 for peer in 10..16{s.queue_tftp_response(1,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:0x5001},destination:qcom_qmi_router::Address{node:0,port:peer}},b"\0\x04\0\x01").unwrap();}
 s.enable_elf_bounded_reserve();assert_eq!(third(&mut s,&later),Err(Error::NoCapacity));assert_eq!(s.elf_bounded_reserve_status(),[1,1,0,9]);assert!(s.reply_fully_published(&a)&&s.reply_fully_published(&b));
}
#[test]
fn elf_reserve_default_off_and_invalid_or_untyped_reply_cannot_borrow_storage(){
 let(mut s,a,b,h,_,_)=reserved_full();assert_eq!(third(&mut s,&h),Err(Error::NoCapacity));s.enable_elf_bounded_reserve();assert_eq!(s.queue_elf_third_reply(&h,Reply::Failure{error:0}),Err(Error::NoCapacity));assert_eq!(s.elf_bounded_reserve_status(),[1,0,0,9]);assert_eq!(queue(&mut s,&h,b"kernel/elf_loader"),Err(Error::FlowBusy));
 assert!(s.reply_fully_published(&a)&&s.reply_fully_published(&b));assert_eq!(s.elf_bounded_reserve_status(),[1,0,0,9]);
}
#[test]
fn elf_reserve_unpublished_predecessor_and_generation_identity_still_gate_admission(){
 let(mut s,_,_,h,_,_)=third_control_setup_published(false);s.enable_elf_bounded_reserve();assert_eq!(third(&mut s,&h),Err(Error::FlowBusy));assert_eq!(s.elf_bounded_reserve_status(),[1,0,0,9]);
 let(mut other,_,_,_,_,_)=reserved_full();other.enable_elf_bounded_reserve();assert!(third(&mut other,&h).is_err());assert_eq!(other.elf_bounded_reserve_status(),[1,0,0,9]);s.reset_after_transport_reset(2).unwrap();assert_eq!(s.elf_bounded_reserve_status(),[0,0,0,9]);assert!(third(&mut s,&h).is_err());
}
#[test]
fn elf_reserve_reference_credit_is_real_and_not_spent_on_failure(){
 let mut s=session();s.enable_elf_bounded_reserve();s.register(1,Service::ServiceRegistry,qcom_servreg::LOCAL_PORT).unwrap();s.prepare_service_available(1,Service::ServiceRegistry).unwrap();s.prepare_tftp_server(1,0x5000).unwrap();s.start_control(1).unwrap();s.ingest(1,&intents(&[(200,4096),(201,4096),(202,4096)])).unwrap();let start=offer(&mut s);s.ingest(1,&data(9,start,&qrtr_control(2,[0;4]),0)).unwrap();for _ in 0..3{let i=tx(&mut s);s.ingest(1,&control(14,i)).unwrap();}s.ingest(1,&intents(&[(7,4096),(8,4096),(9,4096)])).unwrap();
 for txn in 1..=8{let id=offer(&mut s);let h=request(&mut s,id,txn,b"tms/servreg");queue(&mut s,&h,b"tms/servreg").unwrap();let i=tx(&mut s);done(&mut s,h,i);s.ingest(1,&intents(&[(100+u32::from(txn),4096)])).unwrap();}
 let id=offer(&mut s);let a=request(&mut s,id,9,b"tms/servreg");queue(&mut s,&a,b"tms/servreg").unwrap();let _=tx(&mut s);let id=offer(&mut s);let b=request(&mut s,id,10,b"tms/servreg");queue(&mut s,&b,b"tms/servreg").unwrap();let _=tx(&mut s);
 let id=offer(&mut s);let h=request(&mut s,id,11,b"kernel/elf_loader");
 for peer in 10..16{s.queue_tftp_response(1,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:0x5001},destination:qcom_qmi_router::Address{node:0,port:peer}},b"\0\x04\0\x01").unwrap();}
 assert_eq!(third(&mut s,&h),Err(Error::FlowBusy));assert_eq!(s.registry_queue_pressure(&h).unwrap().reason,4);assert_eq!(s.elf_bounded_reserve_status(),[1,0,0,9]);assert!(s.reply_fully_published(&a)&&s.reply_fully_published(&b));
}

fn reserve_request(s:&mut Session,id:u32,txn:u16,name:&[u8])->RequestHandle{
 let mut q=vec![0];q.extend(txn.to_le_bytes());q.extend(0x21u16.to_le_bytes());q.extend(((3+name.len())as u16).to_le_bytes());q.push(1);q.extend((name.len()as u16).to_le_bytes());q.extend(name);
 let p=qrtr(1,9,qcom_servreg::LOCAL_PORT,false,&q);let event=s.ingest(1,&data(9,id,&p,0)).unwrap();if let Event::Request(h)=event{h}else{panic!("new exact request id={id} txn={txn}: {event:?}");}
}
#[test]
fn elf_reserve_non_elf_request_cannot_use_full_pool_fallback(){
 let(mut s,a,b,_,_,_)=third_control_setup();let id=offer(&mut s);let other=reserve_request(&mut s,id,6,b"tms/servreg");
 for peer in 10..16{s.queue_tftp_response(1,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:0x5001},destination:qcom_qmi_router::Address{node:0,port:peer}},b"\0\x04\0\x01").unwrap();}
 s.enable_elf_bounded_reserve();assert_eq!(third(&mut s,&other),Err(Error::InvalidReply));assert_eq!(s.elf_bounded_reserve_status(),[1,0,0,9]);assert!(s.reply_fully_published(&a)&&s.reply_fully_published(&b));
}
#[test]
fn elf_reserve_missing_fit_and_blocked_or_uncertain_target_keep_normal_writer_rules(){
 for uncertain in [false,true]{
  let(mut s,a,b,h,_,_)=reserved_full();for _ in 0..5{let _=tx(&mut s);}s.enable_elf_bounded_reserve();third(&mut s,&h).unwrap();
  let mut asked=false;for _ in 0..16{match s.publish_next(1,|_|Ok(())){Ok(Some(Published::RemoteIntentRequest{..}))=>{asked=true;break;},Ok(_)=>{},Err(Error::NoRemoteIntent)=>{},x=>panic!("{x:?}")}}
  assert!(asked);assert!(!s.reply_fully_published(&h));s.ingest(1,&control(8,1)).unwrap();s.ingest(1,&intents(&[(990,4096),(991,4096)])).unwrap();
  let mut blocked=Vec::new();for _ in 0..24{let r=s.publish_next(1,|wire|{if wire.len()>=51&&wire[0]==9&&wire[48]==2&&wire[49..51]==5u16.to_le_bytes(){blocked=wire.to_vec();if uncertain{Err(WriteError::Uncertain)}else{Err(WriteError::WouldBlock)}}else{Ok(())}});if !blocked.is_empty(){assert_eq!(r,Err(if uncertain{Error::PublicationUncertain}else{Error::WouldBlock}));break;}assert!(r.is_ok());}
  assert!(!blocked.is_empty());assert!(!s.reply_fully_published(&h));assert!(s.reply_fully_published(&a)&&s.reply_fully_published(&b));
  if uncertain{assert_eq!(s.publish_next(1,|_|panic!("quarantined")),Err(Error::Quarantined));}else{let mut retried=Vec::new();s.publish_next(1,|wire|{retried=wire.to_vec();Ok(())}).unwrap();assert_eq!(blocked,retried);assert!(s.reply_fully_published(&h));}
 }
}
#[test]
fn elf_reserve_wrong_domain_or_peer_cannot_use_full_pool_fallback(){
 for (offset,peer)in[(1u32,9u32),(0u32,0x33u32)]{
  let(mut s,a,b,_,_,_)=third_control_setup();let id=offer(&mut s);let name=b"kernel/elf_loader";let mut tlv=vec![1,name.len()as u8,0];tlv.extend(name);tlv.extend([0x10,4,0]);tlv.extend(offset.to_le_bytes());let mut q=vec![0,6,0,0x21,0,tlv.len()as u8,0];q.extend(tlv);let Event::Request(h)=s.ingest(1,&data(9,id,&qrtr(1,peer,qcom_servreg::LOCAL_PORT,false,&q),0)).unwrap()else{panic!("typed target");};
  for port in 10..16{s.queue_tftp_response(1,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:0x5001},destination:qcom_qmi_router::Address{node:0,port}},b"\0\x04\0\x01").unwrap();}
  s.enable_elf_bounded_reserve();let r=qcom_servreg::respond(qcom_servreg::Query{service_name:name,domain_offset:offset});assert_eq!(s.queue_elf_third_reply(&h,Reply::Success{optional_tlvs:r.optional_tlvs()}),Err(Error::NoCapacity));assert_eq!(s.elf_bounded_reserve_status(),[1,0,0,9]);assert!(s.reply_fully_published(&a)&&s.reply_fully_published(&b));
 }
}
#[test]
fn elf_reserve_ordinary_caller_cannot_borrow_even_with_only_one_older_owner(){
 let(mut s,a,_,h,ia,_)=third_control_setup();done(&mut s,a,ia);
 for peer in 10..17{s.queue_tftp_response(1,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:0x5001},destination:qcom_qmi_router::Address{node:0,port:peer}},b"\0\x04\0\x01").unwrap();}
 s.enable_elf_bounded_reserve();assert_eq!(queue(&mut s,&h,b"kernel/elf_loader"),Err(Error::NoCapacity));assert_eq!(s.elf_bounded_reserve_status(),[1,0,0,9]);third(&mut s,&h).unwrap();assert_eq!(s.elf_bounded_reserve_status(),[1,1,1,9]);
}
#[test]
fn elf_reserve_fairness_returns_its_own_request_before_reserved_data(){
 let mut s=Session::new(config(),1).unwrap();s.register(1,Service::ServiceRegistry,qcom_servreg::LOCAL_PORT).unwrap();s.prepare_service_available(1,Service::ServiceRegistry).unwrap();s.prepare_tftp_server(1,0x5000).unwrap();s.start_control(1).unwrap();s.ingest(1,&intents(&[(100,4096),(101,4096),(102,4096)])).unwrap();let hello=offer(&mut s);s.ingest(1,&data(9,hello,&qrtr_control(2,[0;4]),0)).unwrap();for _ in 0..3{let id=tx(&mut s);s.ingest(1,&control(14,id)).unwrap();}
 s.ingest(1,&intents(&[(7,4096),(8,4096),(9,4096),(10,4096)])).unwrap();let ids=[offer(&mut s),offer(&mut s),offer(&mut s),offer(&mut s)];
 let a=request(&mut s,ids[1],3,b"avs/audio");queue(&mut s,&a,b"avs/audio").unwrap();let _=tx(&mut s);let b=request(&mut s,ids[2],4,b"tms/servreg");queue(&mut s,&b,b"tms/servreg").unwrap();let _=tx(&mut s);
 for peer in 10..15{s.queue_tftp_response(1,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:0x5001},destination:qcom_qmi_router::Address{node:0,port:peer}},b"\0\x04\0\x01").unwrap();let _=tx(&mut s);}
 s.ingest(1,&intents(&[(990,256)])).unwrap();let h=request(&mut s,ids[3],5,b"kernel/elf_loader");
 let Event::TftpRequest(other)=s.ingest(1,&data(9,ids[0],&qrtr(1,0x90,0x5000,false,b"\0\x01/readwrite/other\0octet\0"),0)).unwrap()else{panic!("unrelated request");};s.finish_tftp_request(&other).unwrap();
 let mut large=vec![0x42;1024];large[..4].copy_from_slice(b"\0\x03\0\x01");s.queue_tftp_response(1,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:0x5001},destination:qcom_qmi_router::Address{node:0,port:0x99}},&large).unwrap();s.enable_elf_bounded_reserve();third(&mut s,&h).unwrap();assert_eq!(s.elf_bounded_reserve_status(),[1,1,1,9]);
 let mut prior=false;let mut own=false;
 for _ in 0..16{let(e,wire)=publish(&mut s).unwrap();
  assert!(!matches!(e,Published::Data{..}),"ordinary fairness must return this exact request before slot9 DATA: {e:?}");
  if e==Published::ReceiveDone(ids[0]){prior=true;assert_eq!(word(&wire,4),ids[0]);}
  if e==Published::ReceiveDone(ids[3]){assert!(prior);assert_eq!(word(&wire,4),ids[3]);own=true;break;}
  if matches!(e,Published::RemoteIntentRequest{..}){s.ingest(1,&control(8,0)).unwrap();}
 }
 assert!(own);assert!(!s.reply_fully_published(&h));
 let(ie,wire)=publish_until_data(&mut s);let Published::Data{remote_intent,last_fragment:true}=ie else{panic!("ELF DATA");};assert_eq!(&wire[49..51],&5u16.to_le_bytes());assert!(s.reply_fully_published(&h));done(&mut s,h,remote_intent);assert!(s.reply_fully_published(&a)&&s.reply_fully_published(&b));
}
/* ELF_TX4_IO_WORK_BEGIN */
#[test]
fn elf_tx4_replay_publication_gate_then_real_eight_older_returns(){
 for deleted in [10u32,0x49]{
 let(mut s,a,b,h,ia,_)=third_control_setup_published(false);s.enable_elf_bounded_reserve();
 assert_eq!(third(&mut s,&h),Err(Error::FlowBusy));assert_eq!(third(&mut s,&h),Err(Error::FlowBusy));
 assert_eq!(s.elf_bounded_reserve_status(),[1,0,0,9]);let ib=tx(&mut s);assert!(s.reply_fully_published(&b));
 s.ingest(1,&intents(&(200..212).map(|id|(id,4096)).collect::<Vec<_>>())).unwrap();let mut other=Vec::new();
 for port in 10..16{s.queue_tftp_response(1,qcom_glink_qmi::TftpReplyRoute{source:qcom_qmi_router::Address{node:1,port:0x5001},destination:qcom_qmi_router::Address{node:0,port}},b"\0\x04\0\x01").unwrap();other.push(tx(&mut s));}
 third(&mut s,&h).unwrap();assert_eq!(s.elf_bounded_reserve_status(),[1,1,1,9]);let w=s.elf_window_trace().unwrap();assert_eq!(w.ledger[..3].iter().map(|a|a.unwrap().reason).collect::<Vec<_>>(),[1,1,0]);
 let ie=tx(&mut s);let local=offer(&mut s);let close=data(9,local,&qrtr_control(6,[0,deleted,0,0]),0);assert_eq!(close.len(),72);
 s.ingest(1,&close).unwrap();assert!(s.reply_fully_published(&a)&&s.reply_fully_published(&b)&&s.reply_fully_published(&h),"DEL_CLIENT must not fabricate registry receipts");
 // All IDs came from actual successful publications, not invented accepted returns.
 let mut bytes=72;let mut positions=Vec::new();for(index,id)in [other[0],other[1],other[2],other[3],ia,other[4],ib,other[5]].into_iter().enumerate(){let event=s.ingest(1,&control(14,id)).unwrap();if event==Event::ReplyRxDone(a){positions.push((index+1,3));}if event==Event::ReplyRxDone(b){positions.push((index+1,4));}bytes+=8;assert!(!s.elf_window_trace().unwrap().finished);}
 assert_eq!(positions,[(5,3),(7,4)],"saved trace places transaction3/4 receipts fifth/seventh");assert_eq!(bytes,136);done(&mut s,h,ie);assert!(s.elf_window_trace().unwrap().finished);
 }
}
/* ELF_TX4_IO_WORK_END */
