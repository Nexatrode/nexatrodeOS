#[test]
fn ordinary_work_known_counts_survive_retention_and_match_covered_counts(){
 for wrap in [0,0x3ff8]{let(s,id)=prefix(false,false,false);let(mut a,p)=ordinary_attach(s,wrap);a.publish_first_grant_turn(1).unwrap();p.take_tx();for n in 1..=16{p.push(&crate::data(id,&announce()));a.poll_receive(1).unwrap();a.publish_next(1).unwrap();p.take_tx();let i=a.ordinary_rx_trace().records.iter().position(|r|r.is_some_and(|r|r.ordinal==n)).unwrap();let r=a.ordinary_rx_trace().records[i].unwrap();for phase in 0..3{assert_eq!(r.all_calls(phase),Some(a.reuse_cycle_costs().phase(i,phase).unwrap().calls));}assert_eq!(r.all_calls(1),Some([2,2,0,5]));assert_eq!(r.all_calls(2),Some([4,4,1,12]));}assert_eq!(a.ordinary_rx_trace().all_call_totals(2),(Some([48,48,12,144]),12));assert_eq!(a.ordinary_rx_trace().omitted,4);}
}
#[test]
fn ordinary_work_unknown_backend_and_failed_boundaries_do_not_fabricate_counts(){
 let(s,id)=prefix(false,false,false);let(mut a,p)=attach(s,0);a.publish_first_grant_turn(1).unwrap();p.take_tx();p.push(&crate::data(id,&announce()));a.poll_receive(1).unwrap();a.publish_next(1).unwrap();assert_eq!(a.ordinary_rx_trace().records[0].unwrap().all_calls(0),None);
 for fault in ["tail","write_tx"]{let(s,id)=prefix(false,false,false);let(mut a,p)=ordinary_attach(s,0);a.publish_first_grant_turn(1).unwrap();p.take_tx();p.push(&crate::data(id,&announce()));if fault=="tail"{p.0.borrow_mut().fail=Some(fault);assert!(a.poll_receive(1).is_err());assert_eq!(a.ordinary_rx_trace().records[0].unwrap().all_calls(1),None);}else{a.poll_receive(1).unwrap();p.0.borrow_mut().fail=Some(fault);assert!(a.publish_next(1).is_err());}assert_eq!(a.ordinary_rx_trace().records[0].unwrap().all_calls(2),None);}
}
struct UnprofiledIo(OrdinaryIo);
impl Io for UnprofiledIo{
 fn ordinary_return_io_calls(&self)->Option<[u32;4]>{Some(self.0.n)}
 fn observe(&mut self)->Result<Observation,crate::qcom_glink_fifo::Fault>{self.0.observe()}
 fn descriptor(&mut self,n:usize)->Result<u32,crate::qcom_glink_fifo::Fault>{self.0.descriptor(n)}
 fn cursor_snapshot(&mut self)->Result<(Option<usize>,[u32;8]),crate::qcom_glink_fifo::Fault>{self.0.cursor_snapshot()}
 fn read_rx(&mut self,a:usize,b:&mut[u8])->Result<(),crate::qcom_glink_fifo::Fault>{self.0.read_rx(a,b)}
 fn read_tx(&mut self,a:usize,b:&mut[u8])->Result<(),crate::qcom_glink_fifo::Fault>{self.0.read_tx(a,b)}
 fn write_tx(&mut self,a:usize,b:&[u8])->Result<(),crate::qcom_glink_fifo::Fault>{self.0.write_tx(a,b)}
 fn store_tx_head(&mut self,a:u32)->Result<(),crate::qcom_glink_fifo::Fault>{self.0.store_tx_head(a)}
 fn store_rx_tail(&mut self,a:u32)->Result<(),crate::qcom_glink_fifo::Fault>{self.0.store_rx_tail(a)}
 fn barrier(&mut self,a:Barrier)->Result<(),crate::qcom_glink_fifo::Fault>{self.0.barrier(a)}
 fn barrier_observe(&mut self,a:Barrier)->Result<Observation,crate::qcom_glink_fifo::Fault>{self.0.barrier_observe(a)}
 fn notify_peer(&mut self)->Result<(),crate::qcom_glink_fifo::Fault>{self.0.notify_peer()}
}
#[test]
fn ordinary_work_unprofiled_receive_and_return_count_without_making_times_known(){
 for wrap in [0,0x3ff8]{let(s,id)=prefix(false,false,false);let p=Fake::new(wrap,wrap);let mut a=Adapter::attach(UnprofiledIo(OrdinaryIo{inner:p.clone(),n:[0;4]}),crate::session(),1).unwrap();a.session=s;a.publish_first_grant_turn(1).unwrap();p.take_tx();p.push(&crate::data(id,&announce()));a.poll_receive(1).unwrap();a.revalidate(1).unwrap();a.publish_next(1).unwrap();let r=a.ordinary_rx_trace().records[0].unwrap();for phase in 0..3{assert_eq!(a.reuse_cycle_costs().phase(0,phase),None);assert!(r.all_calls(phase).is_some());}assert_eq!(r.all_calls(1),Some([2,2,0,5]));let work=r.all_calls(2).unwrap();assert!(work[0]>4&&work[3]>12);assert_eq!(r.flags&14,14);assert_eq!(p.take_tx(),[14,0,1,0,id as u8,0,0,0]);}
}
/* RETURN_CALLERS_BEGIN */
#[cfg(feature="sunfish-return-sample-callers")]
include!("sunfish_return_callers_cases.rs");
/* RETURN_CALLERS_END */
