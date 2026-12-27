// Exercise the checked FIFO with a real confirmed ELF request and a pending
// reusable return. No direct writes to diagnostic counters.
fn credit_block_prefix(wrap:u32) -> (Adapter<Fake>,Fake,u32) {
    let (s,id,_,_)=between_prefix(false,true);
    let (mut a,p)=attach(s,wrap);
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(id))));
    assert_eq!(p.take_tx()[0],14);
    assert!(a.session.reusable_intent_ack_pending());
    p.clear();
    (a,p,id)
}

#[test]
fn passive_counts_rx_entry_checked_and_late_on_real_reuse_ack() {
    for wrap in [0,0x3ff8] {
        for phase in 0..3 {
            let (mut a,p,id)=credit_block_prefix(wrap);
            let incoming=crate::control(13,0,0);
            if phase==2 { p.0.borrow_mut().reuse_ack_late_rx=Some(incoming); }
            else { p.push(&incoming); }
            let before=p.0.borrow().words[1];
            let result=if phase==0 {a.publish_reuse_ack_rx_turn(1,id)} else {a.publish_next(1)};
            assert_eq!(result,Ok(Transmit::Idle));
            assert_eq!(p.0.borrow().words[1],before);
            assert!(!p.log().iter().any(|o|matches!(o,Op::Head(_))));
            let w=a.session.registry_window_trace().early;
            assert_eq!(w.blocked,1);
            assert_eq!(w.fifo.causes,[[1,0,0,0],[0,1,0,0],[0,0,1,0]][phase]);
            assert_eq!(w.fifo.kinds,[0,1,0,0,0,0,0]);
            assert_eq!(w.fifo.reuse,1);
            assert_eq!(w.fifo.rx_max,8);
            assert_eq!(w.fifo.rx_short,0);
            assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));
            assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));
            assert_eq!(p.take_tx(),[8,0,1,0,1,0,0,0]);
            assert_eq!(a.session.registry_window_trace().early.fifo,w.fifo);
        }
    }
}

#[test]
fn passive_counts_twelve_deferrals_rx_or_tx_without_changing_order() {
    for rx in [true,false] {
        let (mut a,p,_)=credit_block_prefix(0x3ff8);
        if rx { p.push(&crate::control(13,0,0)); }
        else {
            fill_usable_fifo(&mut a);
        }
        p.clear();
        for _ in 0..12 {
            let event=a.publish_next(1).unwrap();
            if rx {assert_eq!(event,Transmit::Idle);} else {assert!(matches!(event,Transmit::Blocked{..}));}
        }
        let w=a.session.registry_window_trace().early;
        assert_eq!((w.blocked,w.sent,w.no_fit,w.behind),(12,0,0,0));
        assert_eq!(w.fifo.causes,if rx {[0,12,0,0]}else{[0,0,0,12]});
        assert_eq!(w.fifo.kinds,[0,12,0,0,0,0,0]);
        assert_eq!(w.fifo.reuse,12);
        assert!(a.session.reusable_intent_ack_pending());
        if rx {assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));}
        else {p.take_tx();}
        assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));
        assert_eq!(p.take_tx(),[8,0,1,0,1,0,0,0]);
        for _ in 0..12 {
            a.publish_next(1).unwrap();
            if a.session.registry_window_trace().early.sent==1 {break;}
        }
        let end=a.session.registry_window_trace().early;
        assert_eq!(end.sent,1);
        assert_eq!(end.fifo,w.fifo);
    }
}

#[test]
fn passive_counts_fault_and_reset_separate_from_retry() {
    let (mut a,p,_)=credit_block_prefix(0);
    p.push(&crate::control(13,0,0));
    assert_eq!(a.publish_next(1),Ok(Transmit::Idle));
    assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));
    p.0.borrow_mut().corrupt_readback=true;
    assert_eq!(a.publish_next(1),Err(Error::Readback));
    assert_eq!(a.publish_next(1),Err(Error::Quarantined));
    let w=a.session.registry_window_trace().early;
    assert_eq!((w.blocked,w.sent,w.fifo.causes),(1,0,[0,1,0,0]));
    assert_eq!(a.reset_after_transport_reset(1),Err(Error::StaleGeneration));
    assert_eq!(a.session.registry_window_trace().early,w);
    p.0.borrow_mut().observation.generation=2;
    a.reset_after_transport_reset(2).unwrap();
    assert_eq!(a.session.registry_window_trace().early,Default::default());
}

fn fill_usable_fifo(a:&mut Adapter<Fake>) {
    let mut left=FIFO_BYTES-TX_RESERVE;
    while left!=0 {
        let n=left.min(core::MAX_TX_RECORD_BYTES)/8*8;
        assert!(a.ring.write_checked(&vec![0;n],0,false).unwrap());
        left-=n;
    }
}

#[test]
fn passive_counts_both_conditions_preserving_rx_precedence() {
    let (mut a,p,_)=credit_block_prefix(0);
    fill_usable_fifo(&mut a);
    p.push(&crate::control(13,0,0));
    assert_eq!(a.publish_next(1),Ok(Transmit::Idle));
    let b=a.session.registry_window_trace().early.fifo;
    assert_eq!(b.causes,[0,1,0,0]);
    assert_eq!(b.first,Some([1,8,0,8]));
    assert_eq!((b.rx_short,b.rx_unknown,b.max_shortfall),(1,0,0));
    assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));
    assert!(matches!(a.publish_next(1),Ok(Transmit::Blocked{..})));
    let b=a.session.registry_window_trace().early.fifo;
    assert_eq!(b.causes,[0,1,0,1]);
    assert_eq!(b.first,Some([1,8,0,8]));
    assert_eq!((b.rx_short,b.max_shortfall,b.tx_min),(1,8,Some(0)));
}

#[test]
fn passive_counts_exact_credit_only_when_selected() {
    let (mut a,p,_)=credit_block_prefix(0x3ff8);
    assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::IntentRequestAck{granted:true})));
    p.take_tx();
    for _ in 0..8 {
        fill_usable_fifo(&mut a);
        assert!(matches!(a.publish_next(1),Ok(Transmit::Blocked{..})));
        p.take_tx();
        let w=a.session.registry_window_trace().early;
        assert_eq!(w.blocked,w.fifo.causes[3]);
        assert_eq!(w.fifo.reuse,0);
        let event=a.publish_next(1).unwrap();
        let bytes=p.take_tx();
        if w.fifo.kinds[6]==1 {
            assert!(matches!(event,Transmit::Session(Published::Data{last_fragment:true,..})));
            assert_eq!(a.session.registry_window_trace().early.sent,1);
            assert_eq!(w.fifo.max_shortfall,bytes.len() as u32);
            return;
        }
        assert_eq!(a.session.registry_window_trace().early.sent,0);
    }
    panic!("credit was never selected");
}
