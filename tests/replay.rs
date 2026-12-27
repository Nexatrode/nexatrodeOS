include!("sunfish_mpss_linux_transport_test.rs");

#[test]
fn passive_counts_before_dispatch_even_on_rejected_destination() {
    for port in [0x5000, 0x5ffe, 0] {
        let (peer, mut owner) = owner();
        owner.prepare_tftp_server(0x5000).unwrap();
        owner.start_control().unwrap();
        let mut intents = control(5, 2, 8);
        for id in 0u32..8 {
            intents.extend(4096u32.to_le_bytes());
            intents.extend(id.to_le_bytes());
        }
        peer.push(&intents);
        let mut irqs = Irqs::default();
        owner.notified(8, &mut irqs).unwrap();
        peer.take_tx();
        owner_control_peer_hello(&peer, &mut owner, &mut irqs);
        take_owner_datagrams(&peer, &mut owner, &mut irqs);
        let request = owner.offer_receive().unwrap();
        owner.notified(8, &mut irqs).unwrap();
        peer.take_tx();
        assert_eq!(owner.passive_rx(), [0; 3]);
        let rrq = tftp_rrq(b"/readonly/firmware/image/wlanmdsp.mbn", &[(b"tsize", b"0")]);
        peer.push(&data(request, &tftp_qrtr(&rrq, 0x6000, port)));
        let result = owner.notified(1, &mut irqs);
        if port == 0x5000 {
            result.unwrap();
            assert_eq!(owner.passive_rx(), [1, 1, 1]);
            assert_eq!(owner.tftp_wire_counts()[2], 1);
            assert!(owner.pending_tftp_request().is_some());
        } else if port == 0x5ffe {
            // The existing server also routes transfer-port traffic to the parser.
            result.unwrap();
            assert_eq!(owner.passive_rx(), [0, 1, 0]);
            assert_eq!(owner.tftp_wire_counts()[2], 1);
        } else {
            assert!(result.is_err());
            assert_eq!(owner.passive_rx(), [0, 1, 0]);
            assert_eq!(owner.tftp_wire_counts()[2], 0);
            assert!(owner.pending_tftp_request().is_none());
        }
    }
}

#[path = "../rust/src/pixel_probe_display.rs"]
mod passive_display;

mod passive_panel {
    use super::{Fake, Owner, passive_display::Display, qcom_modem_owner::*};
    type ModemOwner = Owner<Fake>;
    #[derive(Default)]
    pub(super) struct RuntimeDomain {
        pub(super) wlan_query: WlanStateQuery,
        pub(super) wlan_listener: WlanStateListener,
        ipa_complete_seen: bool,
        runtime_started: u64,
        error: u32,
    }
    impl RuntimeDomain {
        // The replay has no event clock. One tick represents one microsecond.
        fn time_from_us(&self, start: Option<u64>, end: Option<u64>) -> u32 {
            start.zip(end).and_then(|(a,b)| b.checked_sub(a))
                .and_then(|n| u32::try_from(n).ok()).unwrap_or(u32::MAX)
        }
    }
    include!("passive_panel.rs");
pub(super) fn check_tx4_display() {
    let pack = RuntimeDomain::tx4_wire_word;
    assert_eq!(pack(0, false, 7, 52, None), 0x00000734);
    assert_eq!(pack(9_001, true, 5, 1, None), 0x00098501);
    assert_eq!(pack(10_999, true, 8, 1, None), 0x000a8801);
    assert_eq!(pack(11_000, true, 14, 0x45, None), 0x000b8e45);
    assert_eq!(pack(12_001, false, 9, 7, Some(4)), 0x000c4407);
    assert_eq!(pack(726_110, true, 9, 4, Some(7)), 0x02d6c704);
    assert_eq!(pack(1_103_289, true, 9, 5, Some(1)), 0x044fc105);
    assert_eq!(pack(u32::MAX, true, 9, 5, None), 0xffff8905);
    assert_eq!(pack(100_000_000, false, 7, 0x134, None), 0xfffe07ff);
    assert_eq!(
        pack(u32::MAX, true, 9, u32::MAX, Some(u32::MAX)),
        0xfffffeff
    );
}

}

#[test]
fn passive_counts_and_render_with_announcements() {
    passive_panel::check_tx4_display();
    let (peer, mut owner, mut irqs) = wlan_query_owner();
    let domain = passive_panel::RuntimeDomain::default();
    wlan_query_announce(&peer, &mut owner, &mut irqs, 0x42, 0xb401, 3);
    let query = domain.wlan_query.snapshot(&owner);
    assert_eq!((query[0], query[4], query[7]), (2, 1, 0));
    assert_eq!(domain.wlan_listener.snapshot(&owner)[0], 1);
    assert!(peer.take_tx().is_empty());
    const PAGE: usize = 1080 * 2340;
    let mut actual = vec![0x55aabbccu32; 2 * PAGE + 2];
    let mut expected = actual.clone();
    let display = unsafe { passive_display::Display::new(actual[1..].as_mut_ptr()) };
    let reference = unsafe { passive_display::Display::new(expected[1..].as_mut_ptr()) };
    domain.show_registry_grant_headers(&display, &owner);
    wlan_query_announce(&peer, &mut owner, &mut irqs, 0x45, 1, 81);
    domain.show_registry_grant_headers(&display, &owner);
    assert_eq!(domain.wlan_query.snapshot(&owner)[7], 1);
    assert!(peer.take_tx().is_empty());
    assert_eq!((actual[0],actual[2*PAGE+1]), (0x55aabbcc,0x55aabbcc));
    assert!(actual[1..=PAGE] == actual[PAGE+1..=2*PAGE]);


    for (n, text) in [(1,"WLAN STAGE COSTS"),(4,"TRACE BAD BIG N TFTP N OMIT CONFIRM CREDITS"),(9,"DRIVER ID RETURN COMMIT PREP Q TRY US TURN"),(10,"IND ID TX RETURN RX US TX3 RX ELF PUB US"),(11,"DRV WATCH TX RX LEFT TAIL US EDGE"),(12,"DRV ABS VIS AHEAD RETURN ENTRY COMMIT US"),(13,"PRE RETURN DONE GRANT ADD CLOSE DATA OTHER"),(14,"IND QUEUE PASS FIT READY SELECT US"),(15,"IND FIRST SLOT LEN FLAGS FIT AD DONE"),(16,"IND PASS NOFIT NOTREADY FLOW WAIT FOLLOW"),(17,"IND AHEAD AD ACK DONE CREDIT DATA REQ"),(18,"IND OUT OK BLOCK OTHER ERROR FLAGS"),(19,"BURST STATE BASE AVAIL PEND RX REUSE"),(20,"WRQ OACK DATA ACK PUB DONE CLOSE US"),(23,"FIRST108 ORD ID SRC DST BYTES FLAGS OP PATH"),
        (24,"WLAN NAME RX 00000000"),(27,"WLFW LIVE 00000001"),(28,"WLFW PORT 00000051")] {
        if matches!(n,4|9|10|11|12|13|14|15|16|17|18|19|20|23) {
            reference.header_label(n,text);
            let missing=u32::MAX;
            let values=match n {
                9 => [0,missing,missing,missing,missing,0],
                10 => [0,missing,missing,missing,missing,missing],
                11 => [0,0,0,0,missing,0],
                12 => [missing;6],
                14..=20 => [missing;6],
                _ => [0;6],
            };
            reference.header_row(n,true,&values.map(|v|(v,8)));
        } else {
            reference.replace_line(n, text);
        }
        let offset = 1 + (180+n*72)*1080;
        assert!(actual[offset..offset+72*1080] == expected[offset..offset+72*1080], "row {n}");
    }
}

#[test]
fn passive_counts_exact_credit_clock() {

    use std::sync::atomic::{AtomicU64,Ordering::Relaxed};
    static CLOCK: AtomicU64 = AtomicU64::new(0);
    for timed in [false,true] {
    let mut session = session();
    if timed { session.set_registry_ack_clock(|| CLOCK.load(Relaxed)); }
    let locator = qcom_servreg::LOCAL_PORT;
    session.register(1, Service::ServiceRegistry, locator).unwrap();
    session.prepare_service_available(1, Service::ServiceRegistry).unwrap();
    session.prepare_tftp_server(1, 0x5000).unwrap();
    session.start_control(1).unwrap();
    let mut advertisement = control(5, 2, 4);
    for intent in 7u32..11 {
        advertisement.extend(4096u32.to_le_bytes());
        advertisement.extend(intent.to_le_bytes());
    }
    assert_eq!(session.ingest(1, &advertisement), Ok(Event::RemoteIntents));

    let publish = |session: &mut Session| {
        let mut frame = Vec::new();
        let event = session.publish_next(1, |bytes| {
            frame.extend_from_slice(bytes);
            Ok(())
        }).unwrap();
        (event, frame)
    };
    let publish_data = |session: &mut Session| {
        for _ in 0..8 {
            if let (Some(Published::Data { remote_intent, last_fragment: true }), frame) =
                publish(session)
            {
                return (remote_intent, frame);
            }
        }
        panic!("expected a complete data record");
    };
    let offer = |session: &mut Session| {
        let id = session.offer_receive(1).unwrap();
        assert_eq!(publish(session).0, Some(Published::ReceiveIntent(id)));
        id
    };
    let complete = |session: &mut Session, intent| {
        session.ingest(1, &control(14, 2, intent)).unwrap()
    };

    let (hello, _) = publish_data(&mut session);
    assert_eq!(complete(&mut session, hello), Event::TransmitDone);
    let id = offer(&mut session);
    assert!(matches!(session.ingest(1, &data(id, &owner_control_frame(2, [0; 4]))),
        Ok(Event::QrtrControl(_))));
    while let (Some(event), _) = publish(&mut session) {
        if let Published::Data { remote_intent, last_fragment: true } = event {
            assert_eq!(complete(&mut session, remote_intent), Event::TransmitDone);
        }
    }

    let mut query = servreg_query_datagram_with_transaction(b"kernel/elf_loader", 5);
    query[16..20].copy_from_slice(&1u32.to_le_bytes());
    let id = offer(&mut session);
    let Event::Request(handle) = session.ingest(1, &data(id, &query)).unwrap()
    else { panic!("expected ELF lookup") };

    // Capture the failed writer callback too. A blocked frame is never a publication.
    CLOCK.store(111, Relaxed);
    let mut blocked = Vec::new();
    for _ in 0..8 {
        let attempt = session.publish_next(1, |bytes| {
            if bytes.first() == Some(&9) {
                blocked.extend_from_slice(bytes);
                Err(qcom_glink_qmi::WriteError::WouldBlock)
            } else { Ok(()) }
        });
        if !blocked.is_empty() {
            assert_eq!(attempt, Err(qcom_glink_qmi::Error::WouldBlock));
            break;
        }
        assert!(attempt.unwrap().is_some());
    }
    assert!(!blocked.is_empty());
    let blocked_trace = session.registry_window_trace().early;
    assert_eq!(blocked_trace.first, timed.then_some(111));
    assert_eq!(blocked_trace.ready, timed.then_some(111));
    assert_eq!(blocked_trace.blocked, 1);
    assert_eq!(blocked_trace.sent, 0);
    CLOCK.store(248, Relaxed);
    let (resume_intent, resume) = publish_data(&mut session);
    assert_eq!(blocked, resume);
    let frozen = session.registry_window_trace().early;
    assert_eq!(frozen.sent, 1);
    assert_eq!(frozen.passes, blocked_trace.passes + 1);
    assert_eq!(frozen.max_gap, if timed {137} else {0});

    let expected: Vec<u8> = [1u32, 7, 1, locator, 0, 20, 0, 9, 7, 1, locator, 0, 0]
        .into_iter().flat_map(u32::to_le_bytes).collect();
    assert_eq!(&resume[16..68], expected);

    let response = qcom_servreg::respond(qcom_servreg::Query {
        service_name: b"kernel/elf_loader",
        domain_offset: 0,
    });
    session.queue_reply(&handle, Reply::Success { optional_tlvs: response.optional_tlvs() }).unwrap();
    session.observe_elf_reply(&handle);
    let credit = session.elf_exchange().unwrap().host_credit.unwrap();
    assert!(credit.requested);
    assert_eq!(credit.remote_intent, Some(resume_intent));
    assert!(!credit.completed);
    assert_eq!(credit.published_at, timed.then_some(248));
    assert_eq!(credit.done_at, None);
    CLOCK.store(500, Relaxed);
    let (elf_intent, _) = publish_data(&mut session);
    assert_ne!(resume_intent, elf_intent);

    let tftp = |session: &mut Session, payload: &[u8]| {
        let id = offer(session);
        let mut packet = qrtr(1, payload);
        packet[12..16].copy_from_slice(&0x21u32.to_le_bytes());
        packet[28..32].copy_from_slice(&0x5000u32.to_le_bytes());
        let Event::TftpRequest(handle) = session.ingest(1, &data(id, &packet)).unwrap()
        else { panic!("expected TFTP packet") };
        session.finish_tftp_request(&handle).unwrap();
        assert_eq!(publish(session).0, Some(Published::ReceiveDone(id)));
    };
    let modem_efs = b"\x00\x01/readwrite/modem_efs\x00octet\x00";
    tftp(&mut session, modem_efs);
    assert!(session.elf_exchange().unwrap().first_tftp_request.is_none());
    assert_eq!(complete(&mut session, elf_intent), Event::ReplyRxDone(handle));
    assert!(!session.elf_exchange().unwrap().host_credit.unwrap().completed);
    assert_eq!(session.elf_exchange().unwrap().host_credit.unwrap().done_at, None);
    CLOCK.store(777, Relaxed);
    assert_eq!(complete(&mut session, resume_intent), Event::TransmitDone);
    let credit = session.elf_exchange().unwrap().host_credit.unwrap();
    assert!(credit.completed);
    assert_eq!(credit.before_reply, Some([true, false]));

    tftp(&mut session, b"\x00\x03\x00\x01");
    assert!(session.elf_exchange().unwrap().first_tftp_request.is_none());
    tftp(&mut session, modem_efs);

    CLOCK.store(1000, Relaxed);
    let id = offer(&mut session);
    let mut other_request = qrtr(1, modem_efs);
    other_request[12..16].copy_from_slice(&0x22u32.to_le_bytes());
    other_request[16..20].copy_from_slice(&1u32.to_le_bytes());
    other_request[28..32].copy_from_slice(&0x5000u32.to_le_bytes());
    let Event::TftpRequest(other_request) = session.ingest(1, &data(id, &other_request)).unwrap()
        else { panic!("expected second TFTP request") };
    session.finish_tftp_request(&other_request).unwrap();
    let (other, _) = publish_data(&mut session);
    assert_eq!(complete(&mut session, other), Event::TransmitDone);
    let old = session.elf_exchange().unwrap().host_credit.unwrap();
    assert_eq!(old.published_at, timed.then_some(248));
    assert_eq!(old.done_at, timed.then_some(777));
    assert_eq!(session.registry_window_trace().early, frozen);
    }
}

#[test]
fn passive_counts_staggered_tx3_without_window() {
    use std::sync::atomic::{AtomicU64,Ordering::Relaxed};
    static T: AtomicU64 = AtomicU64::new(100);
    let mut s=session();
    s.set_registry_ack_clock(|| T.load(Relaxed));
    s.register(1, Service::ServiceRegistry, qcom_servreg::LOCAL_PORT).unwrap();
    s.prepare_service_available(1, Service::ServiceRegistry).unwrap();
    let mut ad=control(5,2,2);
    for i in [7u32,8] {
        ad.extend(4096u32.to_le_bytes());
        ad.extend(i.to_le_bytes());
    }
    s.ingest(1,&ad).unwrap();
    let mut ids=vec![];
    for _ in 0..3 {
        let id=s.offer_receive(1).unwrap();
        assert_eq!(s.publish_next(1, |_| Ok(())).unwrap(), Some(Published::ReceiveIntent(id)));
        ids.push(id);
    }
    let mut receive=|i:usize, name:&[u8]| {
        let mut packet=servreg_query_datagram_with_transaction(name,3+i as u16);
        if i==2 {packet[16..20].copy_from_slice(&1u32.to_le_bytes());}
        let Event::Request(h)=s.ingest(1,&data(ids[i],&packet)).unwrap() else {panic!()};
        h
    };
    let a=receive(0,b"avs/audio");
    let b=receive(1,b"tms/servreg");
    let _elf=receive(2,b"kernel/elf_loader");
    T.store(140,Relaxed);
    s.queue_reply(&a,Reply::Failure{error:3}).unwrap();
    assert_eq!(s.queue_reply(&b,Reply::Failure{error:3}), Err(qcom_glink_qmi::Error::FlowBusy));
    T.store(200,Relaxed);
    for _ in 0..12 {
        if let Some(Published::Data{remote_intent,..})=s.publish_next(1, |_|Ok(())).unwrap(){
            if s.ingest(1,&control(14,2,remote_intent)).unwrap()==Event::ReplyRxDone(a) {break;}
        }
    }
    s.queue_reply(&b,Reply::Failure{error:3}).unwrap();
    let w=s.registry_window_trace();
    assert!(w.target.is_none());
    assert_eq!(w.predecessor.unwrap().done_at,Some(200));
    assert_eq!(w.early.tx3_rx,Some(100));
    assert_eq!(w.early.tx3_first,Some(200));
    assert_eq!(w.early.sent,1);
    assert_eq!(w.early.ready,Some(200));
    s.reset_after_transport_reset(2).unwrap();
    assert_eq!(s.registry_window_trace().early,Default::default());
}

#[test]
fn passive_counts_grant_and_older_credit_with_one_modem_buffer() {
    let mut s = session();
    s.register(1,Service::ServiceRegistry,qcom_servreg::LOCAL_PORT).unwrap();
    s.prepare_service_available(1,Service::ServiceRegistry).unwrap();
    let mut ad=control(5,2,1);
    ad.extend(4096u32.to_le_bytes());
    ad.extend(7u32.to_le_bytes());
    s.ingest(1,&ad).unwrap();
    let mut ids = vec![];
    for _ in 0..2 {
        let id = s.offer_receive(1).unwrap();
        assert_eq!(s.publish_next(1, |_|Ok(())).unwrap(),Some(Published::ReceiveIntent(id)));
        ids.push(id);
    }
    for (id,txn,name) in [(ids[0],3,b"avs/audio".as_slice()),(ids[1],5,b"kernel/elf_loader")] {
        let mut q = servreg_query_datagram_with_transaction(name,txn);
        q[16..20].copy_from_slice(&1u32.to_le_bytes());
        assert!(matches!(s.ingest(1,&data(id,&q)),Ok(Event::Request(_))));
    }
    assert_eq!(s.ingest(1,&control(7,2,108)).unwrap(),Event::ReceiveIntentRequest{granted:true});
    let mut writes=vec![];
    for _ in 0..8 {
        let event=s.publish_next(1, |_|Ok(())).unwrap().unwrap();
        writes.push(event);
        if matches!(event,Published::Data{..}) {break;}
    }
    let ad_pos=writes.iter().position(|o|matches!(o,Published::ReceiveIntent(_))).unwrap();
    let ack_pos=writes.iter().position(|o|matches!(o,Published::IntentRequestAck{granted:true})).unwrap();
    assert!(ad_pos<ack_pos);
    let early=s.registry_window_trace().early;
    assert_eq!(early.sent,0);
    assert!(early.behind>=1 && early.positive>=2);
    assert_eq!(&early.writes[..2],&[1,1]);
    assert_eq!(early.writes[3],1);
    let _ = s.publish_next(1, |_|Ok(()));
    assert!(s.registry_window_trace().early.no_fit>=1);
    assert_eq!(s.ingest(1,&control(14,2,7)).unwrap(),Event::TransmitDone);
    for _ in 0..8 {
        if matches!(s.publish_next(1, |_|Ok(())).unwrap(),Some(Published::Data{..})) {break;}
    }
    let done=s.registry_window_trace().early;
    assert_eq!(done.sent,1);
    assert_eq!(done.passes,done.head+done.no_fit+done.behind);
    assert_eq!(done.writes[3],1);
}
