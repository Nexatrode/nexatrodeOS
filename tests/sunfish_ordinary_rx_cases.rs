struct OrdinaryIo{inner:Fake,n:[u32;4]}
impl OrdinaryIo{fn done<T>(&mut self,i:usize,r:T)->T{self.n[i]+=1;r}}
impl Io for OrdinaryIo{
/* ORDINARY_WORK_BEGIN */
#[cfg(feature="sunfish-ordinary-return-work")]
 fn ordinary_return_io_calls(&self)->Option<[u32;4]>{Some(self.n)}
/* ORDINARY_WORK_END */
 fn ordinary_io_epoch(&self)->Option<u64>{Some(0)}
 fn elf_io_calls(&self)->Option<[u32;4]>{Some(self.n)}
 fn elf_io_totals(&self)->Option<[u64;12]>{Some(std::array::from_fn(|i|if i<4{u64::from(self.n[i])*(i as u64+1)*10}else{0}))}
 fn observe(&mut self)->Result<Observation,crate::qcom_glink_fifo::Fault>{let r=self.inner.observe();self.done(0,r)}
 fn descriptor(&mut self,n:usize)->Result<u32,crate::qcom_glink_fifo::Fault>{let r=self.inner.descriptor(n);self.done(1,r)}
 fn cursor_snapshot(&mut self)->Result<(Option<usize>,[u32;8]),crate::qcom_glink_fifo::Fault>{let r=self.inner.cursor_snapshot();self.done(1,r)}
 fn read_rx(&mut self,a:usize,b:&mut[u8])->Result<(),crate::qcom_glink_fifo::Fault>{let r=self.inner.read_rx(a,b);self.done(2,r)}
 fn read_tx(&mut self,a:usize,b:&mut[u8])->Result<(),crate::qcom_glink_fifo::Fault>{let r=self.inner.read_tx(a,b);self.done(2,r)}
 fn write_tx(&mut self,a:usize,b:&[u8])->Result<(),crate::qcom_glink_fifo::Fault>{let r=self.inner.write_tx(a,b);self.done(3,r)}
 fn store_tx_head(&mut self,a:u32)->Result<(),crate::qcom_glink_fifo::Fault>{let r=self.inner.store_tx_head(a);self.done(3,r)}
 fn store_rx_tail(&mut self,a:u32)->Result<(),crate::qcom_glink_fifo::Fault>{let r=self.inner.store_rx_tail(a);self.done(3,r)}
 fn barrier(&mut self,a:Barrier)->Result<(),crate::qcom_glink_fifo::Fault>{let r=self.inner.barrier(a);self.done(3,r)}
 fn barrier_observe(&mut self,a:Barrier)->Result<Observation,crate::qcom_glink_fifo::Fault>{let r=self.inner.barrier_observe(a);self.done(3,r)}
 fn notify_peer(&mut self)->Result<(),crate::qcom_glink_fifo::Fault>{let r=self.inner.notify_peer();self.done(3,r)}
}


fn ordinary_attach(s:core::Session,wrap:u32)->(Adapter<OrdinaryIo>,Fake){let p=Fake::new(wrap,wrap);let mut a=Adapter::attach(OrdinaryIo{inner:p.clone(),n:[0;4]},crate::session(),1).unwrap();a.session=s;a.ring.io.n=[0;4];p.clear();(a,p)}
#[test]
fn ordinary_rx_without_target_measures_copy_tail_and_return_without_extra_writer(){
 for wrap in [0,0x3ff8]{let(s,id)=prefix(false,false,false);let(mut a,p)=ordinary_attach(s,wrap);a.publish_first_grant_turn(1).unwrap();p.take_tx();assert!(a.registry_window_trace().target.is_none());
  for n in 0..10{p.push(&crate::data(id,&announce()));assert!(matches!(a.poll_receive(1),Ok(Receive::Session(Event::QrtrControl(_)))));assert_eq!(a.ordinary_rx_trace().total,n+1);let(first,extra)=a.publish_first_grant_turn(1).unwrap();assert_eq!(first,Transmit::Session(Published::ReceiveDone(id)));assert_eq!(extra,0);let wire=p.take_tx();assert_eq!(wire[0],14);let r=a.ordinary_rx_trace().records[n as usize].unwrap();assert_eq!(r.flags&14,14);assert_eq!(r.return_command,Some(14));assert_eq!(a.reuse_cycle_costs().phase(n as usize,0).unwrap().calls,[2,2,if wrap==0x3ff8&&n==0{6}else{4},3]);assert_eq!(a.reuse_cycle_costs().phase(n as usize,1).unwrap().calls,[2,2,0,5]);assert_eq!(a.reuse_cycle_costs().phase(n as usize,2).unwrap().calls,[4,4,1,12]);}
  assert_eq!(a.reuse_ack_rx_trace().total,0);assert_eq!(a.ordinary_rx_trace().return_total,10);
 }
}

#[test]
fn ordinary_rx_staggered_completed_three_before_four_and_unknown_counters_are_captured(){
 let(s,id)=ordinary_staggered();assert!(s.registry_window_trace().target.is_none());let(mut a,p)=ordinary_attach(s,0);let fresh=id;p.push(&crate::data(fresh,&announce()));a.poll_receive(1).unwrap();assert_eq!(a.ordinary_rx_trace().total,1);assert_eq!(a.ordinary_rx_trace().records[0].unwrap().flags&6,6);
 let(s,id)=prefix(false,false,false);let(mut a,p)=attach(s,0);a.publish_first_grant_turn(1).unwrap();p.take_tx();p.push(&crate::data(id,&announce()));a.poll_receive(1).unwrap();assert_eq!(a.ordinary_rx_trace().total,1);assert_eq!(a.reuse_cycle_costs().phase(0,0),None);
}
#[test]
fn ordinary_rx_fragment_and_failed_copy_tail_return_preserve_unknowns_and_quarantine(){
 for mode in 0..4{let(s,id)=prefix(false,false,false);let(mut a,p)=ordinary_attach(s,0);a.publish_first_grant_turn(1).unwrap();p.take_tx();p.push(&crate::data(id,&announce()));if mode==0{p.0.borrow_mut().mutate_rx=true;}if mode==1{p.0.borrow_mut().fail=Some("tail");}let rx=a.poll_receive(1);if mode<=1{assert!(rx.is_err());assert_eq!(a.ordinary_rx_trace().tail_total,0);assert_eq!(a.ordinary_rx_trace().total,u32::from(mode==1));}else{rx.unwrap();if mode==2{p.0.borrow_mut().fail=Some("write_tx");}else{p.0.borrow_mut().fail_after_store=true;}assert!(a.publish_next(1).is_err());assert_eq!(a.ordinary_rx_trace().return_total,0);assert_eq!(a.reuse_cycle_costs().phase(0,2),None);}assert_eq!(a.publish_next(1),Err(Error::Quarantined));}
 let(s,id)=prefix(false,false,false);let(mut a,p)=ordinary_attach(s,0);a.publish_first_grant_turn(1).unwrap();p.take_tx();let b=announce();let mut first=crate::data(id,&b[..8]);first[12..16].copy_from_slice(&((b.len()-8)as u32).to_le_bytes());p.push(&first);assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::Fragment)));assert_eq!(a.ordinary_rx_trace().records[0].unwrap().flags&2,0);let mut last=crate::data(id,&b[8..]);last[0]=12;p.push(&last);a.poll_receive(1).unwrap();a.publish_next(1).unwrap();assert_eq!(a.ordinary_rx_trace().return_total,1);assert_eq!(a.reuse_cycle_costs().phase(0,2),None);assert!(a.reuse_cycle_costs().phase(1,2).is_some());
 p.take_tx();let saved=*a.ordinary_rx_trace();assert_eq!(a.reset_after_transport_reset(1),Err(Error::StaleGeneration));assert_eq!(*a.ordinary_rx_trace(),saved);p.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert_eq!(*a.ordinary_rx_trace(),OrdinaryRx::default());assert_eq!(*a.reuse_cycle_costs(),CycleCosts::default());
}

#[test]
fn ordinary_rx_parent_overlap_keeps_ack_guard_but_does_not_fill_legacy_costs(){
 let(s,_)=prefix(true,false,false);let(mut a,p)=ordinary_attach(s,0);let(_,extra)=a.publish_first_grant_turn(1).unwrap();assert_eq!(extra,1);assert_eq!(a.reuse_ack_rx_trace().total,1);assert_eq!(a.ordinary_rx_trace().total,0);assert_eq!(a.reuse_cycle_costs().total,0);assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),2);
}
/* ORDINARY_WORK_BEGIN */
#[cfg(feature="sunfish-ordinary-return-work")]
include!("sunfish_ordinary_work_cases.rs");
/* ORDINARY_WORK_END */
