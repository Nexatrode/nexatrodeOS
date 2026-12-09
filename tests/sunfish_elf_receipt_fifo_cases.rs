use super::*;
fn pending(clocked:bool,capacity:u32)->(Adapter<Fake>,Fake,RequestHandle) {
    use core::sync::atomic::{AtomicU64,Ordering::Relaxed};
    static NOW:AtomicU64=AtomicU64::new(100);
    let mut s=session();s.register(1,Service::ServiceRegistry,qcom_servreg::LOCAL_PORT).unwrap();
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
    a.observe_elf_reply(&h);assert!(a.elf_reply_fifo().is_none());(a,peer,h)
}
fn sent(a:&mut Adapter<Fake>,peer:&Fake)->u32 {
    for _ in 0..16{let e=a.publish_next(1).unwrap();if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{return remote_intent;}peer.take_tx();}
    panic!("ELF not published")
}
#[test]fn elf_receipt_fifo_exact_wrap_clockless_prefix_and_retained_identity(){
 for clocked in [false,true]{
    let(mut a,peer,h)=pending(clocked,4096);let intent=sent(&mut a,&peer);
    let start=a.elf_reply_fifo().expect("successful publication arms");assert_eq!(start.remote_intent,intent);assert!(!start.fifo.finished);
    peer.take_tx();a.revalidate(1).unwrap();assert_eq!(a.elf_reply_fifo().unwrap().fifo.peer_tail_at.is_some(),clocked);
    peer.push(&control(13,0,0));peer.push(&control(14,2,intent));a.revalidate(1).unwrap();
    assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));assert!(!a.elf_reply_fifo().unwrap().fifo.finished);
    assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));
    let done=a.elf_reply_fifo().unwrap();assert!(done.fifo.finished);assert_eq!(done.fifo.completion.unwrap().bytes_ahead,Some(8));
    assert_eq!(done.core_done_at.is_some(),clocked);assert_eq!(done.fifo.completion.unwrap().first_visible.is_some(),clocked);
    let log=peer.log();assert_eq!(a.elf_reply_fifo(),Some(done));assert_eq!(peer.log(),log);
    // An already consumed reusable remote intent and later FIFO activity do not rebind.
    peer.push(&control(13,0,0));a.poll_receive(1).unwrap();a.revalidate(1).unwrap();assert_eq!(a.elf_reply_fifo(),Some(done));
    peer.take_tx();peer.0.borrow_mut().observation.generation=2;
    a.reset_after_transport_reset(2).unwrap();assert!(a.elf_reply_fifo().is_none());
 }
}
#[test]fn elf_receipt_fifo_no_fit_or_failed_publication_cannot_arm(){
 let(mut a,peer,_)=pending(true,16);
 for _ in 0..4{let _=a.publish_next(1);peer.take_tx();assert!(a.elf_reply_fifo().is_none());}
 let(mut a,peer,_)=pending(false,4096);
 // Return the request normally, then fail the actual reply's checked writer.
 loop{let e=a.publish_next(1).unwrap();peer.take_tx();if matches!(e,Transmit::Session(Published::ReceiveDone(_))){break;}}
 peer.0.borrow_mut().fail=Some("write_tx");
 assert!(a.publish_next(1).is_err());assert!(a.elf_reply_fifo().is_none());
}
#[test]fn elf_receipt_fifo_invalid_sample_cannot_advance_observer(){
 let(mut a,peer,_)=pending(true,4096);let _=sent(&mut a,&peer);let before=a.elf_reply_fifo();
 peer.0.borrow_mut().words[4]=1;assert!(a.revalidate(1).is_err());assert_eq!(a.elf_reply_fifo(),before);
}
#[test]fn elf_receipt_fifo_unrelated_exact_receipt_does_not_finish_watch(){
 let(mut a,peer,elf)=pending(false,4096);let elf_intent=sent(&mut a,&peer);peer.take_tx();
 let id=advertised(&mut a,&peer);let mut p=qrtr(1,&[0,78,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o']);p[28..32].copy_from_slice(&qcom_servreg::LOCAL_PORT.to_le_bytes());peer.push(&data(id,&p));
 let Ok(Receive::Session(Event::Request(other)))=a.poll_receive(1)else{panic!("other registry")};
 a.queue_reply(1,&other,Reply::Failure{error:3}).unwrap();let other_intent=sent(&mut a,&peer);assert_ne!(elf_intent,other_intent);
 peer.take_tx();peer.push(&control(14,2,other_intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(other))));assert!(!a.elf_reply_fifo().unwrap().fifo.finished);
 peer.push(&control(14,2,elf_intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(elf))));assert!(a.elf_reply_fifo().unwrap().fifo.finished);
}
#[test]fn elf_receipt_fifo_evicted_appearance_stays_unknown(){
 let(mut a,peer,h)=pending(true,4096);let intent=sent(&mut a,&peer);peer.take_tx();
 peer.push(&control(14,2,intent));a.revalidate(1).unwrap();
 for _ in 0..40{peer.push(&control(13,0,0));a.revalidate(1).unwrap();}
 assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));
 let done=a.elf_reply_fifo().unwrap();assert!(done.fifo.finished);assert!(done.fifo.history_evictions>0);
 let bounds=done.fifo.completion.unwrap();assert_eq!(bounds.first_visible,None);assert_eq!(bounds.last_absent,None);assert_eq!(bounds.bytes_ahead,None);
}
/* ELF_ADMISSION_RX_WORK_BEGIN */
#[cfg(feature="sunfish-elf-admission-rx-work")]
#[test]fn elf_rx_work_records_ordered_136_byte_prefix_and_exact_receipt(){
 let(mut a,peer,h)=pending(true,4096);let intent=sent(&mut a,&peer);peer.take_tx();
 // An unrelated intent completion is tested separately; read notifications are
 // legitimate eight-byte records and make a maximal seventeen-record prefix.
 for _ in 0..17{peer.push(&control(13,0,0));}peer.push(&control(14,2,intent));a.revalidate(1).unwrap();
 for _ in 0..17{assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));assert!(!a.elf_receive_work().unwrap().finished);}
 assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));
 let w=a.elf_receive_work().unwrap();assert_eq!((w.count,w.omitted,w.bytes,w.finished),(18,0,Some(144),true));
 for(i,r)in w.records.iter().take(18).enumerate(){let r=r.unwrap();assert_eq!(r.ordinal,i as u32+1);assert_eq!(r.bytes_end,Some((i as u64+1)*8));assert_eq!(r.header.unwrap().command,if i==17{14}else{13});assert!(r.header.unwrap().at.is_some());}
 assert_eq!(a.elf_reply_fifo().unwrap().fifo.completion.unwrap().bytes_ahead,Some(136));
 let frozen=w.count;peer.push(&control(13,0,0));a.poll_receive(1).unwrap();assert_eq!(a.elf_receive_work().unwrap().count,frozen);
 peer.take_tx();peer.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert!(a.elf_receive_work().is_none());
}
#[cfg(feature="sunfish-elf-admission-rx-work")]
#[test]fn elf_rx_work_invalid_sample_and_decoder_error_do_not_append(){
 let(mut a,peer,_)=pending(false,4096);let _=sent(&mut a,&peer);peer.take_tx();
 peer.0.borrow_mut().words[4]=1;assert!(a.revalidate(1).is_err());assert_eq!(a.elf_receive_work().unwrap().count,0);
 let(mut a,peer,_)=pending(false,4096);let _=sent(&mut a,&peer);peer.take_tx();peer.push(&control(14,2,0xdead));assert!(a.poll_receive(1).is_err());assert_eq!(a.elf_receive_work().unwrap().count,0);
}
#[cfg(feature="sunfish-elf-admission-rx-work")]
#[test]fn elf_rx_work_unrelated_receipt_and_clockless_records_remain_active(){
 let(mut a,peer,elf)=pending(false,4096);let elf_intent=sent(&mut a,&peer);peer.take_tx();
 let id=advertised(&mut a,&peer);let mut p=qrtr(1,&[0,78,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o']);p[28..32].copy_from_slice(&qcom_servreg::LOCAL_PORT.to_le_bytes());peer.push(&data(id,&p));
 let Ok(Receive::Session(Event::Request(other)))=a.poll_receive(1)else{panic!("other registry")};a.queue_reply(1,&other,Reply::Failure{error:3}).unwrap();let other_intent=sent(&mut a,&peer);peer.take_tx();
 peer.push(&control(14,2,other_intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(other))));assert!(!a.elf_receive_work().unwrap().finished);
 peer.push(&control(14,2,elf_intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(elf))));let w=a.elf_receive_work().unwrap();assert!(w.finished);assert_eq!(w.unknown_samples,w.count);assert!(w.records.iter().flatten().all(|r|r.header.unwrap().at.is_none()));
}

#[cfg(feature="sunfish-elf-admission-rx-work")]
#[test]fn elf_rx_work_decoded_record_survives_tail_fault_without_claiming_tail_commit(){
 let(mut a,peer,_)=pending(false,4096);let _=sent(&mut a,&peer);peer.take_tx();peer.push(&control(13,0,0));peer.0.borrow_mut().fail=Some("tail");assert!(a.poll_receive(1).is_err());
 let w=a.elf_receive_work().unwrap();assert_eq!((w.count,w.finished),(1,false));let n=peer.log().len();assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert_eq!(peer.log().len(),n);
}
#[test]fn elf_rx_work_default_off_complete_wire_and_io_replay(){
 let(mut a,peer,h)=pending(false,4096);let intent=sent(&mut a,&peer);peer.take_tx();for _ in 0..17{peer.push(&control(13,0,0));}peer.push(&control(14,2,intent));a.revalidate(1).unwrap();for _ in 0..17{assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));}assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));
 println!("ELF_RX_WORK_IO {:?}",peer.log());println!("ELF_RX_WORK_WIRE {:?}",peer.take_tx());
}
/* ELF_ADMISSION_RX_WORK_END */
/* ELF_TX4_IO_WORK_BEGIN */
#[cfg(feature="sunfish-elf-tx4-io-work")]
#[test]fn elf_tx_work_committed_only_and_exact_freeze_reset(){
 for clocked in [false,true]{let(mut a,peer,h)=pending(clocked,4096);let intent=sent(&mut a,&peer);peer.take_tx();assert_eq!(a.elf_transmit_work().unwrap().count,0,"ELF publication itself precedes window");
 let id=advertised(&mut a,&peer);let w=a.elf_transmit_work().unwrap();assert_eq!((w.count,w.bytes),(1,Some(16)));let r=w.records[0].unwrap();assert_eq!((r.header.unwrap().command,r.header.unwrap().parameter,r.size),(5,1,16));assert_eq!(r.header.unwrap().at.is_some(),clocked);assert_eq!(r.calls,None);
 peer.push(&control(14,2,intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));let n=a.elf_transmit_work().unwrap().count;
 let _=a.offer_receive(1).unwrap();a.publish_next(1).unwrap();assert_eq!(a.elf_transmit_work().unwrap().count,n,"exact receipt freezes TX journal");let _=id;
 peer.take_tx();peer.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert!(a.elf_transmit_work().is_none());}
}
#[cfg(feature="sunfish-elf-tx4-io-work")]
#[test]fn elf_tx_work_idle_invalid_and_uncertain_writes_never_claim_commit(){
 for fault in ["write_tx","head","notify"]{let(mut a,peer,_)=pending(false,4096);sent(&mut a,&peer);peer.take_tx();a.offer_receive(1).unwrap();peer.0.borrow_mut().fail=Some(fault);assert!(a.publish_next(1).is_err(),"{fault}");assert_eq!(a.elf_transmit_work().unwrap().count,0,"{fault} is not a confirmed write");}
 let(mut a,peer,_)=pending(false,4096);sent(&mut a,&peer);peer.take_tx();assert_eq!(a.publish_next(1),Ok(Transmit::Idle));assert_eq!(a.elf_transmit_work().unwrap().count,0);
 a.offer_receive(1).unwrap();peer.0.borrow_mut().words[4]=1;assert!(a.publish_next(1).is_err());assert_eq!(a.elf_transmit_work().unwrap().count,0);
}
#[test]fn elf_tx_work_complete_wire_io_parity(){let(mut a,peer,h)=pending(false,4096);let intent=sent(&mut a,&peer);peer.take_tx();advertised(&mut a,&peer);peer.push(&control(13,0,0));peer.push(&control(14,2,intent));assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));println!("ELF_TX_WORK_IO {:?}",peer.log());println!("ELF_TX_WORK_WIRE {:?}",peer.take_tx());}
#[cfg(feature="sunfish-elf-tx4-io-work")]
#[test]fn elf_tx_work_positive_counter_snapshots_bind_arm_write_rx_and_freeze(){
 let(mut a,peer,h)=pending(true,4096);peer.0.borrow_mut().elf_calls=Some([10,20,30,40]);let intent=sent(&mut a,&peer);peer.take_tx();assert_eq!(a.elf_transmit_work().unwrap().arm_calls,Some([10,20,30,40]));/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
assert_eq!(a.elf_transmit_work().unwrap().window_calls,[Some([10,20,30,40]),None]);
/* ELF_WINDOW_COVERAGE_END */

 let log=peer.log();let _=a.elf_transmit_work();assert_eq!(peer.log(),log,"getter is CPU-only");peer.0.borrow_mut().elf_calls=Some([11,22,33,44]);advertised(&mut a,&peer);assert_eq!(a.elf_transmit_work().unwrap().records[0].unwrap().calls,Some([11,22,33,44]));
 peer.0.borrow_mut().elf_calls=Some([13,26,39,52]);peer.push(&control(13,0,0));assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));assert_eq!(a.elf_transmit_work().unwrap().last_rx_calls,Some([13,26,39,52]));/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
assert_eq!(a.elf_transmit_work().unwrap().window_calls,[Some([10,20,30,40]),Some([13,26,39,52])]);
/* ELF_WINDOW_COVERAGE_END */

 peer.0.borrow_mut().elf_calls=Some([17,34,51,68]);peer.push(&control(14,2,intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));assert_eq!(a.elf_transmit_work().unwrap().last_rx_calls,Some([17,34,51,68]));/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
assert_eq!(a.elf_transmit_work().unwrap().window_calls,[Some([10,20,30,40]),Some([17,34,51,68])]);
/* ELF_WINDOW_COVERAGE_END */

 peer.0.borrow_mut().elf_calls=Some([19,38,57,76]);peer.push(&control(13,0,0));a.poll_receive(1).unwrap();advertised(&mut a,&peer);let w=a.elf_transmit_work().unwrap();assert_eq!((w.arm_calls,w.last_rx_calls,w.count),(Some([10,20,30,40]),Some([17,34,51,68]),1));/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
assert_eq!(w.window_calls,[Some([10,20,30,40]),Some([17,34,51,68])]);
/* ELF_WINDOW_COVERAGE_END */

}
#[cfg(feature="sunfish-elf-tx4-io-work")]
#[test]fn elf_tx_work_full_fifo_does_not_count_blocked_packet(){
 let(mut a,peer,_)=pending(false,4096);sent(&mut a,&peer);peer.take_tx();
 for _ in 0..4096{peer.push(&control(7,2,u32::MAX));a.poll_receive(1).unwrap();let before=a.elf_transmit_work().unwrap().count;let result=a.publish_next(1).unwrap();if let Transmit::Blocked{read_notification_sent}=result{let w=a.elf_transmit_work().unwrap();assert_eq!(w.count,before+u32::from(read_notification_sent));if read_notification_sent{assert_eq!(w.records.iter().flatten().last().unwrap().header.unwrap().command,13);}return;}}
 panic!("real checked FIFO must eventually block without peer consumption");
}
/* ELF_TX4_IO_WORK_END */
/* ELF_QUEUE_IO_COSTS_BEGIN */
#[cfg(feature="sunfish-elf-queue-io-costs")]
#[test]fn elf_costs_actual_adapter_positive_snapshots_freeze_and_reset(){
 let(mut a,peer,h)=pending(true,4096);peer.0.borrow_mut().elf_cost_values=Some(Some(core::array::from_fn(|i|100+i as u64)));peer.0.borrow_mut().elf_cost_counts=Some([10;8]);let intent=sent(&mut a,&peer);peer.take_tx();let costs=a.elf_checked_costs().unwrap();assert_eq!(costs.arm,Some(core::array::from_fn(|i|104+i as u64)));assert!(costs.last.is_none());assert_eq!(costs.arm_calls,Some([10;8]));let log=peer.log();let _=a.elf_checked_costs();assert_eq!(peer.log(),log);
 peer.0.borrow_mut().elf_cost_values=Some(Some(core::array::from_fn(|i|200+i as u64)));peer.0.borrow_mut().elf_cost_counts=Some([20;8]);peer.push(&control(13,0,0));a.poll_receive(1).unwrap();assert_eq!(a.elf_checked_costs().unwrap().time_delta(7),Some(100));assert_eq!(a.elf_checked_costs().unwrap().call_delta(7),Some(10));
 peer.0.borrow_mut().elf_cost_values=Some(Some(core::array::from_fn(|i|300+i as u64)));peer.0.borrow_mut().elf_cost_counts=Some([30;8]);peer.push(&control(14,2,intent));assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));let frozen=*a.elf_checked_costs().unwrap();assert_eq!(frozen.time_delta(0),Some(200));assert_eq!(frozen.call_delta(0),Some(20));peer.0.borrow_mut().elf_cost_values=Some(None);peer.0.borrow_mut().elf_cost_counts=None;peer.push(&control(13,0,0));a.poll_receive(1).unwrap();assert_eq!(a.elf_checked_costs(),Some(&frozen));
 peer.take_tx();peer.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert!(a.elf_checked_costs().is_none());
}
#[cfg(feature="sunfish-elf-queue-io-costs")]
#[test]fn elf_costs_invalid_sample_decoder_fault_and_clockless_are_not_zero_cost(){
 for invalid in [false,true]{let(mut a,peer,_)=pending(false,4096);sent(&mut a,&peer);peer.take_tx();let before=*a.elf_checked_costs().unwrap();assert_eq!(before.time_delta(0),None);assert_eq!(before.call_delta(0),None);peer.0.borrow_mut().elf_cost_values=Some(Some([99;12]));peer.0.borrow_mut().elf_cost_counts=Some([99;8]);if invalid{peer.0.borrow_mut().words[4]=1;}else{peer.push(&control(14,2,0xDEAD));}assert!(a.poll_receive(1).is_err());assert_eq!(a.elf_checked_costs(),Some(&before));}
}
#[test]fn elf_costs_complete_wire_io_parity(){let(mut a,peer,h)=pending(false,4096);let intent=sent(&mut a,&peer);peer.take_tx();advertised(&mut a,&peer);peer.push(&control(13,0,0));peer.push(&control(14,2,intent));a.poll_receive(1).unwrap();assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::ReplyRxDone(h))));println!("ELF_COSTS_IO {:?}",peer.log());println!("ELF_COSTS_WIRE {:?}",peer.take_tx());}
/* ELF_QUEUE_IO_COSTS_END */
/* ELF_SAMPLES_BEGIN */
#[cfg(feature="sunfish-elf-sample-callers")]
include!("sunfish_elf_sample_adapter_cases.rs");
/* ELF_SAMPLES_END */
