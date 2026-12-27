// A live, full receive pool. The modem asks for 108 bytes. Returning a separate
// TFTP record lets the ordinary writer reserve the backing for a fresh grant.
fn follow_prefix(wrap:u32, confirm:bool, older:bool, capacity:u32, count:u32)
    ->(Adapter<Fake>,Fake,core::RequestHandle,u32) {
    let mut s=crate::session();
    let service=crate::qcom_modem_services::Service::ServiceRegistry;
    s.register(1,service,crate::qcom_servreg::LOCAL_PORT).unwrap();
    s.prepare_service_available(1,service).unwrap();
    s.prepare_tftp_server(1,0x5000).unwrap();
    s.start_control(1).unwrap();
    let mut init=crate::control(5,2,3);
    for id in [17u32,18,19] {init.extend(4096u32.to_le_bytes());init.extend(id.to_le_bytes());}
    s.ingest(1,&init).unwrap();
    let hello=offer(&mut s);
    s.ingest(1,&crate::data(hello,&crate::owner_control_frame(2,[0;4]))).unwrap();
    for _ in 0..32 {
        let Some((event,_))=publish(&mut s) else {break};
        if let Published::Data{remote_intent,..}=event {
            s.ingest(1,&crate::control(6,2,remote_intent)).unwrap();
        }
    }
    assert_eq!(s.control_status().announced_services,12);
    let ids:Vec<_>=(0..3).map(|_|offer(&mut s)).collect();
    fill(&mut s);
    let pkt=crate::servreg_query_datagram_with_transaction(b"avs/audio",3);
    let Event::Request(three)=s.ingest(1,&crate::data(ids[0],&pkt)).unwrap()else{panic!("TX3")};
    assert_eq!(publish(&mut s).unwrap().0,Published::ReceiveDone(ids[0]));
    offer(&mut s);
    let response=crate::qcom_servreg::respond(crate::qcom_servreg::Query{
        service_name:b"avs/audio",domain_offset:0});
    s.queue_reply(&three,core::Reply::Success{optional_tlvs:response.optional_tlvs()}).unwrap();
    let tftp=packet(1,0x22,0x5000,older,b"\x00\x01/readwrite/modem_efs\x00octet\x00");
    let Event::TftpRequest(request)=s.ingest(1,&crate::data(ids[2],&tftp)).unwrap()else{panic!("RRQ")};
    let mut elf=crate::servreg_query_datagram_with_transaction(b"kernel/elf_loader",5);
    elf[16..20].copy_from_slice(&u32::from(confirm).to_le_bytes());
    assert!(matches!(s.ingest(1,&crate::data(ids[1],&elf)),Ok(Event::Request(_))));
    assert_eq!(publish(&mut s).unwrap().0,Published::RemoteIntentRequest{size:88});
    assert_eq!(publish(&mut s).unwrap().0,Published::ReceiveDone(ids[1]));
    fill(&mut s);
    s.finish_tftp_request(&request).unwrap();
    let mut remote=crate::control(5,2,count);
    for id in 41..41+count {remote.extend(capacity.to_le_bytes());remote.extend(id.to_le_bytes());}
    assert_eq!(s.ingest(1,&remote),Ok(Event::RemoteIntents));
    s.ingest(1,&crate::control(8,2,u32::from(capacity>=88))).unwrap();
    assert_eq!(s.ingest(1,&crate::control(7,2,108)),Ok(Event::ReceiveIntentRequest{granted:false}));
    let (mut a,p)=attach(s,wrap);
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(ids[2]))));
    assert_eq!(p.take_tx(),crate::control(6,1,ids[2]));
    (a,p,three,ids[2])
}

fn follow_ad(a:&mut Adapter<Fake>, p:&Fake)->u32 {
    let Ok(Transmit::Session(Published::ReceiveIntent(id)))=a.publish_next(1) else {panic!("advertisement expected")};
    let wire=p.take_tx();
    assert_eq!((wire[0],word(&wire,8),word(&wire,12)),(5,4096,id));
    id
}
fn follow_ack(a:&mut Adapter<Fake>, p:&Fake) {
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));
    assert_eq!(p.take_tx(),crate::control(8,1,1));
}
fn follow_request(a:&mut Adapter<Fake>, p:&Fake,id:u32) {
    let body=packet(1,0x23,0x5000,false,b"\x00\x01/readwrite/modem_efs\x00octet\x00");
    let Event::TftpRequest(req)=a.session.ingest(1,&crate::data(id,&body)).unwrap() else {panic!("TFTP read")};
    a.session.finish_tftp_request(&req).unwrap();
    assert_eq!(a.session.ingest(1,&crate::control(7,2,108)),Ok(Event::ReceiveIntentRequest{granted:false}));
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(id))));
    assert_eq!(p.take_tx(),crate::control(6,1,id));
}
fn follow_credit(a:&mut Adapter<Fake>,p:&Fake,remote:u32,src:u32,dst:u32) {
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:remote,last_fragment:true})));
    let wire=p.take_tx();
    assert_eq!((word(&wire,8),word(&wire,20),word(&wire,28),word(&wire,44)),(52,7,src,dst));
}
fn two_conversions(wrap:u32,capacity:u32,count:u32)->(Adapter<Fake>,Fake,core::RequestHandle,u32){
    let(mut a,p,three,_)=follow_prefix(wrap,true,true,capacity,count);
    follow_credit(&mut a,&p,41,0x5000,0x22);
    let id=follow_ad(&mut a,&p);
    follow_ack(&mut a,&p);
    follow_request(&mut a,&p,id);
    (a,p,three,id)
}
#[test]
fn passive_counts_follow_exact_after_next_conversion(){
    for wrap in [0,0x3ff8] {
        let(mut a,p,three,first)=two_conversions(wrap,4096,3);
        follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);
        let second=follow_ad(&mut a,&p);
        assert_ne!(first,second);
        follow_ack(&mut a,&p);
        assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:43,last_fragment:true})));
        let wire=p.take_tx();
        assert_eq!((word(&wire,8),word(&wire,20),wire[49]),(88,1,3));
        assert!(a.session.reply_fully_published(&three));
        for id in [42,41] {
            p.push(&crate::control(14,2,id));
            assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::TransmitDone)));
        }
        p.push(&crate::control(14,2,43));
        assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(three))));
        assert_credit_buckets(&a);
    }
}

fn follow_block(a:&mut Adapter<Fake>,p:&Fake) {
    fill_usable_fifo(a);
    p.clear();
    assert_eq!(a.publish_next(1),Ok(Transmit::Blocked{read_notification_sent:true}));
    let b=p.take_tx();
    assert_eq!(&b[FIFO_BYTES-TX_RESERVE..],&[13,0,0,0,0,0,0,0]);
}
#[test]
fn passive_counts_follow_waits_for_ad_and_ack_commits(){
    for block_ad in [false,true] {
        let(mut a,p,_,_)=follow_prefix(0x3ff8,true,true,4096,3);
        follow_credit(&mut a,&p,41,0x5000,0x22);
        let id=a.session.registry_window_trace().early.follow[0];
        assert_ne!(id,0);
        assert_eq!(a.session.registry_window_trace().early.follow,[id,0,0,0,0]);
        assert_eq!(a.session.ingest(1,&crate::control(7,2,108)),Err(core::Error::NoCapacity));
        if block_ad {
            follow_block(&mut a,&p);
            assert_eq!(a.session.registry_window_trace().early.follow,[id,0,0,0,0]);
        }
        assert_eq!(follow_ad(&mut a,&p),id);
        assert_eq!(a.session.ingest(1,&crate::control(7,2,108)),Err(core::Error::NoCapacity));
        if !block_ad {follow_block(&mut a,&p);}
        assert_eq!(a.session.registry_window_trace().early.follow,[id,1,0,0,0]);
        follow_ack(&mut a,&p);
        assert_eq!(a.session.registry_window_trace().early.follow,[id,1,1,0,0]);
        follow_request(&mut a,&p,id);
        follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);
        let next=follow_ad(&mut a,&p);
        assert!(next>id);
        follow_ack(&mut a,&p);
        let w=a.session.registry_window_trace().early;
        assert_eq!(w.follow,[id,1,1,next,1]);
        assert_eq!(w.tx3_loan,[2,1]);
        assert_eq!((w.priority_attempts,w.priority_commits,w.priority_blocks),(6,6,0));
    }
}
#[test]
fn passive_counts_follow_blocked_predecessor_never_arms(){
    let(mut a,p,_,_)=follow_prefix(0,true,true,4096,3);
    follow_block(&mut a,&p);
    let first=follow_ad(&mut a,&p);
    follow_ack(&mut a,&p);
    follow_credit(&mut a,&p,41,0x5000,0x22);
    follow_request(&mut a,&p,first);
    assert_ne!(follow_ad(&mut a,&p),first);
    follow_ack(&mut a,&p);
    let w=a.session.registry_window_trace().early;
    assert_eq!(w.follow,[0;5]);
    assert_eq!(w.tx3_loan,[2,2]);
    follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);
}
#[test]
fn passive_counts_follow_spent_when_fifo_full(){
    let(mut a,p,_,first)=two_conversions(0x3ff8,4096,3);
    follow_block(&mut a,&p);
    let second=follow_ad(&mut a,&p);
    assert_eq!(a.session.registry_window_trace().early.follow,[first,1,1,second,2]);
    follow_ack(&mut a,&p);
    follow_request(&mut a,&p,second);
    assert_ne!(follow_ad(&mut a,&p),second);
    follow_ack(&mut a,&p);
    let w=a.session.registry_window_trace().early;
    assert_eq!(w.follow,[first,1,1,second,2]);
    assert_eq!((w.priority_attempts,w.priority_commits,w.priority_blocks,w.sent),(6,2,4,0));
    follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);
    assert_eq!(a.session.registry_window_trace().early.sent,1);
}
#[test]
fn passive_counts_follow_veto_before_selector_and_during_callback(){
    for late in [false,true] {
        let(mut a,p,_,first)=two_conversions(0x3ff8,4096,3);
        let before=p.0.borrow().words[1];
        if late {p.0.borrow_mut().append_notification_on_write=true;}
        else {p.push(&crate::control(13,0,0));}
        assert_eq!(a.publish_tx4_credit_ack_guarded(1),Ok(Transmit::Idle));
        assert_eq!(p.0.borrow().words[1],before);
        let w=a.session.registry_window_trace().early;
        assert_eq!(w.sent,0);
        assert_eq!(w.follow[4],if late{2}else{0});
        assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));
        if !late {follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);}
        let second=follow_ad(&mut a,&p);
        follow_ack(&mut a,&p);
        if late {follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);}
        assert_eq!(a.session.registry_window_trace().early.follow,[first,1,1,second,if late{2}else{1}]);
    }
}
#[test]
fn passive_counts_follow_faults_quarantine_and_reset(){
    for fault in ["write_tx","head","after_store","notify","readback"] {
        let(mut a,p,_,_)=two_conversions(0,4096,3);
        if fault=="readback" { p.0.borrow_mut().corrupt_readback=true; }
        else if fault=="after_store" { p.0.borrow_mut().fail_after_store=true; }
        else { p.0.borrow_mut().fail=Some(fault); }
        assert!(a.publish_next(1).is_err(),"{fault}");
        p.0.borrow_mut().fail=None;
        p.0.borrow_mut().corrupt_readback=false;
        p.0.borrow_mut().fail_after_store=false;
        p.clear();
        assert_eq!(a.publish_next(1),Err(Error::Quarantined));
        assert!(!p.log().iter().any(|op|matches!(op,Op::Write(..))));
        let w=a.session.registry_window_trace().early;
        assert_eq!((w.follow[4],w.sent),(3,0),"{fault}");
        assert_eq!(a.reset_after_transport_reset(1),Err(Error::StaleGeneration));
        p.0.borrow_mut().observation.generation=2;
        // Head may already have been stored. The device must first drain
        // the published record. A generation change alone is insufficient.
        let words=p.0.borrow().words;
        // read_tx verifies the bytes before store_tx_head. Only the
        // post-store and notification faults leave a visible record.
        assert_eq!(words[0]!=words[1],matches!(fault,"after_store"|"notify"),"{fault}");
        if words[0]!=words[1] {
            assert_eq!(a.reset_after_transport_reset(2),Err(Error::ResetNotEmpty));
            assert_eq!(a.session.registry_window_trace().early,w);
            let bytes=p.take_tx();
            assert_eq!((word(&bytes,8),word(&bytes,20),word(&bytes,44)),(52,7,9));

        }
        a.reset_after_transport_reset(2).unwrap();
        assert_eq!(a.session.registry_window_trace().early,Default::default());
    }
}
#[test]
fn passive_counts_follow_single_remote_requires_receipts(){
    let(mut a,p,three,first)=two_conversions(0,4096,1);
    assert_ne!(follow_ad(&mut a,&p),first);
    follow_ack(&mut a,&p);
    assert_eq!(a.session.registry_window_trace().early.follow,[first,1,1,0,0]);
    assert_eq!(a.session.registry_window_trace().early.sent,0);
    for kind in [7,1] {
        p.push(&crate::control(14,2,41));
        assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::TransmitDone)));
        assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:41,last_fragment:true})));
        assert_eq!(word(&p.take_tx(),20),kind);
    }
    p.push(&crate::control(14,2,41));
    assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(three))));
}
#[test]
fn passive_counts_follow_ordinary_credit_cancels_special_turn(){
    let(mut a,p,_,_)=follow_prefix(0,true,true,4096,3);
    follow_credit(&mut a,&p,41,0x5000,0x22);
    let first=follow_ad(&mut a,&p);
    follow_ack(&mut a,&p);
    follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);
    let w=a.session.registry_window_trace().early;
    assert_eq!(w.follow,[first,1,1,0,0]);
    assert_eq!(w.sent,1);
    follow_request(&mut a,&p,first);
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:43,last_fragment:true})));
    let packet=p.take_tx();
    assert_eq!((word(&packet,20),packet[49]),(1,3));
    assert_ne!(follow_ad(&mut a,&p),first);
    follow_ack(&mut a,&p);
    assert_eq!(a.session.registry_window_trace().early.follow,w.follow);
}
#[test]
fn passive_counts_follow_uncertain_ad_or_ack_never_authorizes(){
    for fault in ["intent_head_before","intent_head_after","ack_head_before","ack_head_after"] {
        let(mut a,p,_,_)=follow_prefix(0,true,true,4096,3);
        follow_credit(&mut a,&p,41,0x5000,0x22);
        let first=a.session.registry_window_trace().early.follow[0];
        let ack=fault.starts_with("ack");
        if ack {assert_eq!(follow_ad(&mut a,&p),first);}
        p.0.borrow_mut().fail=Some(fault);
        assert!(a.publish_next(1).is_err(),"{fault}");
        p.0.borrow_mut().fail=None;
        assert_eq!(a.publish_next(1),Err(Error::Quarantined));
        assert_eq!(a.session.registry_window_trace().early.follow,[first,u32::from(ack),0,0,0]);
    }
}
#[test]
fn passive_counts_follow_unrelated_or_unconfirmed_cannot_arm(){
    for (confirm,older,capacity) in [(false,true,4096),(true,false,4096),(true,true,52),(true,true,32)] {
        let(mut a,p,_,_)=follow_prefix(0,confirm,older,capacity,3);
        if !older {follow_credit(&mut a,&p,41,crate::qcom_servreg::LOCAL_PORT,9);}
        let _=follow_ad(&mut a,&p);
        follow_ack(&mut a,&p);
        assert_eq!(a.session.registry_window_trace().early.follow,[0;5]);
    }
}
