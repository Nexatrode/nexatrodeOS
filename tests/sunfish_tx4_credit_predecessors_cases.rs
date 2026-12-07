/* TX4_CREDIT_PREDECESSORS_BEGIN */
#[test]fn tx4_credit_predecessors_names_actual_ready_credit_and_preserves_wire(){
 let(mut a,p,three,four,id3,mut held)=post_burst_prefix();
 assert_eq!(a.session.tx4_post_burst_state(four).unwrap().credit,None);
 let local=a.session.grant_available_ids().into_iter().flatten().next().unwrap();let q=[0,5,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];p.push(&crate::data(local,&packet(1,0x70,crate::qcom_servreg::LOCAL_PORT,true,&q)));
 let Receive::Session(Event::Request(extra))=a.poll_receive(1).unwrap()else{panic!("confirmed query")};held.push(extra);p.clear();
 let state=a.session.tx4_post_burst_state(four).unwrap();
 let c=state.credit.expect("actual queued QRTR credit");
 assert_eq!((c.source.node,c.source.port,c.destination.node,c.destination.port,c.len,c.sent,c.remote,c.ready_count),(1,crate::qcom_servreg::LOCAL_PORT,0,0x70,52,0,103,1));
 let before=a.session.tx4_veto_fallback_state(four);assert_eq!(a.session.tx4_post_burst_state(four).unwrap().credit,Some(c));assert_eq!(a.session.tx4_veto_fallback_state(four),before);
 a.publish_next(1).unwrap();p.take_tx();let r=a.registry_control_work().unwrap().post_burst.records[0].unwrap();assert_eq!(r.state.unwrap().credit,Some(c));assert_eq!(r.wire_qrtr,None,"grant ACK is not credit DATA");
 let Transmit::Session(Published::Data{remote_intent:credit,..})=a.publish_next(1).unwrap()else{panic!("credit")};let b=p.take_tx();assert_eq!(word(&b,20),7);let r=a.registry_control_work().unwrap().post_burst.records[1].unwrap();assert_eq!(r.wire_qrtr,Some([7,crate::qcom_servreg::LOCAL_PORT,0x70]));assert_eq!(r.published_after,Some(false));p.push(&crate::control(14,2,credit));assert!(a.poll_receive(1).is_ok());
 let Transmit::Session(Published::Data{remote_intent,..})=a.publish_next(1).unwrap()else{panic!("TX4")};p.take_tx();return_complete(&mut a,&p,three,four,id3,held,remote_intent);
}

#[test]fn tx4_credit_predecessors_counts_real_credits_keeps_first_ready_and_guarded_path(){
 let(mut a,p,three,four,id3,mut held)=post_burst_prefix();p.push(&crate::control(14,2,id3));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(three))));let ids:Vec<_>=a.session.grant_available_ids().into_iter().flatten().collect();assert!(ids.len()>=2);
 for(i,port)in[0xfedcba98,0x87654321].into_iter().enumerate(){let q=[0,6+i as u8,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];p.push(&crate::data(ids[i],&packet(1,port,crate::qcom_servreg::LOCAL_PORT,true,&q)));let e=a.poll_receive(1).unwrap();let Receive::Session(Event::Request(h))=e else{panic!("confirmed query {e:?}")};held.push(h);}
 let before=p.log();a.session.set_registry_ack_clock(||panic!("pure credit view cannot read clock"));let c=a.session.tx4_post_burst_state(four).unwrap().credit.unwrap();assert_eq!((c.ready_count,c.source.port,c.destination.port,c.len,c.sent,c.remote),(2,crate::qcom_servreg::LOCAL_PORT,0xfedcba98,52,0,102));assert_eq!(p.log(),before);a.session.set_registry_ack_clock(||0);
 assert!(matches!(a.publish_tx4_credit_ack_guarded(1),Ok(Transmit::Session(Published::IntentRequestAck{..}))));p.take_tx();let r=a.registry_control_work().unwrap().post_burst.records[0].unwrap();assert!(r.guarded);assert_eq!(r.state.unwrap().credit,Some(c));assert_eq!(r.wire_qrtr,None);
 for (n,port)in[0xfedcba98,0x87654321].into_iter().enumerate(){let state=a.session.tx4_post_burst_state(four).unwrap().credit.unwrap();assert_eq!(state.ready_count,2-n as u32);assert_eq!(state.destination.port,port);let mut chosen=None;for _ in 0..16{let e=a.publish_next(1).unwrap();let bytes=p.take_tx();if let Transmit::Session(Published::Data{remote_intent,..})=e{assert_eq!(word(&bytes,20),7,"ready credit retains normal turn");chosen=Some(remote_intent);break;}}let remote_intent=chosen.expect("credit after required receive returns");let r=*a.registry_control_work().unwrap().post_burst.records.iter().flatten().last().unwrap();assert_eq!(r.wire_qrtr,Some([7,crate::qcom_servreg::LOCAL_PORT,port]));assert_eq!(r.published_after,Some(false));p.push(&crate::control(14,2,remote_intent));assert!(a.poll_receive(1).is_ok());}
 assert_eq!(a.session.tx4_post_burst_state(four).unwrap().credit,None);let Transmit::Session(Published::Data{remote_intent,..})=a.publish_next(1).unwrap()else{panic!("TX4")};p.take_tx();credit_finish_after_old_receipt(&mut a,&p,four,held,remote_intent);
}
fn credit_finish_after_old_receipt(a:&mut Adapter<Fake>,p:&Fake,four:core::RequestHandle,held:Vec<core::RequestHandle>,id4:u32){
 p.push(&crate::control(14,2,id4));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(four))));
 for h in held{a.session.queue_reply(&h,core::Reply::Failure{error:3}).unwrap();let mut done=false;for _ in 0..24{let e=a.publish_next(1).unwrap();p.take_tx();if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));done=true;break;}}assert!(done);}
 assert_eq!(a.publish_next(1),Ok(Transmit::Idle));assert!(p.take_tx().is_empty());assert_eq!(a.session.in_flight(),0);
}
#[test]fn tx4_credit_predecessors_empty_guard_and_ambiguous_join_cannot_copy_stale_qrtr(){
 for bad in 0..3{let(mut a,p,_,_,_,_)=post_burst_prefix();let b=a.begin_tx4_post_burst(false,None);let mut h=RegistryWireHeader::read(&crate::control(8,1,1),true,None).unwrap();h.command=9;h.qrtr=Some([7,0x5000,0x80]);a.ring.record_registry_work(Some(h),true);match bad{0=>a.ring.record_registry_work(Some(h),true),1=>a.ring.record_registry_work(Some(h),false),_=>a.ring.control_work.as_mut().unwrap().trace.unparsed+=1};a.end_tx4_post_burst(b,&Ok(Transmit::Session(Published::Data{remote_intent:103,last_fragment:true})));let r=a.registry_control_work().unwrap().post_burst.records[0].unwrap();assert_eq!(r.header,None);assert_eq!(r.wire_qrtr,None);p.push(&crate::control(13,0,0));assert_eq!(a.publish_tx4_credit_ack_guarded(1),Ok(Transmit::Idle));assert_eq!(a.registry_control_work().unwrap().post_burst.records[1].unwrap().wire_qrtr,None);}
}
/* TX4_CREDIT_PREDECESSORS_END */
/* TX4_ORDINARY_CREDIT_BEGIN */
#[cfg(any(feature="sunfish-tx4-ordinary-credit-turn",tx4_ordinary_credit_parity))]
include!("sunfish_tx4_ordinary_credit_cases.rs");
/* TX4_ORDINARY_CREDIT_END */
