/* ELF_RETRY_WORK_BEGIN */
//! Passive counters at existing boundaries. These values carry no IO authority.
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub struct Counters{pub all:Option<[u32;4]>,pub profile:Option<[u32;4]>}
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub struct Attempt{pub sequence:u32,pub at:Option<u64>,pub reason:u8,pub gates:u16,pub calls:Option<[u32;4]>,pub checked:Option<u64>}
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct Revalidation{pub groups:u32,pub failed:u32,pub all:Option<[u32;4]>,pub profile:Option<[u32;4]>,pub first_site:Option<[u32;2]>,pub last_site:Option<[u32;2]>}
impl Default for Revalidation{fn default()->Self{Self{groups:0,failed:0,all:Some([0;4]),profile:Some([0;4]),first_site:None,last_site:None}}}
fn valid(v:[u32;4])->Option<[u32;4]>{if v.contains(&u32::MAX)||v.into_iter().try_fold(0u32,u32::checked_add)?==u32::MAX{return None;}Some(v)}
fn delta(a:Option<[u32;4]>,b:Option<[u32;4]>)->Option<[u32;4]>{let(a,b)=(valid(a?)?,valid(b?)?);let mut d=[0;4];for i in 0..4{d[i]=b[i].checked_sub(a[i])?;}valid(d)}
fn add(a:Option<[u32;4]>,b:Option<[u32;4]>)->Option<[u32;4]>{let(a,b)=(a?,b?);let mut d=[0;4];for i in 0..4{d[i]=a[i].checked_add(b[i])?;}valid(d)}
impl Revalidation{pub fn gap(&self)->Option<[u32;4]>{delta(self.profile,self.all)}}
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub struct RetryWork{pub rows:[Option<Attempt>;8],pub count:u32,pub omitted:u32,pub finished:bool,pub revalidation:[Revalidation;2]}
impl RetryWork{
 pub fn record(&mut self,a:Attempt){if self.finished||a.sequence==0||a.sequence==u32::MAX||self.rows.iter().rev().flatten().next().is_some_and(|r|r.sequence>=a.sequence){return;}let i=self.count as usize;if i<8{self.rows[i]=Some(a);}else{self.rows.copy_within(5..8,4);self.rows[7]=Some(a);self.omitted=self.omitted.saturating_add(1);}self.count=self.count.saturating_add(1);self.finished=a.reason==0;}
 pub fn delta(&self,i:usize,timed_valid:bool)->Option<([u32;4],Option<u64>)>{let r=self.rows.get(i).copied().flatten()?;let previous=if i==0{None}else{Some(self.rows[i-1]?)};let c=delta(previous.map_or(Some([0;4]),|r|r.calls),r.calls)?;let t=if timed_valid{previous.map_or(Some(0),|r|r.checked).zip(r.checked).and_then(|(a,b)|(a!=u64::MAX&&b!=u64::MAX).then(||b.checked_sub(a)).flatten())}else{None};Some((c,t))}
 pub fn revalidate(&mut self,stage:usize,before:Counters,after:Counters,site:[u32;2],failed:bool){let Some(r)=self.revalidation.get_mut(stage)else{return;};r.groups=r.groups.saturating_add(1);r.failed=r.failed.saturating_add(u32::from(failed));r.first_site.get_or_insert(site);r.last_site=Some(site);r.all=add(r.all,delta(before.all,after.all));r.profile=add(r.profile,delta(before.profile,after.profile));}
}
const _:()=assert!(core::mem::size_of::<RetryWork>()<=1024);
#[cfg(test)]#[path="../../tests/sunfish_elf_retry_work_cases.rs"]mod tests;
/* ELF_RETRY_WORK_END */
