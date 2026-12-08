/* ELF_ADMISSION_DOMAIN_BEGIN */
//! CPU-only identity watch; it owns no transport lease and changes no scheduler.
use super::*;
#[derive(Clone,Copy,Debug)]
pub(super)struct Watch{request:core::RequestHandle,start:Option<u64>,end:Option<u64>,calls:[Option<[u32;4]>;2],finished:bool,clock:Option<fn()->u64>,clock_compatible:bool}
impl<I:Io> Adapter<I>{
 pub fn begin_elf_admission_domain(&mut self,request:core::RequestHandle,at:Option<u64>,clock:Option<fn()->u64>){
  if self.ring.elf_admission_domain.is_some()||self.session.elf_admission_domain_state(request)!=Some(false){return;}
  self.ring.io.elf_admission_domain_begin();
  self.ring.elf_admission_domain=Some(Watch{request,start:at,end:None,calls:[self.ring.io.elf_admission_domain_calls(),None],finished:false,clock,clock_compatible:matches!((clock,self.ring.io.elf_admission_domain_clock()),(Some(a),Some(b))if ::core::ptr::fn_addr_eq(a,b))});
 }
 pub fn finish_elf_admission_domain(&mut self,request:core::RequestHandle,at:Option<u64>,clock:Option<fn()->u64>){
  if self.session.elf_admission_domain_state(request)!=Some(true){return;}
  let Some(w)=self.ring.elf_admission_domain.as_mut().filter(|w|w.request==request&&!w.finished)else{return;};
  w.end=at;w.calls[1]=self.ring.io.elf_admission_domain_calls();w.clock_compatible&=matches!((w.clock,clock,self.ring.io.elf_admission_domain_clock()),(Some(a),Some(b),Some(c))if ::core::ptr::fn_addr_eq(a,b)&&::core::ptr::fn_addr_eq(a,c));w.finished=true;self.ring.io.elf_admission_domain_finish();
 }
 pub fn elf_admission_domain_summary(&self)->Option<AdmissionDomainSummary>{
  let w=self.ring.elf_admission_domain?;Some(AdmissionDomainSummary{domain:self.ring.io.elf_admission_domain_costs(),start:w.start,end:w.end,calls:w.calls,finished:w.finished,clock_compatible:w.clock_compatible,outer:self.ring.io.elf_admission_domain_bounds(),saturated:self.ring.io.elf_admission_domain_saturated()})
 }
}
/* ELF_ADMISSION_DOMAIN_END */
