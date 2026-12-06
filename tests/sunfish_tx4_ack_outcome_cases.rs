/* TX4_ACK_OUTCOME_BEGIN */
// Real protocol prefix and checked writer. Only the RED harness supplies no-observer fallback.
fn ack_outcome(s:&core::Session)->[u32;12]{
 #[cfg(feature="sunfish-tx4-ack-outcome")]{let t=s.registry_window_trace().target.unwrap().ack_followup;return [u32::from(t.started),u32::from(t.finished),u32::from(t.result),t.command.map_or(u32::MAX,u32::from),t.parameter,t.published_before.map_or(u32::MAX,u32::from),t.published_after.map_or(u32::MAX,u32::from),u32::from(t.rx_veto),t.fresh_rx.map_or(u32::MAX,|v|v.0),t.fresh_rx.map_or(u32::MAX,|v|v.1),t.work_before.unwrap_or(u32::MAX),t.work_after.unwrap_or(u32::MAX)];}
 #[cfg(not(feature="sunfish-tx4-ack-outcome"))]{let _=s;[0,0,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX]}
}
#[test]fn tx4_ack_outcome_committed_exact_reply_and_work_bracket_freeze(){
 for wrap in [0,0x3ff8]{for clock in [false,true]{let(mut e,_,_,_)=credit_ack_prefix(clock);let ack=publish(&mut e).unwrap();let reply=publish(&mut e).unwrap();let Published::Data{remote_intent:id4,..}=reply.0 else{panic!()};let(s,three,four,id3)=credit_ack_prefix(clock);let(mut a,p)=attach(s,wrap);a.arm_registry_work(four);assert_eq!(ack_outcome(&a.session)[0],0);assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(ack.0),1)));let mut bytes=ack.1;bytes.extend(reply.1);assert_eq!(p.take_tx(),bytes);assert_eq!(ack_outcome(&a.session),[1,1,5,9,id4,0,1,0,u32::MAX,u32::MAX,1,2]);let saved=ack_outcome(&a.session);credit_ack_complete(&mut a,&p,three,four,id3,id4);assert_eq!(ack_outcome(&a.session),saved);}}
}
#[test]fn tx4_ack_outcome_known_fresh_and_late_rx_keep_real_fallback(){
 fn during_data(m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){let at=m.words[3]as usize;for(i,b)in crate::control(13,0,0).into_iter().enumerate(){m.rx[(at+i)%FIFO_BYTES]=b;}m.words[3]=((at+8)%FIFO_BYTES)as u32;m.sample_counter_hook=None;}}
 for arrival in 0..3{let(mut e,_,_,_)=credit_ack_prefix(false);let ack=publish(&mut e).unwrap();let reply=publish(&mut e).unwrap();let(s,three,four,id3)=credit_ack_prefix(false);let(mut a,p)=attach(s,0);a.arm_registry_work(four);if arrival==0{p.0.borrow_mut().reuse_ack_late_rx=Some(crate::control(13,0,0));}else if arrival==1{p.0.borrow_mut().append_after_notify=Some(crate::control(13,0,0));}else{p.0.borrow_mut().sample_counter_hook=Some(during_data);}
 assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(ack.0),0)));assert_eq!(p.take_tx(),ack.1);assert!(a.session.unpublished_registry_reply(&four));let t=ack_outcome(&a.session);if arrival==0{assert_eq!(t[0],0,"known backlog never enters followup");}else{assert_eq!(&t[..2],&[1,1]);assert_eq!(t[6],0);assert_eq!(t[3],u32::MAX,"no committed header on veto");assert_eq!(t[2],1);assert_eq!(&t[7..],&[1,8,0,1,1],"entry and late DATA RX vetoes both recorded");}
 assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(reply.0),0)));assert_eq!(p.take_tx(),reply.1);let Published::Data{remote_intent:id4,..}=reply.0 else{panic!()};credit_ack_complete(&mut a,&p,three,four,id3,id4);if arrival!=0{assert_eq!(ack_outcome(&a.session),t,"normal fallback cannot overwrite one-shot outcome");}}
}
#[test]fn tx4_ack_outcome_backpressure_error_and_unwind_preserve_ownership(){
 fn fail_data(m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){m.fail=Some("write_tx");m.sample_counter_hook=None;}}
 fn panic_data(_m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){panic!("one-shot unwind");}}
 for mode in 0..3{let(s,_,four,_)=credit_ack_prefix(false);let(mut a,p)=attach(s,0);a.arm_registry_work(four);if mode==0{let mut n=FIFO_BYTES-(TX_RESERVE+8);while n!=0{let k=n.min(core::MAX_TX_RECORD_BYTES)/8*8;assert_eq!(a.ring.write_checked(&vec![0;k],0,false),Ok(true));n-=k;}p.clear();let _=a.publish_first_grant_turn(1).unwrap();let t=ack_outcome(&a.session);assert_eq!(&t[..3],&[1,1,4]);assert_eq!(&t[3..7],&[13,0,0,0]);}else{p.0.borrow_mut().sample_counter_hook=Some(if mode==1{fail_data}else{panic_data});if mode==1{assert!(a.publish_first_grant_turn(1).is_err());assert_eq!(&ack_outcome(&a.session)[..7],&[1,1,6,u32::MAX,u32::MAX,0,u32::MAX]);}else{assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||a.publish_first_grant_turn(1))).is_err());assert_eq!(&ack_outcome(&a.session)[..7],&[1,0,0,u32::MAX,u32::MAX,0,u32::MAX]);}p.0.borrow_mut().sample_counter_hook=None;p.clear();assert!(a.publish_next(1).is_err());assert!(!p.log().iter().any(|o|matches!(o,Op::Write(..))));}assert!(a.session.unpublished_registry_reply(&four));}
}
#[cfg(feature="sunfish-tx4-ack-outcome")]
#[test]fn tx4_ack_outcome_cpu_observers_reject_foreign_handles_and_never_sample_clocks(){
 let(mut s,three,four,_)=credit_ack_prefix(false);let(_,_,foreign,_)=credit_ack_prefix(false);assert_eq!(publish(&mut s).unwrap().0,Published::IntentRequestAck{granted:true});assert!(s.take_tx4_credit_ack_turn());s.set_registry_ack_clock(||panic!("observation must not sample clock"));
 s.begin_tx4_ack_outcome(Some(three),Some(0));s.begin_tx4_ack_outcome(Some(foreign),Some(0));assert_eq!(ack_outcome(&s)[0],0);s.begin_tx4_ack_outcome(Some(four),Some(0xf1234567));s.observe_tx4_ack_veto(Some((0x87654321,0x12345678)));s.end_tx4_ack_outcome(Some(four),1,None,u32::MAX,Some(0xf1234567));assert_eq!(ack_outcome(&s),[1,1,1,u32::MAX,u32::MAX,0,0,1,0x87654321,0x12345678,0xf1234567,0xf1234567]);s.end_tx4_ack_outcome(Some(four),5,Some(9),1,Some(2));assert_eq!(ack_outcome(&s)[2],1);s.reset_after_transport_reset(2).unwrap();s.begin_tx4_ack_outcome(Some(four),Some(0));assert!(s.registry_window_trace().target.is_none());
}

#[test]fn tx4_ack_outcome_complete_checked_streams(){
 fn during_data(m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){let at=m.words[3]as usize;for(i,b)in crate::control(13,0,0).into_iter().enumerate(){m.rx[(at+i)%FIFO_BYTES]=b;}m.words[3]=((at+8)%FIFO_BYTES)as u32;m.sample_counter_hook=None;}}
 for wrap in [0,0x3ff8]{for mode in 0..4{let(mut e,_,_,_)=credit_ack_prefix(false);let ack=publish(&mut e).unwrap();let reply=publish(&mut e).unwrap();let Published::Data{remote_intent:id4,..}=reply.0 else{panic!()};let(s,three,four,id3)=credit_ack_prefix(false);let(mut a,p)=attach(s,wrap);
 if mode==1{p.0.borrow_mut().append_after_notify=Some(crate::control(13,0,0));}else if mode==2{p.0.borrow_mut().sample_counter_hook=Some(during_data);}else if mode==3{let mut n=FIFO_BYTES-(TX_RESERVE+8);while n!=0{let k=n.min(core::MAX_TX_RECORD_BYTES)/8*8;assert_eq!(a.ring.write_checked(&vec![0;k],0,false),Ok(true));n-=k;}p.clear();}
 a.arm_registry_work(four);let _=a.publish_first_grant_turn(1).unwrap();let mut wire=p.take_tx();if mode==0{let mut want=ack.1;want.extend(reply.1.clone());assert_eq!(wire,want);}else{assert!(a.session.unpublished_registry_reply(&four));if mode==1||mode==2{assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));}else{let mut m=p.0.borrow_mut();m.words[0]=m.words[1];}/* TX4_VETO_FALLBACK_BEGIN */
#[cfg(any(feature="sunfish-tx4-veto-fallback",tx4_veto_fallback_parity))]
assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(reply.0),0)));
#[cfg(not(any(feature="sunfish-tx4-veto-fallback",tx4_veto_fallback_parity)))]
/* TX4_VETO_FALLBACK_END */
assert_eq!(a.publish_next(1),Ok(Transmit::Session(reply.0)));let bytes=p.take_tx();assert_eq!(bytes,reply.1);wire.extend(bytes);}
 credit_ack_complete(&mut a,&p,three,four,id3,id4);assert_eq!(a.session.in_flight(),0);println!("TX4_ACK_EXCHANGE wrap={wrap} mode={mode} wire={wire:?} io={:?} idle=true in_flight=0",p.log());}}
}

#[test]fn tx4_ack_outcome_cancelled_notification_records_exact_rx_veto(){
 fn during_notice(m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&13)){let at=m.words[3]as usize;for(i,b)in crate::control(13,0,0).into_iter().enumerate(){m.rx[(at+i)%FIFO_BYTES]=b;}m.words[3]=((at+8)%FIFO_BYTES)as u32;m.sample_counter_hook=None;}}
 for wrap in [0,0x3ff8]{let(s,_,four,_)=credit_ack_prefix(false);let(mut a,p)=attach(s,wrap);let mut n=FIFO_BYTES-(TX_RESERVE+8);while n!=0{let k=n.min(core::MAX_TX_RECORD_BYTES)/8*8;assert_eq!(a.ring.write_checked(&vec![0;k],0,false),Ok(true));n-=k;}p.clear();a.arm_registry_work(four);p.0.borrow_mut().sample_counter_hook=Some(during_notice);assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(Published::IntentRequestAck{granted:true}),0)));assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),1);assert!(a.ring.read_notification_end.is_none());assert!(a.session.unpublished_registry_reply(&four));assert_eq!(ack_outcome(&a.session),[1,1,3,u32::MAX,u32::MAX,0,0,1,8,0,1,1],"canceled notification is a known RX veto, not ordinary backpressure");}
}
/* TX4_VETO_FALLBACK_BEGIN */
#[cfg(any(feature="sunfish-tx4-veto-fallback",tx4_veto_fallback_red))]
#[test]fn tx4_veto_fallback_request120_matches_normal_publication_and_freezes(){
 for wrap in [0,0x3ff8]{let(s,three,four,id3)=credit_ack_prefix(false);let(mut a,p)=attach(s,wrap);a.arm_registry_work(four);p.0.borrow_mut().append_after_notify=Some(crate::control(7,2,120));
 assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(Published::IntentRequestAck{granted:true}),0)));assert_eq!(p.take_tx(),[8,0,1,0,1,0,0,0]);assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReceiveIntentRequest{granted:false})));
 let (tx,extra)=a.publish_first_grant_turn(1).unwrap();assert_eq!(extra,0);let Transmit::Session(Published::Data{remote_intent:id4,last_fragment:true})=tx else{panic!("normal reply")};let wire=p.take_tx();assert_eq!(word(&wire,8),224);assert_eq!(&wire[49..51],&4u16.to_le_bytes());
 #[cfg(feature="sunfish-tx4-veto-fallback")]{let f=&a.registry_control_work().unwrap().fallback;assert_eq!(f.calls,1);assert!(f.finished&&!f.active);let x=f.records[0].unwrap();assert_eq!((x.result,x.published_before,x.published_after),(5,Some(false),Some(true)));let h=x.header.unwrap();assert_eq!((h.command,h.parameter),(9,id4));assert_eq!(x.before.map(|v|v+1),x.after);assert_eq!(x.rx,Some((0,0)));assert_eq!((x.priority,x.grant),(Some(2),Some(1)));let saved=*f;assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:false})));assert_eq!(p.take_tx(),[8,0,1,0,0,0,0,0]);credit_ack_complete(&mut a,&p,three,four,id3,id4);assert_eq!(a.registry_control_work().unwrap().fallback,saved);}
 #[cfg(not(feature="sunfish-tx4-veto-fallback"))]{let _=(three,four,id3,id4);assert!(false,"normal fallback observation missing");}
 }}

#[cfg(feature="sunfish-tx4-veto-fallback")]
#[test]fn tx4_veto_fallback_backpressure_retains_first4_latest4_then_exact_commit(){
 for wrap in [0,0x3ff8]{let(s,three,four,id3)=credit_ack_prefix(false);let(mut a,p)=attach(s,wrap);a.arm_registry_work(four);p.0.borrow_mut().append_after_notify=Some(crate::control(13,0,0));a.publish_first_grant_turn(1).unwrap();p.take_tx();a.poll_receive(1).unwrap();
 let mut n=FIFO_BYTES-(TX_RESERVE+8);while n!=0{let k=n.min(core::MAX_TX_RECORD_BYTES)/8*8;assert_eq!(a.ring.write_checked(&vec![0;k],0,false),Ok(true));n-=k;}p.clear();
 let opening={let w=a.registry_control_work().unwrap();w.rx+w.tx};for _ in 0..12{p.push(&crate::control(13,0,0));assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));let(tx,_)=a.publish_first_grant_turn(1).unwrap();assert!(matches!(tx,Transmit::Blocked{..}));}
 let f=&a.registry_control_work().unwrap().fallback;assert_eq!((f.calls,f.omitted),(12,4));assert_eq!(f.records.map(|r|r.unwrap().before.unwrap()-opening),[1,3,4,5,10,11,12,13]);assert!(f.records.iter().all(Option::is_some));assert_eq!(f.records[0].unwrap().result,4);assert_eq!(f.records[0].unwrap().header.unwrap().command,13);assert!(f.records[1..].iter().all(|r|r.unwrap().header.is_none()));assert!(f.records.iter().all(|r|r.unwrap().published_after==Some(false)));assert!(!f.finished);
 {let mut m=p.0.borrow_mut();m.words[0]=m.words[1];}let(tx,_)=a.publish_first_grant_turn(1).unwrap();let Transmit::Session(Published::Data{remote_intent:id4,..})=tx else{panic!()};p.take_tx();let f=&a.registry_control_work().unwrap().fallback;assert_eq!((f.calls,f.omitted),(13,5));assert!(f.finished);assert_eq!(f.records[7].unwrap().header.unwrap().parameter,id4);assert_eq!(f.records[7].unwrap().published_after,Some(true));credit_ack_complete(&mut a,&p,three,four,id3,id4);
 }}
#[cfg(feature="sunfish-tx4-veto-fallback")]
#[test]fn tx4_veto_fallback_fault_and_unwind_never_claim_head_or_publication(){
 fn fail(m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){m.fail=Some("write_tx");m.sample_counter_hook=None;}}
 fn panic_data(_: &mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){panic!("fallback unwind");}}
 for unwind in [false,true]{let(s,_,four,_)=credit_ack_prefix(false);let(mut a,p)=attach(s,0);a.arm_registry_work(four);p.0.borrow_mut().append_after_notify=Some(crate::control(13,0,0));a.publish_first_grant_turn(1).unwrap();p.take_tx();a.poll_receive(1).unwrap();p.0.borrow_mut().sample_counter_hook=Some(if unwind{panic_data}else{fail});
 if unwind{assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||a.publish_first_grant_turn(1))).is_err());}else{assert!(a.publish_first_grant_turn(1).is_err());}
 let f=&a.registry_control_work().unwrap().fallback;assert_eq!(f.calls,1);assert_eq!(f.active,unwind);let x=f.records[0].unwrap();assert_eq!(x.result,if unwind{0}else{6});assert!(x.header.is_none()&&x.published_after.is_none()&&x.rx.is_none());assert!(a.session.unpublished_registry_reply(&four));p.0.borrow_mut().sample_counter_hook=None;p.clear();assert!(a.publish_next(1).is_err());assert!(!p.log().iter().any(|o|matches!(o,Op::Write(..))));
 }}
#[cfg(feature="sunfish-tx4-veto-fallback")]
#[test]fn tx4_veto_fallback_does_not_capture_without_exact_veto_or_after_reset(){
 let(s,_,four,_)=credit_ack_prefix(false);let(mut a,p)=attach(s,0);a.arm_registry_work(four);a.publish_first_grant_turn(1).unwrap();p.take_tx();let _=a.publish_first_grant_turn(1).unwrap();assert_eq!(a.registry_control_work().unwrap().fallback.calls,0);
 let(s,_,four,_)=credit_ack_prefix(false);let(_,_,foreign,_)=credit_ack_prefix(false);let(mut a,p)=attach(s,0);a.arm_registry_work(four);a.ring.control_work.as_mut().unwrap().handle=foreign;p.0.borrow_mut().append_after_notify=Some(crate::control(13,0,0));a.publish_first_grant_turn(1).unwrap();p.take_tx();a.poll_receive(1).unwrap();a.publish_first_grant_turn(1).unwrap();assert_eq!(a.registry_control_work().unwrap().fallback.calls,0);
 a.session.reset_after_transport_reset(2).unwrap();assert!(a.session.tx4_veto_fallback_state(four).is_none());
}
#[cfg(feature="sunfish-tx4-veto-fallback")]
#[test]fn tx4_veto_fallback_alternate_checked_publication_closes_without_inventing_call(){
 for bracketed in [false,true]{let(s,three,four,id3)=credit_ack_prefix(false);let(mut a,p)=attach(s,0);a.arm_registry_work(four);p.0.borrow_mut().append_after_notify=Some(crate::control(13,0,0));a.publish_first_grant_turn(1).unwrap();p.take_tx();a.poll_receive(1).unwrap();
 if bracketed{let mut n=FIFO_BYTES-(TX_RESERVE+8);while n!=0{let k=n.min(core::MAX_TX_RECORD_BYTES)/8*8;assert_eq!(a.ring.write_checked(&vec![0;k],0,false),Ok(true));n-=k;}p.clear();assert!(matches!(a.publish_first_grant_turn(1).unwrap().0,Transmit::Blocked{..}));let mut m=p.0.borrow_mut();m.words[0]=m.words[1];}
 let saved=a.registry_control_work().unwrap().fallback;let Transmit::Session(Published::Data{remote_intent:id4,..})=a.publish_next(1).unwrap()else{panic!("alternate writer")};p.take_tx();assert!(a.registry_control_work().unwrap().finished);let f=&a.registry_control_work().unwrap().fallback;assert!(f.finished,"exact successful publication closes window outside ordinary bracket");assert_eq!(f.calls,u32::from(bracketed));assert_eq!(f.records,saved.records,"no invented call/header or rewritten per-call publication");assert!(!f.active);credit_ack_complete(&mut a,&p,three,four,id3,id4);
 }}
/* TX4_VETO_FALLBACK_END */
/* TX4_ACK_OUTCOME_END */
/* TX4_RETURN_BURST_BEGIN */
#[cfg(any(feature="sunfish-tx4-return-burst",tx4_return_burst_red,tx4_return_burst_parity))]
include!("sunfish_tx4_return_burst_cases.rs");
/* TX4_RETURN_BURST_END */
