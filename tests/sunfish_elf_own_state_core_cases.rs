#[cfg(test)]
impl Session{
 pub(crate)fn test_elf_state_predicates(make:fn()->(Session,u32,RequestHandle,RequestHandle)){
  for bit in 0..14{
   let(mut s,_,elf,_)=make();s.enable_elf_own_return_turn();let slot=s.transmit.iter().position(|t|t.elf_ready_credit_target).unwrap();let TxKind::Reply{receive:mut rx,..}=s.transmit[slot].kind else{unreachable!()};
   assert!(s.elf_own_state().is_none());assert!(s.elf_own_return_candidate(true,false).is_some());assert!(s.elf_own_state().is_none(),"eligible is not a rejection");
   match bit{
    0=>{let spare=(RX_SLOTS..REQUEST_SLOTS).find(|i|s.receive[*i].state==RxState::Free).unwrap();s.receive.swap(rx,spare);if let TxKind::Reply{receive,..}=&mut s.transmit[slot].kind{*receive=spare;}rx=spare;},
    1=>s.transmit[slot].sent=1,2=>s.transmit[slot].registry_return_turn_due=false,3=>s.transmit[slot].registry_own_return_used=true,4=>s.transmit[slot].registry_grant_turn_used=true,5=>s.transmit[slot].registry_credit_turn_used=true,6=>s.transmit[slot].elf_ready_credit_committed=true,
    7=>s.receive[rx].state=RxState::Request,8=>s.receive[rx].done_pending=false,
    9=>if let TxKind::Reply{route,..}=&mut s.transmit[slot].kind{route.service=Service::RemoteStorage;},
    10=>if let TxKind::Reply{route,..}=&mut s.transmit[slot].kind{route.source.port=0x123;},
    11=>if let TxKind::Reply{route,..}=&mut s.transmit[slot].kind{route.destination.port=0x999;},
    12=>s.receive[rx].context=None,13=>s.receive[rx].ticket=None,_=>unreachable!(),
   }
   assert_eq!(s.elf_own_return_candidate(true,false),None);let t=*s.elf_own_state().expect("first exact gate4 rejection recorded");assert_eq!(t.request,elf,"full original admitted handle, including migrated private slot");assert_eq!(t.intent,elf.intent);assert_eq!(t.intent,s.receive[rx].id);assert_eq!(t.slot,rx as u32);assert_eq!(t.state,s.receive[rx].state.diagnostic_code());let missing=(1<<bit)|if (9..=11).contains(&bit){1<<13}else{0};assert_eq!(t.passed,0x3fff^missing,"exact14predicate truth table at bit{bit}");assert_eq!(t.free,if bit==0{0}else{1});assert_eq!(t.len,s.transmit[slot].len as u32);assert_eq!(t.sent,s.transmit[slot].sent as u32);
   s.capture_elf_own_state(slot,rx,4);assert_eq!(s.elf_own_state(),Some(&t));s.owner=s.owner.wrapping_add(1);s.receive[rx].id=s.receive[rx].id.wrapping_add(1);s.capture_elf_own_state(slot,rx,4);assert_eq!(s.elf_own_state(),Some(&t),"cannot rebind later reused identity");s.owner=t.request.owner;s.receive[rx].id=t.intent;
   assert!(s.reset_after_transport_reset(1).is_err());assert_eq!(s.elf_own_state(),Some(&t));s.reset_after_transport_reset(2).unwrap();assert!(s.elf_own_state().is_none());
  }
 }
}
