// Available in both leaf profiles: complete actual Adapter/FIFO transcripts.
#[test]
fn reuse_cycle_feature_transcript_matches_parent_on_normal_wrap_and_faults(){
 for wrap in [0,0x3ff8]{for mode in 0..8{
  let(s,id)=prefix(true,false,false);let(mut a,p)=attach(s,wrap);a.ring.registry_wire=Some(RegistryWireTrace::default());let mut results=Vec::new();let mut wire=Vec::new();
  if mode==6{let(s,_)=prefix(true,false,false);let(mut probe,q)=attach(s,wrap);q.0.borrow_mut().append_after_notify=Some(crate::data(id,&announce()));probe.publish_next(1).unwrap();let nth=q.log().iter().filter(|o|**o==Op::Barrier(Barrier::Acquire)).count()+1;let mut changed=p.0.borrow().observation;changed.generation+=1;p.0.borrow_mut().late_barrier_observation=Some((Barrier::Acquire,nth,changed));}
  for _ in 0..if mode==0{10}else{1}{
   if matches!(mode,0|4|5|6|7){let packet=if mode==7{let b=announce();let mut x=crate::data(id,&b[..8]);x[12..16].copy_from_slice(&((b.len()-8)as u32).to_le_bytes());x}else{crate::data(id,&announce())};p.0.borrow_mut().append_after_notify=Some(packet);}
   if mode==1{p.0.borrow_mut().fail=Some("write_tx");}if mode==2{p.0.borrow_mut().fail=Some("ack_head_before");}if mode==3{p.0.borrow_mut().fail=Some("ack_head_after");}
   let tx=a.publish_first_grant_turn(1);results.push(format!("tx={tx:?}"));wire.extend(p.take_tx());if tx.is_err(){break;}
   if mode==4{p.0.borrow_mut().mutate_rx=true;}if mode==5{p.0.borrow_mut().fail=Some("tail");}
   let rx=a.poll_receive(1);results.push(format!("rx={rx:?}"));if rx.is_err(){break;}
  }
  let next=a.publish_next(1);results.push(format!("next={next:?}"));wire.extend(p.take_tx());if (1..=6).contains(&mode){assert!(a.quarantined);assert_eq!(next,Err(Error::Quarantined));}
  println!("REUSE_CYCLE_TRANSCRIPT wrap={wrap:04x} mode={mode} results={results:?} wire={wire:?} io={:?} cursors={:?} quarantine={}",p.log(),p.0.borrow().words,a.quarantined);
 }}
}
