// Pure policy counterexamples around a real admitted request/ticket/flow prefix.
#[cfg(test)]
impl Session{
 pub(crate)fn test_elf_own_guards(make:fn()->(Session,u32,RequestHandle,RequestHandle)){
  for mode in 0..19{
   let(mut s,_,_,_)=make();s.enable_elf_own_return_turn();let slot=s.transmit.iter().position(|t|t.elf_ready_credit_target).unwrap();let TxKind::Reply{receive:rx,..}=s.transmit[slot].kind else{unreachable!()};
   match mode{
    0=>s.elf_own_return_enabled=false,
    1=>for i in RX_SLOTS..REQUEST_SLOTS{s.receive[i].state=RxState::Control;},
    2=>{for r in &mut s.remote{*r=None;}},
    3=>s.transmit[slot].elf_ready_credit_target=false,
    4=>s.intent_request_ack=Some(true),
    5=>s.intent_ack_backing=Some(0x1234),
    6=>s.intent_ack_reused=Some(0x1234),
    7=>s.transmit[slot].registry_own_return_used=true,
    8=>s.receive[rx].done_pending=false,
    9=>s.transmit[slot].sent=1,
    10=>s.receive[rx].context=None,
    11=>s.receive[rx].ticket=None,
    12=>if let TxKind::Reply{route,..}=&mut s.transmit[slot].kind{route.destination.port=0x999;},
    13=>s.outbound_intent_request=OutboundIntentRequest::Waiting{size:88,granted:false},
    14=>s.registry_turn_used=true,
    15|16=>{},
    17=>s.intent_request_ack=None,
    18=>s.next_local_intent=u32::MAX,
    _=>unreachable!(),
   }
   assert_eq!(s.elf_own_return_candidate(mode!=16,mode==15),None,"guard mode{mode}");assert!(s.elf_own_return_trace().is_none_or(|t|t.attempts==0&&t.committed==0));
  }
  let(mut s,_,_,_)=make();s.enable_elf_own_return_turn();assert!(s.elf_own_return_candidate(true,false).is_some());// Passive observations cannot authorize or veto an otherwise live opportunity.
  let selected=s.elf_own_return_candidate(true,false);{let t=s.elf_own_return_trace.as_mut().unwrap();t.request.owner=t.request.owner.wrapping_add(1);t.gates=[u32::MAX;8];t.attempts=u32::MAX;t.committed=u32::MAX;t.result=u32::MAX;}assert_eq!(s.elf_own_return_candidate(true,false),selected);
  let saved=*s.elf_own_return_trace().unwrap();assert!(s.reset_after_transport_reset(1).is_err());assert_eq!(s.elf_own_return_trace(),Some(&saved));s.reset_after_transport_reset(2).unwrap();assert!(!s.elf_own_return_enabled());assert!(s.elf_own_return_trace().is_none());
 }
}
