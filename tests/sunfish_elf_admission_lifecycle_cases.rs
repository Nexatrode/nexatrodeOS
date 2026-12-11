/* ELF_ADMISSION_DOMAIN_BEGIN */
fn admission_pending()->(core::Session,core::RequestHandle){
 let mut s=crate::session();s.register(1,crate::qcom_modem_services::Service::ServiceRegistry,crate::qcom_servreg::LOCAL_PORT).unwrap();s.prepare_service_available(1,crate::qcom_modem_services::Service::ServiceRegistry).unwrap();s.start_control(1).unwrap();let mut remote=crate::control(5,2,3);for id in [0x66u32,0x67,0x68]{remote.extend(4096u32.to_le_bytes());remote.extend(id.to_le_bytes());}s.ingest(1,&remote).unwrap();let hello=offer(&mut s);let mut body=Vec::new();for v in [2u32,0,0,0,0]{body.extend(v.to_le_bytes());}s.ingest(1,&crate::data(hello,&packet(2,0xfffffffe,0xfffffffe,false,&body))).unwrap();for _ in 0..32{let Some((e,_))=publish(&mut s)else{break;};if let Published::Data{remote_intent,..}=e{s.ingest(1,&crate::control(14,2,remote_intent)).unwrap();}}
 let id=offer(&mut s);let name=b"kernel/elf_loader";let mut q=vec![0,5,0,0x21,0];q.extend(((name.len()+3)as u16).to_le_bytes());q.push(1);q.extend((name.len()as u16).to_le_bytes());q.extend(name);let Event::Request(h)=s.ingest(1,&crate::data(id,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,false,&q))).unwrap()else{panic!("ELF")};(s,h)
}
#[test]
fn elf_admission_domain_adapter_exact_identity_duplicates_and_queue_boundary(){
 for wrap in [0,0x3ff8]{let(s,h)=admission_pending();let(_,foreign)=admission_pending();let(mut a,p)=attach(s,wrap);p.clear();a.begin_elf_admission_domain(foreign,Some(1),None);assert!(a.elf_admission_domain_summary().is_none());a.begin_elf_admission_domain(h,Some(10),None);let start=a.elf_admission_domain_summary().expect("exact unadmitted ELF begins observer");assert!(!start.finished);a.begin_elf_admission_domain(h,Some(999),None);a.begin_elf_admission_domain(foreign,Some(999),None);a.finish_elf_admission_domain(h,Some(11),None);assert_eq!(a.elf_admission_domain_summary(),Some(start));assert!(p.log().is_empty(),"diagnostic starts/stops must perform no I/O");let reply=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:b"kernel/elf_loader",domain_offset:0});a.queue_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()}).unwrap();p.clear();a.finish_elf_admission_domain(foreign,Some(20),None);assert_eq!(a.elf_admission_domain_summary(),Some(start));a.finish_elf_admission_domain(h,Some(20),None);let end=a.elf_admission_domain_summary().unwrap();assert!(end.finished);assert_eq!(end.start,Some(10));assert_eq!(end.end,Some(20));a.begin_elf_admission_domain(h,Some(30),None);a.finish_elf_admission_domain(h,Some(40),None);assert_eq!(a.elf_admission_domain_summary(),Some(end));assert!(p.log().is_empty());}
}
#[test]
fn elf_admission_domain_adapter_reset_and_clockless_remain_unknown(){let(s,h)=admission_pending();let(mut a,p)=attach(s,0);a.begin_elf_admission_domain(h,None,None);assert!(!a.elf_admission_domain_summary().unwrap().valid());p.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert!(a.elf_admission_domain_summary().is_none());a.begin_elf_admission_domain(h,Some(1),None);assert!(a.elf_admission_domain_summary().is_none());}
#[test]
fn elf_admission_domain_adapter_binds_marker_and_native_clock_sources(){
 fn a()->u64{1}fn b()->u64{2}
 for mode in 0..4{let(s,h)=admission_pending();let(mut adapter,p)=attach(s,0);p.0.borrow_mut().admission_clock=Some(a);adapter.begin_elf_admission_domain(h,Some(10),if mode==3{None}else{Some(a)});let reply=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:b"kernel/elf_loader",domain_offset:0});adapter.queue_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()}).unwrap();if mode==2{p.0.borrow_mut().admission_clock=Some(b);}adapter.finish_elf_admission_domain(h,Some(20),if mode==1{Some(b)}else{Some(a)});let s=adapter.elf_admission_domain_summary().unwrap();assert!(s.finished);assert_eq!(s.clock_compatible,mode==0);assert_eq!(s.call_delta(),Some([0;4]));}
}
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_QUEUED_WORK_BEGIN */
#[cfg(feature="sunfish-elf-queued-work")]
#[test]fn queued_work_exact_publication_foreign_duplicate_and_reset(){
 fn tick()->u64{100}
 for wrap in [0,0x3ff8]{let(s,h)=admission_pending();let(_,foreign)=admission_pending();let(mut a,p)=attach(s,wrap);a.set_registry_ack_clock(tick);p.0.borrow_mut().admission_clock=Some(tick);p.0.borrow_mut().elf_calls=Some([10;4]);p.0.borrow_mut().elf_cost_values=Some(Some([10;12]));a.begin_elf_admission_domain(h,Some(1),Some(tick));assert!(a.elf_queued_work().is_none());let reply=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:b"kernel/elf_loader",domain_offset:0});a.queue_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()}).unwrap();p.clear();a.finish_elf_admission_domain(h,Some(10),Some(tick));let early=a.elf_admission_domain_summary();let q=*a.elf_queued_work().unwrap();assert!(!q.finished);assert_eq!(q.start,Some(10));a.finish_elf_queued_work(foreign,Some(99),Some(tick));a.finish_elf_queued_work(h,Some(80),Some(tick));a.finish_elf_admission_domain(h,Some(50),Some(tick));assert_eq!(a.elf_queued_work(),Some(&q));assert!(p.log().is_empty(),"hooks add no physical IO");p.0.borrow_mut().elf_calls=Some([12;4]);p.0.borrow_mut().elf_cost_values=Some(Some([12;12]));a.observe_elf_reply(&h);let mut published=false;for _ in 0..40{let event=a.publish_next(1).unwrap();p.take_tx();if a.session.reply_fully_published(&h){assert!(matches!(event,Transmit::Session(Published::Data{last_fragment:true,..})));published=true;break;}assert!(!a.elf_queued_work().unwrap().finished);}assert!(published);let done=*a.elf_queued_work().unwrap();assert_eq!(done.end,Some(100));assert_eq!(done.calls(),Some([2;4]));assert_eq!(done.summary(),Some([90,8,82]));assert_eq!(a.elf_admission_domain_summary(),early);a.finish_elf_queued_work(h,Some(999),None);assert_eq!(a.elf_queued_work(),Some(&done));p.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert!(a.elf_queued_work().is_none());}
}
#[cfg(feature="sunfish-elf-queued-work")]
#[test]fn queued_work_clock_change_and_reset_before_publication(){
 fn a()->u64{100}fn b()->u64{200}
 for reset in [false,true]{let(s,h)=admission_pending();let(mut adapter,p)=attach(s,0);p.0.borrow_mut().admission_clock=Some(a);p.0.borrow_mut().elf_calls=Some([0;4]);p.0.borrow_mut().elf_cost_values=Some(Some([0;12]));adapter.set_registry_ack_clock(a);adapter.begin_elf_admission_domain(h,Some(1),Some(a));let reply=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:b"kernel/elf_loader",domain_offset:0});adapter.queue_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()}).unwrap();adapter.finish_elf_admission_domain(h,Some(10),Some(a));if reset{p.0.borrow_mut().observation.generation=2;adapter.reset_after_transport_reset(2).unwrap();assert!(adapter.elf_queued_work().is_none());adapter.finish_elf_queued_work(h,Some(99),Some(a));assert!(adapter.elf_queued_work().is_none());continue;}adapter.set_registry_ack_clock(b);adapter.observe_elf_reply(&h);for _ in 0..40{adapter.publish_next(1).unwrap();p.take_tx();if adapter.session.reply_fully_published(&h){break;}}let q=adapter.elf_queued_work().unwrap();assert!(q.finished);assert!(!q.compatible);assert_eq!(q.calls(),Some([0;4]));assert_eq!(q.summary(),None);}
}

#[cfg(feature="sunfish-elf-queued-work")]
struct IndependentQueuedIo{inner:Fake,all:std::rc::Rc<std::cell::Cell<[u32;4]>>}
#[cfg(feature="sunfish-elf-queued-work")]
impl Io for IndependentQueuedIo{
 fn ordinary_return_io_calls(&self)->Option<[u32;4]>{Some(self.all.get())}
 fn elf_io_calls(&self)->Option<[u32;4]>{self.inner.elf_io_calls()}
 fn elf_io_totals(&self)->Option<[u64;12]>{self.inner.elf_io_totals()}
 fn elf_admission_domain_clock(&self)->Option<fn()->u64>{self.inner.elf_admission_domain_clock()}
 fn observe(&mut self)->Result<Observation,Fault>{self.inner.observe()}
 fn descriptor(&mut self,w:usize)->Result<u32,Fault>{self.inner.descriptor(w)}
 fn cursor_snapshot(&mut self)->Result<(Option<usize>,[u32;8]),Fault>{self.inner.cursor_snapshot()}
 fn read_rx(&mut self,o:usize,b:&mut[u8])->Result<(),Fault>{self.inner.read_rx(o,b)}
 fn read_tx(&mut self,o:usize,b:&mut[u8])->Result<(),Fault>{self.inner.read_tx(o,b)}
 fn write_tx(&mut self,o:usize,b:&[u8])->Result<(),Fault>{self.inner.write_tx(o,b)}
 fn store_tx_head(&mut self,v:u32)->Result<(),Fault>{self.inner.store_tx_head(v)}
 fn store_rx_tail(&mut self,v:u32)->Result<(),Fault>{self.inner.store_rx_tail(v)}
 fn barrier(&mut self,b:Barrier)->Result<(),Fault>{self.inner.barrier(b)}
 fn notify_peer(&mut self)->Result<(),Fault>{self.inner.notify_peer()}
}
#[cfg(feature="sunfish-elf-queued-work")]
#[test]fn queued_work_independent_getters_paused_profile_at_exact_publication(){
 fn tick()->u64{100}
 for wrap in [0,0x3ff8]{let(s,h)=admission_pending();let p=Fake::new(wrap,wrap);let all=std::rc::Rc::new(std::cell::Cell::new([10,20,30,40]));let io=IndependentQueuedIo{inner:p.clone(),all:all.clone()};let mut a=Adapter::attach(io,crate::session(),1).unwrap();a.session=s;a.set_registry_ack_clock(tick);p.0.borrow_mut().admission_clock=Some(tick);p.0.borrow_mut().elf_calls=Some([1,2,3,4]);p.0.borrow_mut().elf_cost_values=Some(Some([0;12]));a.begin_elf_admission_domain(h,Some(1),Some(tick));let reply=crate::qcom_servreg::respond(crate::qcom_servreg::Query{service_name:b"kernel/elf_loader",domain_offset:0});a.queue_reply(1,&h,core::Reply::Success{optional_tlvs:reply.optional_tlvs()}).unwrap();p.clear();a.finish_elf_admission_domain(h,Some(10),Some(tick));assert!(p.log().is_empty(),"counter snapshots perform no physical IO");all.set([12,23,34,45]);p.0.borrow_mut().elf_calls=Some([2,3,4,5]);let mut costs=[0;12];costs[..4].copy_from_slice(&[7,11,13,17]);p.0.borrow_mut().elf_cost_values=Some(Some(costs));a.observe_elf_reply(&h);for _ in 0..40{a.publish_next(1).unwrap();p.take_tx();if a.session.reply_fully_published(&h){break;}}let q=a.elf_queued_work().unwrap();assert!(q.finished);assert_eq!(q.calls(),Some([2,3,4,5]));assert_eq!(q.profile_calls(),Some([1;4]));assert_eq!(q.gap(),Some([1,2,3,4]));assert!(!q.covered());assert_eq!(q.times(),None);assert_eq!(q.summary(),None);}
}
/* ELF_QUEUED_WORK_END */
/* ELF_RETRY_WORK_BEGIN */
#[cfg(feature="sunfish-elf-retry-work")]
#[path="sunfish_elf_retry_work_adapter_cases.rs"]mod retry_work;
/* ELF_RETRY_WORK_END */
