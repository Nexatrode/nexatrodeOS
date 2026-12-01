static BETWEEN_CLOCK_CALLS:std::sync::atomic::AtomicU32=std::sync::atomic::AtomicU32::new(0);
// Real Session and checked Adapter/FIFO continuation. No handset timing model.
fn between_prefix(clock:bool,confirm:bool)->(core::Session,u32,core::RequestHandle,core::RequestHandle){
 let mut s=crate::session();s.register(1,crate::qcom_modem_services::Service::ServiceRegistry,crate::qcom_servreg::LOCAL_PORT).unwrap();s.prepare_service_available(1,crate::qcom_modem_services::Service::ServiceRegistry).unwrap();s.prepare_tftp_server(1,0x5000).unwrap();s.start_control(1).unwrap();
 let mut remote=crate::control(5,2,3);for id in [0x66u32,0x67,0x68]{remote.extend(4096u32.to_le_bytes());remote.extend(id.to_le_bytes());}s.ingest(1,&remote).unwrap();
 let hello=offer(&mut s);let mut body=Vec::new();for v in [2u32,0,0,0,0]{body.extend(v.to_le_bytes());}s.ingest(1,&crate::data(hello,&packet(2,0xfffffffe,0xfffffffe,false,&body))).unwrap();
 for _ in 0..32{let Some((e,_))=publish(&mut s)else{break;};if let Published::Data{remote_intent,..}=e{s.ingest(1,&crate::control(14,2,remote_intent)).unwrap();}}
 // The existing announcement-reuse exception is scoped to a published,
 // unreturned registry transaction 3. Retain that real owner as on handset.
 let old=offer(&mut s);let body=[0,3,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];
 let Event::Request(h)=s.ingest(1,&crate::data(old,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,false,&body))).unwrap()else{panic!("old request")};
 s.queue_reply(&h,core::Reply::Failure{error:3}).unwrap();
 for _ in 0..32{if publish(&mut s).is_some_and(|(e,_)|matches!(e,Published::Data{last_fragment:true,..})){break;}}
 assert!(s.reply_fully_published(&h));
 let id=offer(&mut s);let elf_id=offer(&mut s);fill(&mut s);
 if clock{s.set_registry_ack_clock(||{BETWEEN_CLOCK_CALLS.fetch_add(1,std::sync::atomic::Ordering::Relaxed);17});}
 let name=b"kernel/elf_loader";let mut q=vec![0,5,0,0x21,0];q.extend(((name.len()+3)as u16).to_le_bytes());q.push(1);q.extend((name.len()as u16).to_le_bytes());q.extend(name);
 let Event::Request(elf)=s.ingest(1,&crate::data(elf_id,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,confirm,&q))).unwrap()else{panic!("actual ELF request");};
 let answer=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:name,domain_offset:0});s.queue_reply(&elf,core::Reply::Success{optional_tlvs:answer.optional_tlvs()}).unwrap();
 assert!(s.elf_window_trace().unwrap().admitted.is_some());
 assert!(matches!(s.ingest(1,&crate::data(id,&announce())),Ok(Event::QrtrControl(_))));assert_eq!(s.ingest(1,&crate::control(7,2,52)),Ok(Event::ReceiveIntentRequest{granted:false}));(s,id,elf,h)
}

fn between_ownership(s:&core::Session,old:&core::RequestHandle,elf:&core::RequestHandle)->(usize,bool,bool,bool,bool,core::ReceiveSnapshot){
 (s.in_flight(),(s.unpublished_registry_reply(old)||s.reply_fully_published(old)),s.reply_fully_published(old),(s.unpublished_registry_reply(elf)||s.reply_fully_published(elf)),s.reply_fully_published(elf),s.receive_snapshot())
}
#[test]
fn between_replay_actual_elf_and_repeated_return_receive_stream(){
 for wrap in [0,0x3ff8]{for clock in [false,true]{for confirm in [false,true]{
  BETWEEN_CLOCK_CALLS.store(0,std::sync::atomic::Ordering::Relaxed);
  let(s,id,elf,old)=between_prefix(clock,confirm);let ownership_before=between_ownership(&s,&old,&elf);assert_eq!((ownership_before.0,ownership_before.1,ownership_before.2,ownership_before.3,ownership_before.4),(2,true,true,true,false));
  let(mut a,p)=attach(s,wrap);let mut all=Vec::new();let mut rx_results=Vec::new();let mut tx_results=Vec::new();
  for n in 0..10{
   let e=a.publish_next(1).unwrap();tx_results.push(e);assert_eq!(e,Transmit::Session(Published::ReceiveDone(id)),"cycle{n}");all.extend(p.take_tx());
   p.push(&crate::data(id,&announce()));let rx=a.poll_receive(1);assert!(rx.is_ok());rx_results.push(rx);
   #[cfg(feature="sunfish-elf-between-writers")]{let t=a.elf_between_trace().expect("queued ELF scope");assert_eq!(t.rx_count,n+1);let r=t.rx[n as usize];assert_eq!((r.ordinal,r.pass,r.head[1],r.head[5]),(n+1,t.last_pass,id,4));assert!(!t.finished);}
  }
  let mut found=false;
  for _ in 0..48{let e=a.publish_next(1).unwrap();tx_results.push(e);let published=a.session.reply_fully_published(&elf);all.extend(p.take_tx());if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));let rx=a.poll_receive(1);assert!(rx.is_ok());rx_results.push(rx);}if published{found=true;break;}}
  assert!(found,"ELF publishes through normal arbitration");
  #[cfg(feature="sunfish-elf-between-writers")]{let t=a.elf_between_trace().unwrap();assert!(t.finished&&!t.invalidated&&!t.failed&&!t.overflow);assert_eq!(t.rx_count,10+u32::from(confirm));assert!(t.writer_count>=11);assert_eq!(t.writer_count,t.last_pass);assert_eq!(t.lost_passes,0);let last=t.writers.iter().filter(|r|r.pass!=0).last().unwrap();assert_eq!((last.command,last.kind,last.transaction,last.result),(9,4,5,1));}
  // Release the original GLINK owner and return the two published reply credits.
  p.push(&crate::control(14,2,0x66));let rx=a.poll_receive(1);assert!(matches!(rx,Ok(Receive::Session(Event::ReplyRxDone(h)))if h==old));rx_results.push(rx);
  for expected in [old,elf]{if !a.session.unpublished_registry_reply(&expected)&&!a.session.reply_fully_published(&expected){continue;}let free=a.session.grant_available_ids().into_iter().flatten().next().unwrap();let mut body=Vec::new();for v in [7u32,0,9,0,0]{body.extend(v.to_le_bytes());}p.push(&crate::data(free,&packet(7,9,crate::qcom_servreg::LOCAL_PORT,false,&body)));let rx=a.poll_receive(1);assert!(matches!(rx,Ok(Receive::Session(Event::ReplyQrtrResume(h)))if h==expected),"{rx:?}");rx_results.push(rx);}
  let mut terminal_idle=false;
  for _ in 0..64{let before=p.0.borrow().words;let e=a.publish_next(1).unwrap();tx_results.push(e);let b=p.take_tx();all.extend(b);if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));let rx=a.poll_receive(1);assert!(rx.is_ok());rx_results.push(rx);}let after=p.0.borrow().words;if matches!(e,Transmit::Idle)&&before==after{terminal_idle=true;break;}}
  assert!(terminal_idle,"budget exhaustion is not successful quiescence");let words=p.0.borrow().words;assert_eq!(words[0],words[1]);assert_eq!(words[2],words[3]);let ownership_after=between_ownership(&a.session,&old,&elf);assert_eq!((ownership_after.0,ownership_after.1,ownership_after.3),(0,false,false));
  println!("BETWEEN_REPLAY wrap={wrap} clock={clock} confirm={confirm} calls={} terminal_idle={terminal_idle} ownership_before={ownership_before:?} ownership_after={ownership_after:?} tx_results={tx_results:?} rx_results={rx_results:?} wire={all:?} io={:?} words={words:?}",BETWEEN_CLOCK_CALLS.load(std::sync::atomic::Ordering::Relaxed),p.log());
 }}}
}
#[test]
fn between_replay_absent_scope_keeps_ordinary_path(){
 BETWEEN_CLOCK_CALLS.store(0,std::sync::atomic::Ordering::Relaxed);let(s,_)=prefix(false,false,false);let ownership_before=(s.in_flight(),s.receive_snapshot());let(mut a,p)=attach(s,0);let mut tx_results=Vec::new();let rx_results:Vec<Result<Receive,Error>>=Vec::new();let mut wire=Vec::new();let mut terminal_idle=false;
 for _ in 0..64{let e=a.publish_next(1).unwrap();tx_results.push(e);wire.extend(p.take_tx());if matches!(e,Transmit::Idle){terminal_idle=true;break;}}
 assert!(terminal_idle);let words=p.0.borrow().words;assert_eq!(words[0],words[1]);assert_eq!(words[2],words[3]);let ownership_after=(a.session.in_flight(),a.session.receive_snapshot());assert_eq!(ownership_before.0,ownership_after.0);
 #[cfg(feature="sunfish-elf-between-writers")]assert!(a.elf_between_trace().is_none());
 println!("BETWEEN_ABSENT calls={} terminal_idle={terminal_idle} ownership_before={ownership_before:?} ownership_after={ownership_after:?} tx_results={tx_results:?} rx_results={rx_results:?} wire={wire:?} io={:?} words={words:?}",BETWEEN_CLOCK_CALLS.load(std::sync::atomic::Ordering::Relaxed),p.log());
}

#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_state_getter_has_no_clock_or_transport_observation(){let(mut s,_,_,_old)=between_prefix(false,false);s.set_registry_ack_clock(||panic!("pure getter must not call a clock"));let a=s.elf_between_state().expect("admitted ELF state");assert_eq!(a.1,0);assert!(!a.2&&!a.3);assert!(a.4.is_none());let b=s.elf_between_state().unwrap();assert_eq!(a.0,b.0);}

#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_failed_tail_cannot_invent_consumption_and_reset_is_checked(){
 for fault in ["tail","read_rx"]{let(s,id,_,_old)=between_prefix(false,false);let(mut a,p)=attach(s,0x3ff8);a.publish_next(1).unwrap();p.take_tx();p.push(&crate::data(id,&announce()));p.0.borrow_mut().fail=Some(fault);assert!(a.poll_receive(1).is_err());assert_eq!(a.elf_between_trace().unwrap().rx_count,0);let saved=a.elf_between_trace().unwrap().clone();assert!(a.reset_after_transport_reset(1).is_err());assert_eq!(a.elf_between_trace(),Some(&saved));{let mut m=p.0.borrow_mut();m.fail=None;m.words[0]=m.words[1];m.words[2]=m.words[3];m.observation.generation=2;}a.reset_after_transport_reset(2).unwrap();assert!(a.elf_between_trace().is_none());}
}
#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_uncertain_publication_is_partial_and_cannot_replay(){
 let(s,_,_,_old)=between_prefix(false,false);let(mut a,p)=attach(s,0);a.publish_next(1).unwrap();p.take_tx();p.0.borrow_mut().fail=Some("write_tx");assert!(a.publish_next(1).is_err());let t=a.elf_between_trace().unwrap();assert!(t.failed&&!t.finished);assert_eq!((t.writer_count,t.last_pass),(1,1));p.clear();assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert!(!p.log().iter().any(|op|matches!(op,Op::Write(..))));
}
#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_scope_never_rebinds_another_owner_or_duplicates_completed_pass(){
 let(s,_,_,_old)=between_prefix(false,false);let(mut a,_)=attach(s,0);a.publish_next(1).unwrap();let t=a.elf_between_trace().unwrap().clone();a.sync_between(false);assert_eq!(a.elf_between_trace(),Some(&t));let(s,_,_,_old)=between_prefix(false,false);a.session=s;a.sync_between(false);assert!(a.elf_between_trace().unwrap().invalidated);assert_eq!(a.elf_between_trace().unwrap().writer_count,t.writer_count);
}
#[cfg(feature="sunfish-elf-between-writers")]
pub(super)fn between_prefix_for_observer()->(core::Session,u32,core::RequestHandle){let(s,id,h,_)=between_prefix(false,false);(s,id,h)}

#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_rejected_entries_cannot_arm_or_change_healthy_scope(){
 let(s,_,_,_old)=between_prefix(false,false);let(mut a,p)=attach(s,0);assert_eq!(a.publish_next(0),Err(Error::StaleGeneration));assert!(a.elf_between_trace().is_none());assert!(p.log().is_empty());a.publish_next(1).unwrap();let saved=a.elf_between_trace().unwrap().clone();p.clear();assert_eq!(a.publish_next(0),Err(Error::StaleGeneration));assert_eq!(a.elf_between_trace(),Some(&saved));a.suspend();assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert_eq!(a.elf_between_trace(),Some(&saved));assert!(p.log().is_empty());
}
#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_confirmed_consume_survives_notification_failure(){
 let(s,_,_,_old)=between_prefix(false,false);let(mut a,p)=attach(s,0);a.sync_between(false);p.push(&crate::control(13,0,0));p.0.borrow_mut().fail=Some("notify");assert!(a.poll_receive(1).is_err());assert_eq!(p.0.borrow().words[2],8);let t=a.elf_between_trace().unwrap();assert_eq!(t.rx_count,1);assert_eq!((t.rx[0].position,t.rx[0].head[0]),(0,13));assert!(t.failed);
}
#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_blocked_then_retry_records_both_real_passes(){
 let(s,id,_,_old)=between_prefix(false,false);let(mut a,p)=attach(s,0);let mut remaining=FIFO_BYTES-TX_RESERVE;while remaining!=0{let n=remaining.min(core::MAX_TX_RECORD_BYTES)/8*8;assert!(a.ring.write_checked(&vec![0;n],0,false).unwrap());remaining-=n;}assert!(matches!(a.publish_next(1).unwrap(),Transmit::Blocked{..}));let t=a.elf_between_trace().unwrap();assert_eq!((t.writer_count,t.last_pass,t.writers[0].result),(1,1,2));assert!(!t.failed);p.take_tx();assert_eq!(a.publish_next(1).unwrap(),Transmit::Session(Published::IntentRequestAck{granted:false}));let t=a.elf_between_trace().unwrap();assert_eq!((t.writer_count,t.last_pass,t.writers[1].command,t.writers[1].result),(2,2,8,1));let _=id;
}
#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_changed_copy_and_failed_ingest_never_create_consumed_rows(){
 for changed in [false,true]{let(s,id,_,_old)=between_prefix(false,false);let(mut a,p)=attach(s,0);a.publish_next(1).unwrap();p.take_tx();p.push(&crate::data(if changed{id}else{u32::MAX},&announce()));p.0.borrow_mut().mutate_rx=changed;assert!(a.poll_receive(1).is_err());assert_eq!(a.elf_between_trace().unwrap().rx_count,0);assert_eq!(p.0.borrow().words[2],0);}
}
#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_cached_logical_delivery_does_not_invent_a_physical_consume(){
 let(s,_,_,_)=between_prefix(false,false);let(mut a,p)=attach(s,0);a.sync_between(false);let mut cached=crate::control(5,2,1);cached.extend(4096u32.to_le_bytes());cached.extend(0x99u32.to_le_bytes());boot::between_queue_cached(&mut a,&cached);p.clear();let rx=a.poll_receive(1);assert!(rx.is_ok());assert_eq!(a.elf_between_trace().unwrap().rx_count,0);assert!(!p.log().iter().any(|op|matches!(op,Op::ReadRx(..)|Op::Tail(_))));
}
#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_deferred_delivery_is_not_a_second_tail_commit(){
 let(mut s,_,elf,old)=between_prefix(false,false);let ids:Vec<_>=s.grant_available_ids().into_iter().flatten().collect();assert!(ids.len()>=4);
 let request=|id,txn:u8,peer|{let body=[0,txn,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];crate::data(id,&packet(1,peer,crate::qcom_servreg::LOCAL_PORT,false,&body))};
 for(i,txn)in[6u8,7].into_iter().enumerate(){assert!(matches!(s.ingest(1,&request(ids[i],txn,11+i as u32)),Ok(Event::Request(_))));}assert_eq!(s.in_flight(),4);
 let(mut a,p)=attach(s,0);p.push(&request(ids[2],8,13));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::RequestDeferred)));assert_eq!(a.elf_between_trace().unwrap().rx_count,1);
 p.push(&crate::control(14,2,0x66));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(old))));
 let before=a.elf_between_trace().unwrap().rx_count;let tail=p.0.borrow().words[2];p.clear();let rx=a.poll_receive(1).unwrap();let Receive::Session(Event::Request(h))=rx else{panic!("{rx:?}")};assert_eq!(a.session.request_qmi(&h).unwrap().0.transaction,8);assert_eq!(a.elf_between_trace().unwrap().rx_count,before);assert_eq!(p.0.borrow().words[2],tail);assert!(!p.log().iter().any(|op|matches!(op,Op::ReadRx(..)|Op::Tail(_))));assert!(a.session.unpublished_registry_reply(&elf));
}
#[cfg(feature="sunfish-elf-between-writers")]
#[test]
fn between_post_store_validation_failure_is_not_a_confirmed_consume(){
 let(s,_,_,_)=between_prefix(false,false);let(mut a,p)=attach(s,0);a.sync_between(false);p.push(&crate::control(13,0,0));{let mut m=p.0.borrow_mut();let mut observation=m.observation;observation.generation=2;m.late_barrier_observation=Some((Barrier::Complete,1,observation));}assert!(a.poll_receive(1).is_err());assert_eq!(p.0.borrow().words[2],8);assert_eq!(a.elf_between_trace().unwrap().rx_count,0);
}
