// Missing feature uses a test-only no-op so RED exercises old wire behavior.
trait MissingNormalAnnouncement { fn enable_elf_normal_announcement_return(&mut self) {} }
impl MissingNormalAnnouncement for core::Session {}
#[test]
fn elf_normal_announcement_returns_selected_control_without_private_spare(){
 for wrap in[0,0x3ff8]{let(mut s,id,elf,old3,old4)=own_two_predecessors();s.enable_elf_own_return_turn();s.enable_elf_normal_announcement_return();let(mut a,p)=attach(s,wrap);
  assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(id)));
  assert_eq!(p.take_tx(),crate::control(6,1,id),"one normal announcement RX_DONE must free fresh backing instead of renewing reuse");
  assert!(a.session.unpublished_registry_reply(&elf));assert!(a.session.reply_fully_published(&old3)&&a.session.reply_fully_published(&old4));assert_eq!(a.session.in_flight(),3);
 }
}
#[test]
fn elf_normal_announcement_fresh_ad_precedes_ack_and_retires_old_id(){
 let(mut s,id,elf,_,_)=own_two_predecessors();s.enable_elf_own_return_turn();s.enable_elf_normal_announcement_return();let(mut a,p)=attach(s,0);
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(i))if i==id));assert_eq!(p.take_tx()[0],6);
 let mut committed=Vec::new();for _ in 0..24{let e=a.publish_next(1).unwrap();let b=p.take_tx();if !b.is_empty(){committed.push((b[0],word(&b,4)));}if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));assert!(a.poll_receive(1).is_ok());}if matches!(e,Transmit::Idle){break;}}
 let ad=committed.iter().position(|(c,_)|*c==5).unwrap();let ack=committed.iter().position(|(c,_)|*c==8).unwrap();assert!(ad<ack);assert!(a.session.reply_fully_published(&elf)||a.session.in_flight()<3);assert!(!a.session.grant_available_ids().into_iter().flatten().any(|got|got==id));
 let t=a.elf_normal_announcement_trace().unwrap();assert_eq!((t.control,t.attempts,t.committed,t.result),(id,1,1,1));
 println!("ELF_NORMAL_GRANT {committed:?}");
}
#[test]
fn elf_normal_announcement_blocked_once_falls_back_to_reuse(){
 let(mut s,id,elf,_,_)=own_two_predecessors();s.enable_elf_own_return_turn();s.enable_elf_normal_announcement_return();let(mut a,p)=attach(s,0);let mut left=FIFO_BYTES-TX_RESERVE;
 while left!=0{let n=left.min(core::MAX_TX_RECORD_BYTES)/8*8;assert!(a.ring.write_checked(&vec![0;n],0,false).unwrap());left-=n;}
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Blocked{..}));let t=*a.elf_normal_announcement_trace().unwrap();assert_eq!((t.control,t.attempts,t.committed,t.result),(id,1,0,2));assert!(a.session.unpublished_registry_reply(&elf));p.take_tx();assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:false}));assert_eq!(p.take_tx(),crate::control(8,1,0),"blocked denial-return preserves negative ACK next");assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(id)));assert_eq!(p.take_tx(),crate::control(14,1,id));assert_eq!(a.elf_normal_announcement_trace(),Some(&t));assert_eq!(a.session.in_flight(),3);
}
#[test]
fn elf_normal_announcement_faults_quarantine_without_a_second_return(){
 for mode in 0..3{let(mut s,_,elf,_,_)=own_two_predecessors();s.enable_elf_own_return_turn();s.enable_elf_normal_announcement_return();let(mut a,p)=attach(s,0);
  match mode{0=>p.0.borrow_mut().fail=Some("write_tx"),1=>p.0.borrow_mut().revoke_after_write=true,_=>p.0.borrow_mut().panic_on_notify=true}
  if mode==2{assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||a.publish_next(1))).is_err());}else{assert!(a.publish_next(1).is_err());}
  let t=*a.elf_normal_announcement_trace().unwrap();assert_eq!((t.attempts,t.committed,t.result),(1,0,if mode==2{0}else{3}));assert!(a.session.unpublished_registry_reply(&elf));assert_eq!(a.session.in_flight(),3);p.clear();assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert!(p.log().is_empty());
 }
}
#[test]
fn elf_normal_announcement_unread_and_late_rx_keep_checked_boundaries(){
 for wrap in[0,0x3ff8]{for late in[false,true]{let(mut s,id,elf,_,_)=own_two_predecessors();s.enable_elf_own_return_turn();s.enable_elf_normal_announcement_return();let(mut a,p)=attach(s,wrap);if late{p.0.borrow_mut().append_notification_on_write=true;}else{p.push(&crate::control(13,0,0));p.push(&crate::control(13,0,0));assert_eq!(a.poll_receive(1).unwrap(),Receive::ReadNotification);}
  let tail=p.0.borrow().words[2];assert!(matches!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(i))if i==id));assert_eq!(p.take_tx()[0],6);assert_eq!(p.0.borrow().words[2],tail);assert_ne!(p.0.borrow().words[2],p.0.borrow().words[3]);assert_eq!(a.poll_receive(1).unwrap(),Receive::ReadNotification);assert_eq!(p.0.borrow().words[2],p.0.borrow().words[3]);assert!(a.session.unpublished_registry_reply(&elf));assert!(p.log().iter().any(|op|matches!(op,Op::ReadTx(..))));
 }}
}
#[test]
fn elf_normal_announcement_stale_generation_and_prewrite_fault_never_spend(){
 for fault in[false,true]{let(mut s,_,_,_,_)=own_two_predecessors();s.enable_elf_normal_announcement_return();let(mut a,p)=attach(s,0);if fault{p.0.borrow_mut().fail=Some("observe");assert!(a.publish_next(1).is_err());}else{assert_eq!(a.publish_next(0),Err(Error::StaleGeneration));assert!(p.log().is_empty());}assert!(a.elf_normal_announcement_trace().is_none());}
}
#[test]
fn elf_normal_announcement_control_identity_retires_after_normal_return(){
 let(mut s,id,_,_,_)=own_two_predecessors();s.enable_elf_normal_announcement_return();let(mut a,p)=attach(s,0);a.publish_next(1).unwrap();assert_eq!(p.take_tx()[0],6);p.push(&crate::data(id,&announce()));assert!(a.poll_receive(1).is_err(),"a non-reused retired physical intent cannot accept another packet");p.clear();assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert!(p.log().is_empty());
}

fn normal_two_prefix(clock:bool,confirm:bool)->(core::Session,u32,core::RequestHandle,Vec<core::RequestHandle>){
 let priors=2u8;let announcement=true;let enabled=true;let mut s=crate::session();s.register(1,crate::qcom_modem_services::Service::ServiceRegistry,crate::qcom_servreg::LOCAL_PORT).unwrap();s.prepare_service_available(1,crate::qcom_modem_services::Service::ServiceRegistry).unwrap();s.start_control(1).unwrap();let mut remote=crate::control(5,2,3);for id in[0x66u32,0x67,0x68]{remote.extend(4096u32.to_le_bytes());remote.extend(id.to_le_bytes());}s.ingest(1,&remote).unwrap();let hello=offer(&mut s);let mut body=Vec::new();for v in[2u32,0,0,0,0]{body.extend(v.to_le_bytes());}s.ingest(1,&crate::data(hello,&packet(2,0xfffffffe,0xfffffffe,false,&body))).unwrap();for _ in 0..32{let Some((e,_))=publish(&mut s)else{break;};if let Published::Data{remote_intent,..}=e{s.ingest(1,&crate::control(14,2,remote_intent)).unwrap();}}
 let mut older=Vec::new();for txn in 3u8..3+priors{let id=offer(&mut s);let q=[0,txn,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];let Event::Request(h)=s.ingest(1,&crate::data(id,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,false,&q))).unwrap()else{panic!("prior")};s.queue_reply(&h,core::Reply::Failure{error:3}).unwrap();for _ in 0..32{publish(&mut s);if s.reply_fully_published(&h){break;}}assert!(s.reply_fully_published(&h));older.push(h);}
 let id=offer(&mut s);let qid=offer(&mut s);fill(&mut s);if clock{s.set_registry_ack_clock(||{BETWEEN_CLOCK_CALLS.fetch_add(1,std::sync::atomic::Ordering::Relaxed);17});}let name=b"kernel/elf_loader";let mut q=vec![0,5,0,0x21,0,20,0,1,17,0];q.extend(name);let Event::Request(elf)=s.ingest(1,&crate::data(qid,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,confirm,&q))).unwrap()else{panic!("ELF")};let answer=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:name,domain_offset:0});if enabled{s.enable_elf_own_return_turn();}let reply=core::Reply::Success{optional_tlvs:answer.optional_tlvs()};if priors==2{s.queue_elf_third_reply(&elf,reply).unwrap();}else{s.queue_reply(&elf,reply).unwrap();}if announcement{s.ingest(1,&crate::data(id,&announce())).unwrap();}assert_eq!(s.ingest(1,&crate::control(7,2,52)),Ok(Event::ReceiveIntentRequest{granted:false}));(s,id,elf,older)
}
#[test]
fn elf_normal_announcement_complete_checked_streams(){
 for wrap in[0,0x3ff8]{for confirm in[false,true]{for clock in[false,true]{for early in[false,true]{
  let expected=own_expected_reply(clock,confirm);let(mut s,id,elf,older)=normal_two_prefix(clock,confirm);s.enable_elf_normal_announcement_return();let(mut a,p)=attach(s,wrap);let mut txs=Vec::new();let mut rxs=Vec::new();let mut bytes=Vec::new();let mut records=Vec::new();let mut granted=None;let mut offered=None;let mut announced=0;let mut idle=false;let mut published=false;let mut actual=None;let original=a.elf_own_return_trace().unwrap().intent;let mut own_returns=0;
  for _ in 0..128{
   let e=a.publish_next(1).unwrap();let b=p.take_tx();let kind=if b.first()==Some(&9){word(&b,20)}else{u32::MAX};let txn=if kind==1&&b.len()>=53{u16::from_le_bytes([b[49],b[50]])}else{u16::MAX};
   if b.first()==Some(&5){offered=Some(word(&b,12));}if matches!(e,Transmit::Session(Published::IntentRequestAck{granted:true})){granted=offered;}
   if !b.is_empty(){records.push((b[0],word(&b,4),kind,txn));}if txn==5{actual=Some(b[16..16+word(&b,8)as usize].to_vec());published=true;}
   if b.first()==Some(&6)&&word(&b,4)==original{own_returns+=1;}assert!(!(b.first()==Some(&14)&&word(&b,4)==original),"ELF request needs ordinary completion, not reusable credit");
   bytes.extend(b);txs.push(e);
   if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{if txn==5{assert!(a.session.reply_fully_published(&elf));assert_eq!(a.session.in_flight(),3);}p.push(&crate::control(14,2,remote_intent));let rx=a.poll_receive(1);if txn==5{assert_eq!(rx,Ok(Receive::Session(Event::ReplyRxDone(elf))),"outgoing reply completion must match exact ELF owner");}else{assert!(rx.is_ok());}rxs.push(rx);}
   if announced<7&&granted.is_some()&&(early||published){let live=granted.unwrap();let is_ready=a.session.grant_available_ids().into_iter().flatten().any(|x|x==live);if is_ready{p.push(&crate::data(live,&announce()));let rx=a.poll_receive(1);assert!(rx.is_ok());rxs.push(rx);announced+=1;}}
   if matches!(e,Transmit::Idle){idle=true;break;}
  }
  assert!(idle&&published);assert_eq!(actual.as_ref(),Some(&expected));assert_eq!(announced,7);assert_eq!(records[0],(6,id,u32::MAX,u16::MAX));let ad=records.iter().position(|(c,..)|*c==5).unwrap();let ack=records.iter().position(|(c,..)|*c==8).unwrap();assert!(ad<ack);let elf_at=records.iter().position(|(c,_,k,t)|*c==9&&*k==1&&*t==5).unwrap();if confirm{let credit=records.iter().position(|(c,_,k,_)|*c==9&&*k==7).unwrap();assert!(credit<elf_at);}
  assert_eq!(a.session.in_flight(),2,"published predecessors stay owned until their matching completions");for (h,remote)in older.iter().zip([0x66,0x67]){assert!(a.session.reply_fully_published(h));p.push(&crate::control(14,2,remote));let rx=a.poll_receive(1);assert!(matches!(rx,Ok(Receive::Session(Event::ReplyRxDone(got)))if got==*h));rxs.push(rx);}
  idle=false;for _ in 0..128{let e=a.publish_next(1).unwrap();let b=p.take_tx();if b.first()==Some(&6)&&word(&b,4)==original{own_returns+=1;}assert!(!(b.first()==Some(&14)&&word(&b,4)==original));bytes.extend(b);txs.push(e);if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));let rx=a.poll_receive(1);assert!(rx.is_ok());rxs.push(rx);}if matches!(e,Transmit::Idle){idle=true;break;}}
  assert!(idle);assert_eq!(own_returns,1,"original incoming ELF buffer must receive exactly one real ordinary RX_DONE across both drains");assert_eq!(a.session.in_flight(),0);assert!(!a.session.unpublished_registry_reply(&elf)&&!a.session.reply_fully_published(&elf));let words=p.0.borrow().words;assert_eq!(words[0],words[1]);assert_eq!(words[2],words[3]);let t=*a.elf_normal_announcement_trace().unwrap();assert_eq!((t.attempts,t.committed,t.result),(1,1,1));assert!(t.own_done,"status must reflect the actual original request RX_DONE");
  println!("ELF_NORMAL_EXCHANGE wrap={wrap} confirm={confirm} clock={clock} early={early} trace={t:?} records={records:?} txs={txs:?} rxs={rxs:?} bytes={bytes:?} io={:?} words={words:?} terminal_idle={idle} in_flight={}",p.log(),a.session.in_flight());
 }}}}
}
#[test]
fn elf_normal_announcement_live_scope_and_pressure_guards(){core::elf_normal_announcement::guard_matrix(||{let(s,id,_,_,_)=own_two_predecessors();(s,id)});}
#[test]
fn elf_normal_announcement_owner_opt_in_has_no_io(){let(p,mut o)=crate::owner();p.clear();assert!(!o.elf_normal_announcement_enabled());o.enable_elf_normal_announcement_return();assert!(o.elf_normal_announcement_enabled());assert!(o.elf_normal_announcement_trace().is_none());assert!(p.log().is_empty());}
#[test]
fn elf_normal_announcement_second_grant_and_fresh_rx_keep_existing_order(){
 let(mut s,id,elf,_,_)=own_two_predecessors();s.enable_elf_normal_announcement_return();let(mut a,p)=attach(s,0);
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(i))if i==id));assert_eq!(p.take_tx()[0],6);
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveIntent(_))));let ad=p.take_tx();assert_eq!(ad[0],5);let fresh=word(&ad,12);assert_ne!(fresh,id);
 p.push(&crate::data(fresh,&announce()));assert!(matches!(a.poll_receive(1),Ok(Receive::Session(Event::QrtrControl(_)))));
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:true}));assert_eq!(p.take_tx(),crate::control(8,1,1));
 p.push(&crate::control(7,2,108));assert_eq!(a.poll_receive(1).unwrap(),Receive::Session(Event::ReceiveIntentRequest{granted:false}));
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(i))if i==fresh));assert_eq!(p.take_tx(),crate::control(14,1,fresh),"second grant uses unchanged reuse policy; no second normal loan");assert!(a.session.unpublished_registry_reply(&elf));let t=a.elf_normal_announcement_trace().unwrap();assert_eq!((t.control,t.attempts,t.committed,t.result),(id,1,1,1));
}
#[test]
fn elf_normal_announcement_blocked_attempt_cannot_reborrow_on_a_new_denial(){
 let(mut s,id,elf,_,_)=own_two_predecessors();s.enable_elf_own_return_turn();s.enable_elf_normal_announcement_return();let(mut a,p)=attach(s,0);let mut left=FIFO_BYTES-TX_RESERVE;
 while left!=0{let n=left.min(core::MAX_TX_RECORD_BYTES)/8*8;assert!(a.ring.write_checked(&vec![0;n],0,false).unwrap());left-=n;}
 assert!(matches!(a.publish_next(1).unwrap(),Transmit::Blocked{..}));let trace=*a.elf_normal_announcement_trace().unwrap();assert_eq!((trace.attempts,trace.committed,trace.result),(1,0,2));p.take_tx();
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:false}));assert_eq!(p.take_tx(),crate::control(8,1,0));
 p.push(&crate::control(7,2,52));assert_eq!(a.poll_receive(1).unwrap(),Receive::Session(Event::ReceiveIntentRequest{granted:false}));
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(id)));assert_eq!(p.take_tx(),crate::control(14,1,id),"spent normal-return latch must survive another actual denied grant");assert_eq!(a.elf_normal_announcement_trace(),Some(&trace));assert!(a.session.unpublished_registry_reply(&elf));assert_eq!(a.session.in_flight(),3);
 p.push(&crate::data(id,&announce()));assert!(matches!(a.poll_receive(1),Ok(Receive::Session(Event::QrtrControl(_)))));
 assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(id)));assert_eq!(p.take_tx(),crate::control(14,1,id),"after reusable consumption revokes the grant and clears ACK yield, the normal loan stays spent");assert_eq!(a.elf_normal_announcement_trace(),Some(&trace));
}
#[test]
fn elf_normal_announcement_fresh_ack_contract_already_exists_without_feature(){
 let(mut s,id,_,_)=own_prefix_config(2,false,false);let mut body=Vec::new();for v in[6u32,0,0x999,0,0]{body.extend(v.to_le_bytes());}assert!(matches!(s.ingest(1,&crate::data(id,&packet(6,0xfffffffe,0xfffffffe,false,&body))),Ok(Event::QrtrControl(_))));let(mut a,p)=attach(s,0);
 assert!(!a.elf_normal_announcement_enabled());assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::ReceiveDone(id)));assert_eq!(p.take_tx(),crate::control(6,1,id));a.publish_next(1).unwrap();let ad=p.take_tx();assert_eq!(ad[0],5);let fresh=word(&ad,12);
 p.push(&crate::data(fresh,&announce()));assert!(matches!(a.poll_receive(1),Ok(Receive::Session(Event::QrtrControl(_)))));assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:true}));assert_eq!(p.take_tx(),crate::control(8,1,1),"fresh ACK acknowledges its completed advertisement even after peer use; reused backing follows separate revocation rules");assert!(a.elf_normal_announcement_trace().is_none());
}
#[test]
fn elf_normal_announcement_retirement_preserves_physical_return_without_duplicate_private_return(){
 for wrap in[0,0x3ff8]{for private in[false,true]{let(mut s,_,elf,older)=if private{let(s,id,elf,old)=between_prefix(false,false);(s,id,elf,vec![old])}else{own_prefix_config(2,false,true)};s.enable_elf_own_return_turn();s.enable_elf_normal_announcement_return();let original=s.elf_own_return_trace().unwrap().intent;let(mut a,p)=attach(s,wrap);let mut own=0;let mut target=false;let mut idle=false;
  for _ in 0..128{let e=a.publish_next(1).unwrap();let b=p.take_tx();if b.first()==Some(&6)&&word(&b,4)==original{own+=1;}if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{let exact=b.first()==Some(&9)&&word(&b,20)==1&&b.len()>=53&&u16::from_le_bytes([b[49],b[50]])==5;if exact{target=true;assert!(a.session.reply_fully_published(&elf));}p.push(&crate::control(14,2,remote_intent));let rx=a.poll_receive(1);if exact{assert_eq!(rx,Ok(Receive::Session(Event::ReplyRxDone(elf))));}else{assert!(rx.is_ok());}}if matches!(e,Transmit::Idle){idle=true;break;}}
  assert!(idle&&target);assert_eq!(own,1,"both physical pending and already-returned private owners need exactly one real wire return");assert!(a.elf_normal_announcement_trace().is_none());
  for(h,remote)in older.iter().zip([0x66,0x67]){assert!(a.session.reply_fully_published(h));p.push(&crate::control(14,2,remote));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(*h))));}
  idle=false;for _ in 0..128{let e=a.publish_next(1).unwrap();let b=p.take_tx();if b.first()==Some(&6)&&word(&b,4)==original{own+=1;}if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));assert!(a.poll_receive(1).is_ok());}if matches!(e,Transmit::Idle){idle=true;break;}}
  assert!(idle);assert_eq!(own,1);assert_eq!(a.session.in_flight(),0);let words=p.0.borrow().words;assert_eq!(words[0],words[1]);assert_eq!(words[2],words[3]);
 }}
}
/* ELF_SECOND_BEGIN */
#[cfg(feature="sunfish-elf-second-grant-return")]
include!("sunfish_elf_second_grant_cases.rs");
/* ELF_SECOND_END */
