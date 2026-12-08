fn own_expected_reply(clock:bool,confirm:bool)->Vec<u8>{
 let(mut s,_,_,_)=between_prefix(clock,confirm);
 for _ in 0..64{let Some((e,b))=publish(&mut s)else{continue;};if b[0]==9&&word(&b,20)==1&&u16::from_le_bytes([b[49],b[50]])==5{return b[16..16+word(&b,8)as usize].to_vec();}if let Published::Data{remote_intent,last_fragment:true}=e{s.ingest(1,&crate::control(14,2,remote_intent)).unwrap();}}
 panic!("disabled baseline must publish exact ELF reply");
}
// Actual Core + checked FIFO, explicit config differs from disabled legacy paths.
#[test]
fn elf_own_return_precedes_lower_announcement_without_retiring_reply(){
 for wrap in [0,0x3ff8]{for confirm in [false,true]{for clock in[false,true]{
  let(mut s,id,elf,old)=between_prefix(clock,confirm);s.enable_elf_own_return_turn();let(mut a,p)=attach(s,wrap);
  let before=between_ownership(&a.session,&old,&elf);assert_eq!(before.0,2);
  let first=a.publish_next(1).unwrap();let wire=p.take_tx();
  assert!(matches!(first,Transmit::Session(Published::ReceiveDone(i))if i!=id),"exact ELF own return must precede lower announcement; got{first:?}");
  assert_eq!(wire[0],6);let t=*a.elf_own_return_trace().unwrap();assert_eq!(word(&wire,4),t.intent);assert_eq!((t.attempts,t.committed,t.result),(1,1,1));
  assert_eq!(a.session.in_flight(),2);assert!(a.session.unpublished_registry_reply(&elf));assert!(a.session.reply_fully_published(&old));
 }}}
}
#[test]
fn elf_own_return_disabled_keeps_announcement_choice(){let(s,id,_,_)=between_prefix(false,false);let(mut a,p)=attach(s,0);assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(id)));assert_eq!(p.take_tx()[0],14);assert!(!a.elf_own_return_enabled());assert!(a.elf_own_return_trace().is_none());}
#[test]
fn elf_own_return_complete_checked_exchange_keeps_grant_and_credit_order(){
 for wrap in [0,0x3ff8]{for confirm in [false,true]{for clock in[false,true]{
  let expected_reply=own_expected_reply(clock,confirm);let(mut s,id,elf,old)=between_prefix(clock,confirm);s.enable_elf_own_return_turn();let(mut a,p)=attach(s,wrap);let mut got_reply=None;let mut txs=Vec::new();let mut rxs=Vec::new();let mut bytes=Vec::new();let mut committed=Vec::new();let mut announced=0;let mut target_seen=false;let mut idle=false;
  for _ in 0..80{
   let e=a.publish_next(1).unwrap();let b=p.take_tx();if !b.is_empty(){let kind=if b[0]==9{word(&b,20)}else{u32::MAX};let txn=if kind==1&&b.len()>=53{u16::from_le_bytes([b[49],b[50]])}else{u16::MAX};if kind==1&&txn==5{got_reply=Some(b[16..16+word(&b,8)as usize].to_vec());}committed.push((b[0],word(&b,4),kind,txn));}bytes.extend(b);txs.push(e);
   if a.session.reply_fully_published(&elf){target_seen=true;}
   if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));let rx=a.poll_receive(1);assert!(rx.is_ok());rxs.push(rx);}
   if matches!(e,Transmit::Session(Published::ReceiveDone(i))if i==id)&&announced<7{p.push(&crate::data(id,&announce()));let rx=a.poll_receive(1);assert!(rx.is_ok());rxs.push(rx);announced+=1;}
   if matches!(e,Transmit::Idle){idle=true;break;}
  }
  assert!(idle&&target_seen);assert_eq!(got_reply.as_ref(),Some(&expected_reply),"byte-identical full QRTR/QMI reply against disabled baseline");assert_eq!(announced,7);let trace=*a.elf_own_return_trace().unwrap();assert_eq!(committed[0],(6,trace.intent,u32::MAX,u16::MAX));
  let elf_at=committed.iter().position(|(cmd,_,kind,txn)|*cmd==9&&*kind==1&&*txn==5).unwrap();let ad=committed.iter().position(|(c,..)|*c==5).unwrap();let ack=committed.iter().position(|(c,..)|*c==8).unwrap();assert!(ad<ack,"advertisement must precede its ACK");assert!(elf_at<ad,"existing ELF ready loan must precede fresh AD");if confirm{let credit=committed.iter().position(|(c,_,kind,_)|*c==9&&*kind==7).unwrap();assert!(credit<elf_at);}
  // The exact old response remains owned until its own real GLINK completion.
  assert!(a.session.reply_fully_published(&old));p.push(&crate::control(14,2,0x66));let rx=a.poll_receive(1);assert!(matches!(rx,Ok(Receive::Session(Event::ReplyRxDone(h)))if h==old));rxs.push(rx);
  for h in[old,elf]{if a.session.unpublished_registry_reply(&h)||a.session.reply_fully_published(&h){let free=a.session.grant_available_ids().into_iter().flatten().next().unwrap();let mut body=Vec::new();for v in[7u32,0,9,0,0]{body.extend(v.to_le_bytes());}p.push(&crate::data(free,&packet(7,9,crate::qcom_servreg::LOCAL_PORT,false,&body)));let rx=a.poll_receive(1);assert!(matches!(rx,Ok(Receive::Session(Event::ReplyQrtrResume(got)))if got==h));rxs.push(rx);}}
  idle=false;for _ in 0..64{let e=a.publish_next(1).unwrap();bytes.extend(p.take_tx());txs.push(e);if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));let rx=a.poll_receive(1);assert!(rx.is_ok());rxs.push(rx);}if matches!(e,Transmit::Idle){idle=true;break;}}
  assert!(idle);let words=p.0.borrow().words;assert_eq!(words[0],words[1]);assert_eq!(words[2],words[3]);assert_eq!(a.session.in_flight(),0);assert_eq!(*a.elf_own_return_trace().unwrap(),trace);
  println!("ELF_OWN_EXCHANGE wrap={wrap} confirm={confirm} clock={clock} trace={trace:?} txs={txs:?} rxs={rxs:?} bytes={bytes:?} io={:?} words={words:?} terminal_idle={idle} in_flight={}",p.log(),a.session.in_flight());
 }}}
}
#[test]
fn elf_own_return_already_reusable_positive_ack_keeps_its_turn(){let(mut s,id,_,_)=between_prefix(false,false);assert_eq!(publish(&mut s).unwrap().0,Published::ReceiveDone(id));s.enable_elf_own_return_turn();let(mut a,p)=attach(s,0);assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:true}));assert_eq!(p.take_tx(),[8,0,1,0,1,0,0,0]);assert_eq!(a.elf_own_return_trace().unwrap().attempts,0);}
#[test]
fn elf_own_return_wouldblock_spends_only_the_loan_and_keeps_normal_fallback(){let(mut s,id,elf,_)=between_prefix(false,false);s.enable_elf_own_return_turn();let(mut a,p)=attach(s,0);let mut left=FIFO_BYTES-TX_RESERVE;while left!=0{let n=left.min(core::MAX_TX_RECORD_BYTES)/8*8;assert!(a.ring.write_checked(&vec![0;n],0,false).unwrap());left-=n;}assert!(matches!(a.publish_next(1).unwrap(),Transmit::Blocked{..}));let t=*a.elf_own_return_trace().unwrap();assert_eq!((t.attempts,t.committed,t.result),(1,0,2));assert!(a.session.unpublished_registry_reply(&elf));p.take_tx();let cursor=p.0.borrow().words[2];let(mut baseline,_,_,_)=between_prefix(false,false);let expected=publish(&mut baseline).unwrap();assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(expected.0));assert_eq!(p.take_tx(),expected.1);assert_eq!(p.0.borrow().words[2],cursor);assert!(a.session.unpublished_registry_reply(&elf));assert_eq!(a.session.in_flight(),2);assert_eq!(a.elf_own_return_trace().unwrap().attempts,1);
 let mut ordinary_own_return=false;let mut actual_elf=None;for _ in 0..32{let e=a.publish_next(1).unwrap();let b=p.take_tx();ordinary_own_return|=matches!(e,Transmit::Session(Published::ReceiveDone(i))if i==t.intent);if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{if a.session.reply_fully_published(&elf){assert_eq!(&b[16..16+word(&b,8)as usize],own_expected_reply(false,false).as_slice());actual_elf=Some(remote_intent);break;}p.push(&crate::control(14,2,remote_intent));assert!(a.poll_receive(1).is_ok());}}
 let remote=actual_elf.expect("spent loan must retain ordinary complete publication fallback");for _ in 0..32{if ordinary_own_return{break;}let e=a.publish_next(1).unwrap();p.take_tx();ordinary_own_return|=matches!(e,Transmit::Session(Published::ReceiveDone(i))if i==t.intent);}assert!(ordinary_own_return,"ordinary return remains reachable after fallback publication");p.push(&crate::control(14,2,remote));assert_eq!(a.poll_receive(1).unwrap(),Receive::Session(Event::ReplyRxDone(elf)));assert_eq!(a.session.in_flight(),1);let end=a.elf_own_return_trace().unwrap();assert_eq!((end.intent,end.attempts,end.committed,end.result),(t.intent,1,0,2));assert!(end.gates[4]>=1,"spent one-shot remains vetoed");let _=id;}
#[test]
fn elf_own_return_uncertainty_and_unwind_never_retry_the_consumed_loan(){for unwind in[false,true]{let(mut s,_,elf,_)=between_prefix(false,false);s.enable_elf_own_return_turn();let(mut a,p)=attach(s,0);if unwind{p.0.borrow_mut().panic_on_notify=true;assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||a.publish_next(1))).is_err());}else{p.0.borrow_mut().fail=Some("write_tx");assert!(a.publish_next(1).is_err());}let t=*a.elf_own_return_trace().unwrap();assert_eq!((t.attempts,t.committed),(1,0));assert_eq!(t.result,if unwind{0}else{3});assert!(a.session.unpublished_registry_reply(&elf));p.clear();assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert!(p.log().is_empty());}}
#[test]
fn elf_own_return_guard_pressure_and_scope_matrix(){core::Session::test_elf_own_guards(||between_prefix(false,false));}
#[test]
fn elf_own_return_owner_opt_in_is_explicit_and_has_no_io(){let(p,mut o)=crate::owner();p.clear();assert!(!o.elf_own_return_enabled());o.enable_elf_own_return_turn();assert!(o.elf_own_return_enabled());assert!(o.elf_own_return_trace().is_none());assert!(p.log().is_empty());}
#[test]
fn elf_own_return_wrong_generation_and_post_write_fault_preserve_boundaries(){
 let(mut s,_,_,_)=between_prefix(false,false);s.enable_elf_own_return_turn();let(mut a,p)=attach(s,0);assert_eq!(a.publish_next(0),Err(Error::StaleGeneration));assert_eq!(a.elf_own_return_trace().unwrap().attempts,0);assert!(p.log().is_empty());p.0.borrow_mut().revoke_after_write=true;assert!(a.publish_next(1).is_err());let t=*a.elf_own_return_trace().unwrap();assert_eq!((t.attempts,t.committed,t.result),(1,0,3));assert!(!p.log().iter().any(|op|matches!(op,Op::Head(_))));p.clear();assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert!(p.log().is_empty());
}
// Both earlier registry replies retain real private-spare tickets and buffers.
fn own_prefix_config(priors:u8,announcement:bool,enabled:bool)->(core::Session,u32,core::RequestHandle,Vec<core::RequestHandle>){
 let mut s=crate::session();s.register(1,crate::qcom_modem_services::Service::ServiceRegistry,crate::qcom_servreg::LOCAL_PORT).unwrap();s.prepare_service_available(1,crate::qcom_modem_services::Service::ServiceRegistry).unwrap();s.start_control(1).unwrap();let mut remote=crate::control(5,2,3);for id in[0x66u32,0x67,0x68]{remote.extend(4096u32.to_le_bytes());remote.extend(id.to_le_bytes());}s.ingest(1,&remote).unwrap();let hello=offer(&mut s);let mut body=Vec::new();for v in[2u32,0,0,0,0]{body.extend(v.to_le_bytes());}s.ingest(1,&crate::data(hello,&packet(2,0xfffffffe,0xfffffffe,false,&body))).unwrap();for _ in 0..32{let Some((e,_))=publish(&mut s)else{break;};if let Published::Data{remote_intent,..}=e{s.ingest(1,&crate::control(14,2,remote_intent)).unwrap();}}
 let mut older=Vec::new();for txn in 3u8..3+priors{let id=offer(&mut s);let q=[0,txn,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];let Event::Request(h)=s.ingest(1,&crate::data(id,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,false,&q))).unwrap()else{panic!("prior")};s.queue_reply(&h,core::Reply::Failure{error:3}).unwrap();for _ in 0..32{publish(&mut s);if s.reply_fully_published(&h){break;}}assert!(s.reply_fully_published(&h));older.push(h);}
 let id=offer(&mut s);let qid=offer(&mut s);fill(&mut s);let name=b"kernel/elf_loader";let mut q=vec![0,5,0,0x21,0,20,0,1,17,0];q.extend(name);let Event::Request(elf)=s.ingest(1,&crate::data(qid,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,false,&q))).unwrap()else{panic!("ELF")};let answer=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:name,domain_offset:0});if enabled{s.enable_elf_own_return_turn();}let reply=core::Reply::Success{optional_tlvs:answer.optional_tlvs()};if priors==2{s.queue_elf_third_reply(&elf,reply).unwrap();}else{s.queue_reply(&elf,reply).unwrap();}if announcement{s.ingest(1,&crate::data(id,&announce())).unwrap();}assert_eq!(s.ingest(1,&crate::control(7,2,52)),Ok(Event::ReceiveIntentRequest{granted:false}));(s,id,elf,older)
}
fn own_two_predecessors()->(core::Session,u32,core::RequestHandle,core::RequestHandle,core::RequestHandle){let(s,id,elf,older)=own_prefix_config(2,true,false);(s,id,elf,older[0],older[1])}
#[test]
fn elf_own_return_two_live_predecessors_fill_spares_and_keep_old_choice(){
 for wrap in[0,0x3ff8]{let(mut s,id,elf,old3,old4)=own_two_predecessors();s.enable_elf_own_return_turn();let(mut a,p)=attach(s,wrap);let(s,_,_,_,_)=own_two_predecessors();let(mut baseline,q)=attach(s,wrap);assert_eq!(a.publish_next(1),baseline.publish_next(1));assert_eq!(p.take_tx(),q.take_tx());assert_eq!(p.log(),q.log());let t=a.elf_own_return_trace().unwrap();assert_eq!(t.attempts,0);assert_eq!(t.gates[5],1);assert!(a.session.reply_fully_published(&old3)&&a.session.reply_fully_published(&old4));assert!(a.session.unpublished_registry_reply(&elf));assert_eq!(a.session.in_flight(),3);let _=id;}
}

#[test]
fn elf_own_return_no_control_denial_keeps_exact_negative_ack(){
 for wrap in[0,0x3ff8]{let(s,_,elf,old)=own_prefix_config(1,false,true);let(mut a,p)=attach(s,wrap);let(s,_,_,_)=own_prefix_config(1,false,false);let(mut b,q)=attach(s,wrap);let ordinary=b.publish_next(1).unwrap();assert_eq!(ordinary,Transmit::Session(Published::IntentRequestAck{granted:false}));assert_eq!(a.publish_next(1).unwrap(),ordinary);assert_eq!(p.take_tx(),q.take_tx());assert_eq!(p.log(),q.log());assert_eq!(a.elf_own_return_trace().unwrap().attempts,0);assert!(a.session.unpublished_registry_reply(&elf));assert!(a.session.reply_fully_published(&old[0]));assert_eq!(a.session.in_flight(),2);}
}
#[test]
fn elf_own_return_status_binds_at_admission_before_writer_or_checked_error(){
 let(s,_,_,_)=own_prefix_config(1,true,true);let t=*s.elf_own_return_trace().expect("successful opted-in admission must bind status before scheduler entry");assert_eq!((t.attempts,t.committed,t.result),(0,0,0));assert_eq!(t.gates,[0;8]);let(mut a,p)=attach(s,0);p.0.borrow_mut().fail=Some("observe");assert!(a.publish_next(1).is_err());assert_eq!(a.elf_own_return_trace(),Some(&t));
 let(mut s,_,_,_)=own_prefix_config(1,true,false);assert!(s.elf_own_return_trace().is_none());s.enable_elf_own_return_turn();assert!(s.elf_own_return_trace().is_some());
}
#[test]
fn elf_own_return_enabled_unread_and_late_rx_preserve_cursor_and_checks(){
 for wrap in[0,0x3ff8]{for late in[false,true]{let(mut s,_,elf,old)=between_prefix(false,false);s.enable_elf_own_return_turn();let(mut a,p)=attach(s,wrap);let start=p.0.borrow().words[2];if late{p.0.borrow_mut().append_notification_on_write=true;}else{p.push(&crate::control(13,0,0));p.push(&crate::control(13,0,0));assert_eq!(a.poll_receive(1).unwrap(),Receive::ReadNotification);}let before=p.0.borrow().words[2];let e=a.publish_next(1).unwrap();let bytes=p.take_tx();assert_eq!(bytes[0],6);assert!(matches!(e,Transmit::Session(Published::ReceiveDone(i))if i==a.elf_own_return_trace().unwrap().intent));assert_eq!(p.0.borrow().words[2],before,"writer must not consume unread RX");assert_ne!(p.0.borrow().words[2],p.0.borrow().words[3]);assert_eq!(a.poll_receive(1).unwrap(),Receive::ReadNotification);assert_eq!(p.0.borrow().words[2],p.0.borrow().words[3]);assert!(a.session.unpublished_registry_reply(&elf));assert!(a.session.reply_fully_published(&old));assert_eq!(a.session.in_flight(),2);assert!(p.log().iter().any(|op|matches!(op,Op::ReadTx(..))));let _=start;}}
}
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
include!("sunfish_elf_domain_lifecycle_cases.rs");
/* ELF_DOMAIN_PHASES_END */
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
include!("sunfish_elf_admission_lifecycle_cases.rs");
/* ELF_ADMISSION_DOMAIN_END */
