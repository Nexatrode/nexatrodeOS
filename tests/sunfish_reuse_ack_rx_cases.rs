#[test]
fn reuse_ack_rx_cached_fifo_veto_avoids_duplicate_probe_and_matches_checked_continuation(){
 for wrap in [0,0x3ff8]{for fragment in [false,true]{
  let(s,id)=prefix(true,false,false);let(mut reference,rp)=attach(s,wrap);
  let incoming=if fragment{let p=announce();let mut b=crate::data(id,&p[..8]);b[12..16].copy_from_slice(&((p.len()-8)as u32).to_le_bytes());b}else{crate::control(13,0,0)};rp.push(&incoming);
  assert_eq!(reference.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(id))));let first_wire=rp.take_tx();reference.ring.sample().unwrap();let first_io=rp.log();assert_eq!(reference.publish_next(1),Ok(Transmit::Idle));assert!(rp.take_tx().is_empty());
  let(s,_)=prefix(true,false,false);let(mut candidate,cp)=attach(s,wrap);cp.push(&incoming);assert_eq!(candidate.publish_first_grant_turn(1),Ok((Transmit::Session(Published::ReceiveDone(id)),0)));
  assert_eq!(cp.log(),first_io,"known-nonempty cached RX must cancel only the extra positive ACK after its mandatory entry sample, without a duplicate writer sample");assert_eq!(cp.take_tx(),first_wire);
  assert_eq!(candidate.poll_receive(1),reference.poll_receive(1));
  for _ in 0..16{let a=candidate.publish_next(1);let b=reference.publish_next(1);assert_eq!(a,b);assert_eq!(cp.take_tx(),rp.take_tx(),"continuation bytes and credit/return ordering must match the fully checked RX veto");if matches!(a,Ok(Transmit::Idle|Transmit::AwaitingIntent)){break;}}
 }}
}

#[test]
fn reuse_ack_rx_watch_distinguishes_success_cached_late_space_and_uncertainty(){
 for wrap in [0,0x3ff8]{for mode in 0..6{
  let(s,id)=prefix(true,false,false);let(mut a,p)=attach(s,wrap);
  if mode==1{p.push(&crate::control(13,0,0));}
  if mode==2{p.0.borrow_mut().reuse_ack_late_rx=Some(crate::control(13,0,0));}
  if mode==3{let mut n=FIFO_BYTES-(TX_RESERVE+8);while n!=0{let len=n.min(core::MAX_TX_RECORD_BYTES)/8*8;a.ring.write_checked(&vec![0;len],0,false).unwrap();n-=len;}}
  if mode>=4{p.0.borrow_mut().fail=Some(if mode==4{"ack_head_after"}else{"write_tx"});}
  p.clear();let result=a.publish_first_grant_turn(1);let t=a.reuse_ack_rx_trace();
  if mode==5{assert!(result.is_err());assert_eq!(t.total,0);continue;}
  assert_eq!(t.total,1);assert!(!t.probe.active);let r=t.records[0].unwrap();assert_eq!(r.returned,id);assert_eq!(r.return_at,None);assert_eq!(r.selected,Some([0x10008,1,8]));
  match mode{0=>{assert_eq!((r.result,r.io,r.extra),(1,1,1));assert!(!r.cached);},1=>{assert_eq!((r.result,r.io,r.extra),(2,2,0));assert!(r.cached);assert_eq!((t.cached_veto,t.rx_veto,t.space),(1,0,0));},2=>{assert_eq!((r.result,r.io,r.extra),(2,2,0));assert!(!r.cached);assert_eq!(t.rx_veto,1);},3=>{assert_eq!(r.io,3);assert_eq!(t.space,1);assert!(r.result==3||r.result==4);},_=>{assert!(result.is_err());assert_eq!(r.result,0x80);assert_eq!(r.io,4);}}
  if mode<4{let (first,extra)=result.unwrap();assert!(matches!(first,Transmit::Session(_)));assert_eq!(1+extra as usize,p.log().iter().filter(|o|matches!(o,Op::Head(_))).count());}
 }}
}
#[test]
fn reuse_ack_rx_cached_backlog_keeps_mandatory_lifecycle_validation(){
 let(s,_)=prefix(true,false,false);let(mut reference,p)=attach(s,0);p.push(&crate::control(13,0,0));reference.publish_next(1).unwrap();let n=p.log().iter().filter(|o|**o==Op::Barrier(Barrier::Acquire)).count();
 for mode in 0..4{let(s,_)=prefix(true,false,false);let(mut a,p)=attach(s,0);p.push(&crate::control(13,0,0));let mut changed=p.0.borrow().observation;let err=match mode{0=>{changed.generation+=1;Error::StaleGeneration},1=>{changed.identity+=1;Error::IdentityChanged},2=>{changed.ready=false;Error::NotReady},_=>{changed.fatal=true;Error::Fatal}};p.0.borrow_mut().late_barrier_observation=Some((Barrier::Acquire,n+1,changed));assert_eq!(a.publish_first_grant_turn(1),Err(err));assert!(p.0.borrow().late_barrier_observation.is_none());let t=a.reuse_ack_rx_trace();assert_eq!(t.total,1);assert_eq!(t.records[0].unwrap().result,0x80);assert!(!t.probe.active);assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),1);}
}
#[test]
fn reuse_ack_rx_matches_first_checked_header_payload_and_resets_only_after_valid_reset(){
 for wrap in [0,0x3ff8]{
  let(s,id)=prefix(true,false,false);let(mut a,p)=attach(s,wrap);a.ring.registry_wire=Some(RegistryWireTrace::default());let mut body=Vec::new();for v in [6u32,0,0x23,0,0]{body.extend(v.to_le_bytes());}p.push(&crate::data(id,&packet(6,0xfffffffe,0xfffffffe,false,&body)));
  a.publish_first_grant_turn(1).unwrap();assert_eq!(a.reuse_ack_rx_trace().records[0].unwrap().head_state,0);assert!(matches!(a.poll_receive(1),Ok(Receive::Session(Event::QrtrControl(_)))));let r=a.reuse_ack_rx_trace().records[0].unwrap();assert_eq!(r.head_state,1);let h=r.head.unwrap();assert_eq!(h.qrtr,Some(6));assert_eq!(h.meta,Some([0,0x23]));assert_eq!(h.parameter,id);assert_eq!(h.at,None);
  let saved=*a.reuse_ack_rx_trace();assert_eq!(a.reset_after_transport_reset(1),Err(Error::StaleGeneration));assert_eq!(*a.reuse_ack_rx_trace(),saved);p.take_tx();p.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert_eq!(*a.reuse_ack_rx_trace(),ReuseAckRxTrace::default());
 }
}
#[test]
fn reuse_ack_rx_failed_acquire_cannot_label_new_rx_as_validated_old_transport(){
 for wrap in [0,0x3ff8]{
  let(s,_)=prefix(true,false,false);let(mut reference,p)=attach(s,wrap);p.0.borrow_mut().reuse_ack_late_rx=Some(crate::control(13,0,0));reference.publish_first_grant_turn(1).unwrap();let nth=p.log().iter().filter(|o|**o==Op::Barrier(Barrier::Acquire)).count();
  for mode in 0..2{let(s,_)=prefix(true,false,false);let(mut a,p)=attach(s,wrap);let mut changed=p.0.borrow().observation;let err=if mode==0{changed.generation+=1;Error::StaleGeneration}else{changed.identity+=1;Error::IdentityChanged};p.0.borrow_mut().reuse_ack_late_rx=Some(crate::control(13,0,0));p.0.borrow_mut().late_barrier_observation=Some((Barrier::Acquire,nth,changed));assert_eq!(a.publish_first_grant_turn(1),Err(err));assert!(p.0.borrow().late_barrier_observation.is_none());assert_ne!(p.0.borrow().words[2],p.0.borrow().words[3],"RX advanced during the selected ACK");let t=a.reuse_ack_rx_trace();let r=t.records[0].unwrap();assert_eq!(r.result,0x80);assert_eq!(r.post,[u32::MAX;4],"failed acquire cannot certify post cursors");assert_eq!(r.head_state,4);assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),1);}
 }
}
