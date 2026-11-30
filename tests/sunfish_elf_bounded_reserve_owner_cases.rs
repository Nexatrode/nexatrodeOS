trait OwnerReserveBaseline{fn enable_elf_bounded_reserve(&mut self){}fn elf_bounded_reserve_status(&self)->[u32;4]{[0,0,0,9]}}
impl<I:qcom_glink_fifo::Io> OwnerReserveBaseline for Owner<I>{}
#[test]
fn elf_reserve_owner_uses_normal_dispatch_before_any_full_pool_receipt(){
 let(p,mut o,mut r,_)=capacity_setup(true,false,24);o.enable_elf_bounded_reserve();assert_eq!(o.dispatch_service_registry_step(&mut r),Ok(qcom_modem_owner::ServiceProgress::ReplyQueued));assert_eq!(o.elf_bounded_reserve_status(),[1,1,1,9]);let c=*o.elf_tx_slots().unwrap();assert_eq!(c.admitted_slot,Some(9));assert!(c.first_free.is_none());
 for _ in 0..12{r.schedule().unwrap();r.dispatch(&mut o).unwrap();if o.elf_window_trace().unwrap().writer.finished{break;}}
 assert!(o.elf_window_trace().unwrap().writer.finished);assert!(o.service_registry_trace().elf_exchange.unwrap().qmi_matches_reference);assert!(o.elf_tx_slots().unwrap().first_free.is_none());assert_eq!(o.elf_tx_slots().unwrap().first.slots,c.first.slots);assert!(!p.take_tx().is_empty());assert!(o.error().is_none());
}
#[test]
fn elf_reserve_owner_uncertain_write_stops_without_a_fake_return(){
 let(p,mut o,mut r,_)=capacity_setup(true,false,24);o.enable_elf_bounded_reserve();assert_eq!(o.dispatch_service_registry_step(&mut r),Ok(qcom_modem_owner::ServiceProgress::ReplyQueued));p.0.borrow_mut().fail_after_store=true;assert!(o.notified(8,&mut r).is_err());assert!(o.error().is_some());assert!(o.elf_tx_slots().unwrap().first_free.is_none());assert!(!o.service_registry_trace().elf_exchange.unwrap().completed);assert!(o.notified(8,&mut r).is_err());
}
