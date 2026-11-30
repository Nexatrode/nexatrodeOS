struct CycleIo{inner:Fake,n:[u32;4]}
impl CycleIo{fn done<T>(&mut self,i:usize,r:T)->T{self.n[i]+=1;r}}
impl Io for CycleIo{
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

fn cycle_attach(s:core::Session,wrap:u32)->(Adapter<CycleIo>,Fake){let p=Fake::new(wrap,wrap);let mut a=Adapter::attach(CycleIo{inner:p.clone(),n:[0;4]},crate::session(),1).unwrap();a.session=s;a.ring.io.n=[0;4];a.ring.registry_wire=Some(RegistryWireTrace::default());p.clear();(a,p)}
#[test]
fn reuse_cycle_actual_announcement_stream_preserves_every_wire_and_checked_call(){
 for wrap in [0,0x3ff8]{let(s,id)=prefix(true,false,false);let(mut a,p)=cycle_attach(s,wrap);let(s,_)=prefix(true,false,false);let(mut reference,q)=attach(s,wrap);reference.ring.registry_wire=Some(RegistryWireTrace::default());
  for n in 0..10{let incoming=crate::data(id,&announce());p.0.borrow_mut().append_after_notify=Some(incoming.clone());q.0.borrow_mut().append_after_notify=Some(incoming);assert_eq!(a.publish_first_grant_turn(1),reference.publish_first_grant_turn(1));assert_eq!(p.take_tx(),q.take_tx());assert_eq!(a.poll_receive(1),reference.poll_receive(1));assert_eq!(p.log(),q.log(),"CPU counter copies must not add or remove checked calls");let costs=a.reuse_cycle_costs();assert_eq!(costs.total,n+1);let c=costs.records[n as usize].unwrap();assert!(c.accepted&&c.consumed);assert_eq!(costs.phase(n as usize,0).unwrap().calls,[1,1,0,1]);assert_eq!(costs.phase(n as usize,1).unwrap().calls,[2,2,if wrap==0x3ff8&&n==0{6}else{4},3]);assert_eq!(costs.phase(n as usize,2).unwrap().calls,[2,2,0,5]);if n!=0{assert_eq!(costs.phase(n as usize-1,3).unwrap().calls,[4,4,1,12]);}}
  assert_eq!((a.reuse_cycle_costs().aggregate(0).1,a.reuse_cycle_costs().aggregate(3).1),(10,9));
 }
}
#[test]
fn reuse_cycle_faults_preserve_quarantine_and_unknown_consume_and_reset(){
 for fault in ["write_tx","ack_head_after"]{let(s,_)=prefix(true,false,false);let(mut a,p)=cycle_attach(s,0);p.0.borrow_mut().fail=Some(fault);assert!(a.publish_first_grant_turn(1).is_err());let t=a.reuse_cycle_costs();assert_eq!(t.total,if fault=="write_tx"{0}else{1});assert!(t.records.iter().flatten().all(|r|!r.accepted&&!r.consumed));assert_eq!(a.publish_next(1),Err(Error::Quarantined));}
 let(s,id)=prefix(true,false,false);let(mut a,p)=cycle_attach(s,0);p.0.borrow_mut().append_after_notify=Some(crate::data(id,&announce()));a.publish_first_grant_turn(1).unwrap();p.0.borrow_mut().fail=Some("tail");assert!(a.poll_receive(1).is_err());let t=a.reuse_cycle_costs();assert!(t.records[0].unwrap().accepted);assert!(!t.records[0].unwrap().consumed);assert_eq!(t.phase(0,2),None);let saved=*t;assert_eq!(a.reset_after_transport_reset(1),Err(Error::StaleGeneration));assert_eq!(*a.reuse_cycle_costs(),saved);{let mut m=p.0.borrow_mut();m.fail=None;m.words[0]=m.words[1];m.words[2]=m.words[3];m.observation.generation=2;}a.reset_after_transport_reset(2).unwrap();assert_eq!(*a.reuse_cycle_costs(),CycleCosts::default());
}
#[test]
fn reuse_cycle_unknown_counters_invalid_copy_and_mismatched_parent_stay_unknown(){
 let(s,id)=prefix(true,false,false);let(mut a,p)=attach(s,0);p.0.borrow_mut().append_after_notify=Some(crate::data(id,&announce()));a.publish_first_grant_turn(1).unwrap();assert_eq!(a.reuse_cycle_costs().total,1);assert_eq!(a.reuse_cycle_costs().phase(0,0),None);
 for mismatch in [false,true]{let(s,id)=prefix(true,false,false);let(mut a,p)=cycle_attach(s,0);p.0.borrow_mut().append_after_notify=Some(crate::data(id,&announce()));a.publish_first_grant_turn(1).unwrap();if mismatch{a.ring.reuse_ack_rx.records[0].as_mut().unwrap().post[0]^=8;assert!(matches!(a.poll_receive(1),Ok(Receive::Session(_))));assert_eq!(a.reuse_ack_rx_trace().records[0].unwrap().head_state,2);}else{p.0.borrow_mut().mutate_rx=true;assert_eq!(a.poll_receive(1),Err(Error::ChangedRecord));}let r=a.reuse_cycle_costs().records[0].unwrap();assert!(!r.accepted&&!r.consumed);assert_eq!(a.reuse_cycle_costs().phase(0,1),None);}
}
