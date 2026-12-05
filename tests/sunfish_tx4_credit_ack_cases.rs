// Actual Session prefix and checked Adapter: one unused registry loan after ACK.
fn credit_ack_prefix(clock:bool)->(core::Session,core::RequestHandle,core::RequestHandle,u32){
 let mut s=crate::session();s.register(1,crate::qcom_modem_services::Service::ServiceRegistry,crate::qcom_servreg::LOCAL_PORT).unwrap();s.prepare_service_available(1,crate::qcom_modem_services::Service::ServiceRegistry).unwrap();s.prepare_tftp_server(1,0x5000).unwrap();s.start_control(1).unwrap();
 let mut intents=crate::control(5,2,3);for id in [0x66u32,0x67,0x68]{intents.extend(4096u32.to_le_bytes());intents.extend(id.to_le_bytes());}s.ingest(1,&intents).unwrap();
 let hello=offer(&mut s);let mut body=Vec::new();for v in [2u32,0,0,0,0]{body.extend(v.to_le_bytes());}s.ingest(1,&crate::data(hello,&packet(2,0xfffffffe,0xfffffffe,false,&body))).unwrap();
 for _ in 0..32{let Some((e,_))=publish(&mut s)else{break;};if let Published::Data{remote_intent,..}=e{s.ingest(1,&crate::control(14,2,remote_intent)).unwrap();}}
 fill(&mut s);let ids:Vec<_>=s.grant_available_ids().into_iter().flatten().collect();assert_eq!(ids.len(),core::RX_SLOTS);
 let q=[0,3,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];let Event::Request(three)=s.ingest(1,&crate::data(ids[0],&packet(1,9,crate::qcom_servreg::LOCAL_PORT,false,&q))).unwrap()else{panic!("three")};
 assert_eq!(publish(&mut s).unwrap().0,Published::ReceiveDone(ids[0]));offer(&mut s);s.queue_reply(&three,core::Reply::Failure{error:3}).unwrap();
 let mut id3=None;for _ in 0..32{if let Some((Published::Data{remote_intent,..},_))=publish(&mut s){id3=Some(remote_intent);break;}}let id3=id3.unwrap();assert!(s.reply_fully_published(&three));
 let q=[0,4,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];let Event::Request(four)=s.ingest(1,&crate::data(ids[1],&packet(1,9,crate::qcom_servreg::LOCAL_PORT,true,&q))).unwrap()else{panic!("four")};
 assert_eq!(publish(&mut s).unwrap().0,Published::ReceiveDone(ids[1]));let last=offer(&mut s);
 let mut tlvs=vec![0x10];tlvs.extend(175u16.to_le_bytes());tlvs.extend([0u8;175]);s.queue_reply(&four,core::Reply::Success{optional_tlvs:&tlvs}).unwrap();
 let mut resume=Vec::new();for v in [7u32,0,0xdead0000,0,0]{resume.extend(v.to_le_bytes());}assert_eq!(s.ingest(1,&crate::data(ids[2],&packet(7,0xdead0000,0x4000,false,&resume))),Ok(Event::CreditReceived));assert_eq!(s.ingest(1,&crate::control(7,2,108)),Ok(Event::ReceiveIntentRequest{granted:false}));
 if clock{s.set_registry_ack_clock(||12345);}
 assert_eq!(publish(&mut s).unwrap().0,Published::ReceiveDone(ids[2]));
 let(e,b)=publish(&mut s).unwrap();let Published::Data{remote_intent:credit,..}=e else{panic!("credit {e:?}")};assert_eq!(word(&b,20),7);assert_eq!(s.ingest(1,&crate::control(14,2,credit)),Ok(Event::TransmitDone));
 assert_eq!(publish(&mut s).unwrap().0,Published::ReceiveIntent(last+1));assert!(s.unpublished_registry_reply(&four));
 let mask=s.registry_window_trace().target.unwrap().publication.unwrap().mask;assert_eq!(mask&(3<<17),3<<17);assert_eq!(mask&(3<<8),0,"registry loan is unused after the credit loan");
 (s,three,four,id3)
}
fn credit_ack_complete(a:&mut Adapter<Fake>,p:&Fake,three:core::RequestHandle,four:core::RequestHandle,id3:u32,id4:u32){
 assert_ne!(id3,id4);p.push(&crate::control(14,2,id4));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(four))));assert!(a.session.reply_fully_published(&three));p.push(&crate::control(14,2,id3));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(three))));
 let mut idle=false;for _ in 0..32{let e=a.publish_next(1).unwrap();let b=p.take_tx();assert!(b.is_empty(),"no hidden credit or reply may remain");if e==Transmit::Idle{idle=true;break;}}assert!(idle);assert_eq!(a.session.in_flight(),0);let w=p.0.borrow().words;assert_eq!(w[0],w[1]);assert_eq!(w[2],w[3]);
}
#[test]
fn tx4_credit_ack_commits_one_normal_reply_after_ordered_ack_and_finishes_exact_owners(){
 for wrap in [0,0x3ff8]{for clock in [false,true]{
  let(mut expected,_,_,_)=credit_ack_prefix(clock);let ack=publish(&mut expected).unwrap();assert_eq!(ack.0,Published::IntentRequestAck{granted:true});let reply=publish(&mut expected).unwrap();let Published::Data{remote_intent:id4,last_fragment:true}=reply.0 else{panic!("reply")};assert_eq!(word(&reply.1,8),224);let mut wire=ack.1;wire.extend(reply.1);
  let(s,three,four,id3)=credit_ack_prefix(clock);let(mut a,p)=attach(s,wrap);assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(ack.0),1)),"ACK must lend exactly one ordinary checked attempt");assert_eq!(p.take_tx(),wire);assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),2);assert!(a.session.reply_fully_published(&four));assert_ne!(a.session.registry_window_trace().target.unwrap().publication.unwrap().mask&(1<<23),0);credit_ack_complete(&mut a,&p,three,four,id3,id4);
 }}
}
#[test]
fn tx4_credit_ack_known_and_late_rx_veto_keep_fresh_checks_and_normal_fallback(){
 fn during_data(m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){let record=crate::control(13,0,0);let at=m.words[3]as usize;for(i,b)in record.into_iter().enumerate(){m.rx[(at+i)%FIFO_BYTES]=b;}m.words[3]=((at+8)%FIFO_BYTES)as u32;m.sample_counter_hook=None;}}
 for wrap in [0,0x3ff8]{for arrival in 0..3{let late=arrival!=0;let(mut e,_,_,_)=credit_ack_prefix(false);let ack=publish(&mut e).unwrap();let reply=publish(&mut e).unwrap();let(s,three,four,id3)=credit_ack_prefix(false);let(mut a,p)=attach(s,wrap);if arrival==2{p.0.borrow_mut().sample_counter_hook=Some(during_data);}else if late{p.0.borrow_mut().append_after_notify=Some(crate::control(13,0,0));}else{p.0.borrow_mut().reuse_ack_late_rx=Some(crate::control(13,0,0));}assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(ack.0),0)));assert_eq!(p.take_tx(),ack.1);assert!(a.session.unpublished_registry_reply(&four));assert_eq!(a.session.registry_window_trace().target.unwrap().publication.unwrap().mask&(1<<23),u32::from(late)<<23,"known RX vetoes before consuming; newly arriving RX still vetoes the fresh attempt");if late{assert!(!a.session.take_tx4_credit_ack_turn(),"fresh-vetoed loan remains spent");}assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(reply.0),0)));assert_eq!(p.take_tx(),reply.1);let Published::Data{remote_intent:id4,..}=reply.0 else{panic!()};credit_ack_complete(&mut a,&p,three,four,id3,id4);}}
}
#[test]
fn tx4_credit_ack_backpressure_keeps_reply_and_byte_identical_retry(){
 for wrap in [0,0x3ff8]{let(mut e,_,_,_)=credit_ack_prefix(false);let _=publish(&mut e);let reply=publish(&mut e).unwrap();let(s,three,four,id3)=credit_ack_prefix(false);let(mut a,p)=attach(s,wrap);let mut n=FIFO_BYTES-(TX_RESERVE+8);while n!=0{let k=n.min(core::MAX_TX_RECORD_BYTES)/8*8;assert_eq!(a.ring.write_checked(&vec![0;k],0,false),Ok(true));n-=k;}p.clear();let(first,extra)=a.publish_first_grant_turn(1).unwrap();assert_eq!(first,Transmit::Session(Published::IntentRequestAck{granted:true}));assert_eq!(1+extra as usize,p.log().iter().filter(|o|matches!(o,Op::Head(_))).count());assert!(a.session.unpublished_registry_reply(&four));assert_ne!(a.session.registry_window_trace().target.unwrap().publication.unwrap().mask&(1<<23),0);assert!(!a.session.take_tx4_credit_ack_turn(),"blocked attempt spends the shared loan");{let mut m=p.0.borrow_mut();m.words[0]=m.words[1];}p.clear();assert_eq!(a.publish_next(1),Ok(Transmit::Session(reply.0)));assert_eq!(p.take_tx(),reply.1);let Published::Data{remote_intent:id4,..}=reply.0 else{panic!()};credit_ack_complete(&mut a,&p,three,four,id3,id4);}
}
#[test]
fn tx4_credit_ack_shared_and_guarded_writers_do_not_borrow_hidden_turns(){
 for group in 0..4{let(mut e,_,_,_)=credit_ack_prefix(false);let mut wire=Vec::new();let count=if group==0{1}else{2};for _ in 0..count{wire.extend(publish(&mut e).unwrap().1);}let(s,_,_,_)=credit_ack_prefix(false);let(mut a,p)=attach(s,0);let n=match group{0=>{assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));1},1=>a.publish_mcfg_idle_turn(1).unwrap(),2=>a.publish_efs_error_turn(1).unwrap(),_=>{let mut t=RulesetWriterTrace::default();a.publish_ruleset_error_turn(1,&mut t).unwrap()}};assert_eq!(n,count);assert_eq!(p.take_tx(),wire);assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),count as usize);assert_eq!(a.session.registry_window_trace().target.unwrap().publication.unwrap().mask&(1<<23),0,"shared bounded group must not lend invisibly");}
}
#[test]
fn tx4_credit_ack_failed_ack_cannot_open_extra_writer(){
 for fault in ["ack_head_before","ack_head_after"]{let(s,_,four,_)=credit_ack_prefix(false);let(mut a,p)=attach(s,0);p.0.borrow_mut().fail=Some(fault);assert!(a.publish_first_grant_turn(1).is_err());assert!(a.session.unpublished_registry_reply(&four));assert_eq!(a.session.registry_window_trace().target.unwrap().publication.unwrap().mask&(1<<23),0);p.clear();assert!(a.publish_next(1).is_err());assert!(!p.log().iter().any(|o|matches!(o,Op::Write(..))));}
}
#[cfg(feature="sunfish-elf-sample-callers")]
#[test]
fn tx4_credit_ack_followup_fault_and_unwind_quarantine_without_reply_retirement(){
 fn fail_data(m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){m.fail=Some("write_tx");}}
 fn panic_data(_m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){panic!("lost extra writer result");}}
 for unwind in [false,true]{let(s,_,four,_)=credit_ack_prefix(false);let(mut a,p)=attach(s,0);p.0.borrow_mut().sample_counter_hook=Some(if unwind{panic_data}else{fail_data});if unwind{assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||a.publish_first_grant_turn(1))).is_err());}else{assert!(a.publish_first_grant_turn(1).is_err());}assert!(a.session.unpublished_registry_reply(&four));assert_ne!(a.session.registry_window_trace().target.unwrap().publication.unwrap().mask&(1<<23),0);p.0.borrow_mut().sample_counter_hook=None;p.clear();assert!(a.publish_next(1).is_err());assert!(!p.log().iter().any(|o|matches!(o,Op::Write(..))));}
}

#[test]
fn tx4_credit_ack_budget_is_pure_once_per_reply_and_stale_after_reset(){
 let(mut s,_,four,_)=credit_ack_prefix(false);assert!(!s.take_tx4_credit_ack_turn(),"pending ACK cannot lend");assert_eq!(publish(&mut s).unwrap().0,Published::IntentRequestAck{granted:true});s.set_registry_ack_clock(||panic!("eligibility cannot sample a clock"));assert!(s.take_tx4_credit_ack_turn());assert!(!s.take_tx4_credit_ack_turn(),"same actual reply cannot lend twice");assert!(s.unpublished_registry_reply(&four));s.reset_after_transport_reset(2).unwrap();assert!(!s.take_tx4_credit_ack_turn());assert_eq!(s.queue_reply(&four,core::Reply::Failure{error:3}),Err(core::Error::StaleGeneration));
}
#[test]
fn tx4_credit_ack_keeps_earlier_control_and_qrtr_credit_before_reply_through_idle(){
 fn prepared()->(core::Session,core::RequestHandle,core::RequestHandle,u32,core::RequestHandle){
  let(mut s,three,four,id3)=credit_ack_prefix(false);let id=s.grant_available_ids().into_iter().flatten().next().unwrap();let q=[0,7,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];let Event::Request(other)=s.ingest(1,&crate::data(id,&packet(1,11,crate::qcom_servreg::LOCAL_PORT,true,&q))).unwrap()else{panic!("extra request")};s.queue_reply(&other,core::Reply::Failure{error:3}).unwrap();(s,three,four,id3,other)
 }
 for wrap in [0,0x3ff8]{let mut streams=Vec::new();for enabled in [false,true]{let(s,three,four,id3,other)=prepared();let(mut a,p)=attach(s,wrap);let mut wire=Vec::new();if enabled{let(tx,n)=a.publish_first_grant_turn(1).unwrap();assert_eq!(tx,Transmit::Session(Published::IntentRequestAck{granted:true}));assert_eq!(n,1);wire.extend(p.take_tx());}else{assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));wire.extend(p.take_tx());let _=a.publish_next(1).unwrap();wire.extend(p.take_tx());}
  assert!(a.session.unpublished_registry_reply(&four),"one normal follow-up honors the earlier receive return");let mut sequence=Vec::new();let mut completed=[false;2];let mut idle=false;
  for _ in 0..64{let e=a.publish_next(1).unwrap();let b=p.take_tx();if let Transmit::Session(Published::Data{remote_intent,..})=e{let kind=word(&b,20);let txn=if kind==1{u16::from_le_bytes([b[49],b[50]])}else{u16::MAX};sequence.push((kind,word(&b,44),txn));p.push(&crate::control(14,2,remote_intent));let rx=a.poll_receive(1).unwrap();if txn==4{assert_eq!(rx,Receive::Session(Event::ReplyRxDone(four)));completed[0]=true;}else if txn==7{assert_eq!(rx,Receive::Session(Event::ReplyRxDone(other)));completed[1]=true;}else{assert_eq!(rx,Receive::Session(Event::TransmitDone));}}wire.extend(b);if e==Transmit::Idle{idle=true;break;}}
  assert!(idle&&completed==[true,true]);let credit=sequence.iter().position(|v|v.0==7).unwrap();let reply=sequence.iter().position(|v|v.2==4).unwrap();assert!(credit<reply,"ordinary QRTR credit keeps priority");assert!(a.session.reply_fully_published(&three));p.push(&crate::control(14,2,id3));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(three))));assert_eq!(a.publish_next(1),Ok(Transmit::Idle));assert!(p.take_tx().is_empty());assert_eq!(a.session.in_flight(),0);let w=p.0.borrow().words;assert_eq!(w[0],w[1]);assert_eq!(w[2],w[3]);streams.push((wire,sequence));
 }assert_eq!(streams[0],streams[1],"borrowed grouping preserves complete bytes, credit order, exact owners and terminal idle");}
}

#[test]
fn tx4_credit_ack_ready_tftp_preserves_protected_turn_and_does_not_spend_loan(){
 let(mut s,three,four,id3)=credit_ack_prefix(false);s.queue_tftp_response(1,core::TftpReplyRoute{source:crate::qcom_qmi_router::Address{node:1,port:0x5001},destination:crate::qcom_qmi_router::Address{node:0,port:0x70}},&[0,4,0,1]).unwrap();let(mut a,p)=attach(s,0);assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(Published::IntentRequestAck{granted:true}),0)));assert_eq!(p.take_tx(),[8,0,1,0,1,0,0,0]);assert_eq!(a.session.registry_window_trace().target.unwrap().publication.unwrap().mask&(1<<23),0);assert!(!a.session.take_tx4_credit_ack_turn(),"protected TFTP retains priority");let Transmit::Session(Published::Data{remote_intent:tftp,..})=a.publish_next(1).unwrap()else{panic!("TFTP")};let b=p.take_tx();assert_eq!(word(&b,44),0x70);assert_eq!(&b[48..52],&[0,4,0,1]);assert!(a.session.unpublished_registry_reply(&four));p.push(&crate::control(14,2,tftp));assert!(a.poll_receive(1).is_ok());let Transmit::Session(Published::Data{remote_intent:id4,..})=a.publish_next(1).unwrap()else{panic!("TX4")};let b=p.take_tx();assert_eq!(&b[49..51],&4u16.to_le_bytes());credit_ack_complete(&mut a,&p,three,four,id3,id4);
}

#[test]
fn tx4_credit_ack_backpressure_notice_retains_empty_rx_guard_and_fallback(){
 fn during_notice(m:&mut crate::Memory,o:&Op){
  if matches!(o,Op::Write(_,b)if b.first()==Some(&13)){
   let at=m.words[3]as usize;
   for(i,b)in crate::control(13,0,0).into_iter().enumerate(){m.rx[(at+i)%FIFO_BYTES]=b;}
   m.words[3]=((at+8)%FIFO_BYTES)as u32;
   m.sample_counter_hook=None;
  }
 }
 for wrap in [0,0x3ff8]{for late in [false,true]{
  let(mut e,_,_,_)=credit_ack_prefix(false);
  let _=publish(&mut e);
  let reply=publish(&mut e).unwrap();
  let(s,three,four,id3)=credit_ack_prefix(false);
  let(mut a,p)=attach(s,wrap);
  let mut n=FIFO_BYTES-(TX_RESERVE+8);
  while n!=0{let k=n.min(core::MAX_TX_RECORD_BYTES)/8*8;assert_eq!(a.ring.write_checked(&vec![0;k],0,false),Ok(true));n-=k;}
  p.clear();
  if late{p.0.borrow_mut().sample_counter_hook=Some(during_notice);}
  let(first,extra)=a.publish_first_grant_turn(1).unwrap();
  assert_eq!(first,Transmit::Session(Published::IntentRequestAck{granted:true}));
  assert_eq!(extra,u32::from(!late),"late RX must veto the borrowed notification head");
  assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),1+usize::from(!late));
  assert_eq!(a.ring.read_notification_end.is_some(),!late,"notification ownership only follows a committed head");
  assert!(a.session.unpublished_registry_reply(&four));
  assert_eq!(a.session.credit_ack_test_loans(&four,false),(true,true));
  if late{assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));}
  {let mut m=p.0.borrow_mut();m.words[0]=m.words[1];}
  p.clear();
  assert_eq!(a.publish_next(1),Ok(Transmit::Session(reply.0)));
  assert_eq!(p.take_tx(),reply.1);
  let Published::Data{remote_intent:id4,..}=reply.0 else{panic!()};
  credit_ack_complete(&mut a,&p,three,four,id3,id4);
 }}
}

#[test]
fn tx4_credit_ack_rejects_unspent_credit_other_transaction_and_published_reply(){
 for case in 0..3{
  let txn:u16=if case==1{7}else{4};
  let(mut s,three,four,id3)=credit_ack_prefix(false);
  if case==1{s.credit_ack_test_transaction(&four,u16::from(txn));}
  if case==0{assert_eq!(s.credit_ack_test_loans(&four,true),(false,false));}
  let mut expected_reply=None;
  if case==2{
   assert_eq!(publish(&mut s).unwrap().0,Published::IntentRequestAck{granted:true});
   let reply=publish(&mut s).unwrap();
   assert!(s.reply_fully_published(&four));
   expected_reply=Some(reply);
   let id=s.grant_available_ids().into_iter().flatten().next().unwrap();
   let mut resume=Vec::new();for value in [7u32,0,0xdead0000,0,0]{resume.extend(value.to_le_bytes());}
   assert_eq!(s.ingest(1,&crate::data(id,&packet(7,0xdead0000,0x4000,false,&resume))),Ok(Event::CreditReceived));
   assert_eq!(s.ingest(1,&crate::control(7,2,108)),Ok(Event::ReceiveIntentRequest{granted:false}));
   assert_eq!(publish(&mut s).unwrap().0,Published::ReceiveDone(id));
  }
  let(mut a,p)=attach(s,0);
  let mut ack=false;
  for _ in 0..8{
   let(first,extra)=a.publish_first_grant_turn(1).unwrap();
   assert_eq!(extra,0,"ineligible registry reply cannot borrow at the ordinary ACK entry");
   let wire=p.take_tx();
   assert_eq!(a.session.credit_ack_test_loans(&four,false).1,false,"registry loan remains unspent");
   if first==Transmit::Session(Published::IntentRequestAck{granted:true}){assert_eq!(wire,[8,0,1,0,1,0,0,0]);ack=true;break;}
   assert!(matches!(first,Transmit::Session(Published::ReceiveIntent(_))));
  }
  assert!(ack);
  if expected_reply.is_none(){
   let first=a.publish_next(1).unwrap();
   let wire=p.take_tx();
   let Transmit::Session(Published::Data{remote_intent,..})=first else{panic!("ordinary fallback")};
   assert_eq!(u16::from_le_bytes([wire[49],wire[50]]),u16::from(txn));
   expected_reply=Some((Published::Data{remote_intent,last_fragment:true},wire));
  }
  let Published::Data{remote_intent:id4,..}=expected_reply.unwrap().0 else{panic!()};
  credit_ack_complete(&mut a,&p,three,four,id3,id4);
 }
}
/* TX4_ACK_OUTCOME_BEGIN */
#[cfg(any(feature="sunfish-tx4-ack-outcome",tx4_ack_outcome_red,tx4_ack_outcome_parity))]
include!("sunfish_tx4_ack_outcome_cases.rs");
/* TX4_ACK_OUTCOME_END */
