// Runs with and without the new observation feature; compare all callback bytes.
#[test]
fn elf_denied_policy_complete_wire_parity(){
 let(mut s,_,_,elf,_,_)=third_control_setup();let id=offer(&mut s);while let Ok(id)=s.offer_receive(1){for _ in 0..32{if publish(&mut s).is_some_and(|(e,_)|e==Published::ReceiveIntent(id)){break;}}}
 let p=qrtr_control(4,[0x777,1,0,0x123]);s.ingest(1,&data(9,id,&p,0)).unwrap();assert_eq!(s.ingest(1,&control(7,108)),Ok(Event::ReceiveIntentRequest{granted:false}));third(&mut s,&elf).unwrap();let mut bytes=Vec::new();
 let mut send=|s:&mut Session|s.publish_next(1,|b|{bytes.extend_from_slice(b);Ok(())}).unwrap().unwrap();assert_eq!(send(&mut s),Published::ReceiveDone(id));
 assert_eq!(s.ingest(1,&data(9,id,&p[..8],p.len()-8)),Ok(Event::Fragment));s.ingest(1,&data(12,id,&p[8..],0)).unwrap();assert_eq!(send(&mut s),Published::ReceiveDone(id));assert_eq!(send(&mut s),Published::IntentRequestAck{granted:true});
 for _ in 0..32{let _=send(&mut s);if s.reply_fully_published(&elf){break;}}assert!(s.reply_fully_published(&elf));print!("ELF_DENIED_POLICY_WIRE ");for b in bytes{print!("{b:02x}");}println!();
}
