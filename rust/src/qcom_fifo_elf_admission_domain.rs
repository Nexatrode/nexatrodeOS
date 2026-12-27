/* ELF_ADMISSION_DOMAIN_BEGIN */
//! CPU-only identity watch; it owns no transport lease and changes no scheduler.
use super::*;
#[derive(Clone,Copy,Debug)]
pub(super)struct Watch{/* ELF_RETRY_WORK_BEGIN */
#[cfg(feature="sunfish-elf-retry-work")]
work:ElfRetryWork,
/* ELF_RETRY_WORK_END */
/* ELF_QUEUED_WORK_BEGIN */
#[cfg(feature="sunfish-elf-queued-work")]
queued:Option<QueuedWork>,
/* ELF_QUEUED_WORK_END */
request:core::RequestHandle,start:Option<u64>,end:Option<u64>,calls:[Option<[u32;4]>;2],finished:bool,clock:Option<fn()->u64>,clock_compatible:bool}
impl<I:Io> Adapter<I>{
 pub fn begin_elf_admission_domain(&mut self,request:core::RequestHandle,at:Option<u64>,clock:Option<fn()->u64>){
  if self.ring.elf_admission_domain.is_some()||self.session.elf_admission_domain_state(request)!=Some(false){return;}
  self.ring.io.elf_admission_domain_begin();
  self.ring.elf_admission_domain=Some(Watch{/* ELF_RETRY_WORK_BEGIN */
#[cfg(feature="sunfish-elf-retry-work")]
work:ElfRetryWork::default(),
/* ELF_RETRY_WORK_END */
/* ELF_QUEUED_WORK_BEGIN */
#[cfg(feature="sunfish-elf-queued-work")]
queued:None,
/* ELF_QUEUED_WORK_END */
request,start:at,end:None,calls:[self.ring.io.elf_admission_domain_calls(),None],finished:false,clock,clock_compatible:matches!((clock,self.ring.io.elf_admission_domain_clock()),(Some(a),Some(b))if ::core::ptr::fn_addr_eq(a,b))});
 }
 pub fn finish_elf_admission_domain(&mut self,request:core::RequestHandle,at:Option<u64>,clock:Option<fn()->u64>){
  if self.session.elf_admission_domain_state(request)!=Some(true){return;}
  let Some(w)=self.ring.elf_admission_domain.as_mut().filter(|w|w.request==request&&!w.finished)else{return;};
  w.end=at;w.calls[1]=self.ring.io.elf_admission_domain_calls();w.clock_compatible&=matches!((w.clock,clock,self.ring.io.elf_admission_domain_clock()),(Some(a),Some(b),Some(c))if ::core::ptr::fn_addr_eq(a,b)&&::core::ptr::fn_addr_eq(a,c));w.finished=true;self.ring.io.elf_admission_domain_finish();/* ELF_QUEUED_WORK_BEGIN */
#[cfg(feature="sunfish-elf-queued-work")]
{w.queued=Some(QueuedWork::begin(at,queued_snapshot(&self.ring.io),w.clock_compatible));}
/* ELF_QUEUED_WORK_END */

 }
 pub fn elf_admission_domain_summary(&self)->Option<AdmissionDomainSummary>{
  let w=self.ring.elf_admission_domain?;Some(AdmissionDomainSummary{domain:self.ring.io.elf_admission_domain_costs(),start:w.start,end:w.end,calls:w.calls,finished:w.finished,clock_compatible:w.clock_compatible,outer:self.ring.io.elf_admission_domain_bounds(),saturated:self.ring.io.elf_admission_domain_saturated()})
 }
}
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_QUEUED_WORK_BEGIN */
#[cfg(feature="sunfish-elf-queued-work")]
fn queued_snapshot<I:Io>(io:&I)->QueuedSnapshot{QueuedSnapshot{all:io.ordinary_return_io_calls(),profile:io.elf_io_calls(),ticks:io.elf_io_totals().map(|v|[v[0],v[1],v[2],v[3]])}}
#[cfg(feature="sunfish-elf-queued-work")]
impl<I:Io> Adapter<I>{
 pub fn elf_queued_work(&self)->Option<&QueuedWork>{self.ring.elf_admission_domain.as_ref()?.queued.as_ref()}
 pub(super)fn finish_elf_queued_work(&mut self,request:core::RequestHandle,at:Option<u64>,clock:Option<fn()->u64>){
  if !self.session.reply_fully_published(&request){return;}
  let Some(w)=self.ring.elf_admission_domain.as_mut().filter(|w|w.request==request&&w.finished)else{return;};
  let Some(q)=w.queued.as_mut().filter(|q|!q.finished)else{return;};
  let compatible=matches!((w.clock,clock,self.ring.io.elf_admission_domain_clock()),(Some(a),Some(b),Some(c))if ::core::ptr::fn_addr_eq(a,b)&&::core::ptr::fn_addr_eq(a,c));
  q.finish(at,queued_snapshot(&self.ring.io),compatible);
 }
}
/* ELF_QUEUED_WORK_END */
/* ELF_RETRY_WORK_BEGIN */
#[cfg(feature="sunfish-elf-retry-work")]
impl<I:Io> Adapter<I>{
 pub fn elf_retry_work(&self)->Option<&ElfRetryWork>{self.ring.elf_admission_domain.as_ref().map(|w|&w.work)}
 pub(super)fn record_elf_retry_attempt(&mut self,request:core::RequestHandle){
  if !self.ring.elf_admission_domain.as_ref().is_some_and(|w|w.request==request&&!w.finished){return;}
  let Some(s)=self.session.elf_window_trace().and_then(|w|w.admitted.or(w.last_failure))else{return;};
  let domain=self.ring.io.elf_admission_domain_costs();
  let live=!self.ring.io.elf_admission_domain_saturated()&&!domain.is_some_and(|d|d.finished||d.faults);
  let calls=live.then(||self.ring.io.elf_admission_domain_calls()).flatten();
  let checked=domain.filter(|d|d.seen&&!d.bad&&!d.faults&&calls.and_then(|c|c.into_iter().try_fold(0u32,u32::checked_add))==Some(d.operations)).and_then(|d|d.spans.into_iter().try_fold(0u64,u64::checked_add));
  self.ring.elf_admission_domain.as_mut().unwrap().work.record(ElfRetryAttempt{sequence:s.sequence,at:s.at,reason:s.reason,gates:s.gates,calls,checked});
 }
 pub(super)fn begin_elf_retry_revalidate(&self,generation:u64)->Option<(core::RequestHandle,usize,ElfRetryCounters)>{
  if generation!=self.ring.generation{return None;}
  let w=self.ring.elf_admission_domain.as_ref()?;
/* ELF_ADMISSION_RECEIPT_BEGIN */
  #[cfg(feature="sunfish-elf-admission-receipt")]
  if self.active_receipt(w.request) {
      return Some((w.request, 2, ElfRetryCounters {
          all: self.ring.io.ordinary_return_io_calls(),
          profile: self.ring.io.elf_io_calls(),
      }));
  }
/* ELF_ADMISSION_RECEIPT_END */
  let stage=if !w.finished{0}else if w.queued.as_ref().is_some_and(|q|!q.finished){1}else{return None;};
  Some((w.request,stage,ElfRetryCounters{all:self.ring.io.ordinary_return_io_calls(),profile:self.ring.io.elf_io_calls()}))
 }
 pub(super)fn finish_elf_retry_revalidate(&mut self,before:Option<(core::RequestHandle,usize,ElfRetryCounters)>,site:[u32;2],failed:bool){
  let Some((request,stage,first))=before else{return;};
  let Some((current,current_stage,last))=self.begin_elf_retry_revalidate(self.ring.generation)else{return;};
  if current!=request||stage!=current_stage{return;}
/* ELF_ADMISSION_RECEIPT_BEGIN */
  #[cfg(feature="sunfish-elf-admission-receipt")]
  if stage == 2 {
      self.record_receipt_check(request, first, last, site, failed);
      return;
  }
/* ELF_ADMISSION_RECEIPT_END */
  self.ring.elf_admission_domain.as_mut().unwrap().work.revalidate(stage,first,last,site,failed);
 }
}
/* ELF_RETRY_WORK_END */
