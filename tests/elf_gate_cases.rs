// A live, full receive pool. The modem asks for 108 bytes. Returning a separate
// TFTP record lets the ordinary writer reserve the backing for a fresh grant.
fn gate_prefix(wrap:u32, confirm:bool, older:bool, capacity:u32, count:u32)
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
    let tftp=packet(1,0x21,0x5000,older,b"\x00\x01/readwrite/modem_efs\x00octet\x00");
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
fn gate_grant(a:&mut Adapter<Fake>,p:&Fake) {
    let Ok(Transmit::Session(Published::ReceiveIntent(id)))=a.publish_next(1)
        else {panic!("expected advertisement")};
    let ad=p.take_tx();
    if let Some(first)=a.session.registry_window_trace().predecessor.and_then(|t|t.grant) {
        assert_eq!(id,first.intent);
    }
    assert_eq!((ad[0],word(&ad,12)),(5,id));
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));
    assert_eq!(p.take_tx(),crate::control(8,1,1));
}
#[test]
fn passive_counts_gate_converted_tx3_preserves_first_credit_and_grant() {
    for wrap in [0,0x3ff8] {
        let(mut a,p,three,_)=gate_prefix(wrap,true,true,4096,3);
        assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::Data{
            remote_intent:41,last_fragment:true})));
        let b=p.take_tx();
        assert_eq!((word(&b,8),word(&b,20),word(&b,28),word(&b,44)),(52,7,0x5000,0x21));
        gate_grant(&mut a,&p);
        assert!(!a.session.reply_fully_published(&three));
    }
}

fn assert_credit_buckets(a:&Adapter<Fake>) {
    let w=a.session.registry_window_trace().early;
    let [behind,head]=w.grant_passes;
    assert_eq!(behind.iter().sum::<u32>(),w.behind);
    assert_eq!(head.iter().sum::<u32>(),w.head);
    assert_eq!(w.passes,w.no_fit+w.behind+w.head);
}

#[test]
fn passive_counts_gate_receipts_distinct_and_tx3_after_both_credits() {
    let(mut a,p,three,_)=gate_prefix(0x3ff8,true,true,4096,3);
    assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:41,..}))));
    let first=p.take_tx();
    assert_eq!(word(&first,20),7);
    let w=a.session.registry_window_trace().early;
    assert_eq!(w.tx3_loan,[2,1]);
    assert_eq!(w.first_other.unwrap()[..2],[0x5000,0x21]);
    assert_eq!(w.grant_passes[0][3],1);
    gate_grant(&mut a,&p);
    assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:42,..}))));
    let elf=p.take_tx();
    assert_eq!((word(&elf,20),word(&elf,28),word(&elf,44)),(7,crate::qcom_servreg::LOCAL_PORT,9));
    assert_eq!(a.session.registry_window_trace().early.sent,1);
    assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:43,..}))));
    let tx3=p.take_tx();
    assert_eq!((word(&tx3,8),word(&tx3,20),tx3[49]),(88,1,3));
    for id in [42,41] {
        p.push(&crate::control(14,2,id));
        assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::TransmitDone)));
    }
    p.push(&crate::control(14,2,43));
    assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(three))));
    assert_credit_buckets(&a);
}

#[test]
fn passive_counts_gate_one_modem_buffer_cannot_be_reused_without_return() {
    let(mut a,p,three,_)=gate_prefix(0,true,true,4096,1);
    assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:41,..}))));
    let _=p.take_tx();
    gate_grant(&mut a,&p);
    for _ in 0..3 {
        assert!(!matches!(a.publish_next(1).unwrap(),Transmit::Session(Published::Data{..})));
        assert!(!a.session.reply_fully_published(&three));
    }
    assert_eq!(a.session.registry_window_trace().early.sent,0);
    for kind in [7,1] {
        p.push(&crate::control(14,2,41));
        assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::TransmitDone)));
        assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:41,..}))));
        let b=p.take_tx();
        assert_eq!(word(&b,20),kind);
    }
    p.push(&crate::control(14,2,41));
    assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(three))));
    assert_credit_buckets(&a);
}

#[test]
fn passive_counts_gate_no_predecessor_exact_credit_only() {
    let(mut a,p,_,_)=gate_prefix(0,true,false,4096,3);
    assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:41,..}))));
    let wire=p.take_tx();
    assert_eq!((word(&wire,20),word(&wire,28),word(&wire,44)),(7,crate::qcom_servreg::LOCAL_PORT,9));
    let w=a.session.registry_window_trace().early;
    assert_eq!(w.tx3_loan,[4,1]);
    assert_eq!((w.sent,w.first_other),(1,None));
    assert_eq!(w.grant_passes[1][3],1);
    gate_grant(&mut a,&p);
    assert_credit_buckets(&a);
}

#[test]
fn passive_counts_gate_unconfirmed_and_small_intents_do_not_lend() {
    for (confirm,capacity) in [(false,4096),(true,52),(true,32)] {
        let(mut a,p,_,_)=gate_prefix(0,confirm,true,capacity,3);
        gate_grant(&mut a,&p);
        assert_eq!(a.session.registry_window_trace().early.tx3_loan,[0,0]);
        assert_credit_buckets(&a);
    }
}

#[test]
fn passive_counts_gate_blocked_credit_spent_then_normal_retry() {
    for older in [false,true] {
        let(mut a,p,_,_)=gate_prefix(0x3ff8,true,older,4096,3);
        fill_usable_fifo(&mut a);
        p.clear();
        assert_eq!(a.publish_next(1),Ok(Transmit::Blocked{read_notification_sent:true}));
        let b=p.take_tx();
        assert_eq!(&b[FIFO_BYTES-TX_RESERVE..],&[13,0,0,0,0,0,0,0]);
        let w=a.session.registry_window_trace().early;
        assert_eq!(w.tx3_loan,[if older{2}else{4},2]);
        assert_eq!((w.sent,w.first_other,w.priority_commits),(0,None,0));
        assert_eq!(w.fifo.causes,[0,0,0,1]);
        gate_grant(&mut a,&p);
        assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:41,..}))));
        let wire=p.take_tx();
        assert_eq!(word(&wire,20),7);
        assert_eq!(word(&wire,44),if older{0x21}else{9});
        assert_eq!(a.session.registry_window_trace().early.tx3_loan,w.tx3_loan);
        assert_credit_buckets(&a);
    }
}

#[test]
fn passive_counts_gate_fault_quarantine_and_generation_reset() {
    let(mut a,p,_,_)=gate_prefix(0,true,true,4096,3);
    p.0.borrow_mut().corrupt_readback=true;
    assert_eq!(a.publish_next(1),Err(Error::Readback));
    assert_eq!(a.publish_next(1),Err(Error::Quarantined));
    let w=a.session.registry_window_trace().early;
    assert_eq!(w.tx3_loan,[2,3]);
    assert_eq!((w.sent,w.first_other,w.priority_commits),(0,None,0));
    assert_eq!(a.reset_after_transport_reset(1),Err(Error::StaleGeneration));
    p.0.borrow_mut().observation.generation=2;
    a.reset_after_transport_reset(2).unwrap();
    assert_eq!(a.session.registry_window_trace().early,Default::default());
}

#[test]
fn passive_counts_gate_guarded_rx_deferral_cannot_publish_credit() {
    let(mut a,p,_,_)=gate_prefix(0,true,true,4096,3);
    p.push(&crate::control(13,0,0));
    let before=p.0.borrow().words[1];
    assert_eq!(a.publish_tx4_credit_ack_guarded(1),Ok(Transmit::Idle));
    assert_eq!(p.0.borrow().words[1],before);
    let w=a.session.registry_window_trace().early;
    // The entry veto is before writer selection. Preserve the unused turn.
    assert_eq!(w.tx3_loan,[0,0]);
    assert_eq!(w.fifo.causes,[0,0,0,0]);
    assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));
    assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:41,..}))));
    assert_eq!(word(&p.take_tx(),44),0x21);
    assert_eq!(a.session.registry_window_trace().early.tx3_loan,[2,1]);
    gate_grant(&mut a,&p);
    assert_credit_buckets(&a);
}

#[test]
fn passive_counts_gate_checked_late_arrival_spends_turn_without_head() {
    let(mut a,p,_,_)=gate_prefix(0x3ff8,true,true,4096,3);
    let before=p.0.borrow().words[1];
    p.0.borrow_mut().append_notification_on_write=true;
    assert_eq!(a.publish_tx4_credit_ack_guarded(1),Ok(Transmit::Idle));
    assert_eq!(p.0.borrow().words[1],before);
    let w=a.session.registry_window_trace().early;
    assert_eq!(w.tx3_loan,[2,2]);
    assert_eq!(w.fifo.causes,[0,0,1,0]);
    assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));
    gate_grant(&mut a,&p);
    assert_credit_buckets(&a);
}

#[test]
fn passive_counts_gate_no_second_loan_on_same_reply() {
    let(mut a,p,_,_)=gate_prefix(0,true,true,4096,3);
    let first=a.session.registry_window_trace().predecessor.unwrap().grant.unwrap().intent;
    assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:41,..}))));
    assert_eq!(word(&p.take_tx(),44),0x21);
    gate_grant(&mut a,&p);
    let next=packet(1,0x23,0x5000,false,b"\x00\x01/readwrite/modem_efs\x00octet\x00");
    let Event::TftpRequest(req)=a.session.ingest(1,&crate::data(first,&next)).unwrap() else{panic!("second request")};
    a.session.finish_tftp_request(&req).unwrap();
    assert_eq!(a.session.ingest(1,&crate::control(7,2,108)),Ok(Event::ReceiveIntentRequest{granted:false}));
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(first))));
    p.take_tx();
    let Ok(Transmit::Session(Published::ReceiveIntent(second)))=a.publish_next(1)
        else{panic!("second grant needs its own ad")};
    assert_ne!(first,second);
    assert_eq!(word(&p.take_tx(),12),second);
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));
    assert_eq!(p.take_tx(),crate::control(8,1,1));
    assert_eq!(a.session.registry_window_trace().early.tx3_loan,[2,1]);
    assert_credit_buckets(&a);
}
