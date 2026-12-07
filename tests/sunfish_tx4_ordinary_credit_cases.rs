/* TX4_ORDINARY_CREDIT_BEGIN */
fn ordinary_credit_prefix()->(Adapter<Fake>,Fake,core::RequestHandle,Vec<core::RequestHandle>){
 ordinary_credit_prefix_with_ad(true)
}
fn ordinary_credit_prefix_with_ad(ad:bool)->(Adapter<Fake>,Fake,core::RequestHandle,Vec<core::RequestHandle>){
 let(mut a,p,three,four,id3,held)=post_burst_prefix();p.push(&crate::control(14,2,id3));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(three))));
 let ids:Vec<_>=a.session.grant_available_ids().into_iter().flatten().collect();
 for i in 0..2{p.push(&crate::data(ids[i],&packet(1,0x21+i as u32,0x5000,i==0,b"\0\x01/readwrite/modem_efs\0octet\0")));let Receive::Session(Event::TftpRequest(h))=a.poll_receive(1).unwrap()else{panic!("TFTP read")};a.session.finish_tftp_request(&h).unwrap();}
 for port in [0x70,0x71]{a.session.queue_tftp_response(1,core::TftpReplyRoute{source:crate::qcom_qmi_router::Address{node:1,port:0x5004},destination:crate::qcom_qmi_router::Address{node:0,port}},&[0,4,0,1]).unwrap();}
 assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));p.take_tx();
 for port in [0x70,0x71]{let e=a.publish_next(1).unwrap();let b=p.take_tx();let Transmit::Session(Published::Data{remote_intent,..})=e else{panic!("protected TFTP {e:?}")};assert_eq!(word(&b,44),port);p.push(&crate::control(14,2,remote_intent));assert!(a.poll_receive(1).is_ok());let e=a.publish_next(1).unwrap();p.take_tx();assert!(matches!(e,Transmit::Session(Published::ReceiveDone(_))),"physical return {e:?}");}
 p.push(&crate::control(7,2,108));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReceiveIntentRequest{granted:true})));let e=a.publish_next(1).unwrap();p.take_tx();assert!(matches!(e,Transmit::Session(Published::ReceiveIntent(_))));assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));p.take_tx();if ad{a.session.offer_receive(1).unwrap();}p.clear();(a,p,four,held)
}
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
#[test]fn tx4_ordinary_credit_releases_exact_credit_before_unbacked_advertisement(){
 let(mut a,p,four,held)=ordinary_credit_prefix();
 let Transmit::Session(Published::Data{remote_intent:credit,..})=a.publish_next(1).unwrap()else{panic!("ready credit must precede ordinary unbacked advertisement")};let b=p.take_tx();assert_eq!((word(&b,20),word(&b,28),word(&b,44)),(7,0x5000,0x21));assert!(!a.session.reply_fully_published(&four));
 let t=a.session.registry_window_trace().target.unwrap().ordinary_credit;assert_eq!((t.armed,t.attempts,t.result,t.remote,t.source,t.destination),(true,1,1,credit,0x5000,0x21));
 ordinary_credit_finish(&mut a,&p,four,held,credit);
}
fn ordinary_credit_finish(a:&mut Adapter<Fake>,p:&Fake,four:core::RequestHandle,held:Vec<core::RequestHandle>,credit:u32){
 p.push(&crate::control(14,2,credit));assert!(a.poll_receive(1).is_ok());let mut exact=false;
 for _ in 0..32{let e=a.publish_next(1).unwrap();p.take_tx();if let Transmit::Session(Published::Data{remote_intent,..})=e{assert!(a.session.reply_fully_published(&four));p.push(&crate::control(14,2,remote_intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(four))));exact=true;break;}}assert!(exact);
 for h in held{a.session.queue_reply(&h,core::Reply::Failure{error:3}).unwrap();let mut done=false;for _ in 0..32{let e=a.publish_next(1).unwrap();p.take_tx();if let Transmit::Session(Published::Data{remote_intent,..})=e{p.push(&crate::control(14,2,remote_intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));done=true;break;}}assert!(done);}
 for _ in 0..32{let e=a.publish_next(1).unwrap();let b=p.take_tx();assert!(matches!(e,Transmit::Idle|Transmit::Session(Published::ReceiveDone(_)|Published::ReceiveIntent(_))));if e==Transmit::Idle{assert!(b.is_empty());assert_eq!(a.session.in_flight(),0);let w=p.0.borrow().words;assert_eq!(w[0],w[1]);assert_eq!(w[2],w[3]);return;}}panic!("idle");
}
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
#[test]fn tx4_ordinary_credit_candidate_is_clockless_bounded_and_exact(){
 let(mut a,p,four,_)=ordinary_credit_prefix();let(_,_,foreign,_)=ordinary_credit_prefix();let before=p.log();a.session.set_registry_ack_clock(||panic!("pure selection"));let c=a.session.tx4_ordinary_credit_candidate(true,false);assert!(c.is_some());assert_eq!(a.session.tx4_ordinary_credit_candidate(true,false),c);assert_eq!(a.session.tx4_ordinary_credit_candidate(false,false),None);assert_eq!(a.session.tx4_ordinary_credit_candidate(true,true),None);assert!(!a.session.arm_tx4_ordinary_credit(four));assert!(!a.session.arm_tx4_ordinary_credit(foreign));assert_eq!(p.log(),before);a.session.reset_after_transport_reset(2).unwrap();assert!(!a.session.arm_tx4_ordinary_credit(four));assert_eq!(a.session.tx4_ordinary_credit_candidate(true,false),None);
}
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
#[test]fn tx4_ordinary_credit_wouldblock_spends_once_and_normal_fallback_completes(){
 let(mut a,p,four,held)=ordinary_credit_prefix();let mut bytes=Vec::new();assert_eq!(a.session.publish_next(1,|b|{bytes=b.to_vec();Err(core::WriteError::WouldBlock)}),Err(core::Error::WouldBlock));assert_eq!(word(&bytes,20),7);let t=a.session.registry_window_trace().target.unwrap().ordinary_credit;assert_eq!((t.attempts,t.result),(1,2));assert_eq!(a.session.tx4_ordinary_credit_candidate(true,false),None);assert!(!a.session.arm_tx4_ordinary_credit(four));let mut credit=None;for _ in 0..16{let e=a.publish_next(1).unwrap();let b=p.take_tx();if let Transmit::Session(Published::Data{remote_intent,..})=e{assert_eq!(word(&b,20),7);credit=Some(remote_intent);break;}}ordinary_credit_finish(&mut a,&p,four,held,credit.unwrap());assert_eq!(a.session.registry_window_trace().target.unwrap().ordinary_credit,t);
}
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
#[test]fn tx4_ordinary_credit_uncertain_and_unwind_quarantine_without_second_attempt(){
 for unwind in [false,true]{let(mut a,p,four,_)=ordinary_credit_prefix();if unwind{assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||a.session.publish_next(1,|_|panic!("callback")))).is_err());}else{assert_eq!(a.session.publish_next(1,|_|Err(core::WriteError::Uncertain)),Err(core::Error::PublicationUncertain));}let t=a.session.registry_window_trace().target.unwrap().ordinary_credit;assert_eq!((t.attempts,t.result),(1,if unwind{0}else{3}));assert_eq!(a.session.tx4_ordinary_credit_candidate(true,false),None);assert!(!a.session.arm_tx4_ordinary_credit(four));p.clear();assert!(a.publish_next(1).is_err());assert!(p.log().iter().all(|o|!matches!(o,Op::Write(..))));}
}
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
#[test]fn tx4_ordinary_credit_pending_grants_protected_tftp_and_rx_keep_precedence(){
 for mode in 0..4{let(mut a,p,_,_)=ordinary_credit_prefix();match mode{0=>{p.push(&crate::control(7,2,108));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReceiveIntentRequest{granted:false})));assert_eq!(a.session.tx4_ordinary_credit_candidate(true,false),None);},1=>{a.session.queue_tftp_response(1,core::TftpReplyRoute{source:crate::qcom_qmi_router::Address{node:1,port:0x5004},destination:crate::qcom_qmi_router::Address{node:0,port:0x88}},&[0,4,0,1]).unwrap();p.push(&crate::control(7,2,108));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReceiveIntentRequest{granted:false})));},2=>p.push(&crate::control(13,0,0)),_=>{assert_eq!(a.publish_inner(1,Some(core::OackFollowup::Advertise)),Ok(Transmit::Idle));assert_eq!(a.session.registry_window_trace().target.unwrap().ordinary_credit.attempts,0);continue;}}let e=if mode==2{a.publish_tx4_credit_ack_guarded(1)}else{a.publish_next(1)};assert!(e.is_ok());let b=p.take_tx();if mode==1{assert!(matches!(e,Ok(Transmit::Session(Published::ReceiveIntent(_)|Published::IntentRequestAck{..}|Published::Data{..}))));if matches!(e,Ok(Transmit::Session(Published::Data{..}))){assert_eq!(word(&b,44),0x88);}}if mode==2{assert_eq!(e,Ok(Transmit::Idle));}assert_eq!(a.session.registry_window_trace().target.unwrap().ordinary_credit.attempts,0);}
}
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
#[test]fn tx4_ordinary_credit_guarded_normal_call_and_wrap_keep_checks(){
 let(a,_,four,held)=ordinary_credit_prefix();let(mut a,p)=attach(a.session,0x3ff8);let Transmit::Session(Published::Data{remote_intent:credit,..})=a.publish_tx4_credit_ack_guarded(1).unwrap()else{panic!("credit")};let b=p.take_tx();assert_eq!(word(&b,20),7);assert!(p.log().iter().any(|o|matches!(o,Op::Barrier(..))));assert_eq!(a.session.registry_window_trace().target.unwrap().ordinary_credit.attempts,1);ordinary_credit_finish(&mut a,&p,four,held,credit);
}
/* TX4_ORDINARY_CREDIT_END */
/* TX4_ORDINARY_CREDIT_BEGIN */
#[test]fn tx4_ordinary_credit_complete_checked_streams(){
 for wrap in [0,0x3ff8]{let(a,_,four,held)=ordinary_credit_prefix();let(mut a,p)=attach(a.session,wrap);let mut pending=Vec::new();
 for n in 0..32{p.clear();let e=a.publish_next(1).unwrap();let b=p.take_tx();println!("ORDINARY_STEP wrap={wrap} n={n} wire={b:?} io={:?}",p.log());match e{Transmit::Session(Published::Data{remote_intent,..})=>pending.push((remote_intent,word(&b,20))),Transmit::Idle=>break,_=>{}}if n==31{panic!("publication drain");}}
 assert_eq!(pending.len(),2);for(id,kind)in pending{p.clear();p.push(&crate::control(14,2,id));let e=a.poll_receive(1).unwrap();if kind==1{assert_eq!(e,Receive::Session(Event::ReplyRxDone(four)));}println!("ORDINARY_RX wrap={wrap} id={id} io={:?}",p.log());}
 for(hn,h)in held.into_iter().enumerate(){a.session.queue_reply(&h,core::Reply::Failure{error:3}).unwrap();let mut done=false;for n in 0..32{p.clear();let e=a.publish_next(1).unwrap();let b=p.take_tx();println!("ORDINARY_END wrap={wrap} h={hn} n={n} wire={b:?} io={:?}",p.log());if let Transmit::Session(Published::Data{remote_intent,..})=e{p.clear();p.push(&crate::control(14,2,remote_intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));println!("ORDINARY_END_RX wrap={wrap} h={hn} io={:?}",p.log());done=true;break;}}assert!(done);}
 for n in 0..32{p.clear();let e=a.publish_next(1).unwrap();let b=p.take_tx();println!("ORDINARY_IDLE wrap={wrap} n={n} wire={b:?} io={:?}",p.log());if e==Transmit::Idle{assert_eq!(a.session.in_flight(),0);assert!(b.is_empty());let w=p.0.borrow().words;assert_eq!(w[0],w[1]);assert_eq!(w[2],w[3]);println!("ORDINARY_COMPLETE wrap={wrap} idle=true in_flight=0");break;}if n==31{panic!("idle");}}
 }
}
/* TX4_ORDINARY_CREDIT_END */

/* TX4_ORDINARY_CREDIT_BEGIN */
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
#[test]fn tx4_ordinary_credit_physical_late_rx_spends_once_without_head_and_fallback_retires(){
 fn inject(m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){let at=m.words[3]as usize;for(i,b)in crate::control(13,0,0).into_iter().enumerate(){m.rx[(at+i)%FIFO_BYTES]=b;}m.words[3]=((at+8)%FIFO_BYTES)as u32;m.sample_counter_hook=None;}}
 for wrap in [0,0x3ff8]{let(a,_,four,held)=ordinary_credit_prefix();let(mut a,p)=attach(a.session,wrap);p.0.borrow_mut().sample_counter_hook=Some(inject);assert_eq!(a.publish_tx4_credit_ack_guarded(1),Ok(Transmit::Idle));assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),0);assert!(p.take_tx().is_empty());let t=a.session.registry_window_trace().target.unwrap().ordinary_credit;assert_eq!((t.attempts,t.result),(1,2));assert!(!a.session.arm_tx4_ordinary_credit(four));assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));let mut credit=None;for _ in 0..16{let e=a.publish_next(1).unwrap();let b=p.take_tx();if let Transmit::Session(Published::Data{remote_intent,..})=e{assert_eq!(word(&b,20),7);credit=Some(remote_intent);break;}}ordinary_credit_finish(&mut a,&p,four,held,credit.unwrap());assert_eq!(a.session.registry_window_trace().target.unwrap().ordinary_credit,t);}
}
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
#[test]fn tx4_ordinary_credit_physical_writer_fault_quarantines(){
 fn fault(m:&mut crate::Memory,o:&Op){if matches!(o,Op::Write(_,b)if b.first()==Some(&9)){m.fail=Some("write_tx");m.sample_counter_hook=None;}}
 let(mut a,p,four,_)=ordinary_credit_prefix();p.0.borrow_mut().sample_counter_hook=Some(fault);assert!(a.publish_tx4_credit_ack_guarded(1).is_err());assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),0);let t=a.session.registry_window_trace().target.unwrap().ordinary_credit;assert_eq!((t.attempts,t.result),(1,3));assert!(a.session.unpublished_registry_reply(&four));p.0.borrow_mut().fail=None;p.clear();assert!(a.publish_next(1).is_err());assert!(p.log().iter().all(|o|!matches!(o,Op::Write(..))));
}
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
#[test]fn tx4_ordinary_credit_foreign_unarmed_and_positive_grant_refusal(){
 let(mut a,p,_,four,_,_)=return_prefix(false);let(_,_,_,foreign,_,_)=return_prefix(false);assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(_)))));p.take_tx();assert_eq!(a.session.take_tx4_return_burst(),Some(four));assert!(!a.session.arm_tx4_ordinary_credit(foreign));assert_eq!(a.session.registry_window_trace().target.unwrap().ordinary_credit.armed,false);assert!(a.session.arm_tx4_ordinary_credit(four));
 let(mut a,p,_,_)=ordinary_credit_prefix_with_ad(false);p.push(&crate::control(7,2,108));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReceiveIntentRequest{granted:true})));assert_eq!(a.session.tx4_ordinary_credit_candidate(true,false),None);assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveIntent(_)))));p.take_tx();assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));assert_eq!(p.take_tx(),[8,0,1,0,1,0,0,0]);assert_eq!(a.session.registry_window_trace().target.unwrap().ordinary_credit.attempts,0);
}
/* TX4_ORDINARY_CREDIT_END */
