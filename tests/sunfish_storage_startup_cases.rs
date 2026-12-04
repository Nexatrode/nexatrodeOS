// The capture must identify actual requests, never a later use of their receive intent.
#[test]
fn storage_ledger_linux_sequence_retains_exact_vectors_results_and_receipts() {
    fn tick() -> u64 {
        use core::sync::atomic::{AtomicU64, Ordering};
        static T: AtomicU64 = AtomicU64::new(100);
        T.fetch_add(1, Ordering::Relaxed)
    }
    for mode in 0..3 {
        let sim = Sim::new();
        let (mut c, _, _) = shadows();
        let src: [Vec<u8>; 4] = core::array::from_fn(|i|
            (0..if i == 3 {131072} else {2097152}).map(|n| ((n % 251) + i * 17) as u8).collect());
        for (i, b) in c.bindings.iter_mut().enumerate() {
            b.source = hash(&src[i]); b.disk.bytes = src[i].len() as u64;
        }
        let mut dst = src.each_ref().map(|s| vec![0; s.len()]);
        let mut r = SrRig::new(&sim, c, &src, &mut dst);
        r.t.owner.set_rmtfs_event_clock(tick);
        let close = |r: &mut SrRig<'_>, port| {
            r.t.enqueue(&super::owner_control_frame(6, [0, port, 0, 0]));
            r.drive().unwrap();
        };
        for (i, path) in [b"/boot/modem_fs1".as_slice(), b"/boot/modem_fs2", b"/boot/modem_fsg", b"/boot/modem_fsc"].into_iter().enumerate() {
            let port = 10 + i as u32;
            let txn = r.send(port, 1, &[(1,path)]); r.success(txn);
            assert_eq!(r.message(txn).u32(0x10).unwrap(),i as u32);
            close(&mut r, port);
        }
        let txn = r.send(15,4,&[(1,&0u32.to_le_bytes()),(2,&0x200000u32.to_le_bytes())]);
        r.success(txn); close(&mut r,15);
        let frozen = r.t.owner.storage_startup_trace().records[0];
        for (port, handle, sector, count, offset) in [(16,0,1,1,512),(17,1,1,1,512),(18,0,2,4094,1024),(19,3,0,128,0)] {
            r.t.hold_host = mode != 0;
            let txn = r.iov(port,handle,&[(sector,r::BUFFER_PA as u32+offset,count)],false);
            r.success(txn);
            let at = (port-11) as usize;
            let entry = r.t.owner.storage_startup_trace().records[at].unwrap();
            assert_eq!(entry.result,Some(0)); assert_eq!(entry.error,Some(0));
            assert_eq!(entry.value,None);
            assert_eq!(entry.flags & 31,31);
            if mode != 0 {
                assert_eq!(entry.flags & 32,0); assert_eq!(entry.done,None);
                assert_eq!(r.t.held_host.len(),1);
                let held = r.t.held_host.remove(0);
                let count_before = r.s.report().chunks;
                r.drive().unwrap(); assert_eq!(r.s.report().chunks,count_before);
                r.t.ack_one(&held,mode==1).unwrap();
                r.t.ack_one(&held,mode!=1).unwrap();
                r.t.hold_host=false; r.drive().unwrap();
            }
            close(&mut r,port);
        }
        let t = r.t.owner.storage_startup_trace();
        assert_eq!((t.total,t.omitted,t.vector_total,t.vector_omitted),(9,0,4,0));
        assert_eq!(t.records[0],frozen,"later packets cannot mutate a completed record");
        for (i,(port,message,partition)) in [(10,1,Partition::ModemFs1),(11,1,Partition::ModemFs2),
            (12,1,Partition::ModemFsg),(13,1,Partition::ModemFsc),(15,4,Partition::ModemFs1),
            (16,3,Partition::ModemFs1),(17,3,Partition::ModemFs2),(18,3,Partition::ModemFs1),(19,3,Partition::ModemFsc)].into_iter().enumerate() {
            let e=t.records[i].unwrap();
            assert_eq!((e.ordinal,e.node,e.port,e.transaction,e.message),(i as u32+1,0,port,100+i as u16,message));
            assert_eq!(e.partition,Some(partition)); assert_eq!(e.flags,127);
            let clocks=[e.received,e.dispatched,e.ready,e.queued,e.published,e.done,e.closed];
            assert!(clocks.iter().all(Option::is_some));
            assert!(clocks.windows(2).all(|v|v[0]<=v[1]));
            assert_eq!((e.result,e.error),(Some(0),Some(0)));
        }
        assert_eq!(t.records[4].unwrap().argument,Some(2097152));
        assert_eq!(t.records[4].unwrap().value,Some(0xfde01000));
        for i in 0..4 {assert_eq!(t.records[i].unwrap().value,Some(i as u64));}
        for(i,file)in[(4,0),(5,0),(6,1),(7,0),(8,3)] {assert_eq!(t.records[i].unwrap().file,Some(file));}
        assert_eq!(t.records[7].unwrap().chunks,16);
        for (i,(request,sector,sectors,physical)) in [(6,1,1,0xfde01200),(7,1,1,0xfde01200),
            (8,2,4094,0xfde01400),(9,0,128,0xfde01000)].into_iter().enumerate() {
            let v=t.vectors[i].unwrap();
            assert_eq!((v.request,v.index,v.sector,v.sectors,v.physical),(request,0,sector,sectors,physical));
        }
        assert!(t.records[9..].iter().all(Option::is_none));
        drop(r); assert_eq!(src,dst);
    }
}

#[test]
fn storage_ledger_bounds_and_missing_clocks_do_not_change_storage_results() {
    let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);
    let h=r.open(b"/boot/modem_fs1");
    let vectors=vec![(0,r::BUFFER_PA as u32,1);17];
    let txn=r.iov(20,h,&vectors,false);r.success(txn);
    let t=r.t.owner.storage_startup_trace();let e=t.records[1].unwrap();
    assert_eq!((e.vectors,e.stored_vectors,e.omitted_vectors),(17,16,1));
    assert_eq!(e.flags,63|128);assert_eq!((t.vector_total,t.vector_omitted),(17,1));
    assert_eq!(e.received,None);assert_eq!(e.queued,None);assert_eq!(e.done,None);
    for(i,v)in t.vectors.iter().enumerate(){let v=v.unwrap();assert_eq!((v.request,v.index,v.sector,v.sectors,v.physical),(2,i as u32,0,1,0xfde01000));}
    let frozen=t.records;
    for i in 0..13{let txn=r.send(100+i,5,&[(1,&h.to_le_bytes())]);r.success(txn);}
    let t=r.t.owner.storage_startup_trace();assert_eq!((t.total,t.omitted),(15,3));
    assert_eq!(&t.records[..2],&frozen[..2]);
}

#[test]
fn storage_ledger_invalid_handle_records_failure_without_partition_or_copy() {
    let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);
    let txn=r.iov(20,99,&[(0,r::BUFFER_PA as u32,1)],false);
    assert_eq!(r.message(txn).required(2).unwrap(),[1,0,1,0]);
    let t=r.t.owner.storage_startup_trace();let e=t.records[0].unwrap();
    assert_eq!(e.partition,None);assert_eq!(e.file,Some(99));
    assert_eq!((e.result,e.error,e.chunks),(Some(1),Some(1),0));
    assert_eq!(e.flags,63);assert_eq!(t.vectors[0].unwrap().physical,0xfde01000);
    assert_eq!(r.s.report().chunks,0);
}

#[test]
fn storage_ledger_reused_opaque_key_cannot_rebind_completed_history() {
    let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);
    r.t.enqueue(&lo_packet(1,20,0x4000,true,&lo_message(0,1,123,&[(1,b"/boot/modem_fs1")])));
    r.t.owner.notified(8,&mut r.t.irqs).unwrap();
    let h=r.t.owner.pending_request().unwrap();
    let (context,request)=r.t.owner.request(&h).unwrap();
    let super::qcom_modem_services::Request::Storage(request)=request else{panic!()};
    let mut cap=super::qcom_modem_owner::storage_trace::Capture::new();
    cap.accept(h,context,request,None);cap.completed(h,None);
    assert_eq!(cap.trace().records[0].unwrap().flags,1,"completion before queue cannot fabricate progress");
    cap.dispatch(h,Some(Partition::ModemFs1),0,None);
    cap.ready(h,super::qcom_glink_qmi::Reply::Success{optional_tlvs:&[]},None);
    cap.queued(h,None);
    let sim2=Sim::new();let(c2,src2,mut dst2)=shadows();let mut other=SrRig::new(&sim2,c2,&src2,&mut dst2);
    other.t.enqueue(&lo_packet(1,20,0x4000,true,&lo_message(0,1,123,&[(1,b"/boot/modem_fs1")])));
    other.t.owner.notified(8,&mut other.t.irqs).unwrap();
    let foreign=other.t.owner.pending_request().unwrap();assert_ne!(foreign,h);
    cap.completed(foreign,None);assert_eq!(cap.trace().records[0].unwrap().flags,15,"foreign owner cannot complete this record");
    cap.completed(h,None);
    let frozen=cap.trace().records[0];
    assert_eq!(frozen.unwrap().flags,63);
    assert_eq!(frozen.unwrap().published,None,"receipt cannot manufacture a publication clock");
    cap.accept(h,context,request,None);cap.accept(h,context,request,None);
    assert_eq!(cap.trace().total,2,"same key while live is one request; reuse after completion is new");
    assert_eq!(cap.trace().records[0],frozen);
    assert_eq!(cap.trace().records[1].unwrap().flags,1);
    assert!(super::qcom_modem_owner::storage_trace::Capture::new().trace().records.iter().all(Option::is_none));
}

#[test]
fn storage_ledger_uncertain_copy_never_claims_a_response_or_completion() {
    let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);
    let h=r.open(b"/boot/modem_fs1");sim.0.borrow_mut().fail=Some("write");
    let mut v=vec![1];for n in [0,r::BUFFER_PA as u32,1]{v.extend(n.to_le_bytes());}
    r.t.enqueue(&lo_packet(1,20,0x4000,true,&lo_message(0,3,123,
        &[(1,&h.to_le_bytes()),(2,&[0]),(3,&v),(4,&[0])])));
    assert!(r.drive().is_err());
    let e=r.t.owner.storage_startup_trace().records[1].unwrap();
    assert_eq!(e.flags,3);assert_eq!((e.result,e.error,e.done,e.chunks),(None,None,None,0));
    assert!(r.s.report().failed);
}

#[test]
fn storage_ledger_queue_backpressure_retains_ready_result_without_replay() {
    let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);
    let h=r.open(b"/boot/modem_fs1");r.t.hold_host=true;
    let first=r.iov(9,h,&[(0,r::BUFFER_PA as u32,8)],true);r.success(first);
    let second=r.iov(9,h,&[(0,r::BUFFER_PA as u32,8)],true);
    assert_eq!(r.t.held_host.len(),1);
    let e=r.t.owner.storage_startup_trace().records[2].unwrap();
    assert_eq!(e.flags,7);assert_eq!((e.result,e.value),(Some(0),None));
    assert_eq!((e.queued,e.done),(None,None));
    let counts=(r.s.report().requests,r.s.report().chunks);
    r.drive().unwrap();assert_eq!((r.s.report().requests,r.s.report().chunks),counts);
    let held=r.t.held_host.remove(0);r.t.ack_one(&held,true).unwrap();r.t.ack_one(&held,false).unwrap();r.drive().unwrap();
    assert_eq!(r.t.owner.storage_startup_trace().records[2].unwrap().flags,31);
    r.success(second);
    assert_eq!((r.s.report().requests,r.s.report().chunks),counts);
}

#[test]
fn storage_ledger_post_copy_validation_fault_retains_successful_chunks() {
    let mut observed_completed_copy=false;
    for after in 1..=5 {
        let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);
        let h=r.open(b"/boot/modem_fs1");
        {let mut state=sim.0.borrow_mut();state.observe_after_write=Some(after);state.wrote=false;}
        let mut v=vec![1];for n in [0,r::BUFFER_PA as u32,1]{v.extend(n.to_le_bytes());}
        r.t.enqueue(&lo_packet(1,20,0x4000,true,&lo_message(0,3,123,
            &[(1,&h.to_le_bytes()),(2,&[0]),(3,&v),(4,&[0])])));
        assert!(r.drive().is_err());
        let report=r.s.report();let e=r.t.owner.storage_startup_trace().records[1].unwrap();
        assert_eq!(e.chunks,report.chunks,"successful counter must survive final validation failure at {after}");
        observed_completed_copy |= report.chunks==1;
        assert_eq!(e.flags,3);assert_eq!((e.result,e.queued,e.published,e.done),(None,None,None,None));
        assert!(report.failed);assert_eq!(sim.count("write"),1);
    }
    assert!(observed_completed_copy,"must reach a fault after a known successful copy");
}

#[test]
fn storage_ledger_queue_commit_survives_schedule_failure_without_fake_publication() {
    let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);
    let h=r.open(b"/boot/modem_fs1");
    let mut v=vec![1];for n in [0,r::BUFFER_PA as u32,1]{v.extend(n.to_le_bytes());}
    r.t.enqueue(&lo_packet(1,20,0x4000,true,&lo_message(0,3,123,
        &[(1,&h.to_le_bytes()),(2,&[0]),(3,&v),(4,&[0])])));
    r.t.owner.notified(8,&mut r.t.irqs).unwrap();
    assert_eq!(r.t.owner.dispatch_linux_rmtfs_step(&mut r.s,&mut r.t.irqs).unwrap(),SP::Progress);
    assert_eq!(r.s.step().unwrap(),server::Progress::ReplyReady);
    r.t.owner.test_clear_queue_schedule();r.t.irqs.fail_schedule=true;
    assert_eq!(r.t.owner.dispatch_linux_rmtfs_step(&mut r.s,&mut r.t.irqs),Err(OwnerError::Schedule));
    let e=r.t.owner.storage_startup_trace().records[1].unwrap();
    assert_eq!(e.flags,15,"successful adapter queue is independent of later scheduling");
    assert_eq!((e.result,e.error,e.chunks),(Some(0),Some(0),1));
    assert_eq!((e.published,e.done),(None,None));assert!(r.s.report().failed);
    assert!(r.t.owner.pending_request().is_none());
}
