/* ELF_ADMISSION_DOMAIN_BEGIN */
//! Diagnostic values only: no transport handles, reads or decision authority.
use super::RegistryDomainCosts;
pub const OPERATION_LIMIT:u32=8192;
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub struct AdmissionDomainCosts{domain:RegistryDomainCosts,saturated:bool,calls:[u16;4]}
impl AdmissionDomainCosts{
 pub fn begin(&mut self){*self=Self::default();self.domain.begin();}
 pub fn reset(&mut self){*self=Self::default();}
 pub fn active(&self)->bool{self.domain.active()&&!self.saturated}
 pub fn saturated(&self)->bool{self.saturated}
 pub fn calls(&self)->Option<[u32;4]>{self.domain.seen.then(||self.calls.map(u32::from))}
 pub fn snapshot(&self)->Option<RegistryDomainCosts>{self.domain.seen.then_some(self.domain)}
 pub fn finish(&mut self){self.domain.finish();}
 pub fn note_fault(&mut self){if self.active(){self.domain.note_fault();self.domain.finish();}}
 pub fn close_outer<T>(&mut self,result:T,outer:[Option<u64>;2],inner:[Option<u64>;2])->T{if self.active(){self.domain.close_outer(result,outer,inner)}else{result}}
 pub fn record(&mut self,category:usize,bounds:[Option<u64>;4],parts:[Option<[u64;7]>;2]){
  if !self.active(){return;}
  if category>=4{self.domain.bad=true;self.domain.finish();return;}
  self.calls[category]+=1;
  self.domain.record(bounds,parts);
  if self.domain.operations>=OPERATION_LIMIT{self.saturated=true;self.domain.bad=true;self.domain.finish();}
 }
}
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub struct AdmissionDomainSummary{
 pub domain:Option<RegistryDomainCosts>,pub start:Option<u64>,pub end:Option<u64>,
 pub calls:[Option<[u32;4]>;2],pub finished:bool,pub saturated:bool,pub clock_compatible:bool,
}
impl AdmissionDomainSummary{
 pub fn call_delta(&self)->Option<[u32;4]>{let [Some(a),Some(b)]=self.calls else{return None;};let mut out=[0;4];for i in 0..4{if a[i]==u32::MAX||b[i]==u32::MAX{return None;}out[i]=b[i].checked_sub(a[i])?;}Some(out)}
 pub fn coverage(&self)->bool{self.domain.zip(self.call_delta()).is_some_and(|(d,c)|c.into_iter().try_fold(0u32,u32::checked_add)==Some(d.operations))}
 fn partition(&self)->Option<[u64;3]>{let d=self.domain?;let phases=d.phases.into_iter().try_fold(0u64,u64::checked_add)?;let validation=d.spans[0].checked_add(d.spans[2])?;if phases>validation{return None;}let elapsed=self.end?.checked_sub(self.start?)?;let total=d.spans.into_iter().try_fold(0u64,u64::checked_add)?;Some([elapsed,total,elapsed.checked_sub(total)?])}
 pub fn valid(&self)->bool{self.finished&&self.clock_compatible&&!self.saturated&&self.domain.is_some_and(|d|d.valid())&&self.coverage()&&self.partition().is_some()}
 pub fn window(&self)->Option<[u64;3]>{self.valid().then(||self.partition()).flatten()}
}
const _:()=assert!(::core::mem::size_of::<AdmissionDomainCosts>()<=96);
const _:()=assert!(::core::mem::size_of::<AdmissionDomainSummary>()<=176);
#[cfg(test)]
#[path="../../tests/sunfish_elf_admission_domain_cases.rs"]
mod tests;
/* ELF_ADMISSION_DOMAIN_END */
