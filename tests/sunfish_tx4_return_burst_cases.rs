/* TX4_RETURN_BURST_BEGIN */
// Catch a missing bounded group: real receive returns, grant order, exact reply and ownership.
fn return_prefix(two:bool)->(Adapter<Fake>,Fake,core::RequestHandle,core::RequestHandle,u32,Vec<core::RequestHandle>){
 let(mut s,three,four,id3)=credit_ack_prefix(false);let ids:Vec<_>=s.grant_available_ids().into_iter().flatten().collect();let mut held=Vec::new();
 for i in 0..if two{2}else{1}{let q=[0,5+i as u8,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];let Event::Request(h)=s.ingest(1,&crate::data(ids[i],&packet(1,9,crate::qcom_servreg::LOCAL_PORT,two&&i==0,&q))).unwrap()else{panic!("held query")};held.push(h);}
 let mut body=Vec::new();for v in [7u32,0,0xdead0000,0,0]{body.extend(v.to_le_bytes());}assert_eq!(s.ingest(1,&crate::data(ids[if two{2}else{1}],&packet(7,0xdead0000,0x4000,false,&body))),Ok(Event::CreditReceived));
 let(mut a,p)=attach(s,0);a.arm_registry_work(four);p.0.borrow_mut().append_after_notify=Some(crate::control(7,2,120));assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(Published::IntentRequestAck{granted:true}),0)));assert_eq!(p.take_tx(),[8,0,1,0,1,0,0,0]);assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReceiveIntentRequest{granted:false})));
 p.clear();(a,p,three,four,id3,held)
}
#[test]fn tx4_return_burst_returns_advertises_acks_then_exact_reply_on_one_normal_turn(){
 let(mut a,p,three,four,id3,held)=return_prefix(false);let result=a.publish_first_grant_turn(1).unwrap();assert_eq!(result,(Transmit::Session(Published::ReceiveDone(10)),4),"one normal return plus bounded four checked calls");let b=p.take_tx();assert_eq!(b.len(),280);assert_eq!(&b[..40],&[6,0,1,0,10,0,0,0,6,0,1,0,11,0,0,0,5,0,1,0,1,0,0,0,0,16,0,0,13,0,0,0,8,0,1,0,1,0,0,0]);assert_eq!(&b[40..48],&[9,0,1,0,103,0,0,0]);assert_eq!(&b[89..91],&4u16.to_le_bytes());assert!(a.session.reply_fully_published(&four));assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),5);return_complete(&mut a,&p,three,four,id3,held,103);
}

fn return_complete(a:&mut Adapter<Fake>,p:&Fake,three:core::RequestHandle,four:core::RequestHandle,id3:u32,held:Vec<core::RequestHandle>,id4:u32){
 for(id,h)in[(id4,four),(id3,three)]{p.push(&crate::control(14,2,id));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));}
 for h in held{a.session.queue_reply(&h,core::Reply::Failure{error:3}).unwrap();let mut done=false;for _ in 0..24{let e=a.publish_next(1).unwrap();p.take_tx();if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));done=true;break;}}assert!(done);}
 let mut idle=false;for _ in 0..32{let e=a.publish_next(1).unwrap();assert!(p.take_tx().is_empty());if e==Transmit::Idle{idle=true;break;}}assert!(idle);assert_eq!(a.session.in_flight(),0);let w=p.0.borrow().words;assert_eq!(w[0],w[1]);assert_eq!(w[2],w[3]);
}
#[test]fn tx4_return_burst_caps_four_calls_and_normal_fallback_finishes(){
 let(mut a,p,three,four,id3,held)=return_prefix(true);let(first,extra)=a.publish_first_grant_turn(1).unwrap();assert_eq!(first,Transmit::Session(Published::ReceiveDone(10)));assert_eq!(extra,4);let b=p.take_tx();assert!(b.len()>=40);assert!(a.session.unpublished_registry_reply(&four));let t=a.session.registry_window_trace().target.unwrap().return_burst;assert_eq!((t.started,t.finished,t.attempts,t.commits,t.results,t.end_reason),(true,true,4,4,0x05050505,5));assert!(a.session.take_tx4_return_burst().is_none());let Transmit::Session(Published::Data{remote_intent,..})=a.publish_next(1).unwrap()else{panic!("ordinary exact reply")};p.take_tx();return_complete(&mut a,&p,three,four,id3,held,remote_intent);
}
#[test]fn tx4_return_burst_keeps_complete_wire_order_of_separate_checked_calls(){
 let(mut a,p,three,four,id3,held)=return_prefix(false);a.publish_first_grant_turn(1).unwrap();let grouped=p.take_tx();return_complete(&mut a,&p,three,four,id3,held,103);
 let(mut a,p,three,four,id3,held)=return_prefix(false);for _ in 0..5{assert!(matches!(a.publish_next(1),Ok(Transmit::Session(_))));}assert_eq!(p.take_tx(),grouped);return_complete(&mut a,&p,three,four,id3,held,103);
}

#[test]fn tx4_return_burst_vetoes_at_each_extra_prehead_then_finishes_same_wire(){
 let expected={let(mut a,p,_,_,_,_)=return_prefix(false);a.publish_first_grant_turn(1).unwrap();p.take_tx()};
 fn inject(m:&mut crate::Memory,o:&Op){if let Op::Write(_,b)=o{if b.len()>=8&&[5,6,8,9].contains(&b[0]){let target=m.diagnostic>>16;let n=(m.diagnostic&0xffff)+1;m.diagnostic=(target<<16)|n;if n==target{let at=m.words[3]as usize;for(i,b)in crate::control(13,0,0).into_iter().enumerate(){m.rx[(at+i)%FIFO_BYTES]=b;}m.words[3]=((at+8)%FIFO_BYTES)as u32;m.sample_counter_hook=None;}}}}

 for extra in 1..=4{let mut reference=None;for grouped in [false,true]{
  let(mut a,p,three,four,id3,held)=return_prefix(false);p.0.borrow_mut().diagnostic=(extra+1)<<16;p.0.borrow_mut().sample_counter_hook=Some(inject);
  if grouped{assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(Published::ReceiveDone(10)),extra-1)));}else{assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(10))));for n in 1..=extra{let e=a.publish_tx4_credit_ack_guarded(1).unwrap();if n==extra{assert_eq!(e,Transmit::Idle);}else{assert!(matches!(e,Transmit::Session(_)));}}}
  let mut wire=p.take_tx();assert_eq!(wire.len(),[8,16,32,40][extra as usize-1]);assert_eq!(wire,&expected[..wire.len()]);assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),extra as usize);assert!(a.session.unpublished_registry_reply(&four));
  if grouped{let t=a.session.registry_window_trace().target.unwrap().return_burst;assert_eq!(t.attempts,u8::try_from(extra).unwrap());assert_eq!(t.end_reason,2);assert_eq!(a.session.take_tx4_return_burst(),None);}
  assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));for _ in 0..16{if a.session.reply_fully_published(&four){break;}a.publish_next(1).unwrap();wire.extend(p.take_tx());}assert!(wire.ends_with(&expected[40..]),"same exact reply body and remote intent");return_complete(&mut a,&p,three,four,id3,held,103);if let Some(ref expected)=reference{assert_eq!(&wire,expected,"same RX cancellation and normal fallback stream as separate checked calls");}else{reference=Some(wire);}
 }}
}
#[test]fn tx4_return_burst_policy_is_clockless_exact_and_reset_safe(){
 let(mut a,p,_,four,_,_)=return_prefix(false);assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(_)))));p.take_tx();a.session.set_registry_ack_clock(||panic!("eligibility clock"));assert_eq!(a.session.take_tx4_return_burst(),Some(four));assert_eq!(a.session.take_tx4_return_burst(),None);a.session.reset_after_transport_reset(2).unwrap();assert_eq!(a.session.take_tx4_return_burst(),None);assert_eq!(a.session.queue_reply(&four,core::Reply::Failure{error:3}),Err(core::Error::StaleGeneration));
 let(mut a,_,_,_,_,_)=return_prefix(false);assert_eq!(a.session.take_tx4_return_burst(),None,"no committed ordinary receive return witness");
}
#[test]fn tx4_return_burst_fault_or_unwind_quarantines_without_retirement(){
 fn fault(m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&5)){m.fail=Some("write_tx");m.sample_counter_hook=None;}}
 fn unwind(_: &mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&5)){panic!("burst interrupted advertisement");}}
 for panics in [false,true]{let(mut a,p,_,four,_,_)=return_prefix(false);p.0.borrow_mut().sample_counter_hook=Some(if panics{unwind}else{fault});if panics{assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||a.publish_first_grant_turn(1))).is_err());}else{assert!(a.publish_first_grant_turn(1).is_err());}assert!(a.session.unpublished_registry_reply(&four));p.0.borrow_mut().sample_counter_hook=None;p.clear();assert!(a.publish_next(1).is_err());assert!(!p.log().iter().any(|o|matches!(o,Op::Write(..))));let t=a.session.registry_window_trace().target.unwrap().return_burst;assert!(t.started);assert_eq!(t.finished,!panics);assert_eq!(t.end_reason,if panics{0}else{6});}
}

#[test]fn tx4_return_burst_refuses_fresh_rx_and_preserves_budget_and_head(){
 let(mut a,p,three,four,id3,held)=return_prefix(false);assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(_)))));p.take_tx();assert_eq!(a.session.take_tx4_return_burst(),Some(four));p.push(&crate::control(13,0,0));p.clear();assert_eq!(a.publish_tx4_return_burst(1,four,10),Ok(0));assert!(!p.log().iter().any(|o|matches!(o,Op::Head(_)|Op::Write(..))));let t=a.session.registry_window_trace().target.unwrap().return_burst;assert_eq!((t.attempts,t.commits,t.end_reason,t.published),(1,0,2,Some(false)));assert_eq!(a.session.take_tx4_return_burst(),None);assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));let mut remote=None;for _ in 0..16{let e=a.publish_next(1).unwrap();p.take_tx();if let Transmit::Session(Published::Data{remote_intent,..})=e{remote=Some(remote_intent);break;}}return_complete(&mut a,&p,three,four,id3,held,remote.unwrap());
}
#[test]fn tx4_return_burst_backpressure_notification_is_counted_and_stops(){
 let(mut a,p,_,four,_,_)=return_prefix(false);a.publish_next(1).unwrap();p.take_tx();assert_eq!(a.session.take_tx4_return_burst(),Some(four));let mut n=FIFO_BYTES-(TX_RESERVE+8);while n!=0{let k=n.min(core::MAX_TX_RECORD_BYTES)/8*8;assert_eq!(a.ring.write_checked(&vec![0;k],0,false),Ok(true));n-=k;}p.clear();let extra=a.publish_tx4_return_burst(1,four,10).unwrap();let t=a.session.registry_window_trace().target.unwrap().return_burst;assert_eq!(t.attempts,2);assert_eq!(t.end_reason,3);assert_eq!(extra,2);assert_eq!(t.commits,2);assert_eq!(t.results,0x0405);p.clear();assert_eq!(a.publish_next(1),Ok(Transmit::Blocked{read_notification_sent:false}));assert!(!p.log().iter().any(|o|matches!(o,Op::Head(_))));let b=p.take_tx();assert!(b.ends_with(&[6,0,1,0,11,0,0,0,13,0,0,0,0,0,0,0]));assert!(a.session.unpublished_registry_reply(&four));assert_eq!(a.session.take_tx4_return_burst(),None);
}
#[test]fn tx4_return_burst_failed_original_return_cannot_open_group(){
 let(mut a,p,_,four,_,_)=return_prefix(false);p.0.borrow_mut().fail=Some("write_tx");assert!(a.publish_first_grant_turn(1).is_err());assert!(!a.session.registry_window_trace().target.unwrap().return_burst.started);assert!(a.session.unpublished_registry_reply(&four));assert_eq!(a.session.take_tx4_return_burst(),None);
}

#[test]fn tx4_return_burst_later_unwind_clears_only_current_attempt_observations(){
 fn unwind(_: &mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&5)){panic!("later burst unwind");}}
 let(mut a,p,_,four,_,_)=return_prefix(false);p.0.borrow_mut().sample_counter_hook=Some(unwind);assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||a.publish_first_grant_turn(1))).is_err());let t=a.session.registry_window_trace().target.unwrap().return_burst;assert_eq!((t.attempts,t.commits,t.results,t.finished),(2,1,5,false));assert_eq!((t.published,t.rx,t.after),(None,None,None));assert!(t.before.is_some());assert!(a.session.unpublished_registry_reply(&four));
}
#[test]fn tx4_return_burst_protected_ready_tftp_refuses_new_group_without_spending(){
 let(mut a,p,_,four,_,_)=return_prefix(false);a.session.queue_tftp_response(1,core::TftpReplyRoute{source:crate::qcom_qmi_router::Address{node:1,port:0x5001},destination:crate::qcom_qmi_router::Address{node:0,port:0x70}},&[0,4,0,1]).unwrap();assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(10))));p.take_tx();assert_eq!(a.session.take_tx4_return_burst(),None,"ready protected TFTP preserves its turn");assert_eq!(a.session.registry_window_trace().target.unwrap().publication.unwrap().mask&(1<<24),0);let mut found=false;for _ in 0..12{let e=a.publish_next(1).unwrap();let b=p.take_tx();if let Transmit::Session(Published::Data{..})=e{assert_eq!(word(&b,44),0x70);found=true;break;}}assert!(found);assert!(a.session.unpublished_registry_reply(&four));
}
/* TX4_RETURN_BURST_END */
/* TX4_POST_BURST_GATES_BEGIN */
#[cfg(feature="sunfish-tx4-post-burst-gates")]
include!("sunfish_tx4_post_burst_gates_cases.rs");
/* TX4_POST_BURST_GATES_END */
/* TX4_POST_BURST_GATES_BEGIN */
#[cfg(any(feature="sunfish-tx4-post-burst-gates",tx4_post_burst_parity))]
include!("sunfish_tx4_post_burst_parity_cases.rs");
/* TX4_POST_BURST_GATES_END */
/* TX4_CREDIT_PREDECESSORS_BEGIN */
#[cfg(feature="sunfish-tx4-credit-predecessors")]
include!("sunfish_tx4_credit_predecessors_cases.rs");
/* TX4_CREDIT_PREDECESSORS_END */
