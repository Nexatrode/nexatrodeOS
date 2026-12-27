fn receipt_clock() -> u64 {
    use std::sync::atomic::{AtomicU64, Ordering};
    static CLOCK: AtomicU64 = AtomicU64::new(100);
    CLOCK.fetch_add(1, Ordering::Relaxed)
}
#[test]
fn passive_counts_receipt_separate_credit_and_tx3() {
    for (wrap, cmd) in [(0,6),(0x3ff8,14)] {
        let (mut a,p,three,_)=two_conversions(wrap,4096,3);
        a.set_registry_ack_clock(receipt_clock);
        assert!(a.elf_credit_receipt().is_none());
        follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);
        let armed=a.elf_credit_receipt().unwrap();
        assert_eq!(armed.remote,42);
        assert!(!armed.fifo.finished && armed.fifo.peer_tail_at.is_none());
        a.ring.sample().unwrap();
        let read=a.elf_credit_receipt().unwrap().fifo.peer_tail_at.unwrap();
        follow_ad(&mut a,&p);
        follow_ack(&mut a,&p);
        assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::Data{remote_intent:43,last_fragment:true})));
        p.take_tx();
        p.push(&crate::control(14,2,41));
        p.push(&crate::control(cmd,2,42));
        p.push(&crate::control(14,2,43));
        a.ring.sample().unwrap();
        let before_decode=receipt_clock();
        assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::TransmitDone)));
        assert!(!a.elf_credit_receipt().unwrap().fifo.finished);
        assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::TransmitDone)));
        let done=a.elf_credit_receipt().unwrap();
        assert!(done.fifo.finished);
        assert_eq!(done.seen,[1,0,0,0,0,0]);
        let bounds=done.fifo.completion.unwrap();
        assert_eq!(bounds.bytes_ahead,Some(8));
        assert!(read < bounds.last_absent.unwrap());
        assert!(bounds.last_absent < bounds.first_visible);
        assert!(bounds.first_visible.unwrap()<before_decode);
        assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(three))));
        assert_eq!(a.elf_credit_receipt().unwrap(),done);
        assert!(a.registry_reply_fifo().unwrap().finished);
    }
}
#[test]
fn passive_counts_receipt_fallback_and_no_clock() {
    let(mut a,p,_,_)=two_conversions(0,4096,3);
    follow_block(&mut a,&p);
    assert!(a.elf_credit_receipt().is_none());
    follow_ad(&mut a,&p);
    follow_ack(&mut a,&p);
    follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);
    p.push(&crate::control(6,2,42));
    assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::TransmitDone)));
    let done=a.elf_credit_receipt().unwrap();
    assert!(done.fifo.finished);
    assert_eq!(done.seen,[0;6]);
    let bounds=done.fifo.completion.unwrap();
    assert_eq!((done.fifo.peer_tail_at,bounds.last_absent,bounds.first_visible),(None,None,None));
    assert_eq!(bounds.bytes_ahead,Some(0));
}
#[test]
fn passive_counts_receipt_no_claim_for_bad_id_or_generation() {
    let(mut a,p,_,_)=two_conversions(0,4096,3);
    follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);
    p.push(&crate::control(14,2,99));
    assert!(a.poll_receive(2).is_err());
    assert!(!a.elf_credit_receipt().unwrap().fifo.finished);
    assert!(a.poll_receive(1).is_err());
    assert!(!a.elf_credit_receipt().unwrap().fifo.finished);
}

#[test]
fn passive_counts_receipt_compact_history_matches_registry() {
    // Partial TX consumption, existing unread bytes, split RX records, clock
    // loss, unknown head advances and eviction of the exact target span.
    for clock in [false,true] {
        let t = |x| clock.then_some(x);
        for initial in [0usize,8,64] {
            for steps in [0,1,2,RX_HEAD_HISTORY-1,RX_HEAD_HISTORY,RX_HEAD_HISTORY+8] {
                let mut expected=RegistryReplyWindow::new(24,initial,t(1));
                let mut actual=CreditWindow::new(24,initial,t(1));
                let mut unread=initial;
                for n in 0..steps {
                    let advance=[8,16,24,72][n%4];
                    unread+=advance;
                    let start=t(2+2*n as u64);
                    let end=t(3+2*n as u64);
                    expected.sample(8,advance,unread,start,end);
                    actual.sample(8,advance,unread,start,end);
                    assert_eq!(actual.trace,expected.trace);
                }
                for pending in (8..=unread).step_by(8) {
                    assert_eq!(actual.bounds(pending,8),expected.rx.bounds(pending,8));
                }
                actual.finish(unread,8);
                expected.finish(unread,8);
                assert_eq!(actual.trace,expected.trace);
                actual.sample(72,8,8,t(101),t(102));
                actual.finish(8,8);
                assert_eq!(actual.trace,expected.trace);
            }
        }
    }
}

#[test]
fn passive_counts_receipt_reset_and_quarantine() {
    for fault in [true,false] {
        let(mut a,p,_,_)=two_conversions(0x3ff8,4096,3);
        a.set_registry_ack_clock(receipt_clock);
        if fault {
            p.0.borrow_mut().fail=Some("notify");
            assert!(a.publish_next(1).is_err());
            assert!(a.elf_credit_receipt().is_none());
            p.0.borrow_mut().fail=None;
            p.take_tx();
        } else {
            follow_credit(&mut a,&p,42,crate::qcom_servreg::LOCAL_PORT,9);
            p.push(&crate::control(13,0,0));
            assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));
            assert_eq!(a.elf_credit_receipt().unwrap().seen,[0,0,0,0,0,1]);
            assert_eq!(a.reset_after_transport_reset(1),Err(Error::StaleGeneration));
            assert!(a.elf_credit_receipt().is_some());
        }
        p.0.borrow_mut().observation.generation=2;
        a.reset_after_transport_reset(2).unwrap();
        assert!(a.elf_credit_receipt().is_none());
    }
}
