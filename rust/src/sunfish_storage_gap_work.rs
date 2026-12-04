//! Private software phase accounting. No clock, transport or memory authority.
#![forbid(unsafe_code)]
pub const PHASES:usize=5;
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct Snapshot{pub calls:[u32;PHASES],pub ticks:[u64;PHASES],pub bad:[u32;PHASES],pub events:u32,pub overflow:u32,pub invalid:bool}
impl Snapshot{
 fn valid(&self)->bool{!self.invalid&&self.events!=u32::MAX&&!self.calls.contains(&u32::MAX)&&!self.bad.contains(&u32::MAX)}
 pub fn since(self,b:Self)->Option<Delta>{
  if !self.valid()||!b.valid(){return None;}let events=self.events.checked_sub(b.events)?;let mut d=Delta::default();
  for i in 0..PHASES{d.calls[i]=self.calls[i].checked_sub(b.calls[i])?;let bad=self.bad[i].checked_sub(b.bad[i])?;
   d.ticks[i]=if events!=0||bad!=0||(self.overflow|b.overflow)&(1<<i)!=0{None}else{Some(self.ticks[i].checked_sub(b.ticks[i])?).filter(|t|*t!=u64::MAX)};
  }Some(d)
 }
}
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct Delta{pub calls:[u32;PHASES],pub ticks:[Option<u64>;PHASES]}
impl Default for Delta{fn default()->Self{Self{calls:[0;PHASES],ticks:[Some(0);PHASES]}}}
impl Delta{
 pub fn sum(&self)->Option<u64>{self.ticks.iter().try_fold(0u64,|a,b|a.checked_add((*b)?).filter(|n|*n!=u64::MAX))}
 pub fn residual(&self,gap:Option<u64>)->Option<u64>{gap.filter(|v|*v!=u64::MAX)?.checked_sub(self.sum()?)}
 pub fn unknown_mask(&self)->u32{self.ticks.iter().enumerate().fold(0,|a,(i,v)|a|(u32::from(v.is_none())<<i))}
 fn add(self,b:Self)->Option<Self>{let mut d=Self::default();for i in 0..PHASES{d.calls[i]=self.calls[i].checked_add(b.calls[i]).filter(|n|*n!=u32::MAX)?;d.ticks[i]=self.ticks[i].zip(b.ticks[i]).and_then(|(a,b)|a.checked_add(b)).filter(|n|*n!=u64::MAX);}Some(d)}
}
#[derive(Default)]
pub struct Counters{state:Snapshot,last_end:Option<u64>}
impl Counters{
 #[cfg(test)]pub fn test_seed(&mut self,s:Snapshot){self.state=s;}
 pub fn snapshot(&self)->Snapshot{self.state}
 pub fn record(&mut self,slot:usize,start:Option<u64>,end:Option<u64>){
  if slot>=PHASES||self.state.invalid{self.state.invalid=true;return;}
  let Some(n)=self.state.calls[slot].checked_add(1).filter(|n|*n!=u32::MAX)else{self.state.invalid=true;return;};self.state.calls[slot]=n;
  let start=start.filter(|v|*v!=u64::MAX);let end=end.filter(|v|*v!=u64::MAX);
  let ordered=self.last_end.zip(start).is_none_or(|(a,b)|b>=a);
  let span=start.zip(end).and_then(|(a,b)|b.checked_sub(a));
  if !ordered||span.is_none(){
   match self.state.events.checked_add(1).filter(|n|*n!=u32::MAX){Some(n)=>self.state.events=n,None=>self.state.invalid=true}
   match self.state.bad[slot].checked_add(1).filter(|n|*n!=u32::MAX){Some(n)=>self.state.bad[slot]=n,None=>self.state.invalid=true}
  }else{match self.state.ticks[slot].checked_add(span.unwrap()).filter(|n|*n!=u64::MAX){Some(n)=>self.state.ticks[slot]=n,None=>self.state.overflow|=1<<slot}}
  // Rejected/partial intervals cannot lower or erase a known boundary.
  self.last_end=self.last_end.max(start).max(end);
 }
}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct GapWork{pub steps:u32,prior:Option<Snapshot>,value:Option<Delta>}
impl GapWork{
 pub fn step(&mut self,s:Option<Snapshot>){
  self.value=if self.steps==0{s.filter(Snapshot::valid).map(|_|Delta::default())}else{self.value.zip(self.prior.zip(s)).and_then(|(d,(a,b))|d.add(b.since(a)?))};
  self.steps=match self.steps.checked_add(1).filter(|n|*n!=u32::MAX){Some(n)=>n,None=>{self.value=None;u32::MAX}};self.prior=s;
 }
 pub fn delta(&self)->Option<Delta>{self.value}
}
