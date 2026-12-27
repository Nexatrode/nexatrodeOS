/* ELF_RETRY_WORK_BEGIN */
use super::*;
/* ELF_ADMISSION_RECEIPT_BEGIN */
#[cfg(feature="sunfish-elf-admission-receipt")]
#[test]
fn receipt_checks_bound_to_published_request_until_exact_return() {
    let (session, request) = admission_pending();
    let peer = Fake::new(0, 0);
    let io = WorkIo {
        inner: peer.clone(),
        all: Default::default(),
        profile: Default::default(),
        base: [0; 4],
    };
    let mut adapter = Adapter::attach(io, crate::session(), 1).unwrap();
    adapter.session = session;
    adapter.begin_elf_admission_domain(request, Some(1), None);
    let reply = crate::qcom_servreg::respond(crate::qcom_servreg::Query {
        service_name: b"kernel/elf_loader", domain_offset: 0,
    });
    adapter.queue_reply(1, &request, core::Reply::Success {optional_tlvs: reply.optional_tlvs()}).unwrap();
    adapter.finish_elf_admission_domain(request, Some(2), None);
    adapter.observe_elf_reply(&request);
    adapter.revalidate(1).unwrap();
    assert!(adapter.elf_transmit_work().is_none());
    for _ in 0..40 {
        adapter.publish_next(1).unwrap();
        peer.take_tx();
        if adapter.elf_reply_fifo().is_some() { break; }
    }
    let intent = adapter.elf_reply_fifo().unwrap().remote_intent;
    assert_eq!(adapter.revalidate(2), Err(Error::StaleGeneration));
    peer.clear();
    let site = line!() + 1;
    adapter.revalidate(1).unwrap();
    let checks = &adapter.elf_transmit_work().unwrap().receipt_checks;
    assert_eq!(checks.groups, 1);
    assert_eq!(checks.first_missing, Some([SampleSite::file_id(file!()), site]));
    assert_eq!(checks.missing, [1, 1, 0, 1]);
    assert_eq!(peer.log().iter().filter(|op| matches!(op, Op::Snapshot)).count(), 1);
    peer.push(&crate::control(13, 0, 0));
    peer.push(&crate::control(14, 2, intent));
    assert_eq!(adapter.poll_receive(1), Ok(Receive::ReadNotification));
    adapter.revalidate(1).unwrap();
    assert_eq!(adapter.poll_receive(1), Ok(Receive::Session(Event::ReplyRxDone(request))));
    adapter.revalidate(1).unwrap();
    let checks = &adapter.elf_transmit_work().unwrap().receipt_checks;
    assert_eq!(checks.groups, 2);
    assert_eq!(checks.missing, [2, 2, 0, 2]);
    assert!(!checks.invalid);
    peer.0.borrow_mut().observation.generation = 2;
    adapter.reset_after_transport_reset(2).unwrap();
    assert!(adapter.elf_transmit_work().is_none());
}
/* ELF_ADMISSION_RECEIPT_END */
struct WorkIo{inner:Fake,all:std::rc::Rc<std::cell::Cell<[u32;4]>>,profile:std::rc::Rc<std::cell::Cell<[u32;4]>>,base:[u32;4]}
impl WorkIo{fn note(&self,i:usize){let mut c=self.all.get();c[i]+=1;self.all.set(c);}}
impl Io for WorkIo{
 fn ordinary_return_io_calls(&self)->Option<[u32;4]>{Some(self.all.get())}
 fn elf_io_calls(&self)->Option<[u32;4]>{Some(self.profile.get())}
 fn elf_io_totals(&self)->Option<[u64;12]>{self.inner.elf_io_totals()}
 fn elf_admission_domain_begin(&mut self){self.base=self.all.get();self.inner.elf_admission_domain_begin();}
 fn elf_admission_domain_finish(&mut self){self.inner.elf_admission_domain_finish();}
 fn elf_admission_domain_clock(&self)->Option<fn()->u64>{self.inner.elf_admission_domain_clock()}
 fn elf_admission_domain_calls(&self)->Option<[u32;4]>{Some(::core::array::from_fn(|i|self.all.get()[i]-self.base[i]))}
 fn observe(&mut self)->Result<Observation,Fault>{self.note(0);self.inner.observe()}
 fn descriptor(&mut self,w:usize)->Result<u32,Fault>{self.inner.descriptor(w)}
 fn cursor_snapshot(&mut self)->Result<(Option<usize>,[u32;8]),Fault>{self.note(1);self.inner.cursor_snapshot()}
 fn read_rx(&mut self,o:usize,b:&mut[u8])->Result<(),Fault>{self.note(2);self.inner.read_rx(o,b)}
 fn read_tx(&mut self,o:usize,b:&mut[u8])->Result<(),Fault>{self.note(2);self.inner.read_tx(o,b)}
 fn write_tx(&mut self,o:usize,b:&[u8])->Result<(),Fault>{self.note(3);self.inner.write_tx(o,b)}
 fn store_tx_head(&mut self,v:u32)->Result<(),Fault>{self.note(3);self.inner.store_tx_head(v)}
 fn store_rx_tail(&mut self,v:u32)->Result<(),Fault>{self.note(3);self.inner.store_rx_tail(v)}
 fn barrier(&mut self,b:Barrier)->Result<(),Fault>{self.note(3);self.inner.barrier(b)}
 fn barrier_observe(&mut self,b:Barrier)->Result<Observation,Fault>{self.note(3);self.inner.barrier_observe(b)}
 fn notify_peer(&mut self)->Result<(),Fault>{self.note(3);self.inner.notify_peer()}
}
#[test]fn retry_work_actual_queue_paths_revalidate_counts_and_freeze(){
 fn tick()->u64{100}
 for third in [false,true]{let(s,h)=admission_pending();let p=Fake::new(0,0);let all=std::rc::Rc::new(std::cell::Cell::new([0;4]));let io=WorkIo{inner:p.clone(),all,profile:std::rc::Rc::new(std::cell::Cell::new([0;4])),base:[0;4]};let mut a=Adapter::attach(io,crate::session(),1).unwrap();a.session=s;a.set_registry_ack_clock(tick);p.0.borrow_mut().admission_clock=Some(tick);a.begin_elf_admission_domain(h,Some(1),Some(tick));p.clear();a.revalidate(1).unwrap();assert_eq!(a.elf_retry_work().unwrap().revalidation[0].gap(),Some([1,1,0,1]));let trace=p.log();assert_eq!(trace.iter().filter(|o|matches!(o,Op::Observe)).count(),2);assert_eq!(trace.iter().filter(|o|matches!(o,Op::Snapshot)).count(),1);let reply=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:b"kernel/elf_loader",domain_offset:0});if third{a.queue_elf_third_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()}).unwrap();}else{a.queue_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()}).unwrap();}let w=a.elf_retry_work().unwrap();assert_eq!(w.count,1);assert_eq!(w.rows[0].unwrap().reason,0);assert_eq!(w.rows[0].unwrap().calls,Some([2,2,0,2]));a.finish_elf_admission_domain(h,Some(10),Some(tick));p.clear();a.revalidate(1).unwrap();assert_eq!(a.elf_retry_work().unwrap().revalidation[1].gap(),Some([1,1,0,1]));assert_eq!(p.log(),trace,"observer must preserve exact physical sample stream");a.observe_elf_reply(&h);for _ in 0..40{a.publish_next(1).unwrap();p.take_tx();if a.session.reply_fully_published(&h){break;}}assert!(a.elf_queued_work().unwrap().finished);let old=*a.elf_retry_work().unwrap();a.revalidate(1).unwrap();assert_eq!(a.elf_retry_work(),Some(&old));p.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert!(a.elf_retry_work().is_none());}
}
#[test]fn retry_work_foreign_and_failed_revalidation_keep_error_and_quarantine(){fn tick()->u64{100}let(s,h)=admission_pending();let(_,foreign)=admission_pending();let(mut a,p)=attach(s,0);p.0.borrow_mut().admission_clock=Some(tick);a.begin_elf_admission_domain(h,Some(1),Some(tick));a.record_elf_retry_attempt(foreign);assert_eq!(a.elf_retry_work().unwrap().count,0);
 let original=*a.elf_retry_work().unwrap();let summary=a.elf_admission_domain_summary();p.clear();assert_eq!(a.revalidate(2),Err(Error::StaleGeneration));assert_eq!(a.elf_retry_work(),Some(&original));assert_eq!(a.elf_admission_domain_summary(),summary);assert!(p.log().is_empty());
 let first=line!()+1;
 a.revalidate(1).unwrap();
 let last=line!()+1;
 a.revalidate(1).unwrap();
 let r=a.elf_retry_work().unwrap().revalidation[0];assert_eq!(r.first_site,Some([SampleSite::file_id(file!()),first]));assert_eq!(r.last_site,Some([SampleSite::file_id(file!()),last]));assert_eq!(r.groups,2);
 p.0.borrow_mut().fail=Some("observe");assert!(a.revalidate(1).is_err());assert_eq!(a.elf_retry_work().unwrap().revalidation[0].failed,1);p.clear();assert!(a.revalidate(1).is_err());assert!(p.log().is_empty());}
/* ELF_RETRY_WORK_END */
/* ELF_RETRY_WORK_BEGIN */
#[test]fn retry_work_failed_admission_snapshots_both_paths(){
 fn tick()->u64{100}
 let(mut s,id)=prefix(true,false,false);let mut returned=false;for _ in 0..32{if publish(&mut s).is_some_and(|(e,_)|e==Published::ReceiveDone(id)){returned=true;break;}}assert!(returned);
 let name=b"kernel/elf_loader";let mut q=vec![0,5,0,0x21,0];q.extend(((name.len()+3)as u16).to_le_bytes());q.push(1);q.extend((name.len()as u16).to_le_bytes());q.extend(name);let Event::Request(h)=s.ingest(1,&crate::data(id,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,false,&q))).unwrap()else{panic!("ELF")};
 let(mut a,p)=attach(s,0);a.set_registry_ack_clock(tick);p.0.borrow_mut().admission_clock=Some(tick);a.begin_elf_admission_domain(h,Some(1),Some(tick));
 for i in 0..6{let reply=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:name,domain_offset:0});let result=if i%2==0{a.queue_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()})}else{a.queue_elf_third_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()})};assert_eq!(result,Err(Error::Session(core::Error::FlowBusy)));let w=a.elf_retry_work().unwrap();assert_eq!(w.count,i+1);assert_eq!(w.rows[i as usize].unwrap().reason,1);assert_eq!(w.rows[i as usize].unwrap().gates,0x19);assert!(!w.finished);}
 a.record_elf_retry_attempt(h);assert_eq!(a.elf_retry_work().unwrap().count,6,"duplicate getter cannot manufacture another attempt");
 let(_,foreign)=admission_pending();let reply=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:name,domain_offset:0});assert_eq!(a.session.queue_reply(&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()}),Err(core::Error::FlowBusy));a.record_elf_retry_attempt(foreign);assert_eq!(a.elf_retry_work().unwrap().count,6,"foreign identity cannot consume a fresh unrecorded Core snapshot");a.record_elf_retry_attempt(h);assert_eq!(a.elf_retry_work().unwrap().count,7);
 {let mut m=p.0.borrow_mut();for _ in 0..8192{m.admission_domain.record(0,[None;4],[None;2]);}assert!(m.admission_domain.saturated());}
 for _ in 0..2{let reply=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:name,domain_offset:0});assert_eq!(a.queue_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()}),Err(Error::Session(core::Error::FlowBusy)));let w=a.elf_retry_work().unwrap();assert_eq!(w.rows.iter().rev().flatten().next().unwrap().calls,None);assert_eq!(w.delta(7,false),None);}
 {let mut m=p.0.borrow_mut();m.admission_domain.begin();m.admission_domain.note_fault();assert!(m.admission_domain.snapshot().unwrap().finished);}
 for _ in 0..2{let reply=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:name,domain_offset:0});assert_eq!(a.queue_elf_third_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()}),Err(Error::Session(core::Error::FlowBusy)));assert_eq!(a.elf_retry_work().unwrap().rows[7].unwrap().calls,None);}

}
/* ELF_RETRY_WORK_END */
