/* ELF_SECOND_BEGIN */
trait MissingSecondGrant { fn enable_elf_second_grant_return(&mut self) {} }
impl MissingSecondGrant for core::Session {}
fn second_grant_prefix(wrap:u32,enabled:bool)->(Adapter<Fake>,Fake,core::RequestHandle,u32){
 let(mut s,id,elf,_,_)=own_two_predecessors();s.enable_elf_own_return_turn();s.enable_elf_normal_announcement_return();if enabled{s.enable_elf_second_grant_return();}let(mut a,p)=attach(s,wrap);
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(id)));assert_eq!(p.take_tx(),crate::control(6,1,id));
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveIntent(_))));let ad=p.take_tx();assert_eq!(ad[0],5);let fresh=word(&ad,12);
 p.push(&crate::data(fresh,&announce()));assert!(matches!(a.poll_receive(1),Ok(Receive::Session(Event::QrtrControl(_)))));
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:true}));assert_eq!(p.take_tx(),crate::control(8,1,1));
 p.push(&crate::control(7,2,564));assert_eq!(a.poll_receive(1).unwrap(),Receive::Session(Event::ReceiveIntentRequest{granted:false}));
 // Preserve the existing post-ACK yield. One ordinary reusable return consumes it.
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(fresh)));assert_eq!(p.take_tx(),crate::control(14,1,fresh));
 p.push(&crate::data(fresh,&announce()));assert!(matches!(a.poll_receive(1),Ok(Receive::Session(Event::QrtrControl(_)))));
 (a,p,elf,fresh)
}
#[test]
fn elf_second_grant_return_reclaims_only_one_later_announcement(){
 for wrap in[0,0x3ff8]{let(mut a,p,elf,fresh)=second_grant_prefix(wrap,true);
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(fresh)));
 assert_eq!(p.take_tx(),crate::control(6,1,fresh),"second denied grant must get one normal return, rather than six reuse cycles");
 assert!(a.session.unpublished_registry_reply(&elf));assert_eq!(a.session.in_flight(),3);
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveIntent(_))));let ad=p.take_tx();assert_eq!(ad[0],5);let third=word(&ad,12);
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:true}));assert_eq!(p.take_tx(),crate::control(8,1,1));
 p.push(&crate::control(7,2,108));assert!(a.poll_receive(1).is_ok());p.push(&crate::data(third,&announce()));assert!(a.poll_receive(1).is_ok());
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(third)));assert_eq!(p.take_tx(),crate::control(14,1,third),"never lend a third normal return");
 p.push(&crate::data(third,&announce()));assert!(a.poll_receive(1).is_ok());
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(third)));assert_eq!(p.take_tx(),crate::control(14,1,third),"eligible third return remains reusable after postACKyield");assert_eq!(a.elf_normal_announcement_trace().unwrap().attempts,2);assert!(a.session.unpublished_registry_reply(&elf));assert_eq!(a.session.in_flight(),3);

 }
}

#[test]
fn elf_second_grant_return_disabled_retains_one_use_policy(){let(mut a,p,_,fresh)=second_grant_prefix(0,false);a.publish_next(1).unwrap();assert_eq!(p.take_tx(),crate::control(14,1,fresh));}
#[test]
fn elf_second_grant_return_blocked_attempt_stays_spent(){
 let(mut a,p,elf,fresh)=second_grant_prefix(0,true);let mut left=FIFO_BYTES-TX_RESERVE;
 while left!=0{let n=left.min(core::MAX_TX_RECORD_BYTES)/8*8;assert!(a.ring.write_checked(&vec![0;n],0,false).unwrap());left-=n;}
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Blocked{..}));assert_eq!(a.elf_normal_announcement_trace().unwrap().attempts,2);assert_eq!(a.elf_normal_announcement_trace().unwrap().result,2);p.take_tx();
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:false}));assert_eq!(p.take_tx(),crate::control(8,1,0));
 p.push(&crate::control(7,2,564));assert!(a.poll_receive(1).is_ok());a.publish_next(1).unwrap();assert_eq!(p.take_tx(),crate::control(14,1,fresh));
 p.push(&crate::data(fresh,&announce()));assert!(a.poll_receive(1).is_ok());a.publish_next(1).unwrap();assert_eq!(p.take_tx(),crate::control(14,1,fresh));assert!(a.session.unpublished_registry_reply(&elf));
}
#[test]
fn elf_second_grant_return_faults_quarantine(){
 for mode in 0..3{let(mut a,p,elf,_)=second_grant_prefix(0,true);match mode{0=>p.0.borrow_mut().fail=Some("write_tx"),1=>p.0.borrow_mut().revoke_after_write=true,_=>p.0.borrow_mut().panic_on_notify=true}
 if mode==2{assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||a.publish_next(1))).is_err());}else{assert!(a.publish_next(1).is_err());}
 assert_eq!(a.elf_normal_announcement_trace().unwrap().attempts,2);assert!(a.session.unpublished_registry_reply(&elf));p.clear();assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert!(p.log().is_empty());}
}
#[test]
fn elf_second_grant_return_visible_and_late_rx_preserve_boundaries(){
 for wrap in[0,0x3ff8]{for late in[false,true]{let(mut a,p,elf,fresh)=second_grant_prefix(wrap,true);
 if late{p.0.borrow_mut().append_notification_on_write=true;}else{p.push(&crate::control(13,0,0));p.push(&crate::control(13,0,0));assert_eq!(a.poll_receive(1).unwrap(),Receive::ReadNotification);}
 let tail=p.0.borrow().words[2];assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(fresh)));assert_eq!(p.take_tx(),crate::control(6,1,fresh));assert_eq!(p.0.borrow().words[2],tail);assert_ne!(p.0.borrow().words[2],p.0.borrow().words[3]);assert_eq!(a.poll_receive(1).unwrap(),Receive::ReadNotification);assert_eq!(p.0.borrow().words[2],p.0.borrow().words[3]);assert!(a.session.unpublished_registry_reply(&elf));}}
}
#[test]
fn elf_second_grant_return_prewrite_fault_and_generation(){
 for fault in[false,true]{let(mut a,p,_,_)=second_grant_prefix(0,true);let before=*a.elf_normal_announcement_trace().unwrap();p.clear();if fault{p.0.borrow_mut().fail=Some("observe");assert!(a.publish_next(1).is_err());}else{assert_eq!(a.publish_next(0),Err(Error::StaleGeneration));assert!(p.log().is_empty());}assert_eq!(a.elf_normal_announcement_trace(),Some(&before));}
}
#[test]
fn elf_second_grant_return_success_prerequisites_and_reset(){core::elf_second_grant::guard_matrix(||{let(s,id,_,_,_)=own_two_predecessors();(s,id)});}
#[test]
fn elf_second_grant_return_blocked_first_never_arms(){
 let(mut s,id,_,_,_)=own_two_predecessors();s.enable_elf_normal_announcement_return();s.enable_elf_second_grant_return();let(mut a,p)=attach(s,0);let mut left=FIFO_BYTES-TX_RESERVE;
 while left!=0{let n=left.min(core::MAX_TX_RECORD_BYTES)/8*8;assert!(a.ring.write_checked(&vec![0;n],0,false).unwrap());left-=n;}
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Blocked{..}));p.take_tx();assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:false}));p.take_tx();
 p.push(&crate::control(7,2,564));assert!(a.poll_receive(1).is_ok());a.publish_next(1).unwrap();assert_eq!(p.take_tx(),crate::control(14,1,id));p.push(&crate::data(id,&announce()));assert!(a.poll_receive(1).is_ok());a.publish_next(1).unwrap();assert_eq!(p.take_tx(),crate::control(14,1,id));assert_eq!(a.elf_normal_announcement_trace().unwrap().attempts,1);
}

#[test]
fn elf_second_grant_return_complete_checked_streams(){
 for wrap in[0,0x3ff8]{for confirm in[false,true]{for clock in[false,true]{for enabled in[false,true]{
  let expected=own_expected_reply(clock,confirm);let(mut s,_,elf,older)=normal_two_prefix(clock,confirm);s.enable_elf_normal_announcement_return();if enabled{s.enable_elf_second_grant_return();}let original=s.elf_own_return_trace().unwrap().intent;let(mut a,p)=attach(s,wrap);
  let(mut rx,mut wire,mut records)=(Vec::new(),Vec::new(),Vec::new());let(mut offered,mut available)=(None,None);let(mut acked,mut announced,mut own)=(0,0,0);let(mut actual,mut idle)=(None,false);
  for _ in 0..256{let e=a.publish_next(1).unwrap();let b=p.take_tx();let qt=if b.first()==Some(&9){word(&b,20)}else{u32::MAX};let txn=if qt==1&&b.len()>=53{u16::from_le_bytes([b[49],b[50]])}else{u16::MAX};
   if b.first()==Some(&5){offered=Some(word(&b,12));}if matches!(e,Transmit::Session(Published::IntentRequestAck{granted:true})){acked+=1;available=offered;}
   if b.first()==Some(&6)&&word(&b,4)==original{own+=1;}assert!(!(b.first()==Some(&14)&&word(&b,4)==original));
   if !b.is_empty(){records.push((b[0],word(&b,4),qt,txn));}if txn==5{actual=Some(b[16..16+word(&b,8)as usize].to_vec());assert!(a.session.reply_fully_published(&elf));assert_eq!(a.session.in_flight(),3);}
   wire.extend(b);
   if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));let got=a.poll_receive(1);if txn==5{assert_eq!(got,Ok(Receive::Session(Event::ReplyRxDone(elf))));}else{assert!(got.is_ok());}rx.push(got);}
   if acked==1{acked=2;p.push(&crate::control(7,2,564));let got=a.poll_receive(1);assert_eq!(got,Ok(Receive::Session(Event::ReceiveIntentRequest{granted:false})));rx.push(got);}
   if announced<7&&available.is_some_and(|id|a.session.grant_available_ids().into_iter().flatten().any(|live|live==id)){let id=available.unwrap();p.push(&crate::data(id,&announce()));let got=a.poll_receive(1);assert!(got.is_ok());rx.push(got);announced+=1;}
   if matches!(e,Transmit::Idle){idle=true;break;}
  }
  assert!(idle);assert_eq!(actual,Some(expected));assert_eq!(announced,7);let t=*a.elf_normal_announcement_trace().unwrap();assert_eq!(t.attempts,if enabled{2}else{1});assert_eq!(t.result,1);
  let elf_at=records.iter().position(|(c,_,k,t)|*c==9&&*k==1&&*t==5).unwrap();if confirm{assert!(records.iter().position(|(c,_,k,_)|*c==9&&*k==7).unwrap()<elf_at);}
  assert_eq!(a.session.in_flight(),2);for(h,id)in older.iter().zip([0x66,0x67]){assert!(a.session.reply_fully_published(h));p.push(&crate::control(14,2,id));let receipt=a.poll_receive(1);assert_eq!(receipt,Ok(Receive::Session(Event::ReplyRxDone(*h))));rx.push(receipt);}
  idle=false;
  for _ in 0..64{let e=a.publish_next(1).unwrap();let b=p.take_tx();if b.first()==Some(&6)&&word(&b,4)==original{own+=1;}assert!(!(b.first()==Some(&14)&&word(&b,4)==original));if !b.is_empty(){let qt=if b[0]==9{word(&b,20)}else{u32::MAX};let txn=if qt==1&&b.len()>=53{u16::from_le_bytes([b[49],b[50]])}else{u16::MAX};records.push((b[0],word(&b,4),qt,txn));}wire.extend(b);if let Transmit::Session(Published::Data{remote_intent,..})=e{p.push(&crate::control(14,2,remote_intent));let got=a.poll_receive(1);assert!(got.is_ok());rx.push(got);}if matches!(e,Transmit::Idle){idle=true;break;}}
  assert!(idle,"final drain must observe Idle, not exhaust its budget");assert_eq!(own,1,"exactly one original ordinary return across both drains");
  assert_eq!(a.session.in_flight(),0);let words=p.0.borrow().words;assert_eq!(words[0],words[1]);assert_eq!(words[2],words[3]);println!("SECOND_EXCHANGE wrap={wrap} confirm={confirm} clock={clock} enabled={enabled} records={records:?} elf_at={elf_at} wire={wire:?} io={:?} rx={rx:?} words={words:?} idle={idle} in_flight=0",p.log());
 }}}}
}

#[test]
fn elf_second_grant_return_after_own_completion_matches_capture(){
 for wrap in[0,0x3ff8]{let(mut s,id,elf,older)=normal_two_prefix(false,true);s.enable_elf_normal_announcement_return();s.enable_elf_second_grant_return();let original=s.elf_own_return_trace().unwrap().intent;let(mut a,p)=attach(s,wrap);let mut wire=Vec::new();let mut rx=Vec::new();
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(id)));let b=p.take_tx();assert_eq!(b,crate::control(6,1,id));wire.extend(b);
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveIntent(_))));let ad=p.take_tx();assert_eq!(ad[0],5);let fresh=word(&ad,12);wire.extend(ad);
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:true}));let b=p.take_tx();assert_eq!(b,crate::control(8,1,1));wire.extend(b);
 // A real credit DATA provides the ordinary fairness boundary, without editing
 // internal selector state. This is not a reconstruction of every boot packet.
 let credit=a.publish_next(1).unwrap();let b=p.take_tx();assert_eq!(b[0],9);assert_eq!(word(&b,20),7);let Transmit::Session(Published::Data{remote_intent,..})=credit else{panic!("credit")};wire.extend(b);p.push(&crate::control(14,2,remote_intent));let done=a.poll_receive(1);assert_eq!(done,Ok(Receive::Session(Event::TransmitDone)));rx.push(done);
 let own=a.publish_next(1).unwrap();let b=p.take_tx();assert_eq!(own,Transmit::Session(Published::ReceiveDone(original)));assert_eq!(b,crate::control(6,1,original));wire.extend(b);
 assert!(a.session.offer_receive(1).is_err(),"renewed physical pressure must remain full");
 p.push(&crate::control(7,2,564));let event=a.poll_receive(1);assert_eq!(event,Ok(Receive::Session(Event::ReceiveIntentRequest{granted:false})));rx.push(event);p.push(&crate::data(fresh,&announce()));let event=a.poll_receive(1);assert!(event.is_ok());rx.push(event);
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(fresh)));let b=p.take_tx();assert_eq!(b,crate::control(6,1,fresh));wire.extend(b);assert_eq!(a.elf_normal_announcement_trace().unwrap().attempts,2);assert!(a.session.unpublished_registry_reply(&elf));assert!(older.iter().all(|h|a.session.reply_fully_published(h)));assert_eq!(a.session.in_flight(),3);
 println!("SECOND_OWN_PREFIX wrap={wrap} original={original} wire={wire:?} rx={rx:?} io={:?}",p.log());
 }
}
/* ELF_SECOND_END */
