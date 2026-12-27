include!("sunfish_mpss_linux_transport_test.rs");

// Exercise the real native router and publisher with Linux's observed lookup
// order, confirmation flags and lengths. Endpoints are the local fixture's.
#[test]
fn linux_locator_sequence_native_frames() {
    let mut s=session();
    s.register(1,Service::ServiceRegistry,qcom_servreg::LOCAL_PORT).unwrap();
    s.prepare_service_available(1,Service::ServiceRegistry).unwrap();
    let mut ad=control(5,2,3);
    for n in 41u32..44 {ad.extend(4096u32.to_le_bytes());ad.extend(n.to_le_bytes());}
    s.ingest(1,&ad).unwrap();
    let send=|s:&mut Session| {
        let mut wire=Vec::new();
        let ev=s.publish_next(1,|r|{wire.extend_from_slice(r);Ok(())}).unwrap().unwrap();
        (ev,wire)
    };
    let u32at=|r:&[u8],n:usize| u32::from_le_bytes(r[n..n+4].try_into().unwrap());
    for (txn,name,request_bytes,reply_bytes) in [
        (1,b"tms/pdr_enabled".as_slice(),60,56),(2,b"tms/pddump_disabled",64,56),
        (3,b"avs/audio",52,88),(4,b"tms/servreg",56,224),(5,b"kernel/elf_loader",60,88)] {
        let id=s.offer_receive(1).unwrap();
        assert_eq!(send(&mut s).0,Published::ReceiveIntent(id));
        let mut req=servreg_query_datagram_with_transaction(name,txn);
        req[16..20].copy_from_slice(&u32::from(txn==5).to_le_bytes());
        assert_eq!(req.len(),request_bytes);
        let Event::Request(h)=s.ingest(1,&data(id,&req)).unwrap()else{panic!("request")};
        let pending=(txn==5).then(||s.offer_receive(1).unwrap());
        assert_eq!(send(&mut s).0,Published::ReceiveDone(id));
        if let Some(waiting)=pending {
            let (Published::Data{remote_intent,last_fragment:true},credit)=send(&mut s) else{panic!("credit")};
            assert_eq!(u32at(&credit,8),52);
            assert_eq!(u32at(&credit,20),7);
            assert_eq!(u32at(&credit,32),0);
            assert_eq!(s.ingest(1,&control(14,2,remote_intent)),Ok(Event::TransmitDone));
            assert_eq!(send(&mut s).0,Published::ReceiveIntent(waiting));
        }
        let response=qcom_servreg::respond(qcom_servreg::Query{service_name:name,domain_offset:0});
        s.queue_reply(&h,Reply::Success{optional_tlvs:response.optional_tlvs()}).unwrap();
        let (Published::Data{remote_intent,last_fragment:true},frame)=send(&mut s) else{panic!("reply")};
        assert_eq!(u32at(&frame,8),reply_bytes);
        assert_eq!(u32at(&frame,20),1);
        assert_eq!(u32at(&frame,32),u32::from(txn==5));
        let len=u32at(&frame,36) as usize;
        let qmi=&frame[48..48+len];
        assert_eq!(u16::from_le_bytes(qmi[1..3].try_into().unwrap()),txn);
        println!("LOCATOR {} {}",std::str::from_utf8(name).unwrap(),
            qmi.iter().map(|b|format!("{b:02x}")).collect::<String>());
        assert_eq!(s.ingest(1,&control(14,2,remote_intent)),Ok(Event::ReplyRxDone(h)));
    }
}
