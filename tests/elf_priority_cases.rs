// Use real, routed requests and an ordinary advertisement unrelated to any grant.
fn priority_prefix(prior:bool, confirm:bool, capacity:u32, wrap:u32)
    -> (Adapter<Fake>,Fake,u32,u32) {
    let mut s=crate::session();
    s.register(1,crate::qcom_modem_services::Service::ServiceRegistry,crate::qcom_servreg::LOCAL_PORT).unwrap();
    s.prepare_service_available(1,crate::qcom_modem_services::Service::ServiceRegistry).unwrap();
    let mut ad=crate::control(5,2,3);
    for id in 41u32..44 { ad.extend(capacity.to_le_bytes()); ad.extend(id.to_le_bytes()); }
    assert_eq!(s.ingest(1,&ad),Ok(Event::RemoteIntents));
    let older=prior.then(||offer(&mut s));
    let elf=offer(&mut s);
    for (intent,txn,name,confirmed) in [(older,3,b"avs/audio".as_slice(),true),
                                        (Some(elf),5,b"kernel/elf_loader",confirm)] {
        if let Some(id)=intent {
            let mut q=crate::servreg_query_datagram_with_transaction(name,txn);
            q[16..20].copy_from_slice(&u32::from(confirmed).to_le_bytes());
            assert!(matches!(s.ingest(1,&crate::data(id,&q)),Ok(Event::Request(_))));
        }
    }
    let waiting=s.offer_receive(1).unwrap();
    let (a,p)=attach(s,wrap);
    (a,p,elf,waiting)
}

#[test]
fn passive_counts_priority_returns_elf_then_sends_normal_credit_before_unbound_ad() {
    for wrap in [0,0x3ff8] { for prior in [true,false] {
        let (mut a,p,elf,waiting)=priority_prefix(prior,true,4096,wrap);
        assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(elf))));
        assert_eq!(p.take_tx()[0],6);
        for i in 0..=u32::from(prior) {
            assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{last_fragment:true,..}))));
            let data=p.take_tx();
            assert_eq!((data.len(),word(&data,8),word(&data,20)),(72,52,7));
            let e=a.session.registry_window_trace().early;
            assert_eq!(e.sent,u32::from(i==u32::from(prior)));
            assert_eq!(e.writes[3],u32::from(prior));
        }
        assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveIntent(waiting))));
    }}
}

#[test]
fn passive_counts_priority_never_splits_grant_or_invents_capacity() {
    for (confirm,cap) in [(false,4096),(true,32)] {
        let (mut a,_,_,waiting)=priority_prefix(false,confirm,cap,0);
        assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveIntent(waiting))));
    }
    let (mut a,p,_,_)=priority_prefix(false,true,4096,0);
    assert_eq!(a.session.ingest(1,&crate::control(7,2,108)),Ok(Event::ReceiveIntentRequest{granted:true}));
    assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveIntent(_)))));
    assert_eq!(p.take_tx()[0],5);
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));
    assert_eq!(p.take_tx()[0],8);
}

#[test]
fn passive_counts_priority_block_spends_turn_and_recovers_through_normal_writer() {
    for block_return in [true,false] {
        let (mut a,p,elf,waiting)=priority_prefix(false,true,4096,0x3ff8);
        if !block_return {
            assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(elf))));
            p.take_tx();
        }
        fill_usable_fifo(&mut a);
        p.clear();
        assert_eq!(a.publish_next(1),Ok(Transmit::Blocked{read_notification_sent:true}));
        assert_eq!(p.log().iter().filter(|op|matches!(op,Op::Head(_))).count(),1);
        let w=a.session.registry_window_trace().early;
        assert_eq!((w.priority_attempts,w.priority_blocks,w.priority_commits,w.sent),
                   if block_return {(1,1,0,0)}else{(5,4,1,0)});
        let wire=p.take_tx();
        assert_eq!(wire.len(),FIFO_BYTES-TX_RESERVE+8);
        assert_eq!(&wire[FIFO_BYTES-TX_RESERVE..],&[13,0,0,0,0,0,0,0]);
        assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveIntent(waiting))));
        assert_eq!(p.take_tx()[0],5);
        if block_return {
            assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(elf))));
            p.take_tx();
        }
        assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{last_fragment:true,..}))));
        assert_eq!(word(&p.take_tx(),20),7);
        let w=a.session.registry_window_trace().early;
        assert_eq!(w.sent,1);
        assert_eq!(w.priority_commits,if block_return {0}else{1});
    }
}

#[test]
fn passive_counts_priority_fault_quarantines_and_reset_clears_turn() {
    let (mut a,p,_,_)=priority_prefix(false,true,4096,0);
    assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(_)))));
    p.take_tx();
    p.0.borrow_mut().corrupt_readback=true;
    assert_eq!(a.publish_next(1),Err(Error::Readback));
    assert_eq!(a.publish_next(1),Err(Error::Quarantined));
    let w=a.session.registry_window_trace().early;
    assert_eq!((w.priority_attempts,w.priority_commits,w.priority_blocks,w.sent),(5,1,0,0));
    p.0.borrow_mut().observation.generation=2;
    a.reset_after_transport_reset(2).unwrap();
    assert_eq!(a.session.registry_window_trace().early,Default::default());
}

#[test]
fn passive_counts_priority_one_turn_between_grants_and_no_split() {
    let (mut a,p,elf,_)=priority_prefix(false,true,4096,0);
    for n in 0..3 {
        assert_eq!(a.session.ingest(1,&crate::control(7,2,108)),Ok(Event::ReceiveIntentRequest{granted:true}));
        match n {
            1=>{ assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(elf))));p.take_tx(); }
            2=>{ assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::Data{last_fragment:true,..}))));
                 assert_eq!(word(&p.take_tx(),20),7); }
            _=>{}
        }
        assert!(matches!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveIntent(_)))));
        assert_eq!(p.take_tx()[0],5);
        assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));
        assert_eq!(p.take_tx()[0],8);
    }
    let w=a.session.registry_window_trace().early;
    assert_eq!((w.priority_attempts,w.priority_commits,w.sent),(5,5,1));
}
