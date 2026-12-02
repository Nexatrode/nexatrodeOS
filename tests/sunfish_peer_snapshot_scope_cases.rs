#[test]fn peer_snapshot_scoped_counts_freeze_and_reset_with_exact_elf(){
 let(mut a,p,h)=pending(false,4096);let intent=sent(&mut a,&p);p.take_tx();let empty=[(None,0);crate::qcom_glink_qmi::TFTP_OWNER_PEER_SLOTS];let r=[(None,0,false);crate::qcom_glink_qmi::TFTP_OWNER_PEER_SLOTS];
 let previous=a.refresh_tftp_peer_snapshot_if_changed(1,&[],&r,&empty).unwrap().unwrap();assert_eq!(a.elf_sample_costs().unwrap().peer_snapshot,[1,0,1,0]);p.clear();assert!(a.refresh_tftp_peer_snapshot_if_changed(1,&[],&r,&previous).unwrap().is_none());assert!(p.log().is_empty());assert_eq!(a.elf_sample_costs().unwrap().peer_snapshot,[2,1,1,0]);
 p.push(&control(14,2,intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));let frozen=a.elf_sample_costs().unwrap().clone();let mut changed=r;changed[0]=(Some(crate::qcom_qmi_router::Address{node:0,port:0x88}),4,false);a.refresh_tftp_peer_snapshot_if_changed(1,&[],&changed,&previous).unwrap();assert_eq!(a.elf_sample_costs(),Some(&frozen));p.take_tx();p.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert!(a.elf_sample_costs().is_none());assert!(a.refresh_tftp_peer_snapshot_if_changed(2,&[],&r,&empty).unwrap().is_some(),"reset empty metadata requires fresh first install");
}
pub(crate) fn peer_snapshot_active_elf_fixture(clocked:bool,capacity:u32)->(Adapter<Fake>,Fake,RequestHandle) {
    use core::sync::atomic::{AtomicU64,Ordering::Relaxed};
    static NOW:AtomicU64=AtomicU64::new(100);
    let mut s=session();s.prepare_tftp_server(1,0x5000).unwrap();s.register(1,Service::ServiceRegistry,qcom_servreg::LOCAL_PORT).unwrap();
    s.prepare_service_available(1,Service::ServiceRegistry).unwrap();
    let peer=Fake::new(0x3ff8,0x3ff8);let mut a=Adapter::attach(peer.clone(),s,1).unwrap();
    if clocked{a.set_registry_ack_clock(||NOW.fetch_add(1,Relaxed));}
    let mut remote=control(5,2,2);for id in [7u32,8]{remote.extend(capacity.to_le_bytes());remote.extend(id.to_le_bytes());}
    peer.push(&remote);a.poll_receive(1).unwrap();
    let id=advertised(&mut a,&peer);let name=b"kernel/elf_loader";
    let mut q=vec![0,77,0,0x21,0,20,0,1,17,0];q.extend(name);
    let mut packet=qrtr(1,&q);packet[28..32].copy_from_slice(&qcom_servreg::LOCAL_PORT.to_le_bytes());
    peer.push(&data(id,&packet));
    let Ok(Receive::Session(Event::Request(h)))=a.poll_receive(1)else{panic!("exact ELF request")};
    let response=qcom_servreg::respond(qcom_servreg::Query{service_name:name,domain_offset:0});
    a.queue_reply(1,&h,Reply::Success{optional_tlvs:response.optional_tlvs()}).unwrap();
    a.observe_elf_reply(&h);assert!(a.elf_reply_fifo().is_none());sent(&mut a,&peer);peer.take_tx();(a,peer,h)
}
