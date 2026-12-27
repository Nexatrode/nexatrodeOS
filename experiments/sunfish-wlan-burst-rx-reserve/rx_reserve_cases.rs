mod first_ipa_burst_reserve_tests {
    use super::*;

    const BASE: u32 = 0x31;

    fn session_with_free_slots(free: usize) -> Session {
        let config = Config {
            local_node: 1,
            peer_node: 0,
            local_channel: 1,
            remote_channel: 2,
        };
        let mut session = Session::new(config, 1).unwrap();
        session.enable_linux_ipa(1, 0x4001).unwrap();
        session.commit_post_ipa_burst_advertise(BASE, BASE + Session::POST_IPA_BURST_COUNT);
        for (index, slot) in session.receive[..RX_SLOTS - free].iter_mut().enumerate() {
            slot.id = index as u32 + 1;
            slot.state = if index == 0 { RxState::ReplyQueued } else { RxState::Control };
        }
        session
    }

    #[test]
    fn routine_refill_leaves_first_burst_space_under_img0374_pressure() {
        let mut session = session_with_free_slots(1);
        let next = session.next_local_intent;
        session.maintain_receives(1).unwrap();
        assert_eq!(session.next_local_intent, next);
        assert!(session.receive[RX_SLOTS - 1].state == RxState::Free);

        session.admit_post_ipa_burst_rx(9, BASE, 32, 0).unwrap();
        assert_eq!(session.receive[RX_SLOTS - 1].id, BASE);
        assert_eq!(session.post_ipa_burst_trace().unwrap().rx_packets, 1);

        session.receive[0] = Receive::empty();
        session.maintain_receives(1).unwrap();
        assert!(session.receive[0].state == RxState::Advertising);
        assert_eq!(session.receive[0].id, next);
    }

    #[test]
    fn routine_refill_can_use_extra_space_before_the_burst() {
        let mut session = session_with_free_slots(2);
        session.maintain_receives(1).unwrap();
        assert!(session.receive[RX_SLOTS - 2].state == RxState::Advertising);
        assert!(session.receive[RX_SLOTS - 1].state == RxState::Free);
    }
}
