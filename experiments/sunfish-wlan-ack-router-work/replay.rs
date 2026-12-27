    #[cfg(all(feature = "sunfish-tftp-wlan-mux", feature = "sunfish-wlan-elf-timing",
              feature = "sunfish-tftp-rx-yield-experiment", feature = "sunfish-grant-rx-open"))]
    #[test]
    fn wlan_ack_router_replays_yield_and_normal_writer() {
        use qcom_glink_qmi::wlan_receipt;
        use qcom_modem_owner::TftpServiceProgress;
        use qcom_qrtr_tftp::{AuthorizedWlanImage, Server};
        use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
        static TICK: AtomicU64 = AtomicU64::new(1024);
        fn clock() -> u64 { TICK.fetch_add(1, Relaxed) }

        let (peer, mut owner) = owner();
        owner.prepare_tftp_server(0x5000).unwrap();
        owner.start_control().unwrap();
        let mut intents = control(5, 2, 8);
        for id in 0u32..8 {
            intents.extend(4096u32.to_le_bytes());
            intents.extend(id.to_le_bytes());
        }
        peer.push(&intents);
        let mut setup = Irqs::default();
        owner.notified(8, &mut setup).unwrap();
        peer.take_tx();
        owner_control_peer_hello(&peer, &mut owner, &mut setup);
        take_owner_datagrams(&peer, &mut owner, &mut setup);
        let slots = [owner.offer_receive().unwrap(), owner.offer_receive().unwrap(), owner.offer_receive().unwrap()];
        owner.notified(8, &mut setup).unwrap();
        peer.take_tx();
        let mut router = Router::new(K::default(), 1);
        let image = [0x5au8; 4096];
        let mut firmware = Server::new_bounded(1, 0, 0x5000, 0x5100, 0x51ff, &[],
            AuthorizedWlanImage::test_fixture(&image)).unwrap();
        let mut check = qcom_tftp_server_check::ServerCheck::new();
        let rrq = tftp_rrq(b"/readonly/firmware/image/wlanmdsp.mbn", &[(b"blksize", b"1024")]);
        let packet = |body: &[u8], port| {
            let mut wire = tftp_qrtr(body, 0x60f0, port);
            wire[16..20].copy_from_slice(&0u32.to_le_bytes());
            wire
        };
        peer.push(&data(slots[0], &packet(&rrq, 0x5000)));
        router.capture(1 << 4).unwrap();
        router.dispatch_with_grant_receive_turn(&mut owner).unwrap();
        assert_eq!(owner.service_combined_tftp_step(&mut check, &mut firmware, &mut router),
            Ok(TftpServiceProgress::ResponseQueued));
        router.dispatch_with_grant_receive_turn(&mut owner).unwrap();
        peer.take_tx();
        owner.set_rmtfs_event_clock(clock);

        // Drive two actual checked ACK receive passes before the service drains
        // them. Seed the prior DATA observation without timing host FIFO writes.
        for (index, block) in [111u8, 112].into_iter().enumerate() {
            let ack = [0, 4, 0, block];
            wlan_receipt::started(0x5100, 0x60f0, &[0, 3, 0, block], clock(), 0);
            peer.push(&data(slots[index + 1], &packet(&ack, 0x5100)));
            if index == 0 {
                assert_eq!(router.report().pending_modem, 0);
                router.capture(1 << 4).unwrap();
            }
            router.dispatch_with_grant_receive_turn(&mut owner).unwrap();
            let marks = wlan_receipt::router_work_for_ack(0x5100, 0x60f0, &ack).unwrap();
            let [writer_in, writer_out, loop_end, work_end, owner_end, dispatch_end] = marks;
            if index == 0 {
                assert_eq!([writer_in, writer_out], [u32::MAX; 2], "{marks:x?}");
            } else {
                assert!(writer_in < writer_out && writer_out < loop_end, "{marks:x?}");
            }
            assert!(loop_end < work_end && work_end < owner_end && owner_end < dispatch_end, "{marks:x?}");
            assert!(router.report().continuation_pending);
        }
        let first = wlan_receipt::router_work_for_ack(0x5100, 0x60f0, &[0, 4, 0, 111]).unwrap();
        assert_eq!(first[..2], [u32::MAX; 2], "a later writer cannot fill this gap");
        assert_eq!(router.report().pending_modem, 1 << 4);
        assert_eq!(router.report().error, None);
    }
