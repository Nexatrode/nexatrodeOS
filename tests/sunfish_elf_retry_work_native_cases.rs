/* ELF_RETRY_WORK_BEGIN */
use super::*;
#[test]fn retry_work_native_unprofiled_revalidation_categories_no_extra_clock_or_bytes(){
 use crate::qcom_glink_fifo::{Barrier,Io};
 std::thread_local!{static C:std::cell::Cell<u64>=const{std::cell::Cell::new(0)};}fn tick()->u64{C.replace(C.get()+1)}
 with_native(|gate,peer,_,auth|{let mut boot=live::start_live(gate,auth,session(),19_200_000);boot.step(0).unwrap();peer.allocate_rx(4096,0);let memory=peer.read(0x11d000,0x7c000);boot.with_io(|io|{io.owner_timing_clock(tick);io.owner_timing_enable(false);let all=io.ordinary_return_io_calls().unwrap();let profile=io.elf_io_calls();C.set(0);io.observe().unwrap();io.cursor_snapshot().unwrap();io.barrier_observe(Barrier::Acquire).unwrap();assert_eq!(::core::array::from_fn::<_,4,_>(|i|io.ordinary_return_io_calls().unwrap()[i]-all[i]),[1,1,0,1]);assert_eq!(io.elf_io_calls(),profile);assert_eq!(C.get(),0,"passive observation does not turn on timing clocks");});assert_eq!(peer.read(0x11d000,0x7c000),memory);assert_eq!(peer.free_lock(),0);});
}
/* ELF_RETRY_WORK_END */
