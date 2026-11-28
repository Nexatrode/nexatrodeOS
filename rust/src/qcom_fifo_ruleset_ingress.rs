//! Live request history and bounded successful-work attribution; never authorizes I/O.
use super::*;
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct IngressWork {
 pub checks:u64,pub ticks:[u64;3],pub missing:u64,pub rx:[u64;5],pub tx:[u64;5],pub overflow:bool,
}
impl IngressWork {
 fn add(v:&mut u64,n:u64,over:&mut bool){if let Some(x)=v.checked_add(n){*v=x;}else{*v=u64::MAX;*over=true;}}
 fn delta(self,old:Self)->Option<Self>{
  if self.overflow||old.overflow{return None;}
  let mut d=Self{checks:self.checks.checked_sub(old.checks)?,missing:self.missing.checked_sub(old.missing)?,..Self::default()};
  for i in 0..3{d.ticks[i]=self.ticks[i].checked_sub(old.ticks[i])?;}
  for i in 0..5{d.rx[i]=self.rx[i].checked_sub(old.rx[i])?;d.tx[i]=self.tx[i].checked_sub(old.tx[i])?;}Some(d)
 }
 fn wire(&mut self,tx:bool,cmd:u16){let i=if tx{match cmd{9|12=>0,5=>1,8=>2,6|14=>3,_=>4}}else{match cmd{9|12=>0,6|14=>1,7=>2,5=>3,_=>4}};
  Self::add(if tx{&mut self.tx[i]}else{&mut self.rx[i]},1,&mut self.overflow);
 }
}
#[derive(Clone,Copy)]
struct IngressSpan {previous:u64,head:u64,tail:u64,absent:Option<u64>,visible:Option<u64>,work:IngressWork}
pub struct RulesetIngress {
 spans:[Option<IngressSpan>;32],next:usize,head:u64,checked_head:Option<u32>,last_start:Option<u64>,last_end:Option<u64>,
 totals:IngressWork,pub evictions:u32,pub breaks:u32,pending:bool,pub reports:[Option<RulesetIngressReport>;2],
}
impl Default for RulesetIngress {fn default()->Self{Self{spans:[None;32],next:0,head:0,checked_head:None,last_start:None,last_end:None,totals:IngressWork::default(),evictions:0,breaks:0,pending:false,reports:[None,None]}}}
pub struct RulesetIngressReport {
 handle:TftpHandle,pub record:Option<u64>,pub accepted:Option<u64>,pub bounds:Option<ServerCheckRxDone>,
 pub work:Option<IngressWork>,pub end:Option<u64>,pub checked_head:Option<u32>,pub evictions:u32,pub breaks:u32,
 pub context:[Option<RulesetControlEntry>;8],pub cached:bool,
}
impl RulesetIngress {
 fn begin(&mut self){if !self.tracking(){return;}if self.pending{self.spans=[None;32];self.head=0;self.checked_head=None;self.last_start=None;self.last_end=None;self.breaks=self.breaks.saturating_add(1);}self.pending=true;}
 pub(super) fn tracking(&self)->bool{self.reports.iter().any(Option::is_none)}
 fn sample(&mut self,advanced:usize,unread:usize,peer_head:u32,edges:[Option<u64>;4]){
  if !self.tracking(){return;}
  IngressWork::add(&mut self.totals.checks,1,&mut self.totals.overflow);
  let valid=matches!(edges,[Some(a),Some(b),Some(c),Some(d)]if a<=b&&b<=c&&c<=d&&self.last_end.is_none_or(|old|old<=a));
  if let [Some(a),Some(b),Some(c),Some(d)]=edges&&valid{
   for(i,n)in [b-a,c-b,d-c].iter().enumerate(){IngressWork::add(&mut self.totals.ticks[i],*n,&mut self.totals.overflow);}
  }else{IngressWork::add(&mut self.totals.missing,1,&mut self.totals.overflow);}
  let advanced=if self.checked_head.is_none(){unread}else{advanced};
  if let Some(head)=self.head.checked_add(advanced as u64){
   if advanced!=0{
    if self.spans[self.next].is_some(){self.evictions=self.evictions.saturating_add(1);}
    self.spans[self.next]=Some(IngressSpan{previous:self.head,head,tail:head.saturating_sub(unread as u64),absent:self.last_start,visible:edges[3].filter(|_|valid),work:self.totals});
    self.next=(self.next+1)%self.spans.len();
   }self.head=head;self.checked_head=Some(peer_head);
  }else{self.totals.overflow=true;self.checked_head=None;}
  self.last_start=edges[0].filter(|_|valid);self.last_end=edges[3].filter(|_|valid);self.pending=false;
 }
 fn arrival(&self,peer_head:u32,unread:usize,size:usize)->Option<(ServerCheckRxDone,IngressWork,u64)>{
  if self.pending||self.checked_head!=Some(peer_head)||self.totals.overflow{return None;}
  let start=self.head.checked_sub(unread as u64)?;let end=start.checked_add(size as u64)?;
  if end>self.head{return None;}
  let s=self.spans.iter().flatten().find(|s|s.previous<end&&end<=s.head)?;
  Some((ServerCheckRxDone{last_absent:s.absent,first_visible:s.visible,visible_at_close:None,bytes_ahead:u32::try_from(start.checked_sub(s.tail)?).ok()},self.totals.delta(s.work)?,end))
 }
 fn wire(&mut self,tx:bool,cmd:u16){if self.tracking(){self.totals.wire(tx,cmd);}}
}
impl<I:Io> Adapter<I>{
 pub fn ruleset_ingress_report(&self,n:usize)->Option<&RulesetIngressReport>{self.ring.ruleset_ingress.reports.get(n)?.as_ref()}
 pub(super) fn bind_ruleset_ingress(&mut self){
  for(n,index)in ruleset_reply::INDICES.iter().enumerate(){if let Some(r)=self.session.startup_prerequisites().reads[*index]
   && let Some(q)=self.ring.ruleset_ingress.reports[n].as_mut().filter(|q|q.handle==r.observation_handle()){q.record=r.record_sequence();}}
 }
 pub(super) fn observe_ruleset_ingress_rx(&mut self,size:usize,cached:bool,before:[Option<(Option<u64>,u32)>;2]){
  let reads=self.session.startup_prerequisites();
  for(n,index)in ruleset_reply::INDICES.iter().enumerate(){
   if self.ring.ruleset_ingress.reports[n].is_some()||before[n].is_some(){continue;}
   let Some(r)=reads.reads[*index]else{continue;};
   let a=if cached{None}else{self.ring.rx_bytes.and_then(|len|self.ring.ruleset_ingress.arrival(self.ring.words[3],ring_distance(self.ring.words[2],self.ring.words[3],len),size))};
   let mut context=[None;8];
   // The control hook just appended this accepted record. Keep up to eight
   // preceding records, not the target itself or an unbounded later tail.
   for(i,e)in self.ring.ruleset_control.entries.iter().rev().flatten().skip(1).take(8).enumerate(){context[7-i]=Some(*e);}
   let q=RulesetIngressReport{handle:r.observation_handle(),record:r.record_sequence(),accepted:r.received,bounds:a.map(|v|v.0),work:a.map(|v|v.1),end:a.map(|v|v.2),checked_head:self.ring.ruleset_ingress.checked_head,evictions:self.ring.ruleset_ingress.evictions,breaks:self.ring.ruleset_ingress.breaks,context,cached};
   // Repair the old public projection as well; a frozen legacy history is
   // never used as an arrival source in current builds.
   if let Some(old)=self.ring.ruleset_control.requests[n].as_mut().filter(|old|old.matches_handle(r.observation_handle())){old.bounds=q.bounds;}
   self.ring.ruleset_ingress.reports[n]=Some(q);
  }
  let bytes=if cached{&self.ring.control.as_ref().unwrap().early[0].as_ref().unwrap().bytes[..size]}else{&self.ring.record[..size]};
  let cmd=u16::from_le_bytes([bytes[0],bytes[1]]);self.ring.ruleset_ingress.wire(false,cmd);
 }
}
impl<I:Io> Ring<I>{
 pub(super) fn ruleset_ingress_begin(&mut self){self.ruleset_ingress.begin();}
 pub(super) fn ruleset_ingress_clock(&self)->Option<u64>{self.ruleset_ingress.tracking().then_some(self.first_server_check_clock).flatten().map(|c|c())}
 pub(super) fn ingress_sample(&mut self,old:u32,rx:Option<usize>,new:[u32;8],edges:[Option<u64>;4]){
  if let Some(len)=rx{self.ruleset_ingress.sample(ring_distance(old,new[3],len),ring_distance(new[2],new[3],len),new[3],edges);}else{self.ruleset_ingress.pending=false;}
 }
 pub(super) fn ingress_tx(&mut self,bytes:&[u8]){let cmd=u16::from_le_bytes([bytes[0],bytes[1]]);self.ruleset_ingress.wire(true,cmd);}
}
const _:()={assert!(::core::mem::size_of::<RulesetIngress>()<=12288);};
#[cfg(all(test,mpss_glink_transport_tests))]
mod tests {
 use super::*;
 #[test]fn ingress_arrival_requires_current_head_and_attributes_only_later_work(){
  let mut w=RulesetIngress::default();w.begin();w.sample(0,0,0,[Some(1),Some(2),Some(3),Some(4)]);
  w.begin();w.sample(16,16,16,[Some(10),Some(12),Some(14),Some(16)]);w.wire(false,7);w.wire(true,5);w.wire(true,8);
  w.begin();w.sample(0,8,16,[Some(20),Some(23),Some(25),Some(28)]);
  let(b,c,end)=w.arrival(16,8,8).unwrap();assert_eq!((b.last_absent,b.first_visible,b.bytes_ahead),(Some(1),Some(16),Some(8)));assert_eq!(end,16);assert_eq!((c.checks,c.ticks,c.rx,c.tx),(1,[3,2,3],[0,0,1,0,0],[0,1,1,0,0]));assert!(w.arrival(24,8,8).is_none());
 }
 #[test]fn ingress_evicted_span_and_failed_sample_do_not_alias_old_arrival(){
  let mut w=RulesetIngress::default();w.begin();w.sample(8,8,8,[Some(1),Some(2),Some(3),Some(4)]);
  for n in 2..=34{w.begin();w.sample(8,n*8,(n*8)as u32,[None;4]);}
  assert!(w.arrival(272,272,8).is_none());assert!(w.evictions>0);
  w.begin();assert!(w.arrival(272,8,8).is_none());w.begin();w.sample(8,8,280,[Some(20),Some(21),Some(22),Some(23)]);
  let(b,_,_)=w.arrival(280,8,8).unwrap();assert_eq!((b.last_absent,b.first_visible),(None,Some(23)));assert_eq!(w.breaks,1);
 }
 #[test]fn ingress_clockless_or_reversed_samples_keep_missing_explicit(){
  let mut w=RulesetIngress::default();w.begin();w.sample(8,8,8,[None;4]);w.begin();w.sample(0,8,8,[Some(8),Some(7),Some(9),Some(10)]);
  let(b,c,_)=w.arrival(8,8,8).unwrap();assert_eq!(b.first_visible,None);assert_eq!((c.checks,c.missing,c.ticks),(1,1,[0;3]));
  w.totals.overflow=true;assert!(w.arrival(8,8,8).is_none());
 }
 #[test]fn ingress_actual_adapter_survives_original_registration_history_freeze(){
  use ::core::sync::atomic::{AtomicU64,Ordering};static CLOCK:AtomicU64=AtomicU64::new(1000);
  let(mut a,p,_,_)=crate::qcom_glink_fifo::mcfg_idle_fixture(None);a.ring.first_server_check_clock=Some(||CLOCK.fetch_add(1,Ordering::Relaxed));a.ring.track_first_wrq=false;a.ring.track_ipa_announcement=false;a.ring.init_close.close_end=Some(3);
  let mut old=ServerCheckRxWindow::new(8,Some(10));old.finish(8,8);a.ring.registration_rx=Some(old);
  p.push(&[13,0,0,0,0,0,0,0]);a.revalidate(1).unwrap();
  let(b,_,_)=a.ring.ruleset_ingress.arrival(a.ring.words[3],8,8).unwrap();assert!(b.first_visible.unwrap()>=1000);assert_ne!(b.first_visible,Some(10));assert_eq!(a.ring.registration_rx.as_ref().unwrap().bounds(8,8).unwrap().first_visible,Some(10));
 }
 #[test]fn ingress_real_reset_clears_reports_and_head_only_after_fresh_empty_validation(){
  let(mut a,p,_,_)=crate::qcom_glink_fifo::mcfg_idle_fixture(None);a.ring.ruleset_ingress.begin();a.ring.ruleset_ingress.sample(8,8,8,[None;4]);
  assert!(a.reset_after_transport_reset(1).is_err());assert_eq!(a.ring.ruleset_ingress.checked_head,Some(8));
  {let mut m=p.0.borrow_mut();m.observation.generation=2;m.words[1]=m.words[0];m.words[2]=m.words[3];}
  a.reset_after_transport_reset(2).unwrap();assert_eq!(a.ring.ruleset_ingress.checked_head,None);assert_eq!(a.ring.ruleset_ingress.head,0);assert!(a.ring.ruleset_ingress.reports.iter().all(Option::is_none));
 }
}
