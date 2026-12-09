/* ELF_DOMAIN_PHASES_BEGIN */
#[test]
fn elf_domain_window_arms_only_on_real_full_publication_and_freezes_on_exact_receipt(){
 for wrap in [0,0x3ff8]{for clock in [false,true]{for reset_during in [false,true]{
  let(mut s,_,elf,old)=between_prefix(clock,false);s.enable_elf_own_return_turn();let(mut a,p)=attach(s,wrap);a.observe_elf_reply(&elf);/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
{p.0.borrow_mut().elf_calls=Some([1,2,3,4]);}
/* ELF_WINDOW_COVERAGE_END */
assert!(a.elf_domain_costs().is_none());assert!(p.0.borrow().elf_domain.is_none());let mut complete=false;
  for _ in 0..80{
   let event=a.publish_next(1).unwrap();p.take_tx();
   if let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=event{
    if a.session.reply_fully_published(&elf){
     if reset_during{p.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert!(a.elf_domain_costs().is_none());assert!(p.0.borrow().elf_domain.is_none(),"successful mid-window reset must cancel native collection");complete=true;break;}
/* ELF_WINDOW_COVERAGE_BEGIN */
     #[cfg(feature="sunfish-elf-window-coverage")]
     {let t=a.elf_transmit_work().unwrap();assert_eq!(t.window_calls[0],p.0.borrow().elf_calls);assert_eq!(t.window_calls[1],None);}
/* ELF_WINDOW_COVERAGE_END */
     let d=a.elf_domain_costs().expect("actual full ELF publication arms observer");assert!(d.seen&&!d.finished);a.arm_elf_reply_fifo(Transmit::Idle);assert_eq!(a.elf_domain_costs(),Some(d),"unrelated writer result cannot reset the watch");
     p.push(&crate::control(14,2,0x66));let other=a.poll_receive(1).unwrap();assert!(matches!(other,Receive::Session(Event::ReplyRxDone(h))if h==old));assert!(!a.elf_domain_costs().unwrap().finished,"older request cannot finish ELF phase scope");/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
assert_eq!(a.elf_transmit_work().unwrap().window_calls[1],None);
/* ELF_WINDOW_COVERAGE_END */

     p.push(&crate::control(14,2,remote_intent));let received=a.poll_receive(1).unwrap();assert!(matches!(received,Receive::Session(Event::ReplyRxDone(h))if h==elf));let frozen=a.elf_domain_costs().unwrap();/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
let frozen_calls=a.elf_transmit_work().unwrap().window_calls;
/* ELF_WINDOW_COVERAGE_END */
assert!(frozen.finished);p.push(&crate::control(13,0,0));a.poll_receive(1).unwrap();assert_eq!(a.elf_domain_costs(),Some(frozen));/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
assert_eq!(a.elf_transmit_work().unwrap().window_calls,frozen_calls);
/* ELF_WINDOW_COVERAGE_END */
p.take_tx();p.0.borrow_mut().observation.generation=2;a.reset_after_transport_reset(2).unwrap();assert!(a.elf_domain_costs().is_none(),"absent/reset watch hides stale native counters");complete=true;break;
    }
    p.push(&crate::control(14,2,remote_intent));a.poll_receive(1).unwrap();
   }
  }
  assert!(complete,"actual checked exchange must complete in wrap{wrap}/clock{clock}");
 }}}
}
/* ELF_DOMAIN_PHASES_END */
