// Actual Session prefix plus actual Adapter/FIFO boundary, not a whole-device boot.
use super::*;
use crate::{Fake,Op};
fn word(b:&[u8],at:usize)->u32{u32::from_le_bytes(b[at..at+4].try_into().unwrap())}
fn packet(kind:u32,source:u32,dest:u32,confirm:bool,body:&[u8])->Vec<u8>{let mut b=Vec::new();for v in [1,kind,0,source,u32::from(confirm),body.len()as u32,1,dest]{b.extend(v.to_le_bytes());}b.extend(body);b.resize((b.len()+3)&!3,0);b}
fn announce()->Vec<u8>{let mut b=Vec::new();for v in [4u32,0x777,1,0,0x123]{b.extend(v.to_le_bytes());}packet(4,0xfffffffe,0xfffffffe,false,&b)}
fn publish(s:&mut core::Session)->Option<(Published,Vec<u8>)>{let mut b=Vec::new();s.publish_next(1,|r|{b.extend(r);Ok(())}).unwrap().map(|e|(e,b))}
fn offer(s:&mut core::Session)->u32{let id=s.offer_receive(1).unwrap();for _ in 0..32{if publish(s).is_some_and(|(e,_)|e==Published::ReceiveIntent(id)){return id;}}panic!("offer");}
fn fill(s:&mut core::Session){while let Ok(id)=s.offer_receive(1){let mut found=false;for _ in 0..32{if publish(s).is_some_and(|(e,_)|e==Published::ReceiveIntent(id)){found=true;break;}}assert!(found);}}
fn prefix(target:bool,frozen:bool,confirm:bool)->(core::Session,u32){
 let mut s=crate::session();s.register(1,crate::qcom_modem_services::Service::ServiceRegistry,crate::qcom_servreg::LOCAL_PORT).unwrap();s.prepare_service_available(1,crate::qcom_modem_services::Service::ServiceRegistry).unwrap();s.start_control(1).unwrap();
 let mut intents=crate::control(5,2,3);for id in [0x66u32,0x67,0x68]{intents.extend(4096u32.to_le_bytes());intents.extend(id.to_le_bytes());}s.ingest(1,&intents).unwrap();
 let id=offer(&mut s);let mut hello=Vec::new();for v in [2u32,0,0,0,0]{hello.extend(v.to_le_bytes());}s.ingest(1,&crate::data(id,&packet(2,0xfffffffe,0xfffffffe,false,&hello))).unwrap();
 for _ in 0..32{let Some((e,_))=publish(&mut s)else{break;};if let Published::Data{remote_intent,..}=e{s.ingest(1,&crate::control(14,2,remote_intent)).unwrap();}}
 let old=offer(&mut s);let body=[0,3,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];let Event::Request(h)=s.ingest(1,&crate::data(old,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,false,&body))).unwrap()else{panic!("old request")};s.queue_reply(&h,core::Reply::Failure{error:3}).unwrap();
 for _ in 0..32{if publish(&mut s).is_some_and(|(e,_)|matches!(e,Published::Data{last_fragment:true,..})){break;}}assert!(s.reply_fully_published(&h));
 let id=offer(&mut s);let qid=offer(&mut s);fill(&mut s);
 if target{let body=[0,4,0,0x21,0,6,0,1,3,0,b'f',b'o',b'o'];let Event::Request(h4)=s.ingest(1,&crate::data(qid,&packet(1,9,crate::qcom_servreg::LOCAL_PORT,confirm,&body))).unwrap()else{panic!("target")};s.queue_reply(&h4,core::Reply::Failure{error:3}).unwrap();assert!(s.registry_window_trace().target.is_some());if frozen{for _ in 0..32{let _=publish(&mut s);if s.reply_fully_published(&h4){break;}}assert!(s.reply_fully_published(&h4));fill(&mut s);}}
 assert!(matches!(s.ingest(1,&crate::data(id,&announce())),Ok(Event::QrtrControl(_))));assert_eq!(s.ingest(1,&crate::control(7,2,52)),Ok(Event::ReceiveIntentRequest{granted:false}));(s,id)
}
fn attach(s:core::Session,wrap:u32)->(Adapter<Fake>,Fake){let peer=Fake::new(wrap,wrap);let mut a=Adapter::attach(peer.clone(),crate::session(),1).unwrap();a.session=s;peer.clear();(a,peer)}
#[test]
fn reuse_ack_turn_empty_fifo_commits_exact_ack_once_and_preserves_normal_selection(){
 for wrap in [0,0x3ff8]{for confirm in [false,true]{let(mut expected,id)=prefix(true,false,confirm);let first=publish(&mut expected).unwrap();assert_eq!(first.0,Published::ReceiveDone(id));assert_eq!(first.1[0],14);let second=publish(&mut expected).unwrap();
 let(s,_)=prefix(true,false,confirm);let(mut a,peer)=attach(s,wrap);assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(first.0),1)));let bytes=peer.take_tx();let mut exact=first.1;exact.extend(second.1);assert_eq!(bytes,exact,"exactly one extra ordinary selection, preserving credit/ownership arbitration");assert_eq!(peer.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),2);if !confirm{assert_eq!(&bytes[8..],&[8,0,1,0,1,0,0,0]);assert!(!a.session.reusable_intent_ack_pending());}
 }}
}
#[test]
fn reuse_ack_turn_visible_or_late_rx_cannot_commit_ack_and_consumption_revokes(){
 for wrap in [0,0x3ff8]{for mode in 0..4{let(s,id)=prefix(true,false,false);let(mut a,peer)=attach(s,wrap);let incoming=if mode%2==0{crate::control(13,0,0)}else{let p=announce();let mut b=crate::data(id,&p[..8]);b[12..16].copy_from_slice(&((p.len()-8)as u32).to_le_bytes());b};
 if mode<2{peer.push(&incoming);}else{peer.0.borrow_mut().reuse_ack_late_rx=Some(incoming);}
 assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(Published::ReceiveDone(id)),0)));assert_eq!(peer.take_tx(),[14,0,1,0,id as u8,0,0,0]);assert_eq!(peer.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),1,"only reusable return can commit");
 if mode%2==0{assert_eq!(a.poll_receive(1),Ok(Receive::ReadNotification));}else{assert_eq!(a.poll_receive(1),Ok(Receive::Session(Event::Fragment)));assert!(!a.session.reusable_intent_ack_pending());}
 let mut ack=None;for _ in 0..32{let _=a.publish_next(1).unwrap();let b=peer.take_tx();if b.first()==Some(&8){ack=Some(word(&b,4));break;}}assert_eq!(ack,Some(u32::from(mode%2==0)));
 }}
}
#[test]
fn reuse_ack_turn_absent_or_frozen_target_cannot_borrow(){
 for frozen in [false,true]{let(s,id)=prefix(frozen,frozen,false);let(mut a,peer)=attach(s,0);assert_eq!(a.publish_first_grant_turn(1),Ok((Transmit::Session(Published::ReceiveDone(id)),0)));assert_eq!(peer.take_tx(),[14,0,1,0,id as u8,0,0,0]);assert_eq!(peer.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),1);}
}
#[test]
fn reuse_ack_turn_pressure_and_uncertainty_keep_fallback_and_quarantine(){
 for wrap in [0,0x3ff8]{let(s,id)=prefix(true,false,false);let(mut a,peer)=attach(s,wrap);let mut remaining=FIFO_BYTES-(TX_RESERVE+8);while remaining!=0{let n=remaining.min(core::MAX_TX_RECORD_BYTES)/8*8;assert_eq!(a.ring.write_checked(&vec![0;n],0,false),Ok(true));remaining-=n;}peer.clear();let(first,extra)=a.publish_first_grant_turn(1).unwrap();assert_eq!(first,Transmit::Session(Published::ReceiveDone(id)));assert_eq!(1+extra as usize,peer.log().iter().filter(|o|matches!(o,Op::Head(_))).count());assert!(!peer.log().iter().any(|o|matches!(o,Op::Write(_,b)if b.first()==Some(&8))),"no ACK fits after the return");assert!(a.session.reusable_intent_ack_pending());{let mut m=peer.0.borrow_mut();m.words[0]=m.words[1];}peer.clear();let _=a.publish_next(1).unwrap();assert!(peer.log().iter().any(|o|matches!(o,Op::Write(_,b)if b==&[8,0,1,0,1,0,0,0])));let _=id;}
 for fault in ["write_tx","ack_head_before","ack_head_after"]{let(s,_)=prefix(true,false,false);let(mut a,peer)=attach(s,0);peer.0.borrow_mut().fail=Some(fault);assert!(a.publish_first_grant_turn(1).is_err(),"{fault}");peer.clear();assert!(a.publish_next(1).is_err());assert!(!peer.log().iter().any(|o|matches!(o,Op::Write(..))),"uncertain result cannot replay");}
}

#[test]
fn reuse_ack_turn_predicate_requires_exact_return_and_live_generation(){
 let(mut s,id)=prefix(true,false,false);let first=publish(&mut s).unwrap();assert_eq!(first.0,Published::ReceiveDone(id));assert!(s.reusable_ack_after_tx4_return(id));assert!(!s.reusable_ack_after_tx4_return(id+1));s.reset_after_transport_reset(2).unwrap();assert!(!s.reusable_ack_after_tx4_return(id));
}
#[test]
fn reuse_ack_turn_owner_and_guarded_groups_account_exactly_for_head_commits(){
 for wrap in [0,0x3ff8]{
  let(s,_)=prefix(true,false,false);let(mut a,p)=attach(s,wrap);let(ordinary,extra)=a.publish_first_grant_turn(1).unwrap();assert!(matches!(ordinary,Transmit::Session(_)));assert_eq!(1+extra as usize,p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),"ordinary Owner entry point must report every extra publication");
  let(s,id)=prefix(true,false,false);let(mut a,p)=attach(s,wrap);assert_eq!(a.publish_next(1),Ok(Transmit::Session(Published::ReceiveDone(id))));assert_eq!(p.log().iter().filter(|o|matches!(o,Op::Head(_))).count(),1,"shared single-attempt path cannot borrow invisibly");
  let(mut s,_)=prefix(true,false,false);let mut expected=Vec::new();let mut expected_n=0;for _ in 0..4{let(e,b)=publish(&mut s).unwrap();expected.extend(b);expected_n+=1;if !matches!(e,Published::ReceiveDone(_)|Published::ReceiveIntent(_)|Published::IntentRequestAck{..}){break;}}
  for group in 0..3{let(s,_)=prefix(true,false,false);let(mut a,p)=attach(s,wrap);let n=match group{0=>a.publish_mcfg_idle_turn(1).unwrap(),1=>a.publish_efs_error_turn(1).unwrap(),_=>{let mut t=RulesetWriterTrace::default();a.publish_ruleset_error_turn(1,&mut t).unwrap()}};let heads=p.log().iter().filter(|o|matches!(o,Op::Head(_))).count();assert_eq!(n as usize,heads,"group{group} must count every commit");assert!(heads<=4);assert_eq!(n,expected_n);assert_eq!(p.take_tx(),expected,"group{group} remains four ordinary selections and its normal stop decision");}
 }
}
/* REUSE_ACK_RX_BEGIN */
#[cfg(feature="sunfish-reuse-ack-rx-window")]
include!("sunfish_reuse_ack_rx_cases.rs");
/* REUSE_ACK_RX_END */
/* REUSE_CYCLE_IO_BEGIN */
/* ORDINARY_RX_BEGIN */
#[cfg(not(feature="sunfish-ordinary-rx-return"))]
/* ORDINARY_RX_END */
#[cfg(feature="sunfish-reuse-cycle-io")]
include!("sunfish_reuse_cycle_cases.rs");
include!("sunfish_reuse_cycle_parity.rs");
/* REUSE_CYCLE_IO_END */
/* ORDINARY_RX_BEGIN */
#[cfg(feature="sunfish-ordinary-rx-return")]
include!("sunfish_ordinary_rx_cases.rs");
include!("sunfish_ordinary_rx_parity.rs");
/* ORDINARY_RX_END */
/* ELF_BETWEEN_BEGIN */
#[cfg(feature="sunfish-elf-scheduling-rx")]
include!("sunfish_elf_between_cases.rs");
/* ELF_BETWEEN_END */
/* ELF_OWN_RETURN_BEGIN */
#[cfg(feature="sunfish-elf-own-return-turn")]
include!("sunfish_elf_own_return_cases.rs");
/* ELF_OWN_RETURN_END */
/* ELF_OWN_STATE_BEGIN */
#[cfg(feature="sunfish-elf-own-return-turn")]
include!("sunfish_elf_own_state_cases.rs");
#[cfg(feature="sunfish-elf-own-return-state")]
#[test]
fn elf_state_each_predicate_freeze_and_reset(){core::Session::test_elf_state_predicates(||between_prefix(false,false));}
/* ELF_OWN_STATE_END */
/* ELF_NORMAL_BEGIN */
#[cfg(feature="sunfish-elf-normal-announcement")]
include!("sunfish_elf_normal_announcement_cases.rs");
/* ELF_NORMAL_END */
/* TX4_CREDIT_ACK_BEGIN */
#[cfg(feature="sunfish-tx4-credit-ack-turn")]
include!("sunfish_tx4_credit_ack_cases.rs");
/* TX4_CREDIT_ACK_END */

#[cfg(credit_fifo_replay)]
include!("credit_fifo_cases.rs");

#[cfg(elf_priority_replay)]
include!("elf_priority_cases.rs");

#[cfg(elf_gate_replay)]
include!("elf_gate_cases.rs");

#[cfg(elf_follow_replay)]
include!("elf_follow_cases.rs");

#[cfg(elf_receipts_replay)]
include!("elf_receipts_cases.rs");
