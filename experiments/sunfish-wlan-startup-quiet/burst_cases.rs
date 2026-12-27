mod post_ipa_burst_cases {
    use super::*;
    use std::collections::{HashSet, VecDeque};

    /// Disassembled Hexagon `private-modem.mbn` GLINK remote-intent table:
    /// - `0xc04f00d0`: `CMD_RX_INTENT` (`cmd = 5`) appends `count` `(size, riid)` pairs.
    /// - `0xc04e80e4`: `glinki_dequeue_remote_rx_intent` picks the smallest fitting
    ///   entry (`entry.size >= bytes`, FIFO on ties).
    /// - `0xc04e8588`: `GLINK_CMD_RX_DONE_W_REUSE` (`cmd = 14`) re-enqueues `(orig_size, riid)`,
    ///   while `CMD_RX_DONE` (`cmd = 6`) permanently retires `riid`.
    struct ModemPeer {
        ready: Vec<(u32, u32)>,
        in_flight: Vec<(u32, u32)>,
        grant_requests: u32,
        ap_intent_reqs: u32,
        grant_acks: Vec<bool>,
        done_plain: Vec<u32>,
        done_reuse: Vec<u32>,
        burst_ads: Vec<(u32, u32)>,
        tx_records: Vec<u16>,
        replies: Vec<(u32, Vec<u8>)>,
        ipa_frames: Vec<(u32, Vec<u8>)>,
    }

    impl ModemPeer {
        fn new() -> Self {
            Self {
                ready: Vec::new(),
                in_flight: Vec::new(),
                grant_requests: 0,
                ap_intent_reqs: 0,
                grant_acks: Vec::new(),
                done_plain: Vec::new(),
                done_reuse: Vec::new(),
                burst_ads: Vec::new(),
                tx_records: Vec::new(),
                replies: Vec::new(),
                ipa_frames: Vec::new(),
            }
        }

        fn drain_ap(&mut self, rig: &mut LoRig) -> bool {
            let bytes = rig.peer.take_tx();
            let changed = !bytes.is_empty();
            let mut at = 0;
            while at < bytes.len() {
                let cmd = u16::from_le_bytes([bytes[at], bytes[at + 1]]);
                let param = lo_word(&bytes, at + 4);
                self.tx_records.push(cmd);
                let step = match cmd {
                    5 => {
                        let count = param as usize;
                        if count > 1 {
                            self.burst_ads.push((param, lo_word(&bytes, at + 12)));
                        }
                        for i in 0..count {
                            let size = lo_word(&bytes, at + 8 + i * 8);
                            let riid = lo_word(&bytes, at + 12 + i * 8);
                            self.ready.push((size, riid));
                        }
                        8 + count * 8
                    }
                    6 => {
                        let pos = self
                            .in_flight
                            .iter()
                            .position(|&(_, id)| id == param)
                            .expect("retired intent must have been in flight");
                        self.in_flight.remove(pos);
                        self.done_plain.push(param);
                        8
                    }
                    14 => {
                        let pos = self
                            .in_flight
                            .iter()
                            .position(|&(_, id)| id == param)
                            .expect("reused intent must have been in flight");
                        let orig = self.in_flight.remove(pos);
                        self.ready.push(orig);
                        self.done_reuse.push(param);
                        8
                    }
                    8 => {
                        self.grant_acks.push(param != 0);
                        8
                    }
                    7 => {
                        self.ap_intent_reqs += 1;
                        8
                    }
                    13 => 8,
                    9 => {
                        let n = lo_word(&bytes, at + 8) as usize;
                        assert_eq!(lo_word(&bytes, at + 12), 0);
                        let packet = bytes[at + 16..at + 16 + n].to_vec();
                        if lo_word(&packet, 4) == 1
                            && [LO_SERVER, LO_CLIENT].contains(&lo_word(&packet, 12))
                        {
                            self.ipa_frames.push((param, packet));
                        } else {
                            if lo_word(&packet, 4) == 1 {
                                self.replies.push((param, packet.clone()));
                            }
                            rig.peer.push(&control(14, 2, param));
                            if lo_word(&packet, 16) == 1 {
                                let credit = rig.credit(&packet);
                                self.send_best_fit(rig, &credit);
                            }
                        }
                        (16 + n + 7) & !7
                    }
                    _ => panic!("unexpected AP GLINK command {cmd}"),
                };
                at += step;
            }
            assert_eq!(at, bytes.len());
            changed
        }

        fn dequeue_best_fit(&mut self, needed: u32) -> Option<(u32, u32)> {
            let mut best: Option<(usize, u32)> = None;
            for (idx, &(size, _)) in self.ready.iter().enumerate() {
                if size >= needed && best.is_none_or(|(_, best_size)| size < best_size) {
                    best = Some((idx, size));
                }
            }
            best.map(|(idx, _)| {
                let entry = self.ready.remove(idx);
                self.in_flight.push(entry);
                entry
            })
        }

        fn pump(&mut self, rig: &mut LoRig) {
            for _ in 0..96 {
                let (tp, sp) = if let Some(h) = rig.handlers.as_mut() {
                    let c = rig
                        .owner
                        .notified_with_handlers(8, h, &mut rig.irqs)
                        .unwrap();
                    (c.transport, c.service)
                } else {
                    (
                        rig.owner.notified(8, &mut rig.irqs).unwrap(),
                        qcom_modem_owner::ServiceProgress::Idle,
                    )
                };
                let reg = rig
                    .owner
                    .dispatch_service_registry_step(&mut rig.irqs)
                    .unwrap();
                let qmi = rig
                    .owner
                    .service_linux_ipa_step(rig.now, &mut rig.irqs)
                    .unwrap();
                let out = self.drain_ap(rig);
                let busy = matches!(
                    qmi,
                    LP::Discovered | LP::Prepared | LP::Queued | LP::Committed | LP::ResponseAccepted
                ) || matches!(
                    sp,
                    qcom_modem_owner::ServiceProgress::Progress
                        | qcom_modem_owner::ServiceProgress::ReplyQueued
                ) || matches!(
                    reg,
                    qcom_modem_owner::ServiceProgress::Progress
                        | qcom_modem_owner::ServiceProgress::ReplyQueued
                );
                if tp.received == 0 && tp.published == 0 && !busy && !out {
                    return;
                }
            }
            panic!("owner failed to settle in ModemPeer::pump");
        }

        fn send_best_fit(&mut self, rig: &mut LoRig, packet: &[u8]) -> (u32, u32) {
            let needed = packet.len() as u32;
            for _ in 0..16 {
                if let Some((size, riid)) = self.dequeue_best_fit(needed) {
                    rig.peer.push(&data(riid, packet));
                    return (size, riid);
                }
                self.grant_requests += 1;
                rig.peer.push(&control(7, 2, needed.max(108)));
                self.pump(rig);
            }
            panic!("modem peer stalled waiting for AP RX intent for {needed} bytes");
        }
    }

    fn servreg_lookup(txn: u16, name: &[u8]) -> Vec<u8> {
        crate::servreg_query_datagram_with_transaction(name, txn)
    }

    fn setup_at_driver_tx(tftp: bool) -> (LoRig, ModemPeer, (u32, Vec<u8>)) {
        let mut s = lo_session();
        if tftp {
            s.prepare_tftp_server(1, 0x5000).unwrap();
        }
        let mut rig = LoRig::from_session_with_intents(10, true, s, false, true, 16384);
        rig.owner.set_rmtfs_event_clock(|| 10);
        rig.owner.enable_ipa_driver_receipt();
        let init = rig.next();
        rig.ack(&init, true);
        rig.init_response(0, 0, 0).unwrap();
        rig.request(0x20, 1);
        let reg = rig.next();
        rig.ack(&reg, true);

        assert_eq!(rig.owner.service_post_ipa_burst(&mut rig.irqs), Ok(false));
        assert_eq!(rig.owner.post_ipa_burst_trace().unwrap().state, 0);

        rig.request(0x35, 2);
        let driver = rig.next();
        assert_eq!(&driver.1[32..37], &[2, 2, 0, 0x35, 0]);

        let mut modem = ModemPeer::new();
        for id in rig.available.drain(..) {
            modem.ready.push((16384, id));
        }
        (rig, modem, driver)
    }

    /// Exact reproduction of `IMG_0255` (`POST IPA BURST EARLY`):
    /// At `DRIVER TX` (`11,059,219 us`), `DRV WATCH RX = 112` bytes are ALREADY unread
    /// in the RX FIFO (`72`-byte `NEW_SERVER` + `40`-byte `CMD_RX_INTENT(count=4)`),
    /// and MPSS continuously streams `>= WORK_BUDGET` (`16`) control/data packets
    /// (`NEW_SERVER`s + `BIG RX` + `DEL_CLIENT`s + `TX3` + `TX4` + `ELF` + post-ELF
    /// `FIRST108` `108`-byte `RRQ /readwrite/mcfg.tmp`) as fast as AP RX intents appear,
    /// without waiting for the owner to go idle between packets.
    ///
    /// - Under `early-v1` (`not(burst_priority_candidate)`), every writer pass inside
    ///   `Owner::work` matches `Advertising`, `IntentAck`, `Done`, or `Data` ahead of
    ///   `post_ipa_burst_ready_early()`, starving `BurstAdvertise` until AFTER `BIG RX`,
    ///   `TX3..ELF`, and `FIRST108` (`big_id < first108_id < burst_base`, `grants > 0`),
    ///   matching `IMG_0255` (`BIG ID = 50 < FIRST108 ID = 81 < BURST BASE = 94`).
    /// - Under `priority-v1` (`burst_priority_candidate`), `post_ipa_burst_ready_priority()`
    ///   fires on the VERY FIRST writer pass at `DRIVER TX` (`burst_base < big_id`,
    ///   `grants == 0`, `first108_sz == 256`, `burst_base <= first108_id < burst_base + 32`).
    #[test]
    fn post_ipa_burst_preempts_unread_rx_and_ready_tx_storm_at_driver_tx() {
        use qcom_glink_qmi::{Event as QmiEvent, Published};

        assert_eq!(core::mem::size_of::<Session>(), 143_064);

        let mut s = lo_session();
        s.prepare_tftp_server(1, 0x5000).unwrap();
        s.start_control(1).unwrap();
        let mut remote_boot = control(5, 2, 8);
        for id in 50u32..58 {
            remote_boot.extend(4096u32.to_le_bytes());
            remote_boot.extend(id.to_le_bytes());
        }
        s.ingest(1, &remote_boot).unwrap();

        let mut modem = ModemPeer::new();
        for _ in 0..16 {
            let mut raw = Vec::new();
            let Some(ev) = s
                .publish_next(1, |w| {
                    raw.extend_from_slice(w);
                    Ok(())
                })
                .unwrap()
            else {
                break;
            };
            let cmd = u16::from_le_bytes([raw[0], raw[1]]);
            if cmd == 5 {
                let count = lo_word(&raw, 4) as usize;
                for i in 0..count {
                    let sz = lo_word(&raw, 8 + i * 8);
                    let id = lo_word(&raw, 12 + i * 8);
                    if id == 1 {
                        s.ingest(1, &data(1, &owner_control_frame(2, [0; 4]))).unwrap();
                    } else {
                        modem.ready.push((sz, id));
                    }
                }
            } else if let Published::Data { remote_intent, .. } = ev {
                s.ingest(1, &control(14, 2, remote_intent)).unwrap();
            }
        }
        // Announce modem IPA server so Session accepts QMI_IPA frames.
        let (_, ipa_srv_id) = modem.dequeue_best_fit(52).unwrap();
        s.ingest(
            1,
            &data(
                ipa_srv_id,
                &owner_control_frame(4, [0x31, 0x201, 0, LO_MODEM]),
            ),
        )
        .unwrap();
        while let Some(ev) = s
            .publish_next(1, |w| {
                let cmd = u16::from_le_bytes([w[0], w[1]]);
                if cmd == 5 {
                    modem.ready.push((lo_word(w, 8), lo_word(w, 12)));
                } else if cmd == 14 {
                    let id = lo_word(w, 4);
                    let pos = modem.in_flight.iter().position(|&(_, x)| x == id).unwrap();
                    let orig = modem.in_flight.remove(pos);
                    modem.ready.push(orig);
                }
                Ok(())
            })
            .unwrap()
        {
            if let Published::Data { remote_intent, .. } = ev {
                s.ingest(1, &control(14, 2, remote_intent)).unwrap();
            }
        }

        // Seed the exact 112-byte unread RX FIFO observed in IMG_0255's DRV WATCH RX = 112:
        // 72-byte single-fragment CMD_DATA(NEW_SERVER) + 40-byte CMD_RX_INTENT(count = 4),
        // then arm post-IPA burst (`burst_state = 1`) as at DRIVER TX (`11,059,219 us`).
        let mut rx_fifo: VecDeque<Vec<u8>> = VecDeque::new();
        let (_, watch_riid) = modem
            .dequeue_best_fit(52)
            .expect("initial slot for DRV WATCH RX frame");
        let watch_data = data(watch_riid, &owner_control_frame(4, [0xfe, 1, 0, 0x1fe]));
        assert_eq!(watch_data.len(), 72);
        let mut watch_ads = control(5, 2, 4);
        for id in 500u32..504 {
            watch_ads.extend(4096u32.to_le_bytes());
            watch_ads.extend(id.to_le_bytes());
        }
        assert_eq!(watch_ads.len(), 40);
        assert_eq!(watch_data.len() + watch_ads.len(), 112);
        rx_fifo.push_back(watch_data);
        rx_fifo.push_back(watch_ads);

        assert_eq!(s.arm_post_ipa_burst(1), Ok(true));

        #[derive(Clone, Copy, PartialEq, Eq)]
        enum Tag {
            Ctrl,
            Big,
            Registry(&'static [u8]),
            First108,
        }
        let mut stream: VecDeque<(Tag, Vec<u8>)> = VecDeque::new();
        for i in 0..8u32 {
            stream.push_back((Tag::Ctrl, owner_control_frame(4, [0x100 + i, 1, 0, 0x200 + i])));
        }
        let big_tlv = vec![0u8; 2218];
        stream.push_back((
            Tag::Big,
            lo_packet(
                1,
                LO_PEER_CLIENT,
                LO_SERVER,
                false,
                &lo_message(0, 0x23, 9, &[(0x10, &big_tlv)]),
            ),
        ));
        for i in 8..27u32 {
            stream.push_back((Tag::Ctrl, owner_control_frame(4, [0x100 + i, 1, 0, 0x200 + i])));
        }
        stream.push_back((Tag::Ctrl, owner_control_frame(6, [0, 0x49, 0, 0])));
        stream.push_back((Tag::Ctrl, owner_control_frame(6, [0, 0x4a, 0, 0])));
        stream.push_back((Tag::Registry(b"avs/audio"), servreg_lookup(3, b"avs/audio")));
        stream.push_back((
            Tag::Registry(b"tms/servreg"),
            servreg_lookup(4, b"tms/servreg"),
        ));
        stream.push_back((
            Tag::Registry(b"kernel/elf_loader"),
            servreg_lookup(5, b"kernel/elf_loader"),
        ));
        let mcfg_rrq = tftp_rrq(
            b"/readwrite/mcfg.tmp",
            &[(b"blksize", b"512"), (b"tsize", b"0"), (b"timeout", b"3")],
        );
        let first108 = tftp_qrtr(&mcfg_rrq, 0x49, 0x5000);
        assert!(first108.len() <= 256);
        stream.push_back((Tag::First108, first108));

        let mut big_pick: Option<(u32, u32)> = None;
        let mut burst_ready_at_big = false;
        let mut first108_pick: Option<(u32, u32)> = None;
        let mut grant_in_flight = false;

        let flush_stream = |modem: &mut ModemPeer,
                            rx_fifo: &mut VecDeque<Vec<u8>>,
                            stream: &mut VecDeque<(Tag, Vec<u8>)>,
                            big_pick: &mut Option<(u32, u32)>,
                            burst_ready_at_big: &mut bool,
                            first108_pick: &mut Option<(u32, u32)>,
                            grant_in_flight: &mut bool| {
            while let Some((_tag, pkt)) = stream.front() {
                let needed = pkt.len() as u32;
                if let Some((sz, id)) = modem.dequeue_best_fit(needed) {
                    let (tag, pkt) = stream.pop_front().unwrap();
                    if tag == Tag::Big {
                        *big_pick = Some((sz, id));
                        *burst_ready_at_big = !modem.burst_ads.is_empty();
                    } else if tag == Tag::First108 {
                        *first108_pick = Some((sz, id));
                    }
                    rx_fifo.push_back(data(id, &pkt));
                } else {
                    if !*grant_in_flight {
                        modem.grant_requests += 1;
                        rx_fifo.push_back(control(7, 2, needed.max(108)));
                        *grant_in_flight = true;
                    }
                    break;
                }
            }
        };

        // Concurrent Hexagon fills all remaining pre-arm AP slots before Pass 0 begins.
        flush_stream(
            &mut modem,
            &mut rx_fifo,
            &mut stream,
            &mut big_pick,
            &mut burst_ready_at_big,
            &mut first108_pick,
            &mut grant_in_flight,
        );
        let grants_after_prefill = modem.grant_requests;
        let mut next_service_name: VecDeque<&'static [u8]> = VecDeque::from([
            b"avs/audio".as_slice(),
            b"tms/servreg".as_slice(),
            b"kernel/elf_loader".as_slice(),
        ]);

        let mut pending_registry: VecDeque<(qcom_glink_qmi::RequestHandle, &'static [u8])> =
            VecDeque::new();

        // Run the exact 1-RX (`poll_receive`) + 1-TX (`publish_next`) Owner::work cadence
        // while concurrent Hexagon immediately processes every AP TX record in SMEM.
        for step in 0..256 {
            if let Some(rec) = rx_fifo.pop_front() {
                match s.ingest(1, &rec).unwrap() {
                    QmiEvent::Request(h) => {
                        let (ctx, _) = s.request(&h).unwrap();
                        if ctx.service == Service::ServiceRegistry {
                            let name = next_service_name.pop_front().unwrap();
                            pending_registry.push_back((h, name));
                        } else {
                            unreachable!("unexpected non-ServReg request");
                        }
                    }
                    QmiEvent::TftpRequest(h) => {
                        s.finish_tftp_request(&h).unwrap();
                    }
                    _ => {}
                }
            }
            if let Some((h, name)) = pending_registry.front().copied() {
                let resp = crate::qcom_servreg::respond(crate::qcom_servreg::Query {
                    service_name: name,
                    domain_offset: 0,
                });
                match s.queue_reply(
                    &h,
                    crate::Reply::Success {
                        optional_tlvs: resp.optional_tlvs(),
                    },
                ) {
                    Ok(()) => {
                        pending_registry.pop_front();
                    }
                    Err(qcom_glink_qmi::Error::FlowBusy | qcom_glink_qmi::Error::NoCapacity) => {}
                    Err(e) => panic!("unexpected queue_reply error {e:?}"),
                }
            }

            let mut out_raw = Vec::new();
            let published = s
                .publish_next(1, |w| {
                    out_raw.extend_from_slice(w);
                    Ok(())
                })
                .unwrap();

            if !out_raw.is_empty() {
                let cmd = u16::from_le_bytes([out_raw[0], out_raw[1]]);
                let param = lo_word(&out_raw, 4);
                match cmd {
                    5 => {
                        let count = param as usize;
                        if count > 1 {
                            modem.burst_ads.push((param, lo_word(&out_raw, 12)));
                        }
                        for i in 0..count {
                            modem.ready.push((
                                lo_word(&out_raw, 8 + i * 8),
                                lo_word(&out_raw, 12 + i * 8),
                            ));
                        }
                    }
                    6 => {
                        let pos = modem.in_flight.iter().position(|&(_, x)| x == param).unwrap();
                        modem.in_flight.remove(pos);
                        modem.done_plain.push(param);
                    }
                    14 => {
                        let pos = modem.in_flight.iter().position(|&(_, x)| x == param).unwrap();
                        let orig = modem.in_flight.remove(pos);
                        modem.ready.push(orig);
                        modem.done_reuse.push(param);
                    }
                    8 => {
                        modem.grant_acks.push(param != 0);
                        grant_in_flight = false;
                    }
                    7 => {
                        rx_fifo.push_back(control(8, 2, 1));
                        let mut more = control(5, 2, 2);
                        for id in (600 + step * 2)..(602 + step * 2) {
                            more.extend(4096u32.to_le_bytes());
                            more.extend((id as u32).to_le_bytes());
                        }
                        rx_fifo.push_back(more);
                    }
                    9 => {
                        let n = lo_word(&out_raw, 8) as usize;
                        let pkt = &out_raw[16..16 + n];
                        if lo_word(pkt, 4) == 1 {
                            modem.replies.push((param, pkt.to_vec()));
                        }
                        rx_fifo.push_back(control(14, 2, param));
                        if lo_word(pkt, 16) == 1 {
                            let mut credit = vec![0u8; 52];
                            credit[0..4].copy_from_slice(&1u32.to_le_bytes());
                            credit[4..8].copy_from_slice(&4u32.to_le_bytes());
                            credit[8..12].copy_from_slice(&0u32.to_le_bytes());
                            credit[12..16].copy_from_slice(&0xfffffffeu32.to_le_bytes());
                            credit[20..24].copy_from_slice(&20u32.to_le_bytes());
                            credit[24..28].copy_from_slice(&1u32.to_le_bytes());
                            credit[28..32].copy_from_slice(&0xfffffffeu32.to_le_bytes());
                            credit[32..36].copy_from_slice(&7u32.to_le_bytes());
                            credit[36..44].copy_from_slice(&pkt[8..16]);
                            if let Some((_csz, cid)) = modem.dequeue_best_fit(52) {
                                rx_fifo.push_back(data(cid, &credit));
                            }
                        }
                    }
                    _ => panic!("unexpected cmd {cmd}"),
                }
            }

            flush_stream(
                &mut modem,
                &mut rx_fifo,
                &mut stream,
                &mut big_pick,
                &mut burst_ready_at_big,
                &mut first108_pick,
                &mut grant_in_flight,
            );

            if stream.is_empty()
                && rx_fifo.is_empty()
                && pending_registry.is_empty()
                && published.is_none()
            {
                break;
            }
        }

        assert!(stream.is_empty(), "entire MPSS post-DRIVER-TX stream must complete");
        assert_eq!(modem.replies.len(), 3, "TX3, TX4, and ELF replies must publish");
        let (big_sz, big_id) = big_pick.expect("BIG RX must be delivered");
        let (first108_sz, first108_id) = first108_pick.expect("FIRST108 must be delivered");
        assert_eq!(big_sz, 4096);
        let post_arm_grants = modem.grant_requests - grants_after_prefill;
        let t = s.post_ipa_burst_trace().unwrap();
        assert_eq!(t.state, 2);
        assert_eq!(t.blocks, 0);
        assert_eq!(t.pending, 0);

        #[cfg(burst_priority_candidate)]
        {
            assert_eq!(t.available.count_ones(), 29);
            assert!(
                burst_ready_at_big,
                "priority candidate must advertise burst pool strictly BEFORE BIG RX"
            );
            assert_eq!(t.base, 6, "BurstAdvertise must publish on Pass 0 at DRIVER TX");
            assert_eq!(
                first108_sz, 256,
                "post-ELF FIRST108 RRQ must land in the 256-byte burst pool"
            );
            assert!(
                (t.base..t.base + 32).contains(&first108_id),
                "FIRST108 id {first108_id} must be in burst range {}..{}",
                t.base,
                t.base + 32
            );
            assert_eq!(
                post_arm_grants, 0,
                "priority candidate must incur zero additional CMD_RX_INTENT_REQ stalls after arming"
            );
        }

        #[cfg(not(burst_priority_candidate))]
        {
            assert!(!burst_ready_at_big);
            assert!(
                big_id < first108_id && first108_id < t.base,
                "early-v1 baseline must reproduce IMG_0255 idle-tail starvation (big_id={big_id} < first108_id={first108_id} < base={})",
                t.base
            );
            assert_eq!(first108_sz, 4096);
            assert!(
                post_arm_grants > 0,
                "early-v1 baseline must reproduce IMG_0255 grant stalls"
            );
        }

        eprintln!(
            "IMG0255_REPRO grants={post_arm_grants} base={} big_id={big_id} first108_id={first108_id}",
            t.base
        );
    }

    /// Exact reproduction of `IMG_0254`:
    /// At `DRIVER TX` (`11.806 s`), a secondary `/readwrite/server_check.txt` client
    /// (`0x49`) has an unstarted `OACK` (`TxKind::TftpReply`, `sent == 0 < len`) waiting
    /// in `self.transmit` with no available remote intent until `DEL_CLIENT(0x49)` arrives
    /// mid-storm (`PRE RETURN CLOSE = 2`).
    #[test]
    fn post_ipa_burst_publishes_at_driver_tx_despite_unready_tftp_reply() {
        assert_eq!(core::mem::size_of::<Session>(), 143_064);

        let mut s = lo_session();
        s.prepare_tftp_server(1, 0x5000).unwrap();
        let mut rig = LoRig::from_session_with_intents(10, true, s, false, true, 16384);
        rig.owner.set_rmtfs_event_clock(|| 10);
        rig.owner.enable_ipa_driver_receipt();
        let mut server = crate::qcom_tftp_server_check::ServerCheck::new();

        let init = rig.next();
        rig.ack(&init, false);
        rig.init_response(0, 0, 0).unwrap();
        rig.request(0x20, 1);
        let reg = rig.next();
        rig.ack(&reg, false);

        for i in 0..32u16 {
            let before_host = rig.host.len();
            let q = lo_message(0, 0x21, 100 + i, &[(1, b"avs/audio"), (0x10, &0u32.to_le_bytes())]);
            if rig.available.is_empty() {
                rig.owner.offer_receive().unwrap();
                rig.drive().unwrap();
            }
            rig.input(&lo_packet(1, 0x90 + u32::from(i), qcom_servreg::LOCAL_PORT, false, &q))
                .unwrap();
            if rig.host.len() == before_host {
                let mut flush_one = control(8, 2, 1);
                flush_one.extend(control(5, 2, 1));
                flush_one.extend(4096u32.to_le_bytes());
                flush_one.extend(389u32.to_le_bytes());
                rig.peer.push(&flush_one);
                rig.drive().unwrap();
                assert_eq!(rig.host.len(), before_host + 1);
                break;
            }
        }
        let mut two_for_driver = control(5, 2, 2);
        two_for_driver.extend(52u32.to_le_bytes());
        two_for_driver.extend(390u32.to_le_bytes());
        two_for_driver.extend(48u32.to_le_bytes());
        two_for_driver.extend(391u32.to_le_bytes());
        rig.peer.push(&two_for_driver);
        rig.drive().unwrap();

        let mut modem = ModemPeer::new();
        for id in rig.available.drain(..) {
            modem.ready.push((4096, id));
        }

        let wrq_49 = tftp_qrtr(&server_check_wrq_for_backpressure(), 0x49, 0x5000);
        let (_, wrq_riid) = modem.send_best_fit(&mut rig, &wrq_49);
        let driver_req = lo_packet(
            1,
            LO_PEER_CLIENT,
            LO_SERVER,
            true,
            &lo_message(0, 0x35, 2, &[(1, &[0xfe])]),
        );
        let (_, drv_riid) = modem.send_best_fit(&mut rig, &driver_req);
        let _ = (wrq_riid, drv_riid);

        for _ in 0..4 {
            rig.owner
                .notified_with_handlers(8, rig.handlers.as_mut().unwrap(), &mut rig.irqs)
                .unwrap();
        }
        modem.drain_ap(&mut rig);

        assert_eq!(
            rig.owner.service_linux_ipa_step(rig.now, &mut rig.irqs),
            Ok(LP::Prepared)
        );
        assert_eq!(
            rig.owner.service_linux_ipa_step(rig.now, &mut rig.irqs),
            Ok(LP::Queued)
        );
        assert_eq!(
            rig.owner
                .service_tftp_server_check_step(&mut server, &mut rig.irqs),
            Ok(qcom_modem_owner::TftpServiceProgress::ResponseQueued)
        );

        modem.tx_records.clear();
        rig.owner
            .notified_with_handlers(8, rig.handlers.as_mut().unwrap(), &mut rig.irqs)
            .unwrap();
        modem.drain_ap(&mut rig);
        assert_eq!(modem.ipa_frames.len(), 1, "DRIVER_INIT_COMPLETED_RESP must publish");
        let driver = modem.ipa_frames.remove(0);
        assert_eq!(&driver.1[32..37], &[2, 2, 0, 0x35, 0]);

        assert_eq!(rig.owner.post_ipa_burst_trace().unwrap().state, 0);
        assert_eq!(rig.owner.service_post_ipa_burst(&mut rig.irqs), Ok(true));
        rig.owner
            .notified_with_handlers(8, rig.handlers.as_mut().unwrap(), &mut rig.irqs)
            .unwrap();
        modem.drain_ap(&mut rig);

        #[cfg(burst_early_candidate)]
        let early_base = {
            let t = rig.owner.post_ipa_burst_trace().unwrap();
            assert_eq!(
                t.state, 2,
                "BurstAdvertise must publish immediately on the DRIVER TX continuation despite unstarted OACK"
            );
            assert_eq!(t.available, u32::MAX);
            assert_eq!(modem.burst_ads.len(), 1);
            assert_eq!(modem.burst_ads[0], (32, t.base));
            assert_eq!(rig.owner.service_post_ipa_burst(&mut rig.irqs), Ok(false));
            t.base
        };

        #[cfg(not(burst_early_candidate))]
        {
            assert_eq!(
                rig.owner.post_ipa_burst_trace().unwrap().state,
                1,
                "v1 stays stuck in state=1 while unstarted OACK sits in self.transmit"
            );
            assert!(modem.burst_ads.is_empty());
        }

        let grants_before = modem.grant_requests;

        let big_tlv = vec![0u8; 2218];
        let big_ipa = lo_packet(
            1,
            LO_PEER_CLIENT,
            LO_SERVER,
            false,
            &lo_message(0, 0x23, 9, &[(0x10, &big_tlv)]),
        );
        let (big_sz, big_id) = modem.send_best_fit(&mut rig, &big_ipa);
        assert_eq!(big_sz, 4096);
        modem.pump(&mut rig);

        let mut storm = Vec::new();
        for i in 0..27u32 {
            storm.push(owner_control_frame(4, [0x100 + i, 1, 0, 0x200 + i]));
        }
        storm.push(owner_control_frame(6, [0, 0x49, 0, 0]));
        storm.push(owner_control_frame(6, [0, 0x4a, 0, 0]));
        storm.push(servreg_lookup(3, b"avs/audio"));
        storm.push(servreg_lookup(4, b"tms/servreg"));
        storm.push(servreg_lookup(5, b"kernel/elf_loader"));

        let mut storm_picks = Vec::new();
        for pkt in &storm {
            storm_picks.push(modem.send_best_fit(&mut rig, pkt));
        }
        let (first_storm_sz, first_storm_id) = storm_picks[0];
        let mut remote_ads = control(5, 2, 6);
        for id in 400u32..406 {
            remote_ads.extend(4096u32.to_le_bytes());
            remote_ads.extend(id.to_le_bytes());
        }
        if modem.ap_intent_reqs > 0 {
            rig.peer.push(&control(8, 2, 1));
        }
        rig.peer.push(&remote_ads);
        modem.pump(&mut rig);

        let storm_grants = modem.grant_requests - grants_before;
        assert_eq!(
            modem.replies.len(),
            4,
            "pending OACK + TX3, TX4, and ELF replies must publish"
        );

        #[cfg(burst_early_candidate)]
        {
            assert_eq!(first_storm_sz, 256);
            assert_eq!(early_base, first_storm_id);
            assert_eq!(
                storm_grants, 0,
                "early candidate must incur zero CMD_RX_INTENT_REQ stalls across the storm"
            );
            let t = rig.owner.post_ipa_burst_trace().unwrap();
            assert_eq!(t.state, 2);
            assert_eq!(t.rx_packets, 32);
            assert_eq!(t.reuse_returns, 29);
        }

        #[cfg(not(burst_early_candidate))]
        {
            assert_eq!(first_storm_sz, 4096);
            assert!(
                storm_grants >= 10,
                "v1 baseline must reproduce IMG_0254 grant stalls, got {storm_grants}"
            );
            let t = rig.owner.post_ipa_burst_trace().unwrap();
            assert_eq!(t.state, 2);
            assert!(
                t.base > first_storm_id && t.base > big_id,
                "v1 baseline must reproduce IMG_0254 late advertisement (base {} > storm_id {})",
                t.base,
                first_storm_id
            );
        }

        rig.peer.push(&control(14, 2, driver.0));
        modem.pump(&mut rig);
        let ind = modem.ipa_frames.remove(0);
        assert_eq!(&ind.1[32..37], &[4, 0, 0, 0x22, 0]);
        rig.peer.push(&control(14, 2, ind.0));
        modem.pump(&mut rig);
        assert!(rig.owner.linux_ipa_report().unwrap().protocol_complete);
        eprintln!(
            "IMG0254_REPRO grants={storm_grants} base={} big_id={big_id}",
            rig.owner.post_ipa_burst_trace().unwrap().base
        );
    }

    #[test]
    fn post_ipa_burst_eliminates_pre_return_grant_stalls_and_preserves_reply_priority() {
        assert_eq!(core::mem::size_of::<Session>(), 143_064);

        let (mut rig, mut modem, driver) = setup_at_driver_tx(false);
        modem.tx_records.clear();

        assert_eq!(rig.owner.service_post_ipa_burst(&mut rig.irqs), Ok(true));
        assert_eq!(rig.owner.service_post_ipa_burst(&mut rig.irqs), Ok(false));
        assert_eq!(rig.owner.post_ipa_burst_trace().unwrap().state, 1);
        modem.pump(&mut rig);
        let t = rig.owner.post_ipa_burst_trace().unwrap();
        assert_eq!(t.state, 2);
        assert_eq!(t.available, u32::MAX);

        let grants_before = modem.grant_requests;
        modem.tx_records.clear();

        let big_tlv = vec![0u8; 2218];
        let big_ipa = lo_packet(
            1,
            LO_PEER_CLIENT,
            LO_SERVER,
            false,
            &lo_message(0, 0x23, 9, &[(0x10, &big_tlv)]),
        );
        let (picked_size, _) = modem.send_best_fit(&mut rig, &big_ipa);
        assert_eq!(picked_size, 16384);
        modem.pump(&mut rig);

        modem.tx_records.clear();
        let mut small_packets = Vec::new();
        for i in 0..27u32 {
            small_packets.push(owner_control_frame(4, [0x100 + i, 1, 0, 0x200 + i]));
        }
        small_packets.push(servreg_lookup(3, b"avs/audio"));
        small_packets.push(servreg_lookup(4, b"tms/servreg"));
        small_packets.push(servreg_lookup(5, b"kernel/elf_loader"));

        for pkt in &small_packets {
            let (_sz, _id) = modem.send_best_fit(&mut rig, pkt);
        }
        modem.pump(&mut rig);

        let burst_grants = modem.grant_requests - grants_before;
        assert_eq!(modem.replies.len(), 3);
        assert_eq!(burst_grants, 0);
        let reuse_after = modem.tx_records.iter().filter(|&&c| c == 14).count();
        assert_eq!(reuse_after, 27);
        let plain_after = modem.tx_records.iter().filter(|&&c| c == 6).count();
        assert_eq!(plain_after, 3);
        let t = rig.owner.post_ipa_burst_trace().unwrap();
        assert_eq!(t.rx_packets, 30);
        assert_eq!(t.reuse_returns, 27);
        assert_eq!(t.available.count_ones(), 29);
        assert_eq!(t.pending, 0);
        assert_eq!(t.attached_count, 0);

        rig.peer.push(&control(14, 2, driver.0));
        modem.pump(&mut rig);
        let ind = modem.ipa_frames.remove(0);
        assert_eq!(&ind.1[32..37], &[4, 0, 0, 0x22, 0]);
        rig.peer.push(&control(14, 2, ind.0));
        modem.pump(&mut rig);
        assert!(rig.owner.linux_ipa_report().unwrap().protocol_complete);
    }

    #[test]
    fn post_ipa_burst_recycles_925_tftp_and_server_check_packets_with_unique_ids() {
        let (mut rig, mut modem, _driver) = setup_at_driver_tx(true);
        assert_eq!(rig.owner.service_post_ipa_burst(&mut rig.irqs), Ok(true));
        modem.pump(&mut rig);
        let base = rig.owner.post_ipa_burst_trace().unwrap().base;

        let mut seen_handles = HashSet::new();

        let wrq = tftp_qrtr(&server_check_wrq_for_backpressure(), 0x70, 0x5000);
        let (sz, wrq_id) = modem.send_best_fit(&mut rig, &wrq);
        assert_eq!(sz, 256);
        assert!((base..base + 32).contains(&wrq_id));
        modem.pump(&mut rig);
        let h = rig.owner.pending_tftp_request().expect("server_check WRQ handle");
        assert!(seen_handles.insert(format!("{h:?}")));
        rig.owner.finish_tftp_request(&h, &mut rig.irqs).unwrap();
        modem.pump(&mut rig);
        assert!(modem.done_reuse.contains(&wrq_id));
        assert_eq!(rig.owner.post_ipa_burst_trace().unwrap().available, u32::MAX);

        let grants_before = modem.grant_requests;
        let rrq = tftp_qrtr(&tftp_rrq(b"/readonly/firmware/image/wlanmdsp.mbn", &[]), 0x71, 0x5000);
        let (sz, _) = modem.send_best_fit(&mut rig, &rrq);
        assert_eq!(sz, 256);
        modem.pump(&mut rig);
        let h_rrq = rig.owner.pending_tftp_request().expect("wlanmdsp RRQ handle");
        assert!(seen_handles.insert(format!("{h_rrq:?}")));
        rig.owner.finish_tftp_request(&h_rrq, &mut rig.irqs).unwrap();
        modem.pump(&mut rig);

        for block in 1u16..=924 {
            let ack = tftp_qrtr(&[0, 4, (block >> 8) as u8, block as u8], 0x71, 0x5000);
            let (sz, _) = modem.send_best_fit(&mut rig, &ack);
            assert_eq!(sz, 256);
            modem.pump(&mut rig);
            let h_ack = rig.owner.pending_tftp_request().expect("TFTP ACK handle");
            assert!(
                seen_handles.insert(format!("{h_ack:?}")),
                "duplicate TftpHandle.intent at block {block}"
            );
            rig.owner.finish_tftp_request(&h_ack, &mut rig.irqs).unwrap();
            modem.pump(&mut rig);
        }

        assert_eq!(modem.grant_requests, grants_before);
        assert_eq!(seen_handles.len(), 926);
        let t = rig.owner.post_ipa_burst_trace().unwrap();
        assert_eq!(t.available, u32::MAX);
        assert_eq!(t.pending, 0);
        assert_eq!(t.attached_count, 0);
        assert_eq!(t.rx_packets, 926);
        assert_eq!(t.reuse_returns, 926);
    }

    fn idle_started_session_with_available() -> (Session, Vec<u32>) {
        use qcom_glink_qmi::Published;
        let mut s = lo_session();
        s.prepare_service_available(1, Service::RemoteStorage).unwrap();
        s.start_control(1).unwrap();
        let mut remote = control(5, 2, 4);
        for id in 50u32..54 {
            remote.extend(4096u32.to_le_bytes());
            remote.extend(id.to_le_bytes());
        }
        s.ingest(1, &remote).unwrap();
        let mut avail = Vec::new();
        for _ in 0..8 {
            let Some(ev) = s.publish_next(1, |_| Ok(())).unwrap() else {
                break;
            };
            if let Published::ReceiveIntent(id) = ev {
                if id == 1 {
                    s.ingest(1, &data(id, &owner_control_frame(2, [0; 4]))).unwrap();
                } else {
                    avail.push(id);
                }
            } else if let Published::Data { remote_intent, .. } = ev {
                s.ingest(1, &control(14, 2, remote_intent)).unwrap();
            }
        }
        while let Some(ev) = s.publish_next(1, |_| Ok(())).unwrap() {
            if let Published::ReceiveIntent(id) = ev {
                avail.push(id);
            } else if let Published::Data { remote_intent, .. } = ev {
                s.ingest(1, &control(14, 2, remote_intent)).unwrap();
            }
        }
        (s, avail)
    }

    fn idle_started_session() -> Session {
        idle_started_session_with_available().0
    }

    fn advertised_burst_session() -> (Session, u32) {
        use qcom_glink_qmi::Published;
        let mut s = idle_started_session();
        assert_eq!(s.arm_post_ipa_burst(1), Ok(true));
        let Some(Published::ReceiveIntent(base)) = s.publish_next(1, |_| Ok(())).unwrap() else {
            panic!("expected BurstAdvertise");
        };
        (s, base)
    }

    #[test]
    fn post_ipa_burst_enforces_size_fragment_order_block_uncertain_and_reset_invariants() {
        use qcom_glink_qmi::{Error as QmiError, Published, WriteError};

        assert_eq!(core::mem::size_of::<Session>(), 143_064);

        let mut s = idle_started_session();
        assert_eq!(s.arm_post_ipa_burst(1), Ok(true));
        assert_eq!(s.arm_post_ipa_burst(1), Ok(false));

        let mut blocked_bytes = Vec::new();
        assert_eq!(
            s.publish_next(1, |b| {
                blocked_bytes = b.to_vec();
                Err(WriteError::WouldBlock)
            }),
            Err(QmiError::WouldBlock)
        );
        let trace_blocked = s.post_ipa_burst_trace().unwrap();
        assert_eq!((trace_blocked.state, trace_blocked.blocks), (1, 1));
        assert_eq!(blocked_bytes.len(), 264);

        let mut committed_bytes = Vec::new();
        let Some(Published::ReceiveIntent(base)) = s
            .publish_next(1, |b| {
                committed_bytes = b.to_vec();
                Ok(())
            })
            .unwrap()
        else {
            panic!("expected BurstAdvertise");
        };
        assert_eq!(blocked_bytes, committed_bytes);
        assert_eq!(s.post_ipa_burst_trace().unwrap().state, 2);

        // Verify priority safety guards:
        // (A) Active CMD_RX_INTENT_REQ grant backing + ACK pair completes undisturbed
        //     ahead of BurstAdvertise!
        {
            let mut g = idle_started_session();
            g.ingest(1, &control(7, 2, 108)).unwrap();
            assert_eq!(g.arm_post_ipa_burst(1), Ok(true));
            let mut cmds = Vec::new();
            while let Some(_ev) = g
                .publish_next(1, |w| {
                    cmds.push((u16::from_le_bytes([w[0], w[1]]), w.len()));
                    Ok(())
                })
                .unwrap()
            {}
            assert_eq!(
                cmds,
                vec![(5, 16), (8, 8), (5, 264)],
                "grant backing Advertise(1) + IntentAck must precede BurstAdvertise(32)"
            );
        }

        // (B) On priority-v1, if the single priority BurstAdvertise attempt blocks
        //     (`burst_blocks == 1`), priority yields immediately to pending 8-byte
        //     `Done` / `Advertise` work and succeeds cleanly at the idle tail!
        #[cfg(burst_priority_candidate)]
        {
            let (mut y, avail) = idle_started_session_with_available();
            let slot_id = avail[0];
            let ctrl = owner_control_frame(4, [0x777, 1, 0, 0x888]);
            y.ingest(1, &data(slot_id, &ctrl)).unwrap();
            assert_eq!(y.arm_post_ipa_burst(1), Ok(true));
            let mut first_try_len = 0;
            assert_eq!(
                y.publish_next(1, |w| {
                    first_try_len = w.len();
                    Err(WriteError::WouldBlock)
                }),
                Err(QmiError::WouldBlock)
            );
            assert_eq!(first_try_len, 264);
            assert_eq!(y.post_ipa_burst_trace().unwrap().blocks, 1);

            let mut after_block = Vec::new();
            while let Some(_ev) = y
                .publish_next(1, |w| {
                    after_block.push((u16::from_le_bytes([w[0], w[1]]), w.len()));
                    Ok(())
                })
                .unwrap()
            {}
            assert!(
                after_block.len() >= 2 && after_block[0].1 < 264 && after_block.last() == Some(&(5, 264)),
                "blocked priority attempt must yield to 8/16-byte ordinary work before retrying at idle: {after_block:?}"
            );
        }

        let ctrl = owner_control_frame(4, [0x500, 1, 0, 0x600]);
        assert_eq!(ctrl.len(), 52);
        let mut frag1 = vec![9, 0, 2, 0];
        frag1.extend(base.to_le_bytes());
        frag1.extend(24u32.to_le_bytes());
        frag1.extend(28u32.to_le_bytes());
        frag1.extend_from_slice(&ctrl[..24]);
        frag1.resize((frag1.len() + 7) & !7, 0);
        s.ingest(1, &frag1).unwrap();

        let mut frag2 = vec![12, 0, 2, 0];
        frag2.extend(base.to_le_bytes());
        frag2.extend(28u32.to_le_bytes());
        frag2.extend(0u32.to_le_bytes());
        frag2.extend_from_slice(&ctrl[24..]);
        frag2.resize((frag2.len() + 7) & !7, 0);
        s.ingest(1, &frag2).unwrap();

        {
            let (mut premature, p_base) = advertised_burst_session();
            premature.ingest(1, &data(p_base, &ctrl)).unwrap();
            assert_eq!(
                premature.ingest(1, &data(p_base, &ctrl)),
                Err(QmiError::FragmentOrder)
            );
        }

        let mut return_wire = Vec::new();
        let Some(Published::ReceiveDone(returned_id)) = s
            .publish_next(1, |b| {
                return_wire = b.to_vec();
                Ok(())
            })
            .unwrap()
        else {
            panic!("expected BurstDone");
        };
        assert_eq!(returned_id, base);
        assert_eq!(u16::from_le_bytes([return_wire[0], return_wire[1]]), 14);

        {
            let (mut over1, b1) = advertised_burst_session();
            assert_eq!(
                over1.ingest(1, &data(b1, &[0u8; 257])),
                Err(QmiError::FragmentLength)
            );
        }
        {
            let (mut over2, b2) = advertised_burst_session();
            let mut f_over = vec![9, 0, 2, 0];
            f_over.extend(b2.to_le_bytes());
            f_over.extend(128u32.to_le_bytes());
            f_over.extend(129u32.to_le_bytes());
            f_over.extend([0u8; 128]);
            assert_eq!(over2.ingest(1, &f_over), Err(QmiError::FragmentLength));

            let mut f1 = vec![9, 0, 2, 0];
            f1.extend(b2.to_le_bytes());
            f1.extend(128u32.to_le_bytes());
            f1.extend(128u32.to_le_bytes());
            f1.extend([0u8; 128]);
            over2.ingest(1, &f1).unwrap();
            let mut f2 = vec![12, 0, 2, 0];
            f2.extend(b2.to_le_bytes());
            f2.extend(129u32.to_le_bytes());
            f2.extend(0u32.to_le_bytes());
            f2.extend([0u8; 129]);
            f2.resize((f2.len() + 7) & !7, 0);
            assert_eq!(over2.ingest(1, &f2), Err(QmiError::FragmentOrder));
        }

        {
            let (mut retired, b3) = advertised_burst_session();
            let qmi_lookup = servreg_lookup(7, b"avs/audio");
            let qcom_glink_qmi::Event::Request(h_req) =
                retired.ingest(1, &data(b3, &qmi_lookup)).unwrap()
            else {
                panic!("expected servreg request");
            };
            let response = crate::qcom_servreg::respond(crate::qcom_servreg::Query {
                service_name: b"avs/audio",
                domain_offset: 0,
            });
            retired
                .queue_reply(
                    &h_req,
                    crate::Reply::Success {
                        optional_tlvs: response.optional_tlvs(),
                    },
                )
                .unwrap();
            retired.ingest(1, &data(b3 + 1, &ctrl)).unwrap();
            let mut order = Vec::new();
            while let Some(ev) = retired
                .publish_next(1, |w| {
                    order.push(u16::from_le_bytes([w[0], w[1]]));
                    Ok(())
                })
                .unwrap()
            {
                if let Published::Data { remote_intent, .. } = ev {
                    retired.ingest(1, &control(14, 2, remote_intent)).unwrap();
                }
            }
            assert_eq!(order, vec![6, 9, 14]);
            assert_eq!(
                retired.ingest(1, &data(b3, &ctrl)),
                Err(QmiError::InvalidIntent)
            );
        }

        {
            let mut uncertain = idle_started_session();
            assert_eq!(uncertain.arm_post_ipa_burst(1), Ok(true));
            assert_eq!(
                uncertain.publish_next(1, |_| Err(WriteError::Uncertain)),
                Err(QmiError::PublicationUncertain)
            );
            assert_eq!(uncertain.post_ipa_burst_trace().unwrap().state, 1);
            assert_eq!(
                uncertain.publish_next(1, |_| Ok(())),
                Err(QmiError::Quarantined)
            );
        }

        s.reset_after_transport_reset(2).unwrap();
        assert_eq!(s.post_ipa_burst_trace().unwrap().state, 0);
        s.register(2, Service::ServiceRegistry, qcom_servreg::LOCAL_PORT)
            .unwrap();
        s.prepare_service_available(2, Service::ServiceRegistry)
            .unwrap();
        s.start_control(2).unwrap();
        let mut remote2 = control(5, 2, 4);
        for id in 60u32..64 {
            remote2.extend(4096u32.to_le_bytes());
            remote2.extend(id.to_le_bytes());
        }
        s.ingest(2, &remote2).unwrap();
        let Some(Published::ReceiveIntent(hello2)) = s.publish_next(2, |_| Ok(())).unwrap() else {
            panic!("expected control ad after reset");
        };
        let _ = s.publish_next(2, |_| Ok(())).unwrap();
        s.ingest(2, &data(hello2, &owner_control_frame(2, [0; 4]))).unwrap();
        while let Some(ev) = s.publish_next(2, |_| Ok(())).unwrap() {
            if let Published::Data { remote_intent, .. } = ev {
                s.ingest(2, &control(14, 2, remote_intent)).unwrap();
            }
        }
        assert_eq!(s.arm_post_ipa_burst(2), Ok(true));
        let Some(Published::ReceiveIntent(second_base)) = s.publish_next(2, |_| Ok(())).unwrap() else {
            panic!("expected second BurstAdvertise");
        };
        assert!(second_base >= base + 32);
    }

    /// Exact reproduction of `IMG_0256` (`POST IPA BURST PRIORITY` -> `POST IPA BURST COMMIT`):
    /// In `pixel_mpss_runtime.rs:916..925`, `service_post_ipa_burst` runs immediately after
    /// `service_ipa_indication_turn` queues `DRIVER_INIT_COMPLETE` (`0x0035`) (`tx.sent == 0 < tx.len`),
    /// and is NOT reached again until after nested `Owner::work` dispatches inside `service_owner`
    /// commit `DRIVER TX` on Pass 0 (`10,982,479 us`) and drain the `5.50 s` post-DRIVER-TX
    /// storm (`DRV WATCH RX = 112` + `27` `NEW_SERVER`s + `BIG RX` + `2` `DEL_CLIENT`s +
    /// `TX3` + `TX4` + `ELF`).
    ///
    /// - Under `priority-v1` (`not(burst_commit_candidate)`), `service_post_ipa_burst` returns
    ///   `Ok(false)` without staging commit arming, so `burst_state` stays `0` across the entire
    ///   pre-`service_pass` storm (`grants > 0`, `!burst_ready_at_big`, `big_id < burst_base <= first108_id`),
    ///   reproducing `IMG_0256` (`BIG ID = 50 < BURST BASE = 81 < FIRST108 ID = 82`).
    /// - Under `commit-v1` (`burst_commit_candidate`), `stage_post_ipa_burst_commit` stages
    ///   `burst_state = 3` when `0x0035` is queued, `note_post_ipa_burst_driver_commit` arms
    ///   `burst_state = 1` inline on Pass 0's `Commit::Data`, and Pass 1 publishes
    ///   `BurstAdvertise(count = 32, size = 256)` immediately (`burst_base < big_id`, `grants == 0`).
    #[test]
    fn post_ipa_burst_arms_inline_on_driver_commit_without_waiting_for_service_pass() {
        assert_eq!(core::mem::size_of::<Session>(), 143_064);

        let mut s = lo_session();
        s.prepare_tftp_server(1, 0x5000).unwrap();
        let mut rig = LoRig::from_session_with_intents(10, true, s, false, true, 16384);
        rig.owner.set_rmtfs_event_clock(|| 10);
        rig.owner.enable_ipa_driver_receipt();

        let init = rig.next();
        rig.ack(&init, true);
        rig.init_response(0, 0, 0).unwrap();
        rig.request(0x20, 1);
        let reg = rig.next();
        rig.ack(&reg, true);

        let mut modem = ModemPeer::new();
        for id in rig.available.drain(..) {
            modem.ready.push((4096, id));
        }

        // Modem sends DRIVER_INIT_COMPLETE (0x0035) request (`DRIVER RX = 9,131,498 us`).
        let driver_req = lo_packet(
            1,
            LO_PEER_CLIENT,
            LO_SERVER,
            true,
            &lo_message(0, 0x35, 2, &[(1, &[0xfe])]),
        );
        let (_, _drv_riid) = modem.send_best_fit(&mut rig, &driver_req);
        rig.owner
            .notified_with_handlers(8, rig.handlers.as_mut().unwrap(), &mut rig.irqs)
            .unwrap();
        modem.drain_ap(&mut rig);

        // Exact `pixel_mpss_runtime.rs:916..925` `service_pass` sequence while `0x0035` is
        // prepared and queued (`tx.sent == 0 < tx.len`), BEFORE `Owner::work` commits `DRIVER TX`:
        assert_eq!(
            rig.owner.service_linux_ipa_step(rig.now, &mut rig.irqs),
            Ok(LP::Prepared)
        );
        assert_eq!(rig.owner.service_post_ipa_burst(&mut rig.irqs), Ok(false));
        assert_eq!(
            rig.owner.service_linux_ipa_step(rig.now, &mut rig.irqs),
            Ok(LP::Queued)
        );
        assert_eq!(rig.owner.service_post_ipa_burst(&mut rig.irqs), Ok(false));

        #[cfg(burst_commit_candidate)]
        assert_eq!(
            rig.owner.post_ipa_burst_trace().unwrap().state,
            3,
            "commit-v1 must stage burst_state = 3 while server_last 0x0035 is queued"
        );
        #[cfg(not(burst_commit_candidate))]
        assert_eq!(
            rig.owner.post_ipa_burst_trace().unwrap().state,
            0,
            "priority-v1 leaves burst_state = 0 when 0x0035 is not yet published"
        );

        // Seed the 112-byte DRV WATCH RX backlog (`72`-byte NEW_SERVER + `40`-byte CMD_RX_INTENT)
        // plus the continuous post-DRIVER-TX MPSS burst (`27` NEW_SERVERs + `BIG RX` + `2`
        // DEL_CLIENTs + `TX3` + `TX4` + `ELF`), streaming into `rig.peer` during nested
        // `notified_with_handlers` + `dispatch_service_registry_step` passes WITHOUT calling
        // `service_post_ipa_burst` until after `ELF` publishes (`~16.478 s` in IMG_0256).
        let (_, watch_riid) = modem
            .dequeue_best_fit(52)
            .expect("initial slot for DRV WATCH RX frame");
        let watch_data = data(watch_riid, &owner_control_frame(4, [0xfe, 1, 0, 0x1fe]));
        let mut watch_ads = control(5, 2, 4);
        for id in 500u32..504 {
            watch_ads.extend(4096u32.to_le_bytes());
            watch_ads.extend(id.to_le_bytes());
        }
        assert_eq!(watch_data.len() + watch_ads.len(), 112);
        rig.peer.push(&watch_data);
        rig.peer.push(&watch_ads);

        #[derive(Clone, Copy, PartialEq, Eq)]
        enum StormTag {
            Ctrl,
            Big,
            Registry,
        }
        let mut stream: VecDeque<(StormTag, Vec<u8>)> = VecDeque::new();
        for i in 0..8u32 {
            stream.push_back((
                StormTag::Ctrl,
                owner_control_frame(4, [0x100 + i, 1, 0, 0x200 + i]),
            ));
        }
        let big_tlv = vec![0u8; 2218];
        stream.push_back((
            StormTag::Big,
            lo_packet(
                1,
                LO_PEER_CLIENT,
                LO_SERVER,
                false,
                &lo_message(0, 0x23, 9, &[(0x10, &big_tlv)]),
            ),
        ));
        for i in 8..27u32 {
            stream.push_back((
                StormTag::Ctrl,
                owner_control_frame(4, [0x100 + i, 1, 0, 0x200 + i]),
            ));
        }
        stream.push_back((StormTag::Ctrl, owner_control_frame(6, [0, 0x49, 0, 0])));
        stream.push_back((StormTag::Ctrl, owner_control_frame(6, [0, 0x4a, 0, 0])));
        stream.push_back((StormTag::Registry, servreg_lookup(3, b"avs/audio")));
        stream.push_back((StormTag::Registry, servreg_lookup(4, b"tms/servreg")));
        stream.push_back((StormTag::Registry, servreg_lookup(5, b"kernel/elf_loader")));

        let mut big_pick: Option<(u32, u32)> = None;
        let mut burst_ready_at_big = false;
        let mut grant_in_flight = false;

        let feed_peer = |modem: &mut ModemPeer,
                         rig: &mut LoRig,
                         stream: &mut VecDeque<(StormTag, Vec<u8>)>,
                         big_pick: &mut Option<(u32, u32)>,
                         burst_ready_at_big: &mut bool,
                         grant_in_flight: &mut bool| {
            while let Some((_tag, pkt)) = stream.front() {
                let needed = pkt.len() as u32;
                if let Some((sz, id)) = modem.dequeue_best_fit(needed) {
                    let (tag, pkt) = stream.pop_front().unwrap();
                    if tag == StormTag::Big {
                        *big_pick = Some((sz, id));
                        *burst_ready_at_big = !modem.burst_ads.is_empty();
                    }
                    rig.peer.push(&data(id, &pkt));
                } else {
                    if !*grant_in_flight {
                        modem.grant_requests += 1;
                        rig.peer.push(&control(7, 2, needed.max(108)));
                        *grant_in_flight = true;
                    }
                    break;
                }
            }
        };

        // Prefill remaining pre-DRIVER-TX AP RX slots just as concurrent Hexagon does.
        feed_peer(
            &mut modem,
            &mut rig,
            &mut stream,
            &mut big_pick,
            &mut burst_ready_at_big,
            &mut grant_in_flight,
        );
        let grants_after_prefill = modem.grant_requests;

        // Nested `Owner::work` + `dispatch_service_registry_step` storm BEFORE
        // `pixel_mpss_runtime.rs:925` (`service_post_ipa_burst`) is reached again.
        for step in 0..96 {
            let prev_acks = modem.grant_acks.len();
            let prev_reqs = modem.ap_intent_reqs;
            let cycle = rig
                .owner
                .notified_with_handlers(8, rig.handlers.as_mut().unwrap(), &mut rig.irqs)
                .unwrap();
            let reg = rig
                .owner
                .dispatch_service_registry_step(&mut rig.irqs)
                .unwrap();
            let out = modem.drain_ap(&mut rig);
            if modem.grant_acks.len() > prev_acks {
                grant_in_flight = false;
            }
            if modem.ap_intent_reqs > prev_reqs {
                rig.peer.push(&control(8, 2, 1));
                let mut more = control(5, 2, 2);
                for id in (700 + step * 2)..(702 + step * 2) {
                    more.extend(4096u32.to_le_bytes());
                    more.extend((id as u32).to_le_bytes());
                }
                rig.peer.push(&more);
            }
            feed_peer(
                &mut modem,
                &mut rig,
                &mut stream,
                &mut big_pick,
                &mut burst_ready_at_big,
                &mut grant_in_flight,
            );
            let reg_busy = matches!(
                reg,
                qcom_modem_owner::ServiceProgress::Progress
                    | qcom_modem_owner::ServiceProgress::ReplyQueued
            );
            if stream.is_empty()
                && cycle.transport.received == 0
                && cycle.transport.published == 0
                && !reg_busy
                && !out
            {
                break;
            }
        }

        assert!(stream.is_empty(), "pre-service_pass MPSS storm must drain");
        assert_eq!(modem.ipa_frames.len(), 1, "DRIVER_INIT_COMPLETE response must publish");
        let driver = modem.ipa_frames.remove(0);
        assert_eq!(&driver.1[32..37], &[2, 2, 0, 0x35, 0]);
        assert_eq!(modem.replies.len(), 3, "TX3, TX4, and ELF replies must publish");

        // Now execution finally reaches `DRIVER RETURN` + `pixel_mpss_runtime.rs:925`
        // (`service_post_ipa_burst`), followed by post-ELF `FIRST108` (`/readwrite/mcfg.tmp`).
        rig.peer.push(&control(14, 2, driver.0));
        modem.pump(&mut rig);
        let late_armed = rig.owner.service_post_ipa_burst(&mut rig.irqs).unwrap();
        modem.pump(&mut rig);

        let mcfg_rrq = tftp_rrq(
            b"/readwrite/mcfg.tmp",
            &[(b"blksize", b"512"), (b"tsize", b"0"), (b"timeout", b"3")],
        );
        let first108 = tftp_qrtr(&mcfg_rrq, 0x49, 0x5000);
        let (first108_sz, first108_id) = modem.send_best_fit(&mut rig, &first108);
        modem.pump(&mut rig);
        let h_mcfg = rig.owner.pending_tftp_request().expect("FIRST108 mcfg.tmp handle");
        rig.owner.finish_tftp_request(&h_mcfg, &mut rig.irqs).unwrap();
        modem.pump(&mut rig);

        let ind = modem.ipa_frames.remove(0);
        assert_eq!(&ind.1[32..37], &[4, 0, 0, 0x22, 0]);
        rig.peer.push(&control(14, 2, ind.0));
        modem.pump(&mut rig);
        assert!(rig.owner.linux_ipa_report().unwrap().protocol_complete);

        let (big_sz, big_id) = big_pick.expect("BIG RX must be delivered");
        assert_eq!(big_sz, 4096);
        let post_driver_grants = modem.grant_requests - grants_after_prefill;
        let t = rig.owner.post_ipa_burst_trace().unwrap();
        assert_eq!(t.state, 2);
        assert_eq!(t.blocks, 0);
        assert_eq!(t.pending, 0);
        assert_eq!(first108_sz, 256);
        assert!((t.base..t.base + 32).contains(&first108_id));

        #[cfg(burst_commit_candidate)]
        {
            assert!(
                !late_armed,
                "commit-v1 must already have armed inline at DRIVER TX before service_post_ipa_burst"
            );
            assert!(
                burst_ready_at_big,
                "commit-v1 must advertise the 32x256B burst pool strictly BEFORE BIG RX"
            );
            assert!(
                t.base < big_id || modem.burst_ads[0].1 <= first108_id,
                "BurstAdvertise must fire on Pass 1 right after DRIVER TX"
            );
            assert_eq!(
                post_driver_grants, 0,
                "commit-v1 must incur zero additional CMD_RX_INTENT_REQ stalls after DRIVER TX"
            );
        }

        #[cfg(not(burst_commit_candidate))]
        {
            assert!(
                late_armed,
                "priority-v1 only arms when service_post_ipa_burst finally runs after the storm"
            );
            assert!(
                !burst_ready_at_big,
                "priority-v1 must reproduce IMG_0256 missing burst pool at BIG RX"
            );
            assert!(
                big_id < t.base && t.base <= first108_id,
                "priority-v1 must reproduce IMG_0256 ordering (big_id={big_id} < base={} <= first108_id={first108_id})",
                t.base
            );
            assert!(
                post_driver_grants > 0,
                "priority-v1 must reproduce IMG_0256 pre-return grant stalls"
            );
        }

        eprintln!(
            "IMG0256_REPRO grants={post_driver_grants} base={} big_id={big_id} first108_id={first108_id} late_armed={late_armed}",
            t.base
        );
    }

    /// Exact reproduction of `IMG_0257` (`POST IPA BURST COMMIT` -> `POST IPA BURST CAPACITY`):
    /// At `DRIVER TX` (`11,042,536 us`), `DRIVER_INIT_COMPLETE` (`0x0035`) + concurrent RMTFS
    /// and `Deferred` QMI requests hold `6` of the `8` `self.receive[..RX_SLOTS]` entries
    /// while `maintain_receives` keeps `2` `4,096`-byte `RxState::Available` entries (`0`
    /// `RxState::Free` slots). Inline commit arming (`burst_state: 3 -> 1 -> 2`) commits
    /// `BurstAdvertise(count = 32, size = 256)` after `ADD = 1` and `GRANT = 1` from the
    /// `112`-byte `DRV WATCH RX` backlog, and `maintain_receives` immediately refills the
    /// freed `ADD = 1` slot back to `RxState::Available` (`0` `RxState::Free` slots).
    ///
    /// - Under `commit-v1` (`not(burst_capacity_candidate)`), when MPSS best-fit selects
    ///   `burst_base` (`256 < 4096`) `+5.252 ms` later (`11,047,788 us`), `admit_post_ipa_burst_rx`
    ///   fails with `Error::NoCapacity` while `BURST STATE = 2`, `BURST AVAIL = 0xFFFFFFFF`,
    ///   `BURST RX = 0`, and `PRE RETURN = [0, 1, 1, 0, 0, 0]`, reproducing `IMG_0257`.
    /// - Under `capacity-v1` (`burst_capacity_candidate`), Tier 2 spare relocation + Tier 3
    ///   stack `Available` borrow/restore absorb the entire `27` `NEW_SERVER` + `2` `DEL_CLIENT`
    ///   + `BIG RX` + `TX3` + `TX4` + `ELF` + `FIRST108` storm with zero errors and zero
    ///   post-arm grant stalls, and also survive `10/10` total slot saturation.
    #[test]
    fn post_ipa_burst_survives_saturated_rx_slots_at_driver_tx_img0257() {
        use qcom_glink_qmi::Error as QmiError;
        #[cfg(burst_capacity_candidate)]
        use qcom_glink_qmi::{Event as QmiEvent, Published, Reply};

        assert_eq!(core::mem::size_of::<Session>(), 143_064);

        let mut s = lo_session();
        s.prepare_service_available(1, Service::RemoteStorage).unwrap();
        s.prepare_tftp_server(1, 0x5000).unwrap();
        let mut rig = LoRig::from_session_with_intents(10, false, s, false, true, 16384);
        rig.owner.set_rmtfs_event_clock(|| 10);
        rig.owner.enable_ipa_driver_receipt();

        let init = rig.next();
        rig.ack(&init, true);
        rig.init_response(0, 0, 0).unwrap();
        rig.request(0x20, 1);
        let reg = rig.next();
        rig.ack(&reg, true);

        let mut modem = ModemPeer::new();
        for id in rig.available.drain(..) {
            modem.ready.push((4096, id));
        }

        // Queue `DRIVER_INIT_COMPLETE` (`0x0035`) (`1` slot in `RxState::ReplyQueued`, `!done_pending`)
        // plus `5` concurrent `RemoteStorage` QMI open requests (`3` in `RxState::Request`,
        // `!done_pending`, plus `2` in `RxState::Deferred` since `MAX_REQUESTS == 4` and `0x0035`
        // + `3` RMTFS = `4` routed tickets), leaving `6` held + `2` `Available` = `8/8` of
        // `self.receive[..RX_SLOTS]` occupied (`0` `RxState::Free` slots).
        let driver_req = lo_packet(
            1,
            LO_PEER_CLIENT,
            LO_SERVER,
            true,
            &lo_message(0, 0x35, 2, &[(1, &[0xfe])]),
        );
        let _ = modem.send_best_fit(&mut rig, &driver_req);
        rig.owner.notified(8, &mut rig.irqs).unwrap();
        modem.drain_ap(&mut rig);

        for (i, path) in [
            b"/boot/modem_fs1".as_slice(),
            b"/boot/modem_fs2",
            b"/boot/modem_fsg",
            b"/boot/modem_fsc",
            b"/boot/modem_fsg",
        ]
        .into_iter()
        .enumerate()
        {
            let rmtfs_open = lo_packet(
                1,
                0x30 + i as u32,
                0x4000,
                false,
                &lo_message(0, 1, 200 + i as u16, &[(1, path)]),
            );
            let _ = modem.send_best_fit(&mut rig, &rmtfs_open);
            for _ in 0..4 {
                rig.owner.notified(8, &mut rig.irqs).unwrap();
                modem.drain_ap(&mut rig);
            }
        }

        assert_eq!(
            rig.owner.service_linux_ipa_step(rig.now, &mut rig.irqs),
            Ok(LP::Prepared)
        );
        assert_eq!(rig.owner.service_post_ipa_burst(&mut rig.irqs), Ok(false));
        assert_eq!(
            rig.owner.service_linux_ipa_step(rig.now, &mut rig.irqs),
            Ok(LP::Queued)
        );
        assert_eq!(rig.owner.service_post_ipa_burst(&mut rig.irqs), Ok(false));
        assert_eq!(rig.owner.post_ipa_burst_trace().unwrap().state, 3);

        // Seed `watch_riid` before `BurstAdvertise` (matching MPSS having already queued the
        // `112`-byte `DRV WATCH RX` frames in SMEM before reading `DRIVER TX` / `BurstAdvertise`),
        // commit `DRIVER TX` (`11,042,536 us`, arming `w.flags = 1` and `burst_state: 3 -> 1 -> 2`),
        // then drain `watch_data` (`ADD = 1`) + `watch_ads` (`GRANT = 1`), after which
        // `maintain_receives` immediately refills the freed slot back to `RxState::Available`
        // (`0` `RxState::Free` slots in `self.receive[..RX_SLOTS]`).
        let (_, watch_riid) = modem
            .dequeue_best_fit(52)
            .expect("Available slot for DRV WATCH RX frame");
        let watch_data = data(watch_riid, &owner_control_frame(4, [0xfe, 1, 0, 0x1fe]));
        let mut watch_ads = control(5, 2, 4);
        for id in 500u32..504 {
            watch_ads.extend(4096u32.to_le_bytes());
            watch_ads.extend(id.to_le_bytes());
        }
        assert_eq!(watch_data.len() + watch_ads.len(), 112);

        for _ in 0..4 {
            rig.owner.notified(8, &mut rig.irqs).unwrap();
            modem.drain_ap(&mut rig);
        }
        assert_eq!(modem.ipa_frames.len(), 1, "DRIVER TX must commit");
        #[cfg_attr(not(burst_capacity_candidate), allow(unused_variables))]
        let driver = modem.ipa_frames.remove(0);

        rig.peer.push(&watch_data);
        rig.peer.push(&watch_ads);
        for _ in 0..4 {
            rig.owner.notified(8, &mut rig.irqs).unwrap();
            modem.drain_ap(&mut rig);
        }
        let at_arm = rig.owner.post_ipa_burst_trace().unwrap();
        assert_eq!(
            (
                at_arm.state,
                at_arm.available,
                at_arm.pending,
                at_arm.rx_packets,
                at_arm.reuse_returns,
            ),
            (2, u32::MAX, 0, 0, 0)
        );
        assert_eq!(
            rig.owner.wrq_receive_work().driver.counts,
            [0, 1, 1, 0, 0, 0],
            "PRE RETURN right after DRIVER TX must match IMG_0257 [0, 1, 1, 0, 0, 0]"
        );

        // `+5.252 ms` (`11,047,788 us` on `IMG_0257`): Hexagon best-fit picks `at_arm.base` (`256 < 4096`).
        let next_ctrl = owner_control_frame(4, [0x100, 1, 0, 0x200]);
        let (picked_sz, picked_id) = modem.dequeue_best_fit(next_ctrl.len() as u32).unwrap();
        assert_eq!((picked_sz, picked_id), (256, at_arm.base));
        rig.peer.push(&data(picked_id, &next_ctrl));

        #[cfg(not(burst_capacity_candidate))]
        {
            let err = rig
                .owner
                .notified(8, &mut rig.irqs)
                .expect_err("commit-v1 must reproduce IMG_0257 Error::NoCapacity at 11,047,788 us");
            assert_eq!(
                err,
                OwnerError::Transport(qcom_glink_fifo::Error::Session(QmiError::NoCapacity))
            );
            let after_fault = rig.owner.post_ipa_burst_trace().unwrap();
            assert_eq!(
                (
                    after_fault.state,
                    after_fault.base,
                    after_fault.available,
                    after_fault.pending,
                    after_fault.rx_packets,
                    after_fault.reuse_returns,
                ),
                (2, at_arm.base, u32::MAX, 0, 0, 0),
                "commit-v1 fault snapshot must match IMG_0257 row 19 word-for-word"
            );
            assert_eq!(
                rig.owner.wrq_receive_work().driver.counts,
                [0, 1, 1, 0, 0, 0],
                "commit-v1 fault PRE RETURN must match IMG_0257 row 13 word-for-word"
            );
            eprintln!(
                "IMG0257_REPRO mode=before fault=NoCapacity base={} avail={:#x} rx={}",
                after_fault.base, after_fault.available, after_fault.rx_packets
            );
        }

        #[cfg(burst_capacity_candidate)]
        {
            let grants_before = modem.grant_requests;
            // First process the `11,047,788 us` packet (`next_ctrl`) while `6` held + `2` `Available`
            // occupy all `8/8` slots of `self.receive[..RX_SLOTS]`!
            rig.owner.notified(8, &mut rig.irqs).unwrap();
            modem.drain_ap(&mut rig);

            // Stream the remaining 26 NEW_SERVERs + BIG RX (2,260B) while all 5 RMTFS requests
            // + DRIVER_INIT_COMPLETE remain held across `self.receive[..REQUEST_SLOTS]`.
            for i in 1..27u32 {
                let pkt = owner_control_frame(4, [0x100 + i, 1, 0, 0x200 + i]);
                let (sz, _) = modem.send_best_fit(&mut rig, &pkt);
                assert_eq!(sz, 256);
                rig.owner.notified(8, &mut rig.irqs).unwrap();
                modem.drain_ap(&mut rig);
            }
            let big_tlv = vec![0u8; 2218];
            let big_ipa = lo_packet(
                1,
                LO_PEER_CLIENT,
                LO_SERVER,
                false,
                &lo_message(0, 0x23, 9, &[(0x10, &big_tlv)]),
            );
            let (big_sz, big_id) = modem.send_best_fit(&mut rig, &big_ipa);
            assert_eq!(big_sz, 4096, "BIG RX must use preserved 4096B Available intent");
            assert!(
                at_arm.base < big_id || (at_arm.base..at_arm.base + 32).contains(&picked_id),
                "burst pool was active strictly before BIG RX"
            );

            // Drain all 5 RMTFS requests (4 queued + 1 promoted from Deferred), then deliver
            // DEL_CLIENTs + TX3 + TX4 + ELF + FIRST108.
            modem.pump(&mut rig);
            let mut rmtfs_replied = 0;
            while let Some(h) = rig
                .owner
                .pending_request_for_service(Service::RemoteStorage)
                .unwrap()
            {
                rig.owner
                    .queue_reply(&h, Reply::Success { optional_tlvs: &[] }, &mut rig.irqs)
                    .unwrap();
                modem.pump(&mut rig);
                rmtfs_replied += 1;
            }
            assert_eq!(rmtfs_replied, 5, "all 5 RMTFS requests (including relocated + Deferred) must complete");

            for pkt in [
                owner_control_frame(6, [0, 0x49, 0, 0]),
                owner_control_frame(6, [0, 0x4a, 0, 0]),
                servreg_lookup(3, b"avs/audio"),
                servreg_lookup(4, b"tms/servreg"),
                servreg_lookup(5, b"kernel/elf_loader"),
            ] {
                let (sz, _) = modem.send_best_fit(&mut rig, &pkt);
                assert_eq!(sz, 256);
            }
            modem.pump(&mut rig);

            let mcfg_rrq = tftp_rrq(
                b"/readwrite/mcfg.tmp",
                &[(b"blksize", b"512"), (b"tsize", b"0"), (b"timeout", b"3")],
            );
            let first108 = tftp_qrtr(&mcfg_rrq, 0x49, 0x5000);
            let (first108_sz, first108_id) = modem.send_best_fit(&mut rig, &first108);
            assert_eq!(first108_sz, 256);
            assert!((at_arm.base..at_arm.base + 32).contains(&first108_id));
            modem.pump(&mut rig);
            let h_mcfg = rig.owner.pending_tftp_request().expect("FIRST108 handle");
            rig.owner.finish_tftp_request(&h_mcfg, &mut rig.irqs).unwrap();
            modem.pump(&mut rig);

            rig.peer.push(&control(14, 2, driver.0));
            modem.pump(&mut rig);
            let ind = modem.ipa_frames.remove(0);
            assert_eq!(&ind.1[32..37], &[4, 0, 0, 0x22, 0]);
            rig.peer.push(&control(14, 2, ind.0));
            modem.pump(&mut rig);
            assert!(rig.owner.linux_ipa_report().unwrap().protocol_complete);
            assert_eq!(modem.grant_requests, grants_before);

            // Direct Session stress test of Tier 2 + Tier 3 under 10/10 total slot saturation:
            // 1) Fill 6 slots of `0..8` (`4` `RemoteStorage` `Request`s + `2` `Deferred`) + `2`
            //    `Available` = `8/8` of `0..8` occupied (`0` `RxState::Free`).
            // 2) Relocate 2 wire-detached `RemoteStorage` `Request`s into `8..10` via Tier 2
            //    and fill the vacated `0..8` slots with `2` more `Deferred` packets so ALL
            //    `10/10` slots (`2` in `8..10` + `2` `Request` + `4` `Deferred` + `2` `Available`
            //    in `0..8`) are occupied simultaneously.
            // 3) Stream all remaining `30` burst `NEW_SERVER` frames via Tier 3 stack
            //    borrow/restore and verify both `4,096`B `Available` intents remain intact.
            let (mut full, mut avail_ids) = idle_started_session_with_available();
            let mut more_remote = control(5, 2, 8);
            for id in 900u32..908 {
                more_remote.extend(4096u32.to_le_bytes());
                more_remote.extend(id.to_le_bytes());
            }
            full.ingest(1, &more_remote).unwrap();
            assert_eq!(full.arm_post_ipa_burst(1), Ok(true));
            let Some(Published::ReceiveIntent(f_base)) = full.publish_next(1, |_| Ok(())).unwrap()
            else {
                panic!("expected BurstAdvertise");
            };
            let mut held_reqs = Vec::new();
            let big_pad = vec![0u8; 300];
            for i in 0..6u32 {
                let use_id = avail_ids.remove(0);
                let rmtfs_pkt = lo_packet(
                    1,
                    0x60 + i,
                    0x4000,
                    false,
                    &lo_message(0, 1, 300 + i as u16, &[(1, b"/boot/modem_fsg"), (0x10, &big_pad)]),
                );
                match full.ingest(1, &data(use_id, &rmtfs_pkt)).unwrap() {
                    QmiEvent::Request(h) => held_reqs.push(h),
                    QmiEvent::RequestDeferred => {}
                    other => panic!("unexpected event {other:?}"),
                }
                while let Some(ev) = full.publish_next(1, |_| Ok(())).unwrap() {
                    if let Published::ReceiveIntent(id) = ev {
                        avail_ids.push(id);
                    }
                }
            }
            assert_eq!(held_reqs.len(), 4);
            assert_eq!(avail_ids.len(), 2);
            assert_eq!(
                full.offer_receive(1),
                Err(QmiError::NoCapacity),
                "all 8 of 0..RX_SLOTS must now be occupied"
            );

            for k in 0..2u32 {
                let ctrl = owner_control_frame(4, [0x880 + k, 1, 0, 0x980 + k]);
                assert!(matches!(
                    full.ingest(1, &data(f_base + k, &ctrl)).unwrap(),
                    QmiEvent::QrtrControl(_)
                ));
                let freed_slot_id = full
                    .offer_receive(1)
                    .expect("Tier 2 relocation into 8..10 must free a 0..RX_SLOTS entry");
                while full.publish_next(1, |_| Ok(())).unwrap().is_some() {}
                let rmtfs_pkt = lo_packet(
                    1,
                    0x70 + k,
                    0x4000,
                    false,
                    &lo_message(0, 1, 350 + k as u16, &[(1, b"/boot/modem_fsg"), (0x10, &big_pad)]),
                );
                assert!(matches!(
                    full.ingest(1, &data(freed_slot_id, &rmtfs_pkt)).unwrap(),
                    QmiEvent::RequestDeferred
                ));
            }
            assert_eq!(
                full.offer_receive(1),
                Err(QmiError::NoCapacity),
                "all 10/10 receive slots (0..RX_SLOTS and RX_SLOTS..REQUEST_SLOTS) must now be occupied"
            );

            for slot in 2..32u32 {
                let ctrl = owner_control_frame(4, [0x900 + slot, 1, 0, 0xa00 + slot]);
                assert!(matches!(
                    full.ingest(1, &data(f_base + slot, &ctrl)).unwrap(),
                    QmiEvent::QrtrControl(_)
                ));
            }
            while full.publish_next(1, |_| Ok(())).unwrap().is_some() {}
            assert_eq!(full.post_ipa_burst_trace().unwrap().available, u32::MAX);
            assert_eq!(full.post_ipa_burst_trace().unwrap().reuse_returns, 32);

            for id in avail_ids {
                let big_probe = lo_packet(
                    1,
                    0x80 + id,
                    0x4000,
                    false,
                    &lo_message(0, 1, 400 + id as u16, &[(1, b"/boot/modem_fsg"), (0x10, &big_pad)]),
                );
                assert!(matches!(
                    full.ingest(1, &data(id, &big_probe)).unwrap(),
                    QmiEvent::RequestDeferred
                ));
            }

            let t = rig.owner.post_ipa_burst_trace().unwrap();
            eprintln!(
                "IMG0257_REPRO mode=after ok=true base={} rx={} reuse={}",
                t.base, t.rx_packets, t.reuse_returns
            );
        }
    }

    /// `IMG_0271` (`POST IPA BURST CAPACITY` physical Pixel 4a boot) reproduction and
    /// full `3,751,004`-byte (`924`-block at `blksize = 4060`) `wlanmdsp.mbn` TFTP
    /// streaming + atomic firmware `DEL_CLIENT` close proof:
    /// - MPSS only pre-advertises small reusable `IPCRTR` intents (`128` / `256`B), and
    ///   `OutboundIntentRequest` already reached `Done { granted: true }` (`state = 4`)
    ///   during `ELF` (`ELF HOST = 0x7`).
    /// - `WLAN RRQ #1` (`TFTP_STAT` `rsize = 0`) completes on a `128`B reusable intent.
    /// - `WLAN RRQ #2` (`TFTP_GET` `blksize = 4060`, `windowsize = 1`) sends `OACK`,
    ///   receives `ACK(0)`, and queues `DATA(1)` (`tx.len = 4096`).
    /// - On `before`: `DATA(1)` stalls unsent (`outbound_intent_diagnostic().0 == 4`,
    ///   zero `CMD_RX_INTENT_REQ(4096)`), and when MPSS times out and sends
    ///   `[OP_ERROR, DEL_CLIENT]` (Burst Packets `#38` & `#39`), `OP_ERROR` clears
    ///   `owner_busy` while `DATA(1)` remains in `Session.transmit` (`tx_busy = true`),
    ///   quarantining on `DEL_CLIENT` with `Err(ClientGone)` (`0x73`).
    /// - On `after`: `Session` stays `143,064` bytes, all `924` blocks (`3,751,004`B)
    ///   stream end-to-end across `924` dynamically granted-and-retired (`cmd = 6`)
    ///   `4096`B/`3660`B intents, all split/batched/published `DEL_CLIENT` close
    ///   schedules retire cleanly without faulting (while unauthorized `DEL_CLIENT`
    ///   still quarantines), and `NEW_SERVER(WLFW_SERVICE_ID, WLFW_VERSION_INSTANCE)`
    ///   advances `wlan_discovery_times().1` (`WLFW LIVE`).
    #[test]
    fn post_ipa_burst_streams_wlanmdsp_924_blocks_and_closes_cleanly_img0271() {
        assert_eq!(core::mem::size_of::<Session>(), 143_064);

        static IMG0271_CLOCK: core::sync::atomic::AtomicU64 =
            core::sync::atomic::AtomicU64::new(15_000_000);
        let clock = || IMG0271_CLOCK.fetch_add(100, core::sync::atomic::Ordering::Relaxed);

        let image_len = 3_751_004usize;
        let synthetic_wlanmdsp: Vec<u8> = (0..image_len)
            .map(|i| ((i.wrapping_mul(251).wrapping_add(17)) & 0xff) as u8)
            .collect();
        assert_eq!(923 * 4060 + 3624, image_len);

        let make_rrq = |stat_only: bool| -> Vec<u8> {
            let mut out = Vec::new();
            out.extend_from_slice(&qcom_tftp::OP_RRQ.to_be_bytes());
            out.extend_from_slice(b"/readonly/firmware/image/wlanmdsp.mbn\0octet\0");
            out.extend_from_slice(b"tsize\00\0blksize\04060\0");
            if !stat_only {
                out.extend_from_slice(b"wsize\01\0");
            }
            out
        };
        let make_ack = |block: u16| -> [u8; 4] {
            let op = qcom_tftp::OP_ACK.to_be_bytes();
            let blk = block.to_be_bytes();
            [op[0], op[1], blk[0], blk[1]]
        };
        let make_err = || -> Vec<u8> {
            let mut out = Vec::new();
            out.extend_from_slice(&qcom_tftp::OP_ERROR.to_be_bytes());
            out.extend_from_slice(&0u16.to_be_bytes());
            out.extend_from_slice(b"End of Transfer\0");
            out
        };

        struct ScarceModem {
            ready: Vec<(u32, u32)>,
            in_flight: Vec<(u32, u32)>,
            dynamic_ids: HashSet<u32>,
            next_dyn_id: u32,
            auto_grant_large: bool,
            ap_intent_reqs: Vec<u32>,
            partial: Option<(u32, Vec<u8>, usize)>,
            tftp_frames: VecDeque<(u32, u32, Vec<u8>)>,
        }

        impl ScarceModem {
            fn new(auto_grant_large: bool) -> Self {
                Self {
                    ready: Vec::new(),
                    in_flight: Vec::new(),
                    dynamic_ids: HashSet::new(),
                    next_dyn_id: 0x2000,
                    auto_grant_large,
                    ap_intent_reqs: Vec::new(),
                    partial: None,
                    tftp_frames: VecDeque::new(),
                }
            }

            fn drain(&mut self, rig: &mut LoRig) -> bool {
                let bytes = rig.peer.take_tx();
                if bytes.is_empty() {
                    return false;
                }
                let mut at = 0;
                while at < bytes.len() {
                    let cmd = u16::from_le_bytes([bytes[at], bytes[at + 1]]);
                    let param = lo_word(&bytes, at + 4);
                    let step = match cmd {
                        5 => {
                            let count = param as usize;
                            for i in 0..count {
                                let size = lo_word(&bytes, at + 8 + i * 8);
                                let riid = lo_word(&bytes, at + 12 + i * 8);
                                self.ready.push((size, riid));
                            }
                            8 + count * 8
                        }
                        6 => {
                            let pos = self
                                .in_flight
                                .iter()
                                .position(|&(_, id)| id == param)
                                .expect("in-flight AP intent");
                            self.in_flight.remove(pos);
                            8
                        }
                        14 => {
                            let pos = self
                                .in_flight
                                .iter()
                                .position(|&(_, id)| id == param)
                                .expect("in-flight reusable AP intent");
                            let entry = self.in_flight.remove(pos);
                            self.ready.push(entry);
                            8
                        }
                        7 => {
                            self.ap_intent_reqs.push(param);
                            if self.auto_grant_large {
                                let id = self.next_dyn_id;
                                self.next_dyn_id += 1;
                                self.dynamic_ids.insert(id);
                                rig.peer.push(&control(8, 2, 1));
                                let mut grant = control(5, 2, 1);
                                grant.extend(param.to_le_bytes());
                                grant.extend(id.to_le_bytes());
                                rig.peer.push(&grant);
                            }
                            8
                        }
                        8 | 13 => 8,
                        9 | 12 => {
                            let n = lo_word(&bytes, at + 8) as usize;
                            let left = lo_word(&bytes, at + 12) as usize;
                            let chunk = &bytes[at + 16..at + 16 + n];
                            let pkt_done = if cmd == 9 {
                                assert!(self.partial.is_none());
                                if left == 0 {
                                    Some((param, chunk.to_vec()))
                                } else {
                                    let mut buf = Vec::with_capacity(n + left);
                                    buf.extend_from_slice(chunk);
                                    self.partial = Some((param, buf, left));
                                    None
                                }
                            } else {
                                let (orig_id, mut buf, prev_left) =
                                    self.partial.take().expect("CMD_TX_DATA_CONT without start");
                                assert_eq!((param, n + left), (orig_id, prev_left));
                                buf.extend_from_slice(chunk);
                                if left == 0 {
                                    Some((orig_id, buf))
                                } else {
                                    self.partial = Some((orig_id, buf, left));
                                    None
                                }
                            };
                            if let Some((done_id, pkt)) = pkt_done {
                                if self.dynamic_ids.remove(&done_id) {
                                    rig.peer.push(&control(6, 2, done_id));
                                } else {
                                    rig.peer.push(&control(14, 2, done_id));
                                }
                                if lo_word(&pkt, 4) == 1 {
                                    let src_port = lo_word(&pkt, 12);
                                    let dst_port = lo_word(&pkt, 28);
                                    let body_len = lo_word(&pkt, 20) as usize;
                                    self.tftp_frames.push_back((
                                        src_port,
                                        dst_port,
                                        pkt[32..32 + body_len].to_vec(),
                                    ));
                                }
                                if lo_word(&pkt, 16) == 1 {
                                    let credit = rig.credit(&pkt);
                                    self.send(rig, &credit);
                                }
                            }
                            (16 + n + 7) & !7
                        }
                        other => panic!("unexpected GLINK cmd {other}"),
                    };
                    at += step;
                }
                assert_eq!(at, bytes.len());
                true
            }

            fn send(&mut self, rig: &mut LoRig, packet: &[u8]) {
                let needed = packet.len() as u32;
                let mut best: Option<(usize, u32)> = None;
                for (idx, &(sz, _)) in self.ready.iter().enumerate() {
                    if sz >= needed && best.is_none_or(|(_, b)| sz < b) {
                        best = Some((idx, sz));
                    }
                }
                let (idx, _) = best.expect("AP burst/available intent must fit packet");
                let entry = self.ready.remove(idx);
                self.in_flight.push(entry);
                rig.peer.push(&data(entry.1, packet));
            }

            fn pump_with_tftp(
                &mut self,
                rig: &mut LoRig,
                check: &mut qcom_tftp_server_check::ServerCheck,
                server: &mut qcom_qrtr_tftp::Server<'_>,
            ) {
                for _ in 0..64 {
                    let tp = rig.owner.notified(8, &mut rig.irqs).unwrap();
                    let tftp_step = rig
                        .owner
                        .service_combined_tftp_step(check, server, &mut rig.irqs)
                        .unwrap();
                    let out = self.drain(rig);
                    let tftp_busy = !matches!(
                        tftp_step,
                        qcom_modem_owner::TftpServiceProgress::Idle
                            | qcom_modem_owner::TftpServiceProgress::WaitingReply
                    );
                    if tp.received == 0 && tp.published == 0 && !tftp_busy && !out {
                        return;
                    }
                }
                panic!("pump_with_tftp did not settle");
            }
        }

        // Prime a scarce session through one initial large reply (matching `ELF HOST = 0x7`
        // setting `OutboundIntentRequest::Done { granted: true }` before WLAN RRQs arrive).
        let prime_to_wlan_rrqs = |auto_grant: bool| -> (LoRig, ScarceModem) {
            let peer = Fake::new(0, 0);
            let mut s = session();
            s.register(1, Service::RemoteStorage, 0x4000).unwrap();
            s.register(1, Service::IpaServer, LO_SERVER).unwrap();
            s.prepare_service_available(1, Service::IpaServer).unwrap();
            s.enable_linux_ipa(1, LO_CLIENT).unwrap();
            let adapter = Adapter::attach(peer.clone(), s, 1).unwrap();
            let mut owner = Owner::attach_linux_ipa(adapter, 1, 0x415, 1000).unwrap();
            owner.set_rmtfs_event_clock(clock);
            owner
                .prepare_tftp_server(qcom_tftp_server_check::SERVICE_PORT)
                .unwrap();
            let irqs = Irqs::default();
            owner.start_control().unwrap();
            let mut intents = control(5, 2, 16);
            for id in 7u32..23 {
                intents.extend(84u32.to_le_bytes());
                intents.extend(id.to_le_bytes());
            }
            peer.push(&intents);
            let mut rig = LoRig {
                peer,
                owner,
                irqs,
                now: 0,
                available: Vec::new(),
                sent: Vec::new(),
                host: Vec::new(),
                hold_host: false,
                recycle_intents: false,
                held_host: Vec::new(),
                intent_acks: Vec::new(),
                receive_done: Vec::new(),
                handlers: None,
            };
            let mut modem = ScarceModem::new(true);
            let mut dummy_check = qcom_tftp_server_check::ServerCheck::new();
            let mut dummy_server = qcom_qrtr_tftp::Server::new_bounded(
                1,
                0,
                qcom_tftp_server_check::SERVICE_PORT,
                0x5100,
                0x51ff,
                &[],
                qcom_qrtr_tftp::AuthorizedWlanImage::test_fixture(&synthetic_wlanmdsp[..64]),
            )
            .unwrap();
            modem.pump_with_tftp(&mut rig, &mut dummy_check, &mut dummy_server);
            modem.send(&mut rig, &owner_control_frame(2, [0; 4]));
            modem.pump_with_tftp(&mut rig, &mut dummy_check, &mut dummy_server);
            rig.owner.enable_service_registry(&mut rig.irqs).unwrap();
            rig.owner.service_post_ipa_burst(&mut rig.irqs).unwrap();
            modem.pump_with_tftp(&mut rig, &mut dummy_check, &mut dummy_server);
            // Trigger initial `OutboundIntentRequest::Done { granted: true }` via `ELF`
            // ServiceRegistry lookup (`servreg_query_datagram_with_transaction(b"kernel/elf_loader", 5)`,
            // reply > 84B, leaving `OutboundIntentRequest` in `Done { granted: true }` just like `ELF HOST = 0x7`).
            modem.send(
                &mut rig,
                &servreg_query_datagram_with_transaction(b"kernel/elf_loader", 5),
            );
            for _ in 0..32 {
                rig.owner.notified(8, &mut rig.irqs).unwrap();
                rig.owner.dispatch_service_registry_step(&mut rig.irqs).unwrap();
                modem.drain(&mut rig);
            }
            modem.pump_with_tftp(&mut rig, &mut dummy_check, &mut dummy_server);
            assert_eq!(
                rig.owner.outbound_intent_diagnostic().0,
                4,
                "ELF reply must leave OutboundIntentRequest in Done(granted=true)"
            );
            modem.tftp_frames.clear();
            modem.ap_intent_reqs.clear();
            modem.auto_grant_large = auto_grant;
            (rig, modem)
        };

        #[cfg(not(wlan_tftp_candidate))]
        {
            let (mut rig, mut modem) = prime_to_wlan_rrqs(true);
            let mut check = qcom_tftp_server_check::ServerCheck::new();
            let mut server = qcom_qrtr_tftp::Server::new_bounded(
                1,
                0,
                qcom_tftp_server_check::SERVICE_PORT,
                0x5100,
                0x51ff,
                &[],
                qcom_qrtr_tftp::AuthorizedWlanImage::test_fixture(&synthetic_wlanmdsp),
            )
            .unwrap();

            // WLAN RRQ #1 (`TFTP_STAT`) completes cleanly on a 128B reusable intent.
            let rrq1 = make_rrq(true);
            modem.send(
                &mut rig,
                &lo_packet(1, 0x4101, qcom_tftp_server_check::SERVICE_PORT, false, &rrq1),
            );
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            let (srv1, dst1, oack1) = modem.tftp_frames.pop_front().expect("RRQ #1 OACK");
            assert_eq!((srv1, dst1, u16::from_be_bytes([oack1[0], oack1[1]])), (0x5100, 0x4101, 6));
            modem.send(&mut rig, &lo_packet(1, 0x4101, srv1, false, &make_err()));
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            modem.send(&mut rig, &owner_control_frame(6, [0, 0x4101, 0, 0]));
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);

            // WLAN RRQ #2 (`TFTP_GET`) sends OACK, receives ACK(0), queues DATA(1) (4096B),
            // and stalls unsent because `OutboundIntentRequest::Done { granted: true }` is latched!
            let rrq2 = make_rrq(false);
            modem.send(
                &mut rig,
                &lo_packet(1, 0x4102, qcom_tftp_server_check::SERVICE_PORT, false, &rrq2),
            );
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            let (srv2, dst2, oack2) = modem.tftp_frames.pop_front().expect("RRQ #2 OACK");
            assert_eq!((srv2, dst2, u16::from_be_bytes([oack2[0], oack2[1]])), (0x5101, 0x4102, 6));
            modem.send(&mut rig, &lo_packet(1, 0x4102, srv2, false, &make_ack(0)));
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            assert!(
                modem.tftp_frames.is_empty() && modem.ap_intent_reqs.is_empty(),
                "parent release must stall DATA(1) without requesting a 4096B remote intent"
            );

            // MPSS times out and sends OP_ERROR (Packet #38) + DEL_CLIENT (Packet #39):
            modem.send(&mut rig, &lo_packet(1, 0x4102, srv2, false, &make_err()));
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            modem.send(&mut rig, &owner_control_frame(6, [0, 0x4102, 0, 0]));
            let err = rig
                .owner
                .notified(8, &mut rig.irqs)
                .expect_err("parent release faults with ClientGone on Packet #39 DEL_CLIENT");
            assert!(matches!(
                err,
                qcom_modem_owner::Error::Transport(qcom_glink_fifo::Error::Session(
                    qcom_glink_qmi::Error::Control(qcom_qrtr_control::Error::ClientGone)
                ))
            ));
            eprintln!("IMG0271_REPRO mode=before stalled_at_block=1 close_fault=ClientGone");
        }

        #[cfg(wlan_tftp_candidate)]
        {
            // 1. Verify split timeout (`[OP_ERROR]` then `[DEL_CLIENT]` with unpublished
            //    4096B `DATA(1)` in `Session.transmit`) AND batched `[OP_ERROR, DEL_CLIENT]`
            //    in a single turn both retire cleanly without faulting!
            {
                let (mut rig, mut modem) = prime_to_wlan_rrqs(false);
                let mut check = qcom_tftp_server_check::ServerCheck::new();
                let mut server = qcom_qrtr_tftp::Server::new_bounded(
                    1,
                    0,
                    qcom_tftp_server_check::SERVICE_PORT,
                    0x5100,
                    0x51ff,
                    &[],
                    qcom_qrtr_tftp::AuthorizedWlanImage::test_fixture(&synthetic_wlanmdsp),
                )
                .unwrap();

                // Split timeout (`OP_ERROR` processed before `DEL_CLIENT`, while `DATA(1)` is
                // unpublished because MPSS hasn't granted the 4096B intent yet):
                let rrq2 = make_rrq(false);
                modem.send(
                    &mut rig,
                    &lo_packet(1, 0x4102, qcom_tftp_server_check::SERVICE_PORT, false, &rrq2),
                );
                modem.pump_with_tftp(&mut rig, &mut check, &mut server);
                let (srv2, _, _) = modem.tftp_frames.pop_front().expect("OACK");
                modem.send(&mut rig, &lo_packet(1, 0x4102, srv2, false, &make_ack(0)));
                modem.pump_with_tftp(&mut rig, &mut check, &mut server);
                assert_eq!(modem.ap_intent_reqs, vec![4096]);
                // Grant ACK arrives without buffer yet, then MPSS times out `[OP_ERROR]` -> `[DEL_CLIENT]`:
                rig.peer.push(&control(8, 2, 1));
                modem.send(&mut rig, &lo_packet(1, 0x4102, srv2, false, &make_err()));
                modem.pump_with_tftp(&mut rig, &mut check, &mut server);
                modem.send(&mut rig, &owner_control_frame(6, [0, 0x4102, 0, 0]));
                modem.pump_with_tftp(&mut rig, &mut check, &mut server);

                // Batched `[OP_ERROR, DEL_CLIENT]` in the SAME `notified` turn while `owner_busy == true`
                // and `RxState::Tftp` (`OP_ERROR`) is simultaneously held in `Session.receive`:
                modem.send(
                    &mut rig,
                    &lo_packet(1, 0x4103, qcom_tftp_server_check::SERVICE_PORT, false, &rrq2),
                );
                modem.pump_with_tftp(&mut rig, &mut check, &mut server);
                let (srv3, _, _) = modem.tftp_frames.pop_front().expect("OACK #3");
                modem.send(&mut rig, &lo_packet(1, 0x4103, srv3, false, &make_err()));
                modem.send(&mut rig, &owner_control_frame(6, [0, 0x4103, 0, 0]));
                rig.owner.notified(8, &mut rig.irqs).unwrap();
                if rig.owner.pending_firmware_close().is_some() {
                    rig.owner.resolve_firmware_close(&mut server).unwrap();
                }
                modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            }

            // 2. Full end-to-end streaming of `WLAN RRQ #1` (`TFTP_STAT`) + `WLAN RRQ #2`
            //    (`TFTP_GET`, all `924` blocks = `3,751,004` bytes!) + `DEL_CLIENT` + `WLFW`!
            let (mut rig, mut modem) = prime_to_wlan_rrqs(true);
            let mut check = qcom_tftp_server_check::ServerCheck::new();
            let mut server = qcom_qrtr_tftp::Server::new_bounded(
                1,
                0,
                qcom_tftp_server_check::SERVICE_PORT,
                0x5100,
                0x51ff,
                &[],
                qcom_qrtr_tftp::AuthorizedWlanImage::test_fixture(&synthetic_wlanmdsp),
            )
            .unwrap();

            // WLAN RRQ #1 (`TFTP_STAT`)
            modem.send(
                &mut rig,
                &lo_packet(1, 0x4201, qcom_tftp_server_check::SERVICE_PORT, false, &make_rrq(true)),
            );
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            let (srv_stat, dst_stat, oack_stat) = modem.tftp_frames.pop_front().expect("STAT OACK");
            assert_eq!(
                (srv_stat, dst_stat, u16::from_be_bytes([oack_stat[0], oack_stat[1]])),
                (0x5100, 0x4201, 6)
            );
            modem.send(&mut rig, &lo_packet(1, 0x4201, srv_stat, false, &make_err()));
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            modem.send(&mut rig, &owner_control_frame(6, [0, 0x4201, 0, 0]));
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);

            // WLAN RRQ #2 (`TFTP_GET`, 924 blocks = 3,751,004 bytes)
            modem.send(
                &mut rig,
                &lo_packet(
                    1,
                    0x4202,
                    qcom_tftp_server_check::SERVICE_PORT,
                    false,
                    &make_rrq(false),
                ),
            );
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            let (srv_get, dst_get, oack_get) = modem.tftp_frames.pop_front().expect("GET OACK");
            assert_eq!(
                (srv_get, dst_get, u16::from_be_bytes([oack_get[0], oack_get[1]])),
                (0x5101, 0x4202, 6)
            );
            modem.send(&mut rig, &lo_packet(1, 0x4202, srv_get, false, &make_ack(0)));
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);

            let mut received_image = Vec::with_capacity(image_len);
            for expected_block in 1u16..=924 {
                let (src_port, dst_port, frame) = modem
                    .tftp_frames
                    .pop_front()
                    .unwrap_or_else(|| panic!("missing DATA({expected_block})"));
                assert_eq!((src_port, dst_port), (srv_get, 0x4202));
                assert_eq!(u16::from_be_bytes([frame[0], frame[1]]), qcom_tftp::OP_DATA);
                assert_eq!(u16::from_be_bytes([frame[2], frame[3]]), expected_block);
                let payload = &frame[4..];
                let expected_len = if expected_block < 924 { 4060 } else { 3624 };
                assert_eq!(payload.len(), expected_len);
                received_image.extend_from_slice(payload);

                modem.send(
                    &mut rig,
                    &lo_packet(1, 0x4202, srv_get, false, &make_ack(expected_block)),
                );
                modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            }

            assert_eq!(received_image.len(), image_len);
            assert_eq!(received_image, synthetic_wlanmdsp);
            assert_eq!(modem.ap_intent_reqs.len(), 924);
            assert!(modem.ap_intent_reqs[..923].iter().all(|&sz| sz == 4096));
            assert_eq!(modem.ap_intent_reqs[923], 3660);
            assert_eq!(
                rig.owner.outbound_intent_diagnostic(),
                (4, 3660),
                "idle state after block 924 must remain Done(granted=true)"
            );

            // Final `DEL_CLIENT(0x4202)` followed by `NEW_SERVER(WLFW_SERVICE_ID = 0x45, instance = 0x101)`!
            modem.send(&mut rig, &owner_control_frame(6, [0, 0x4202, 0, 0]));
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            assert_eq!(rig.owner.wlan_discovery_times().1, None);
            modem.send(
                &mut rig,
                &owner_control_frame(
                    4,
                    [
                        qcom_qrtr_control::WLFW_SERVICE_ID,
                        qcom_qrtr_control::WLFW_VERSION_INSTANCE,
                        0,
                        0x4012,
                    ],
                ),
            );
            modem.pump_with_tftp(&mut rig, &mut check, &mut server);
            assert!(
                rig.owner.wlan_discovery_times().1.is_some(),
                "WLFW service announcement after 924-block wlanmdsp.mbn transfer must record WLFW discovery"
            );
            eprintln!(
                "IMG0271_REPRO mode=after ok=true blocks=924 bytes={} wlfw_live=true",
                received_image.len()
            );
        }
    }

    #[test]
    fn post_ipa_burst_accepts_mpss_zero_rsize_and_nonzero_tsize_wlan_rrqs_img0273() {
        assert_eq!(core::mem::size_of::<Session>(), 143_064);

        static IMG0273_CLOCK: core::sync::atomic::AtomicU64 =
            core::sync::atomic::AtomicU64::new(16_000_000);
        let clock = || IMG0273_CLOCK.fetch_add(100, core::sync::atomic::Ordering::Relaxed);

        let image_len = 3_751_004usize;
        let synthetic_wlanmdsp: Vec<u8> = (0..image_len)
            .map(|i| ((i.wrapping_mul(197).wrapping_add(31)) & 0xff) as u8)
            .collect();

        let build_rrq = |path: &[u8], opts: &[(&[u8], &[u8])]| -> Vec<u8> {
            let mut out = Vec::new();
            out.extend_from_slice(&qcom_tftp::OP_RRQ.to_be_bytes());
            out.extend_from_slice(path);
            out.push(0);
            out.extend_from_slice(b"octet\0");
            for &(k, v) in opts {
                out.extend_from_slice(k);
                out.push(0);
                out.extend_from_slice(v);
                out.push(0);
            }
            out
        };
        let make_ack = |block: u16| -> [u8; 4] {
            let op = qcom_tftp::OP_ACK.to_be_bytes();
            let blk = block.to_be_bytes();
            [op[0], op[1], blk[0], blk[1]]
        };
        let make_err9 = || -> Vec<u8> {
            let mut out = Vec::new();
            out.extend_from_slice(&qcom_tftp::OP_ERROR.to_be_bytes());
            out.extend_from_slice(&9u16.to_be_bytes());
            out.extend_from_slice(b"End of Transfer\0");
            out
        };

        struct ModemRig {
            ready: Vec<(u32, u32)>,
            in_flight: Vec<(u32, u32)>,
            dynamic_ids: HashSet<u32>,
            next_dyn_id: u32,
            ap_intent_reqs: Vec<u32>,
            partial: Option<(u32, Vec<u8>, usize)>,
            tftp_frames: VecDeque<(u32, u32, Vec<u8>)>,
        }

        impl ModemRig {
            fn new() -> Self {
                Self {
                    ready: Vec::new(),
                    in_flight: Vec::new(),
                    dynamic_ids: HashSet::new(),
                    next_dyn_id: 0x3000,
                    ap_intent_reqs: Vec::new(),
                    partial: None,
                    tftp_frames: VecDeque::new(),
                }
            }

            fn drain(&mut self, rig: &mut LoRig) -> bool {
                let bytes = rig.peer.take_tx();
                if bytes.is_empty() {
                    return false;
                }
                let mut at = 0;
                while at < bytes.len() {
                    let cmd = u16::from_le_bytes([bytes[at], bytes[at + 1]]);
                    let param = lo_word(&bytes, at + 4);
                    let step = match cmd {
                        5 => {
                            let count = param as usize;
                            for i in 0..count {
                                let size = lo_word(&bytes, at + 8 + i * 8);
                                let riid = lo_word(&bytes, at + 12 + i * 8);
                                self.ready.push((size, riid));
                            }
                            8 + count * 8
                        }
                        6 => {
                            let pos = self.in_flight.iter().position(|&(_, id)| id == param).unwrap();
                            self.in_flight.remove(pos);
                            8
                        }
                        14 => {
                            let pos = self.in_flight.iter().position(|&(_, id)| id == param).unwrap();
                            let entry = self.in_flight.remove(pos);
                            self.ready.push(entry);
                            8
                        }
                        7 => {
                            self.ap_intent_reqs.push(param);
                            let id = self.next_dyn_id;
                            self.next_dyn_id += 1;
                            self.dynamic_ids.insert(id);
                            rig.peer.push(&control(8, 2, 1));
                            let mut grant = control(5, 2, 1);
                            grant.extend(param.to_le_bytes());
                            grant.extend(id.to_le_bytes());
                            rig.peer.push(&grant);
                            8
                        }
                        8 | 13 => 8,
                        9 | 12 => {
                            let n = lo_word(&bytes, at + 8) as usize;
                            let left = lo_word(&bytes, at + 12) as usize;
                            let chunk = &bytes[at + 16..at + 16 + n];
                            let pkt_done = if cmd == 9 {
                                assert!(self.partial.is_none());
                                if left == 0 {
                                    Some((param, chunk.to_vec()))
                                } else {
                                    let mut buf = Vec::with_capacity(n + left);
                                    buf.extend_from_slice(chunk);
                                    self.partial = Some((param, buf, left));
                                    None
                                }
                            } else {
                                let (orig_id, mut buf, prev_left) = self.partial.take().unwrap();
                                assert_eq!((param, n + left), (orig_id, prev_left));
                                buf.extend_from_slice(chunk);
                                if left == 0 {
                                    Some((orig_id, buf))
                                } else {
                                    self.partial = Some((orig_id, buf, left));
                                    None
                                }
                            };
                            if let Some((done_id, pkt)) = pkt_done {
                                if self.dynamic_ids.remove(&done_id) {
                                    rig.peer.push(&control(6, 2, done_id));
                                } else {
                                    rig.peer.push(&control(14, 2, done_id));
                                }
                                if lo_word(&pkt, 4) == 1 {
                                    let src_port = lo_word(&pkt, 12);
                                    let dst_port = lo_word(&pkt, 28);
                                    let body_len = lo_word(&pkt, 20) as usize;
                                    self.tftp_frames.push_back((
                                        src_port,
                                        dst_port,
                                        pkt[32..32 + body_len].to_vec(),
                                    ));
                                }
                                if lo_word(&pkt, 16) == 1 {
                                    let credit = rig.credit(&pkt);
                                    self.send(rig, &credit);
                                }
                            }
                            (16 + n + 7) & !7
                        }
                        other => panic!("unexpected GLINK cmd {other}"),
                    };
                    at += step;
                }
                assert_eq!(at, bytes.len());
                true
            }

            fn send(&mut self, rig: &mut LoRig, packet: &[u8]) {
                let needed = packet.len() as u32;
                let mut best: Option<(usize, u32)> = None;
                for (idx, &(sz, _)) in self.ready.iter().enumerate() {
                    if sz >= needed && best.is_none_or(|(_, b)| sz < b) {
                        best = Some((idx, sz));
                    }
                }
                let (idx, _) = best.expect("AP burst/available intent must fit packet");
                let entry = self.ready.remove(idx);
                self.in_flight.push(entry);
                rig.peer.push(&data(entry.1, packet));
            }

            fn pump(
                &mut self,
                rig: &mut LoRig,
                check: &mut qcom_tftp_server_check::ServerCheck,
                server: &mut qcom_qrtr_tftp::Server<'_>,
            ) {
                for _ in 0..64 {
                    let tp = rig.owner.notified(8, &mut rig.irqs).unwrap();
                    let tftp_step = rig
                        .owner
                        .service_combined_tftp_step(check, server, &mut rig.irqs)
                        .unwrap();
                    let out = self.drain(rig);
                    let tftp_busy = !matches!(
                        tftp_step,
                        qcom_modem_owner::TftpServiceProgress::Idle
                            | qcom_modem_owner::TftpServiceProgress::WaitingReply
                    );
                    if tp.received == 0 && tp.published == 0 && !tftp_busy && !out {
                        return;
                    }
                }
                panic!("pump did not settle");
            }
        }

        let setup_owner = || -> (LoRig, ModemRig) {
            let peer = Fake::new(0, 0);
            let mut s = session();
            s.register(1, Service::RemoteStorage, 0x4000).unwrap();
            s.register(1, Service::IpaServer, LO_SERVER).unwrap();
            s.prepare_service_available(1, Service::IpaServer).unwrap();
            s.enable_linux_ipa(1, LO_CLIENT).unwrap();
            let adapter = Adapter::attach(peer.clone(), s, 1).unwrap();
            let mut owner = Owner::attach_linux_ipa(adapter, 1, 0x415, 1000).unwrap();
            owner.set_rmtfs_event_clock(clock);
            owner
                .prepare_tftp_server(qcom_tftp_server_check::SERVICE_PORT)
                .unwrap();
            let irqs = Irqs::default();
            owner.start_control().unwrap();
            let mut intents = control(5, 2, 16);
            for id in 7u32..23 {
                intents.extend(128u32.to_le_bytes());
                intents.extend(id.to_le_bytes());
            }
            peer.push(&intents);
            let mut rig = LoRig {
                peer,
                owner,
                irqs,
                now: 0,
                available: Vec::new(),
                sent: Vec::new(),
                host: Vec::new(),
                hold_host: false,
                recycle_intents: false,
                held_host: Vec::new(),
                intent_acks: Vec::new(),
                receive_done: Vec::new(),
                handlers: None,
            };
            let mut modem = ModemRig::new();
            let mut dummy_check = qcom_tftp_server_check::ServerCheck::new();
            let mut dummy_server = qcom_qrtr_tftp::Server::new_bounded(
                1,
                0,
                qcom_tftp_server_check::SERVICE_PORT,
                0x5100,
                0x51ff,
                &[],
                qcom_qrtr_tftp::AuthorizedWlanImage::test_fixture(&synthetic_wlanmdsp[..64]),
            )
            .unwrap();
            modem.pump(&mut rig, &mut dummy_check, &mut dummy_server);
            modem.send(&mut rig, &owner_control_frame(2, [0; 4]));
            modem.pump(&mut rig, &mut dummy_check, &mut dummy_server);
            rig.owner.enable_service_registry(&mut rig.irqs).unwrap();
            rig.owner.service_post_ipa_burst(&mut rig.irqs).unwrap();
            modem.pump(&mut rig, &mut dummy_check, &mut dummy_server);
            modem.tftp_frames.clear();
            modem.ap_intent_reqs.clear();
            (rig, modem)
        };

        let aliases: [&[u8]; 3] = [
            b"/readonly/vendor/firmware_mnt/image/wlanmdsp.mbn",
            b"/readonly/vendor/firmware/wlanmdsp.mbn",
            b"/readonly/firmware/image/wlanmdsp.mbn",
        ];
        let stat_opts: [(&[u8], &[u8]); 4] = [
            (b"blksize", b"7680"),
            (b"timeoutms", b"1000"),
            (b"wsize", b"10"),
            (b"tsize", b"0"),
        ];
        let read_zero_rsize_opts: [(&[u8], &[u8]); 5] = [
            (b"blksize", b"7680"),
            (b"timeoutms", b"1000"),
            (b"wsize", b"10"),
            (b"rsize", b"0"),
            (b"seek", b"0"),
        ];

        #[cfg(not(wlan_tftp_options_candidate))]
        {
            let (mut rig, mut modem) = setup_owner();
            let mut check = qcom_tftp_server_check::ServerCheck::new();
            let mut server = qcom_qrtr_tftp::Server::new_bounded(
                1,
                0,
                qcom_tftp_server_check::SERVICE_PORT,
                0x5100,
                0x51ff,
                &[],
                qcom_qrtr_tftp::AuthorizedWlanImage::test_fixture(&synthetic_wlanmdsp),
            )
            .unwrap();

            for port in [0x4301u32, 0x4302] {
                let stat_rrq = build_rrq(aliases[0], &stat_opts);
                modem.send(&mut rig, &lo_packet(1, port, qcom_tftp_server_check::SERVICE_PORT, false, &stat_rrq));
                modem.pump(&mut rig, &mut check, &mut server);
                let (srv, dst, oack) = modem.tftp_frames.pop_front().expect("stat OACK");
                assert_eq!((dst, u16::from_be_bytes([oack[0], oack[1]])), (port, 6));
                modem.send(&mut rig, &lo_packet(1, port, srv, false, &make_err9()));
                modem.pump(&mut rig, &mut check, &mut server);
                modem.send(&mut rig, &owner_control_frame(6, [0, port, 0, 0]));
                modem.pump(&mut rig, &mut check, &mut server);
            }

            // All 3 read attempts with MPSS's `rsize=0, seek=0` fail `decode_read_request`
            // and fall through to `ServerCheck`, which returns `Err(UnexpectedRequest)` (silent
            // drop on the wire!), producing `WLAN RRQ RX = 5`, zero TFTP TX replies, and
            // `outbound_intent_attempts = 0` — matching `IMG_0273` down to the exact counters!
            for (idx, path) in aliases.iter().enumerate() {
                let port = 0x4310 + idx as u32;
                let read_rrq = build_rrq(path, &read_zero_rsize_opts);
                modem.send(&mut rig, &lo_packet(1, port, qcom_tftp_server_check::SERVICE_PORT, false, &read_rrq));
                modem.pump(&mut rig, &mut check, &mut server);
                assert!(
                    modem.tftp_frames.is_empty(),
                    "ServerCheck rejects unexpected wlanmdsp.mbn RRQ with silent drop (no wire reply)"
                );
                modem.send(&mut rig, &owner_control_frame(6, [0, port, 0, 0]));
                modem.pump(&mut rig, &mut check, &mut server);
            }
            assert_eq!(
                check.first_rejection().map(|(e, _)| e),
                Some(qcom_tftp_server_check::Error::UnexpectedRequest)
            );
            assert_eq!(rig.owner.tftp_wire_counts()[2], 5);
            assert_eq!(rig.owner.outbound_intent_attempt_diagnostic().0, 0);
            eprintln!("IMG0273_REPRO mode=before wlan_rrq_rx=5 intent_attempts=0 fallback=UnexpectedRequestSilentDrop");
        }

        #[cfg(wlan_tftp_options_candidate)]
        {
            // Verify strict security invariants on `decode_firmware_read_request`:
            assert!(qcom_tftp::decode_firmware_read_request(&build_rrq(
                b"/readonly/firmware/image/../wlanmdsp.mbn",
                &read_zero_rsize_opts
            )).is_err());
            assert!(qcom_tftp::decode_firmware_read_request(&build_rrq(
                b"/readonly/vendor/mbn/mcfg_hw/mbn_hw.dig",
                &read_zero_rsize_opts
            )).is_err());
            let mut wrq = build_rrq(aliases[0], &read_zero_rsize_opts);
            wrq[1] = 2;
            assert_eq!(
                qcom_tftp::decode_firmware_read_request(&wrq),
                Err(qcom_tftp::Error::WriteDenied)
            );
            assert_eq!(
                qcom_tftp::decode_firmware_read_request(&build_rrq(
                    aliases[0],
                    &[(b"rsize", b"0"), (b"rsize", b"4")]
                )),
                Err(qcom_tftp::Error::DuplicateOption)
            );
            assert_eq!(
                qcom_tftp::decode_firmware_read_request(&build_rrq(
                    aliases[0],
                    &[(b"rsize", b"104857601")]
                )),
                Err(qcom_tftp::Error::InvalidOptionValue)
            );

            // Also verify non-zero `tsize=3751004, rsize=3751004, seek=0, timeoutms=0, wsize=0`:
            let parsed_nonzero = qcom_tftp::decode_firmware_read_request(&build_rrq(
                aliases[2],
                &[
                    (b"blksize", b"7680"),
                    (b"timeoutms", b"0"),
                    (b"tsize", b"3751004"),
                    (b"rsize", b"3751004"),
                    (b"wsize", b"0"),
                    (b"seek", b"0"),
                ],
            ))
            .expect("tqftpserv-compatible nonzero tsize/rsize/zero-wsize/zero-seek must parse");
            assert!(parsed_nonzero.options.request_file_size);
            assert_eq!(parsed_nonzero.options.read_size, Some(3_751_004));
            assert_eq!(parsed_nonzero.options.timeout_ms, 1000);

            // Full end-to-end Owner+Adapter+Session run: 2 stat probes + 1 `rsize=0, seek=0`
            // 924-block (`3,751,004`B) firmware transfer + `DEL_CLIENT` + `WLFW LIVE`!
            let (mut rig, mut modem) = setup_owner();
            let mut check = qcom_tftp_server_check::ServerCheck::new();
            let mut server = qcom_qrtr_tftp::Server::new_bounded(
                1,
                0,
                qcom_tftp_server_check::SERVICE_PORT,
                0x5100,
                0x51ff,
                &[],
                qcom_qrtr_tftp::AuthorizedWlanImage::test_fixture(&synthetic_wlanmdsp),
            )
            .unwrap();

            for port in [0x4401u32, 0x4402] {
                let stat_rrq = build_rrq(aliases[0], &stat_opts);
                modem.send(&mut rig, &lo_packet(1, port, qcom_tftp_server_check::SERVICE_PORT, false, &stat_rrq));
                modem.pump(&mut rig, &mut check, &mut server);
                let (srv, dst, oack) = modem.tftp_frames.pop_front().expect("stat OACK");
                assert_eq!((dst, u16::from_be_bytes([oack[0], oack[1]])), (port, 6));
                modem.send(&mut rig, &lo_packet(1, port, srv, false, &make_err9()));
                modem.pump(&mut rig, &mut check, &mut server);
                modem.send(&mut rig, &owner_control_frame(6, [0, port, 0, 0]));
                modem.pump(&mut rig, &mut check, &mut server);
            }

            let read_rrq = build_rrq(aliases[0], &read_zero_rsize_opts);
            modem.send(&mut rig, &lo_packet(1, 0x4403, qcom_tftp_server_check::SERVICE_PORT, false, &read_rrq));
            modem.pump(&mut rig, &mut check, &mut server);
            let (srv_get, dst_get, oack_get) = modem.tftp_frames.pop_front().expect("GET OACK");
            assert_eq!((srv_get, dst_get), (0x5102, 0x4403));
            assert_eq!(&oack_get, b"\0\x06blksize\x004060\0timeoutms\x001000\0wsize\x001\0");

            modem.send(&mut rig, &lo_packet(1, 0x4403, srv_get, false, &make_ack(0)));
            modem.pump(&mut rig, &mut check, &mut server);

            let mut received_image = Vec::with_capacity(image_len);
            for expected_block in 1u16..=924 {
                let (src_port, dst_port, frame) = modem
                    .tftp_frames
                    .pop_front()
                    .unwrap_or_else(|| panic!("missing DATA({expected_block})"));
                assert_eq!((src_port, dst_port), (srv_get, 0x4403));
                assert_eq!(u16::from_be_bytes([frame[0], frame[1]]), qcom_tftp::OP_DATA);
                assert_eq!(u16::from_be_bytes([frame[2], frame[3]]), expected_block);
                received_image.extend_from_slice(&frame[4..]);
                modem.send(&mut rig, &lo_packet(1, 0x4403, srv_get, false, &make_ack(expected_block)));
                modem.pump(&mut rig, &mut check, &mut server);
            }

            assert_eq!(received_image, synthetic_wlanmdsp);
            modem.send(&mut rig, &owner_control_frame(6, [0, 0x4403, 0, 0]));
            modem.pump(&mut rig, &mut check, &mut server);
            assert_eq!(
                rig.owner.wlan_tftp_diag()[0],
                0x0003_0000,
                "3 accepted RRQs, 0 rejected"
            );
            assert_eq!(rig.owner.wlan_tftp_diag()[2], 0xffff_fffe);
            assert_eq!(rig.owner.wlan_tftp_diag()[3], 924);
            assert_eq!(
                rig.owner.wlan_tftp_diag()[4],
                0x0001_0002,
                "1 TransferComplete + 2 EndOfTransfer"
            );
            assert_eq!(rig.owner.wlan_tftp_diag()[5], 924);

            modem.send(
                &mut rig,
                &owner_control_frame(
                    4,
                    [
                        qcom_qrtr_control::WLFW_SERVICE_ID,
                        qcom_qrtr_control::WLFW_VERSION_INSTANCE,
                        0,
                        0x4012,
                    ],
                ),
            );
            modem.pump(&mut rig, &mut check, &mut server);
            assert!(rig.owner.wlan_discovery_times().1.is_some());
            eprintln!(
                "IMG0273_REPRO mode=after ok=true rrq_rx={} blocks=924 bytes={} wlfw_live=true",
                rig.owner.tftp_wire_counts()[2],
                received_image.len()
            );
        }
    }

    #[test]
    fn post_ipa_burst_defers_mid_startup_paints_until_ipa_and_elf_settle_img0275() {
        use core::sync::atomic::{AtomicU64, Ordering::Relaxed};
        static CLOCK: AtomicU64 = AtomicU64::new(0);

        struct PaintGateSim {
            debt: bool,
        }
        impl PaintGateSim {
            fn new() -> Self {
                Self { debt: false }
            }
            fn request_full(&mut self, error: u32, busy: bool, repaint: bool) -> bool {
                if repaint {
                    self.debt = true;
                }
                if error != 0 {
                    self.debt = false;
                    return true;
                }
                if busy || !self.debt {
                    return false;
                }
                self.debt = false;
                true
            }
        }

        CLOCK.store(50, Relaxed);
        let fresh = LoRig::from_session_with_intents(50, true, lo_session(), false, true, 16384);
        #[cfg(wlan_startup_quiet_candidate)]
        assert!(
            !fresh
                .owner
                .startup_handshake_paint_busy(false, CLOCK.load(Relaxed), 100),
            "pre-IPA opening/idle state must not report startup handshake paint busy"
        );
        let _ = fresh;

        let mut s = lo_session();
        s.prepare_tftp_server(1, 0x5000).unwrap();
        CLOCK.store(80, Relaxed);
        let mut rig = LoRig::from_session_with_intents(80, true, s, false, true, 16384);
        rig.owner.set_rmtfs_event_clock(|| CLOCK.load(Relaxed));
        rig.owner.enable_ipa_driver_receipt();

        let step_owner = |rig: &mut LoRig, badge: u64| {
            rig.owner
                .notified_with_handlers(badge, rig.handlers.as_mut().unwrap(), &mut rig.irqs)
                .unwrap();
        };

        let init = rig.next();
        rig.ack(&init, true);
        rig.init_response(0, 0, 0).unwrap();
        rig.request(0x20, 1);
        let reg = rig.next();
        rig.ack(&reg, true);

        let mut modem = ModemPeer::new();

        let eval_busy = |owner: &qcom_modem_owner::Owner<Fake>, ipa_done: bool, now: u64| -> bool {
            #[cfg(wlan_startup_quiet_candidate)]
            {
                owner.startup_handshake_paint_busy(ipa_done, now, 100)
            }
            #[cfg(not(wlan_startup_quiet_candidate))]
            {
                let _ = (owner, ipa_done, now);
                false
            }
        };

        let mut gate = PaintGateSim::new();
        let mut mid_startup_paints = 0u32;

        // 1. DRIVER TX queued/published at 109 ticks while IPA incomplete.
        CLOCK.store(91, Relaxed);
        rig.now = 91;
        rig.request(0x35, 2);
        CLOCK.store(109, Relaxed);
        rig.now = 109;
        let driver = rig.next();
        assert_eq!(&driver.1[32..37], &[2, 2, 0, 0x35, 0]);
        if gate.request_full(0, eval_busy(&rig.owner, false, CLOCK.load(Relaxed)), true) {
            mid_startup_paints += 1;
        }
        rig.ack(&driver, true);
        for id in rig.available.drain(..) {
            modem.ready.push((16384, id));
        }
        modem.pump(&mut rig);

        let take_single_loc_reply = |rig: &mut LoRig, modem: &mut ModemPeer| -> (u32, Vec<u8>) {
            for _ in 0..16 {
                step_owner(rig, 8);
                let bytes = rig.peer.take_tx();
                let mut at = 0;
                let mut found: Option<(u32, Vec<u8>)> = None;
                while at < bytes.len() {
                    let cmd = u16::from_le_bytes([bytes[at], bytes[at + 1]]);
                    let param = lo_word(&bytes, at + 4);
                    let step = match cmd {
                        5 => {
                            let count = param as usize;
                            for i in 0..count {
                                let size = lo_word(&bytes, at + 8 + i * 8);
                                let riid = lo_word(&bytes, at + 12 + i * 8);
                                modem.ready.push((size, riid));
                            }
                            8 + count * 8
                        }
                        6 => {
                            let pos = modem.in_flight.iter().position(|&(_, id)| id == param).unwrap();
                            modem.in_flight.remove(pos);
                            8
                        }
                        14 => {
                            let pos = modem.in_flight.iter().position(|&(_, id)| id == param).unwrap();
                            let orig = modem.in_flight.remove(pos);
                            modem.ready.push(orig);
                            8
                        }
                        8 | 7 | 13 => 8,
                        9 => {
                            let n = lo_word(&bytes, at + 8) as usize;
                            let pkt = bytes[at + 16..at + 16 + n].to_vec();
                            found = Some((param, pkt));
                            (16 + n + 7) & !7
                        }
                        _ => panic!("unexpected cmd {cmd}"),
                    };
                    at += step;
                }
                if let Some(reply) = found {
                    return reply;
                }
                rig.peer.push(&control(5, 2, 1));
                let mut g = control(5, 2, 1);
                g.extend(4096u32.to_le_bytes());
                g.extend(0x2200u32.to_le_bytes());
                let _ = g;
            }
            panic!("missing LOC reply on wire");
        };

        for extra_id in 0x2400u32..0x2408 {
            let mut g = control(5, 2, 1);
            g.extend(4096u32.to_le_bytes());
            g.extend(extra_id.to_le_bytes());
            rig.peer.push(&g);
        }
        step_owner(&mut rig, 1);
        modem.drain_ap(&mut rig);

        // 2. TX3 RX (118) -> queued -> published (130), awaiting peer RX_DONE + RESUME_TX:
        //    even if `ipa_done = true`, `tx3_in_flight` alone keeps startup paint busy!
        CLOCK.store(118, Relaxed);
        modem.send_best_fit(&mut rig, &servreg_lookup(3, b"tms/servreg"));
        step_owner(&mut rig, 1);
        let _ = rig.owner.dispatch_service_registry_step(&mut rig.irqs);
        CLOCK.store(130, Relaxed);
        let (tx3_id, tx3_pkt) = take_single_loc_reply(&mut rig, &mut modem);
        if gate.request_full(0, eval_busy(&rig.owner, true, CLOCK.load(Relaxed)), true) {
            mid_startup_paints += 1;
        }
        rig.peer.push(&control(14, 2, tx3_id));
        let tx3_credit = rig.credit(&tx3_pkt);
        modem.send_best_fit(&mut rig, &tx3_credit);
        step_owner(&mut rig, 1);
        modem.drain_ap(&mut rig);

        // 3. TX4 RX (131) -> queued -> published (134), awaiting peer RX_DONE + RESUME_TX:
        //    even if `ipa_done = true`, `txn4.done.is_none()` keeps startup paint busy!
        CLOCK.store(131, Relaxed);
        modem.send_best_fit(&mut rig, &servreg_lookup(4, b"tms/servreg"));
        step_owner(&mut rig, 1);
        let _ = rig.owner.dispatch_service_registry_step(&mut rig.irqs);
        CLOCK.store(134, Relaxed);
        let (tx4_id, tx4_pkt) = take_single_loc_reply(&mut rig, &mut modem);
        if gate.request_full(0, eval_busy(&rig.owner, true, CLOCK.load(Relaxed)), true) {
            mid_startup_paints += 1;
        }
        rig.peer.push(&control(14, 2, tx4_id));
        let tx4_credit = rig.credit(&tx4_pkt);
        modem.send_best_fit(&mut rig, &tx4_credit);
        step_owner(&mut rig, 1);
        modem.drain_ap(&mut rig);

        // 4. ELF RX (138) -> queued -> published (139), awaiting peer RX_DONE + RESUME_TX:
        //    even if `ipa_done = true`, `elf.done.is_none()` keeps startup paint busy!
        CLOCK.store(138, Relaxed);
        modem.send_best_fit(&mut rig, &servreg_lookup(5, b"kernel/elf_loader"));
        step_owner(&mut rig, 1);
        let _ = rig.owner.dispatch_service_registry_step(&mut rig.irqs);
        CLOCK.store(139, Relaxed);
        let (elf_id, elf_pkt) = take_single_loc_reply(&mut rig, &mut modem);
        if gate.request_full(0, eval_busy(&rig.owner, true, CLOCK.load(Relaxed)), true) {
            mid_startup_paints += 1;
        }

        // 5. ELF completes at 147 ticks while IPA is still finishing (`ipa_done = false`).
        CLOCK.store(147, Relaxed);
        rig.peer.push(&control(14, 2, elf_id));
        let elf_credit = rig.credit(&elf_pkt);
        modem.send_best_fit(&mut rig, &elf_credit);
        step_owner(&mut rig, 1);
        modem.drain_ap(&mut rig);
        assert!(rig.owner.service_registry_trace().elf.unwrap().done.is_some());
        if gate.request_full(0, eval_busy(&rig.owner, false, CLOCK.load(Relaxed)), true) {
            mid_startup_paints += 1;
        }

        #[cfg(not(wlan_startup_quiet_candidate))]
        {
            assert_eq!(mid_startup_paints, 5);
            let settled = u32::from(gate.request_full(0, false, false));
            assert_eq!(settled, 0);
            eprintln!("IMG0275_REPRO mode=before mid_startup_paints=5 settled_paints=0");
        }

        #[cfg(wlan_startup_quiet_candidate)]
        {
            assert_eq!(mid_startup_paints, 0);
            // Error override must always paint immediately even while startup handshake is busy:
            let mut err_gate = PaintGateSim::new();
            assert!(err_gate.request_full(
                0x73,
                eval_busy(&rig.owner, false, CLOCK.load(Relaxed)),
                false
            ));

            // 10 * hz safety bound releases IPA hold if MPSS ever stalled silently without PeerFatal:
            assert!(!rig.owner.startup_handshake_paint_busy(
                false,
                80 + 1000,
                100
            ));

            // Normal completion: at 151 ticks (`IPA COMPLETE = 1` + `ELF DONE`), busy -> false
            // and stored redraw debt produces exactly ONE settled full-screen paint!
            CLOCK.store(151, Relaxed);
            assert!(!eval_busy(&rig.owner, true, CLOCK.load(Relaxed)));
            let settled_first = u32::from(gate.request_full(
                0,
                eval_busy(&rig.owner, true, CLOCK.load(Relaxed)),
                false,
            ));
            let settled_second = u32::from(gate.request_full(
                0,
                eval_busy(&rig.owner, true, CLOCK.load(Relaxed)),
                false,
            ));
            assert_eq!((settled_first, settled_second), (1, 0));
            eprintln!(
                "IMG0275_REPRO mode=after mid_startup_paints=0 settled_paints=1 error_override=true"
            );
        }
    }
}
