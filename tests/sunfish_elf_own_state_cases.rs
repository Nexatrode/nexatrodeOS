// Complete checked streams; operational spent-loan prefix is identical on/off.
#[test]
fn elf_state_replay_spent_loan_complete(){
 for wrap in [0,0x3ff8]{for confirm in [false,true]{for clock in[false,true]{
  let expected_reply=own_expected_reply(clock,confirm);let(mut s,id,elf,old)=between_prefix(clock,confirm);s.enable_elf_own_return_turn();s.test_spend_first_elf_return();let(mut a,p)=attach(s,wrap);let mut got_reply=None;let mut txs=Vec::new();let mut rxs=Vec::new();let mut bytes=Vec::new();let mut committed=Vec::new();let mut announced=0;let mut target_seen=false;let mut idle=false;
  for _ in 0..80{
   let e=a.publish_next(1).unwrap();let b=p.take_tx();if !b.is_empty(){let kind=if b[0]==9{word(&b,20)}else{u32::MAX};let txn=if kind==1&&b.len()>=53{u16::from_le_bytes([b[49],b[50]])}else{u16::MAX};if kind==1&&txn==5{got_reply=Some(b[16..16+word(&b,8)as usize].to_vec());}committed.push((b[0],word(&b,4),kind,txn));}bytes.extend(b);txs.push(e);
   if a.session.reply_fully_published(&elf){target_seen=true;}
   if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));let rx=a.poll_receive(1);assert!(rx.is_ok());rxs.push(rx);}
   if matches!(e,Transmit::Session(Published::ReceiveDone(i))if i==id)&&announced<7{p.push(&crate::data(id,&announce()));let rx=a.poll_receive(1);assert!(rx.is_ok());rxs.push(rx);announced+=1;}
   if matches!(e,Transmit::Idle){idle=true;break;}
  }
  assert!(idle&&target_seen);assert_eq!(got_reply.as_ref(),Some(&expected_reply),"byte-identical full QRTR/QMI reply against disabled baseline");assert_eq!(announced,7);let trace=*a.elf_own_return_trace().unwrap();assert_eq!(committed[0],(14,id,u32::MAX,u16::MAX));assert_eq!((trace.attempts,trace.committed,trace.result),(0,0,0));
  #[cfg(feature="sunfish-elf-own-return-state")] {let state=*a.elf_own_state().expect("spent loan rejected during real checked writer");assert_eq!(state.intent,trace.intent);assert_eq!(state.passed&8,0);let n=p.log().len();assert_eq!(a.elf_own_state(),Some(&state));assert_eq!(p.log().len(),n);}
  let elf_at=committed.iter().position(|(cmd,_,kind,txn)|*cmd==9&&*kind==1&&*txn==5).unwrap();if confirm{let credit=committed.iter().position(|(c,_,kind,_)|*c==9&&*kind==7).unwrap();assert!(credit<elf_at);}
  // The exact old response remains owned until its own real GLINK completion.
  assert!(a.session.reply_fully_published(&old));p.push(&crate::control(14,2,0x66));let rx=a.poll_receive(1);assert!(matches!(rx,Ok(Receive::Session(Event::ReplyRxDone(h)))if h==old));rxs.push(rx);
  for h in[old,elf]{if a.session.unpublished_registry_reply(&h)||a.session.reply_fully_published(&h){let free=a.session.grant_available_ids().into_iter().flatten().next().unwrap();let mut body=Vec::new();for v in[7u32,0,9,0,0]{body.extend(v.to_le_bytes());}p.push(&crate::data(free,&packet(7,9,crate::qcom_servreg::LOCAL_PORT,false,&body)));let rx=a.poll_receive(1);assert!(matches!(rx,Ok(Receive::Session(Event::ReplyQrtrResume(got)))if got==h));rxs.push(rx);}}
  idle=false;for _ in 0..64{let e=a.publish_next(1).unwrap();bytes.extend(p.take_tx());txs.push(e);if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=e{p.push(&crate::control(14,2,remote_intent));let rx=a.poll_receive(1);assert!(rx.is_ok());rxs.push(rx);}if matches!(e,Transmit::Idle){idle=true;break;}}
  assert!(idle);let words=p.0.borrow().words;assert_eq!(words[0],words[1]);assert_eq!(words[2],words[3]);assert_eq!(a.session.in_flight(),0);assert_eq!(*a.elf_own_return_trace().unwrap(),trace);
  println!("ELF_STATE_EXCHANGE wrap={wrap} confirm={confirm} clock={clock} trace={trace:?} txs={txs:?} rxs={rxs:?} bytes={bytes:?} io={:?} words={words:?} terminal_idle={idle} in_flight={}",p.log(),a.session.in_flight());
 }}}
}
