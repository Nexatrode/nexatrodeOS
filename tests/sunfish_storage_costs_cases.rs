#[test]
fn startup_costs_actual_native_bytes_bounds_counts_and_clockless_failures(){
 use r::costs::*;
 fn tick()->u64{use core::sync::atomic::{AtomicU64,Ordering};static T:AtomicU64=AtomicU64::new(100);T.fetch_add(10,Ordering::Relaxed)}
 for clock in [Some(tick as fn()->u64),None]{
  let buffer=Pages::new(r::BUFFER_BYTES as usize+8192);let scratch=Pages::new(12288);let mut m=mappings();m.buffer.virtual_address=buffer.base();m.scratch.virtual_address=scratch.base();let o=r::Observation{mappings:m,..observation()};
  let mut io=unsafe{native::Native::new(NativeGate(o),Monitor(Rc::new(RefCell::new(0))),m)}.unwrap_or_else(|_|panic!());
  assert_eq!(io.startup_costs(),None);io.set_startup_cost_clock(clock);let base=io.startup_costs().unwrap();
  let data:Vec<u8>=(0..131072).map(|i|(i%251)as u8).collect();io.write(512,&data).unwrap();let mut read=vec![0;data.len()];io.read(512,&mut read).unwrap();assert_eq!(read,data);
  assert_eq!(io.write(r::BUFFER_BYTES-512,&data),Err(Fault::Failed));io.observe().unwrap();
  let c=io.startup_costs().unwrap().since(base).unwrap();assert_eq!(c.calls,[1,1,2]);assert_eq!(c.failed,[0,0,1]);assert_eq!(c.completed,[0,131072,131072]);assert_eq!(c.requested,[0,131072,262144]);assert_eq!(c.unknown,if clock.is_some(){0}else{7});
  assert_eq!(unsafe{*(buffer.base()as*const u8).add(511)},0x5a);assert_eq!(unsafe{*(buffer.base()as*const u8).add(512+131072)},0x5a);buffer.guards();scratch.guards();
 }
}
#[test]
fn startup_costs_owner_freezes_first_ready_and_does_not_invent_native_support(){
 fn tick()->u64{use core::sync::atomic::{AtomicU64,Ordering};static T:AtomicU64=AtomicU64::new(100);T.fetch_add(10,Ordering::Relaxed)}
 let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);r.t.owner.set_rmtfs_event_clock(tick);
 let h=r.open(b"/boot/modem_fs1");r.t.hold_host=true;let first=r.iov(9,h,&[(0,r::BUFFER_PA as u32,8)],false);r.success(first);let second=r.iov(9,h,&[(0,r::BUFFER_PA as u32,8)],false);
 let e=r.t.owner.storage_startup_trace().records[2].unwrap();let costs=e.costs.unwrap();assert!(costs.steps>0);assert!(costs.ticks.unwrap()>0);assert!(costs.window().unwrap()>=costs.ticks.unwrap());assert_eq!(costs.native(),None);assert_eq!(e.flags,7);
 r.drive().unwrap();assert_eq!(r.t.owner.storage_startup_trace().records[2].unwrap().costs,Some(costs));let held=r.t.held_host.remove(0);r.t.ack_one(&held,true).unwrap();r.t.ack_one(&held,false).unwrap();r.drive().unwrap();r.success(second);assert_eq!(r.t.owner.storage_startup_trace().records[2].unwrap().costs,Some(costs));
}

#[test]
fn startup_costs_actual_native_observe_failure_and_unwind_are_not_success(){
 struct BadGate(bool);impl native::Gate for BadGate{fn observe(&mut self)->Result<r::Observation,Fault>{if self.0{panic!("gate unwind")}Err(Fault::Uncertain)}}
 for panic in [false,true]{let buffer=Pages::new(r::BUFFER_BYTES as usize+8192);let scratch=Pages::new(12288);let mut m=mappings();m.buffer.virtual_address=buffer.base();m.scratch.virtual_address=scratch.base();let mut io=unsafe{native::Native::new(BadGate(panic),Monitor(Rc::new(RefCell::new(0))),m)}.unwrap_or_else(|_|panic!());io.set_startup_cost_clock(None);
  if panic{assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||io.observe())).is_err());}else{assert_eq!(io.observe(),Err(Fault::Uncertain));}
  let s=io.startup_costs().unwrap();assert_eq!(s.calls,[1,0,0]);assert_eq!(s.completed,[0;3]);assert_eq!(s.pending,if panic{Some(0)}else{None});assert_eq!(s.failed[0],u32::from(!panic));buffer.guards();scratch.guards();
 }
}
#[test]
fn startup_costs_faulted_step_and_reused_key_cannot_change_prior_costs(){
 let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);let h=r.open(b"/boot/modem_fs1");let frozen=r.t.owner.storage_startup_trace().records[0].unwrap().costs;sim.0.borrow_mut().fail=Some("write");
 let mut v=vec![1];for n in [0,r::BUFFER_PA as u32,1]{v.extend(n.to_le_bytes());}r.t.enqueue(&lo_packet(1,20,0x4000,true,&lo_message(0,3,123,&[(1,&h.to_le_bytes()),(2,&[0]),(3,&v),(4,&[0])])));assert!(r.drive().is_err());let e=r.t.owner.storage_startup_trace().records[1].unwrap();assert_eq!(e.flags,3);let costs=e.costs.unwrap();assert!(costs.steps>0);assert_eq!(costs.ticks,None);assert_eq!(costs.native(),None);assert_eq!(r.t.owner.storage_startup_trace().records[0].unwrap().costs,frozen);
 let before=e.costs;assert!(r.t.owner.dispatch_linux_rmtfs_step(&mut r.s,&mut r.t.irqs).is_err());assert_eq!(r.t.owner.storage_startup_trace().records[1].unwrap().costs,before,"terminal reentry must not extend a request's measured work");
}

#[test]
fn startup_costs_live_key_reuse_and_ready_freeze_keep_distinct_cost_windows(){
 let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);r.t.enqueue(&lo_packet(1,20,0x4000,true,&lo_message(0,1,123,&[(1,b"/boot/modem_fs1")])));r.t.owner.notified(8,&mut r.t.irqs).unwrap();let h=r.t.owner.pending_request().unwrap();let(context,request)=r.t.owner.request(&h).unwrap();let super::qcom_modem_services::Request::Storage(request)=request else{panic!()};let mut cap=super::qcom_modem_owner::storage_trace::Capture::new();cap.accept(h,context,request,None);cap.dispatch(h,Some(Partition::ModemFs1),0,None);let base=r::costs::Snapshot::default();let mut after=base;after.calls[0]=1;after.ticks[0]=3;cap.cost_step(h,Some(100),Some(120),Some(base),Some(after));cap.ready(h,super::qcom_glink_qmi::Reply::Success{optional_tlvs:&[]},None);let first=cap.trace().records[0];cap.cost_step(h,Some(200),Some(250),Some(base),Some(after));assert_eq!(cap.trace().records[0],first);cap.queued(h,None);cap.completed(h,None);let frozen=cap.trace().records[0];cap.cost_step(h,Some(300),Some(350),Some(base),Some(after));assert_eq!(cap.trace().records[0],frozen);
 cap.accept(h,context,request,None);cap.dispatch(h,Some(Partition::ModemFs1),0,None);let before=after;after.calls[0]=2;after.ticks[0]=7;cap.cost_step(h,Some(400),Some(450),Some(before),Some(after));let second=cap.trace().records[1].unwrap().costs.unwrap();assert_eq!(second.steps,1);assert_eq!(second.ticks,Some(50));assert_eq!(second.native().unwrap().calls[0],1);assert_eq!(second.native().unwrap().ticks[0],4);assert_eq!(cap.trace().records[0],frozen);
}
#[test]
fn startup_costs_actual_owner_server_native_path_has_measured_copies_and_scoped_checks(){
 fn tick()->u64{use core::sync::atomic::{AtomicU64,Ordering};static T:AtomicU64=AtomicU64::new(100);T.fetch_add(10,Ordering::Relaxed)}
 fn drive<P:r::Io>(t:&mut LoRig,s:&mut server::Server<'_,P>){for _ in 0..256{let p=t.owner.notified(8,&mut t.irqs).unwrap();let q=t.owner.dispatch_linux_rmtfs_step(s,&mut t.irqs).unwrap();let output=t.drain();if p.received==0&&p.published==0&&!matches!(q,SP::Progress|SP::ReplyQueued)&&!output{return;}}panic!("no idle");}
 let buffer=Pages::new(r::BUFFER_BYTES as usize+8192);let scratch=Pages::new(12288);let mut m=mappings();m.buffer.virtual_address=buffer.base();m.scratch.virtual_address=scratch.base();let o=r::Observation{generation:1,mappings:m,..observation()};let io=unsafe{native::Native::new(NativeGate(o),Monitor(Rc::new(RefCell::new(0))),m)}.unwrap_or_else(|_|panic!());let mut pool=r::Pool::attach(1,m,io);for _ in 0..512{pool.prepare_step().unwrap();}pool.share().unwrap();
 let(mut config,src,mut dst)=shadows();config.generation=1;let[a,b,c,d]=&mut dst;let ram=RamShadow::new(config,src.each_ref().map(|v|v.as_slice()),[a,b,c,d].map(|v|v.as_mut_slice())).unwrap();let mut s=server::Server::attach(server::Configuration{generation:1,local:super::qcom_qmi_router::Address{node:1,port:0x4000},peer_node:0},r::Resources::attach(pool,ram.into_storage().unwrap()));let mut t=sr_transport();t.recycle_intents=true;t.owner.set_rmtfs_event_clock(tick);t.owner.activate_linux_rmtfs(&mut s,&mut t.irqs).unwrap();drive(&mut t,&mut s);
 t.enqueue(&lo_packet(1,9,0x4000,true,&lo_message(0,1,100,&[(1,b"/boot/modem_fs1")])));drive(&mut t,&mut s);
 let mut v=vec![1];for n in[1,r::BUFFER_PA as u32+512,1]{v.extend(n.to_le_bytes());}t.enqueue(&lo_packet(1,20,0x4000,true,&lo_message(0,3,101,&[(1,&0u32.to_le_bytes()),(2,&[0]),(3,&v),(4,&[0])])));drive(&mut t,&mut s);
 let e=t.owner.storage_startup_trace().records[1].unwrap();let c=e.costs.unwrap();let n=c.native().expect("actual native implementation supported through Server and Owner");assert!(n.calls[0]>0);assert_eq!(n.calls[1..],[0,1]);assert_eq!(n.failed,[0;3]);assert_eq!(n.completed,[0,0,512]);assert_eq!(n.requested,[0,0,512]);assert_eq!(n.unknown,0);assert!(n.ticks[0]>0&&n.ticks[2]>0);assert_eq!(n.ticks[1],0);assert!(c.ticks.unwrap()>=n.ticks.iter().sum());assert!(c.gap().is_some());assert_eq!((e.flags,e.chunks),(63,1));assert_eq!(s.report().chunks,1);
 assert_eq!(unsafe{std::slice::from_raw_parts((buffer.base()+512)as*const u8,512)},&src[0][512..1024]);assert_eq!(unsafe{*((buffer.base()+511)as*const u8)},0);assert_eq!(unsafe{*((buffer.base()+1024)as*const u8)},0);buffer.guards();scratch.guards();
}
#[test]
fn startup_costs_post_copy_gate_fault_preserves_bytes_without_claiming_storage_success(){
 struct AfterWrite{observation:r::Observation,buffer:u64,armed:Rc<std::cell::Cell<bool>>}
 impl native::Gate for AfterWrite{fn observe(&mut self)->Result<r::Observation,Fault>{if self.armed.get()&&unsafe{*((self.buffer+512)as*const u8)}==1{return Err(Fault::Uncertain);}Ok(self.observation)}}
 let buffer=Pages::new(r::BUFFER_BYTES as usize+8192);let scratch=Pages::new(12288);let mut m=mappings();m.buffer.virtual_address=buffer.base();m.scratch.virtual_address=scratch.base();let armed=Rc::new(std::cell::Cell::new(false));let io=unsafe{native::Native::new(AfterWrite{observation:r::Observation{generation:1,mappings:m,..observation()},buffer:buffer.base(),armed:armed.clone()},Monitor(Rc::new(RefCell::new(0))),m)}.unwrap_or_else(|_|panic!());let mut pool=r::Pool::attach(1,m,io);for _ in 0..512{pool.prepare_step().unwrap();}pool.share().unwrap();
 let(mut config,src,mut dst)=shadows();config.generation=1;let[a,b,c,d]=&mut dst;let ram=RamShadow::new(config,src.each_ref().map(|v|v.as_slice()),[a,b,c,d].map(|v|v.as_mut_slice())).unwrap();let mut s=server::Server::attach(server::Configuration{generation:1,local:super::qcom_qmi_router::Address{node:1,port:0x4000},peer_node:0},r::Resources::attach(pool,ram.into_storage().unwrap()));let mut t=sr_transport();t.recycle_intents=true;t.owner.activate_linux_rmtfs(&mut s,&mut t.irqs).unwrap();
 let drive=|t:&mut LoRig,s:&mut server::Server<'_,_>|->Result<(),OwnerError>{for _ in 0..256{let p=t.owner.notified(8,&mut t.irqs)?;let q=t.owner.dispatch_linux_rmtfs_step(s,&mut t.irqs)?;let output=t.drain();if p.received==0&&p.published==0&&!matches!(q,SP::Progress|SP::ReplyQueued)&&!output{return Ok(());}}panic!("no idle")};
 drive(&mut t,&mut s).unwrap();t.enqueue(&lo_packet(1,9,0x4000,true,&lo_message(0,1,100,&[(1,b"/boot/modem_fs1")])));drive(&mut t,&mut s).unwrap();armed.set(true);let mut v=vec![1];for n in[1,r::BUFFER_PA as u32+512,1]{v.extend(n.to_le_bytes());}t.enqueue(&lo_packet(1,20,0x4000,true,&lo_message(0,3,101,&[(1,&0u32.to_le_bytes()),(2,&[0]),(3,&v),(4,&[0])])));assert!(drive(&mut t,&mut s).is_err());
 let e=t.owner.storage_startup_trace().records[1].unwrap();let c=e.costs.unwrap();let n=c.native().unwrap();assert_eq!(e.flags,3);assert_eq!(e.chunks,0);assert_eq!(e.result,None);assert_eq!(n.failed,[1,0,0]);assert_eq!(n.calls[2],1);assert_eq!(n.completed[2],512);assert_eq!(n.unknown&5,5);assert!(s.report().failed);let snap=s.startup_costs();assert!(t.owner.dispatch_linux_rmtfs_step(&mut s,&mut t.irqs).is_err());assert_eq!(s.startup_costs(),snap);assert_eq!(t.owner.storage_startup_trace().records[1].unwrap().costs,Some(c));buffer.guards();scratch.guards();
}

#[test]
fn startup_costs_begin_failure_retains_only_the_validated_selected_handle(){
 struct ArmedGate{observation:r::Observation,left:Rc<std::cell::Cell<u32>>}
 impl native::Gate for ArmedGate{fn observe(&mut self)->Result<r::Observation,Fault>{let n=self.left.get();if n>0{self.left.set(n-1);if n==1{return Err(Fault::Uncertain);}}Ok(self.observation)}}
 for fail_at in [1,2]{
 let buffer=Pages::new(r::BUFFER_BYTES as usize+8192);let scratch=Pages::new(12288);let mut m=mappings();m.buffer.virtual_address=buffer.base();m.scratch.virtual_address=scratch.base();let left=Rc::new(std::cell::Cell::new(0));let io=unsafe{native::Native::new(ArmedGate{observation:r::Observation{generation:1,mappings:m,..observation()},left:left.clone()},Monitor(Rc::new(RefCell::new(0))),m)}.unwrap_or_else(|_|panic!());let mut pool=r::Pool::attach(1,m,io);for _ in 0..512{pool.prepare_step().unwrap();}pool.share().unwrap();
 let(mut config,src,mut dst)=shadows();config.generation=1;let[a,b,c,d]=&mut dst;let ram=RamShadow::new(config,src.each_ref().map(|v|v.as_slice()),[a,b,c,d].map(|v|v.as_mut_slice())).unwrap();let mut s=server::Server::attach(server::Configuration{generation:1,local:super::qcom_qmi_router::Address{node:1,port:0x4000},peer_node:0},r::Resources::attach(pool,ram.into_storage().unwrap()));let mut t=sr_transport();t.recycle_intents=true;t.owner.activate_linux_rmtfs(&mut s,&mut t.irqs).unwrap();
 for _ in 0..256{let p=t.owner.notified(8,&mut t.irqs).unwrap();let q=t.owner.dispatch_linux_rmtfs_step(&mut s,&mut t.irqs).unwrap();let output=t.drain();if p.received==0&&p.published==0&&!matches!(q,SP::Progress|SP::ReplyQueued)&&!output{break;}}
 t.enqueue(&lo_packet(1,9,0x4000,true,&lo_message(0,1,100,&[(1,b"/boot/modem_fs1")])));t.owner.notified(8,&mut t.irqs).unwrap();left.set(fail_at);assert!(t.owner.dispatch_linux_rmtfs_step(&mut s,&mut t.irqs).is_err());let e=t.owner.storage_startup_trace().records[0].unwrap();
/* STORAGE_GAP_BEGIN */
 #[cfg(feature="sunfish-storage-interburst-work")]
 if fail_at==2{assert_eq!(e.gap.unwrap().steps,1);assert_eq!(e.gap.unwrap().delta(),None);}else{assert_eq!(e.gap,None);}
/* STORAGE_GAP_END */
 if fail_at==2{assert_eq!(e.flags,3);let c=e.costs.expect("validated selected request must retain failed begin step");assert_eq!(c.steps,1);let n=c.native().unwrap();assert_eq!(n.calls,[2,0,0]);assert_eq!(n.failed,[1,0,0]);}else{assert_eq!(e.flags,1);assert_eq!(e.costs,None,"binding failure must not attach unauthenticated work");}buffer.guards();scratch.guards();
 }
}
