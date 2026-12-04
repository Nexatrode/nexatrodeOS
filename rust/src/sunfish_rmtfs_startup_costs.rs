//! Fixed observational counters. No storage, transport or memory authority.
#![forbid(unsafe_code)]
use core::sync::atomic::{AtomicU64,Ordering};
static NEXT:AtomicU64=AtomicU64::new(1);
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct Snapshot {
 pub calls:[u32;3],pub failed:[u32;3],pub requested:[u64;3],pub completed:[u64;3],pub ticks:[u64;3],
 pub unknown:u32,pub unknown_events:[u32;3],pub overflow:u32,pub invalid:bool,pub pending:Option<u8>,
}
impl Snapshot {
 pub fn since(self,b:Self)->Option<Self>{
  if self.invalid||b.invalid||self.pending.is_some()||b.pending.is_some(){return None;}
  let mut d=Self::default();
  for i in 0..3 {
   if [self.calls[i],b.calls[i],self.failed[i],b.failed[i],self.unknown_events[i],b.unknown_events[i]].contains(&u32::MAX)||[self.requested[i],b.requested[i],self.completed[i],b.completed[i]].contains(&u64::MAX){return None;}
   d.unknown_events[i]=self.unknown_events[i].checked_sub(b.unknown_events[i])?;
   if d.unknown_events[i]!=0||(self.overflow|b.overflow)&(1<<i)!=0{d.unknown|=1<<i;}
   d.calls[i]=self.calls[i].checked_sub(b.calls[i])?;d.failed[i]=self.failed[i].checked_sub(b.failed[i])?;
   d.requested[i]=self.requested[i].checked_sub(b.requested[i])?;d.completed[i]=self.completed[i].checked_sub(b.completed[i])?;
   if d.failed[i]>d.calls[i]||d.completed[i]>d.requested[i]{return None;}
   if d.unknown&(1<<i)==0 {d.ticks[i]=self.ticks[i].checked_sub(b.ticks[i])?;}
  }Some(d)
 }
 pub fn duration(&self,i:usize)->Option<u64>{(i<3&&!self.invalid&&self.pending.is_none()&&self.unknown&(1<<i)==0&&self.ticks[i]!=u64::MAX).then(||self.ticks[i])}
}
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct Token {owner:u64,sequence:u64,kind:u8,bytes:u64,start:Option<u64>}
#[derive(Default)]
pub struct Counter {clock:Option<fn()->u64>,armed:bool,owner:u64,sequence:u64,active:Option<Token>,stats:Snapshot}
impl Counter {
 #[cfg(test)]pub fn test_seed(&mut self,stats:Snapshot){self.stats=stats;}
 pub fn configure(&mut self,clock:Option<fn()->u64>){
  if self.armed{return;}self.armed=true;self.clock=clock;
  match NEXT.fetch_update(Ordering::Relaxed,Ordering::Relaxed,|n|n.checked_add(1)){Ok(n)=>self.owner=n,Err(_)=>self.stats.invalid=true}
 }
 pub fn snapshot(&self)->Option<Snapshot>{self.armed.then(||Snapshot{pending:self.active.map(|a|a.kind),..self.stats})}
 pub fn begin(&mut self,kind:u8,bytes:u64)->Option<Token>{
  if !self.armed{return None;}
  if self.stats.invalid||kind>=3||self.active.is_some(){self.stats.invalid=true;return None;}
  let i=usize::from(kind);
  let Some(calls)=self.stats.calls[i].checked_add(1).filter(|n|*n!=u32::MAX)else{self.stats.invalid=true;return None;};self.stats.calls[i]=calls;
  let Some(n)=self.stats.requested[i].checked_add(bytes).filter(|n|*n!=u64::MAX)else{self.stats.invalid=true;return None;};self.stats.requested[i]=n;
  let Some(seq)=self.sequence.checked_add(1)else{self.stats.invalid=true;return None;};self.sequence=seq;
  // Publish the attempt/pending state before invoking the optional clock.
  let t=Token{owner:self.owner,sequence:seq,kind,bytes,start:None};self.active=Some(t);
  let t=Token{start:self.clock.map(|c|c()).filter(|v|*v!=u64::MAX),..t};self.active=Some(t);Some(t)
 }
 pub fn end(&mut self,token:Option<Token>,success:bool){
  let Some(t)=token else{return;};
  if self.active!=Some(t)||t.owner!=self.owner {self.stats.invalid=true;return;}
  let end=self.clock.map(|c|c()).filter(|v|*v!=u64::MAX);let i=usize::from(t.kind);
  if success {match self.stats.completed[i].checked_add(t.bytes).filter(|n|*n!=u64::MAX){Some(n)=>self.stats.completed[i]=n,None=>self.stats.invalid=true}}
  else {match self.stats.failed[i].checked_add(1).filter(|n|*n!=u32::MAX){Some(n)=>self.stats.failed[i]=n,None=>self.stats.invalid=true}}
  match t.start.zip(end).and_then(|(a,b)|b.checked_sub(a)){
   Some(n)=>match self.stats.ticks[i].checked_add(n).filter(|n|*n!=u64::MAX){Some(n)=>self.stats.ticks[i]=n,None=>{self.stats.overflow|=1<<i;self.stats.unknown|=1<<i;}},
   None=>{self.stats.unknown|=1<<i;match self.stats.unknown_events[i].checked_add(1).filter(|n|*n!=u32::MAX){Some(n)=>self.stats.unknown_events[i]=n,None=>self.stats.invalid=true,}}
  }
  self.active=None;
 }
}
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct StepCosts {
 pub steps:u32,pub first:Option<u64>,pub last:Option<u64>,pub ticks:Option<u64>,
 pub native_before:Option<Snapshot>,pub native_after:Option<Snapshot>,bad:bool,
}
impl Default for StepCosts {fn default()->Self{Self{steps:0,first:None,last:None,ticks:Some(0),native_before:None,native_after:None,bad:false}}}
impl StepCosts {
 pub fn observe(&mut self,start:Option<u64>,end:Option<u64>,before:Option<Snapshot>,after:Option<Snapshot>){
  let start=start.filter(|v|*v!=u64::MAX);let end=end.filter(|v|*v!=u64::MAX);
  if self.steps==0 {self.first=start;self.native_before=before;}
  else if self.last.zip(start).is_none_or(|(a,b)|b<a){self.bad=true;}
  self.steps=match self.steps.checked_add(1){Some(n)=>n,None=>{self.bad=true;u32::MAX}};
  self.last=end;self.native_after=after;
  self.ticks=self.ticks.zip(start.zip(end).and_then(|(a,b)|b.checked_sub(a))).and_then(|(a,b)|a.checked_add(b)).filter(|n|*n!=u64::MAX);
  if self.ticks.is_none(){self.bad=true;}if self.bad{self.ticks=None;}
 }
 pub fn window(&self)->Option<u64>{if self.bad{return None;}self.first.zip(self.last).and_then(|(a,b)|b.checked_sub(a))}
 pub fn gap(&self)->Option<u64>{self.window().zip(self.ticks).and_then(|(a,b)|a.checked_sub(b))}
 pub fn native(&self)->Option<Snapshot>{self.native_before.zip(self.native_after).and_then(|(a,b)|b.since(a))}
}
