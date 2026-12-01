fn ordinary_staggered()->(core::Session,u32){
 let target=true;let frozen=false;let confirm=false;
 let mut s=crate::session();s.register(1,crate::qcom_modem_services::Service::ServiceRegistry,crate::qcom_servreg::LOCAL_PORT).unwrap();s.prepare_service_available(1,crate::qcom_modem_services::Service::ServiceRegistry).unwrap();s.start_control(1).unwrap();
 let mut intents=crate::control(5,2,3);for id in [0x66u32,0x67,0x68]{intents.extend(4096u32.to_le_bytes());intents.extend(id.to_le_bytes());}s.ingest(1,&intents).unwrap();
 let id=offer(&mut s);let mut hello=Vec::new();for v in [2u32,0,0,0,0]{hello.extend(v.to_le_bytes());}s.ingest(1,&crate::data(id,&packet(2,0xfffffffe,0xfffffffe,false,&hello))).unwrap();
 for _ in 0..32{let Some((e,_))=publish(&mut s)else{break;};if let Published::Data{remote_intent,..}=e{s.ingest(1,&crate::control(14,2,remote_intent)).unwrap();}}
 let old=offer(&mut s);let body=[0,3,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];let Event::Request(h)=s.ingest(1,&crate::data(old,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,false,&body))).unwrap()else{panic!("old request")};s.queue_reply(&h,core::Reply::Failure{error:3}).unwrap();
 let mut remote=None;for _ in 0..32{if let Some((Published::Data{remote_intent,last_fragment:true,..},_))=publish(&mut s){remote=Some(remote_intent);break;}}assert!(s.reply_fully_published(&h));s.ingest(1,&crate::control(14,2,remote.unwrap())).unwrap();
 let id=offer(&mut s);let qid=offer(&mut s);fill(&mut s);
 if target{let body=[0,4,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];let Event::Request(h4)=s.ingest(1,&crate::data(qid,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,confirm,&body))).unwrap()else{panic!("target")};s.queue_reply(&h4,core::Reply::Failure{error:3}).unwrap();assert!(s.registry_window_trace().target.is_none());if frozen{for _ in 0..32{let _=publish(&mut s);if s.reply_fully_published(&h4){break;}}assert!(s.reply_fully_published(&h4));fill(&mut s);}}
 (s,id)
}
// Shared actual Adapter/FIFO fixture, compiled with the passive leaf both on and off.
#[test]
fn ordinary_rx_complete_feature_transcripts(){
 for wrap in [0,0x3ff8]{for mode in 0..12{
  let(s,id)=if mode==1{ordinary_staggered()}else{prefix(mode==2||mode==3,mode==3,false)};
  let(mut a,p)=attach(s,wrap);let mut results=Vec::new();let mut wire=Vec::new();
  let first=a.publish_first_grant_turn(1);results.push(format!("first={first:?}"));let initial=p.take_tx();let reusable=initial.first()==Some(&14);wire.extend(initial);
  let next_id=if reusable||mode==1{id}else{let fresh=a.offer_receive(1).unwrap();for _ in 0..32{let t=a.publish_next(1);results.push(format!("advert={t:?}"));wire.extend(p.take_tx());if t==Ok(Transmit::Session(Published::ReceiveIntent(fresh))){break;}}fresh};
  for n in 0..if mode==0{16}else{1}{
   let payload=if mode==7{let b=announce();let mut x=crate::data(next_id,&b[..8]);x[12..16].copy_from_slice(&((b.len()-8)as u32).to_le_bytes());x}else{crate::data(next_id,&announce())};
   if mode!=8&&mode!=9{p.push(&payload);}if mode==9{p.push(&[9,0,2,0,next_id as u8,0,0,0]);}
   if mode==4{p.0.borrow_mut().mutate_rx=true;}if mode==5{p.0.borrow_mut().fail=Some("tail");}if mode==11{p.0.borrow_mut().observation.generation=2;}
   let rx=a.poll_receive(1);results.push(format!("rx{n}={rx:?}"));if rx.is_err(){break;}
   if mode==7{let b=announce();let mut last=crate::data(next_id,&b[8..]);last[0]=12;p.push(&last);results.push(format!("fragment={:?}",a.poll_receive(1)));}
   if mode==6{p.0.borrow_mut().fail=Some("write_tx");}if mode==10{p.0.borrow_mut().fail_after_store=true;}
   let tx=a.publish_next(1);results.push(format!("tx{n}={tx:?}"));wire.extend(p.take_tx());if tx.is_err(){break;}
  }
  let after=a.publish_next(1);results.push(format!("after={after:?}"));wire.extend(p.take_tx());
  println!("ORDINARY_RX_TRANSCRIPT wrap={wrap:04x} mode={mode} results={results:?} wire={wire:?} io={:?} cursors={:?} quarantine={}",p.log(),p.0.borrow().words,a.quarantined);
 }}
}
