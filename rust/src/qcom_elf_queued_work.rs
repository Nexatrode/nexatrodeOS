/* ELF_QUEUED_WORK_BEGIN */
//! Pure diagnostic snapshots; no IO, clocks, handles or transport authority.
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub struct Snapshot{pub all:Option<[u32;4]>,pub profile:Option<[u32;4]>,pub ticks:Option<[u64;4]>}
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub struct QueuedWork{pub start:Option<u64>,pub end:Option<u64>,pub finished:bool,pub compatible:bool,first:Snapshot,last:Snapshot}
impl QueuedWork{
 pub fn begin(start:Option<u64>,first:Snapshot,compatible:bool)->Self{Self{start,first,compatible,..Self::default()}}
 pub fn finish(&mut self,end:Option<u64>,last:Snapshot,compatible:bool){if self.finished{return;}self.end=end;self.last=last;self.compatible&=compatible;self.finished=true;}
 fn delta(&self,a:Option<[u32;4]>,b:Option<[u32;4]>)->Option<[u32;4]>{if !self.finished{return None;}let(a,b)=a.zip(b)?;let mut r=[0;4];for i in 0..4{if a[i]==u32::MAX||b[i]==u32::MAX{return None;}r[i]=b[i].checked_sub(a[i])?;}let total=r.into_iter().try_fold(0u32,u32::checked_add)?;if total==u32::MAX{return None;}Some(r)}
 pub fn calls(&self)->Option<[u32;4]>{self.delta(self.first.all,self.last.all)}
 pub fn profile_calls(&self)->Option<[u32;4]>{self.delta(self.first.profile,self.last.profile)}
 pub fn gap(&self)->Option<[u32;4]>{self.delta(self.profile_calls(),self.calls())}
 pub fn covered(&self)->bool{self.calls().zip(self.profile_calls()).is_some_and(|(a,b)|a==b)}
 pub fn times(&self)->Option<[u64;4]>{if !self.compatible||!self.covered(){return None;}let(start,end)=self.start.zip(self.end)?;if start==u64::MAX||end==u64::MAX{return None;}let elapsed=end.checked_sub(start)?;let(a,b)=self.first.ticks.zip(self.last.ticks)?;let mut r=[0;4];for i in 0..4{if a[i]==u64::MAX||b[i]==u64::MAX{return None;}r[i]=b[i].checked_sub(a[i])?;}let total=r.into_iter().try_fold(0u64,u64::checked_add)?;if total>elapsed{return None;}Some(r)}
 pub fn summary(&self)->Option<[u64;3]>{let times=self.times()?;let elapsed=self.end?.checked_sub(self.start?)?;let checked=times.into_iter().try_fold(0u64,u64::checked_add)?;Some([elapsed,checked,elapsed.checked_sub(checked)?])}
}
const _:()=assert!(core::mem::size_of::<QueuedWork>()<=256);
#[cfg(test)]#[path="../../tests/sunfish_elf_queued_work_cases.rs"]mod tests;
/* ELF_QUEUED_WORK_END */
