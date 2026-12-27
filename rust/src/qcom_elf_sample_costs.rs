//! Passive counter attribution; never transport authority.
#![forbid(unsafe_code)]
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]
pub struct ElfSampleCounters{pub ticks:Option<[u64;3]>,pub calls:Option<[u32;3]>}
impl ElfSampleCounters{
 pub fn from_native(t:Option<[u64;12]>,n:Option<[u32;4]>)->Self{Self{ticks:t.map(|a|[a[0],a[1],a[3]]),calls:n.map(|a|[a[0],a[1],a[3]])}}
}
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct ElfSampleBin{pub site:[u32;2],pub attempts:u32,pub failures:u32,pub ticks:[u64;3],pub calls:[u32;3],pub flags:u16,
 // A private nonzero storage tag lets Option reuse padding instead of adding
 // a discriminant word to every fixed dictionary slot. No transport meaning.
 _present: ::core::num::NonZeroU8}
impl Default for ElfSampleBin{fn default()->Self{Self{site:[0;2],attempts:0,failures:0,ticks:[0;3],calls:[0;3],flags:0,_present: ::core::num::NonZeroU8::MIN}}}
impl ElfSampleBin{
 pub fn total_ticks(&self)->Option<u64>{self.ticks.iter().try_fold(0u64,|n,v|if *v==u64::MAX{None}else{n.checked_add(*v).filter(|v|*v!=u64::MAX)})}
}
#[derive(Clone,Debug,Default,Eq,PartialEq)]
pub struct ElfSampleCosts{/* PEER_SNAPSHOT_BEGIN */
 #[cfg(feature="sunfish-tftp-peer-snapshot-skip")]pub peer_snapshot:[u32;4],
/* PEER_SNAPSHOT_END */
pub entries:[Option<ElfSampleBin>;32],pub other:ElfSampleBin,pub count:u32,pub failures:u32,pub pending:Option<usize>,pub invalid:bool,pub overflow:bool}
fn increment(n:&mut u32)->bool{match n.checked_add(1){Some(next)=>{*n=next;next==u32::MAX},None=>true}}
impl ElfSampleCosts{
/* PEER_SNAPSHOT_BEGIN */
 #[cfg(feature="sunfish-tftp-peer-snapshot-skip")]
 pub fn record_peer_snapshot(&mut self,index:usize){if let Some(n)=self.peer_snapshot.get_mut(index){self.overflow|=increment(n);}else{self.invalid=true;}}
/* PEER_SNAPSHOT_END */
 pub fn begin(&mut self,site:Option<[u32;2]>)->Option<usize>{
  if self.pending.is_some(){self.invalid=true;return None;}
  let index=if let Some(site)=site.filter(|s|s[1]!=0){
   if let Some(i)=self.entries.iter().position(|b|b.is_some_and(|b|b.site==site)){i}
   else if let Some(i)=self.entries.iter().position(Option::is_none){self.entries[i]=Some(ElfSampleBin{site,..Default::default()});i}else{32}
  }else{32};
  self.overflow|=increment(&mut self.count);
  let b=if index==32{&mut self.other}else{self.entries[index].as_mut().unwrap()};
  if increment(&mut b.attempts){b.flags|=0x40;self.overflow=true;}
  self.pending=Some(index);Some(index)
 }
 pub fn end(&mut self,index:usize,before:ElfSampleCounters,after:ElfSampleCounters,failed:bool){
  if self.pending!=Some(index){self.invalid=true;return;}
  let bin=if index==32{Some(&mut self.other)}else{self.entries.get_mut(index).and_then(Option::as_mut)};
  let Some(b)=bin else{self.invalid=true;return;};self.pending=None;
  if failed{self.overflow|=increment(&mut self.failures);if increment(&mut b.failures){b.flags|=0x40;self.overflow=true;}}
  for i in 0..3{
   let pair=before.ticks.zip(after.ticks).map(|(a,z)|(a[i],z[i]));
   let delta=pair.and_then(|(a,z)|(a!=u64::MAX&&z!=u64::MAX).then(||z.checked_sub(a)).flatten());
   if pair.is_some_and(|(a,z)|a!=u64::MAX&&z!=u64::MAX&&z<a){b.flags|=0x80;}
   if delta.is_some_and(|n|b.ticks[i]!=u64::MAX&&b.ticks[i].checked_add(n).is_none_or(|v|v==u64::MAX)){b.flags|=0x40;self.overflow=true;}
   if let Some(v)=delta.and_then(|n|b.ticks[i].checked_add(n)).filter(|v|*v!=u64::MAX){b.ticks[i]=v;}
   else{b.ticks[i]=u64::MAX;b.flags|=1<<i;}
   let pair=before.calls.zip(after.calls).map(|(a,z)|(a[i],z[i]));
   let delta=pair.and_then(|(a,z)|(a!=u32::MAX&&z!=u32::MAX).then(||z.checked_sub(a)).flatten());
   if pair.is_some_and(|(a,z)|a!=u32::MAX&&z!=u32::MAX&&z<a){b.flags|=0x80;}
   if delta.is_some_and(|n|b.calls[i]!=u32::MAX&&b.calls[i].checked_add(n).is_none_or(|v|v==u32::MAX)){b.flags|=0x40;self.overflow=true;}
   if let Some(v)=delta.and_then(|n|b.calls[i].checked_add(n)).filter(|v|*v!=u32::MAX){b.calls[i]=v;}
   else{b.calls[i]=u32::MAX;b.flags|=1<<(i+3);}
  }
 }
}

const _:()={assert!(::core::mem::size_of::<ElfSampleCosts>()<=2048);};
/* ELF_CONTROL_SITES_BEGIN */
#[cfg(feature="sunfish-elf-control-sites")]
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub struct ElfControlSite {pub site:[u32;2],pub detail:u8,pub calls:u32,pub failures:u32,pub ticks:u64,pub spans:Option<[u64;3]>,pub bad:bool}
#[cfg(feature="sunfish-elf-control-sites")]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct ElfControlSites {pub entries:[Option<ElfControlSite>;48],pub calls:u32,pub failures:u32,pub omitted:u32,pub ticks:u64,pub spans:Option<[u64;3]>,pub seen:bool,pub finished:bool,pub bad:bool}
#[cfg(feature="sunfish-elf-control-sites")]
impl Default for ElfControlSites{fn default()->Self{Self{entries:[None;48],calls:0,failures:0,omitted:0,ticks:0,spans:Some([0;3]),seen:false,finished:false,bad:false}}}
#[cfg(feature="sunfish-elf-control-sites")]
impl ElfControlSites {
 pub fn begin(&mut self){*self=Self{seen:true,..Default::default()};}
 pub fn active(&self)->bool{self.seen&&!self.finished}
 pub fn finish(&mut self){if self.seen{self.finished=true;}}
 pub fn record(&mut self,site:[u32;2],detail:Option<usize>,ticks:Option<u64>,failed:bool){self.record_with_spans(site,detail,ticks,failed,None);}
 /// Reuse measured category deltas; missing/overflowing spans never authorize work.
 pub fn record_with_spans(&mut self,site:[u32;2],detail:Option<usize>,ticks:Option<u64>,failed:bool,spans:Option<[u64;3]>){
  if !self.active(){return;}
  let add=|a:u32,b:u32|a.checked_add(b).filter(|v|*v!=u32::MAX);
  self.calls=add(self.calls,1).unwrap_or_else(||{self.bad=true;u32::MAX});
  if failed{self.failures=add(self.failures,1).unwrap_or_else(||{self.bad=true;u32::MAX});}
  let ticks=ticks.filter(|v|*v!=u64::MAX);
  let spans=spans.filter(|v|!failed&&v.iter().all(|t|*t!=u64::MAX)&&v.iter().copied().try_fold(0u64,u64::checked_add).zip(ticks).is_some_and(|(s,t)|s<=t));
  let merge=|a:Option<[u64;3]>,b:Option<[u64;3]>|{let(a,b)=(a?,b?);Some([a[0].checked_add(b[0])?,a[1].checked_add(b[1])?,a[2].checked_add(b[2])?])};
  self.spans=merge(self.spans,spans);
  self.ticks=ticks.and_then(|v|self.ticks.checked_add(v)).filter(|v|*v!=u64::MAX).unwrap_or_else(||{self.bad=true;u64::MAX});
  let detail=detail.filter(|v|*v<6).map(|v|v as u8);
  if site[1]==0||detail.is_none(){self.bad=true;}
  let detail=detail.unwrap_or(u8::MAX);
  let index=self.entries.iter().position(|v|v.is_some_and(|v|v.site==site&&v.detail==detail))
   .or_else(||self.entries.iter().position(Option::is_none));
  let Some(index)=index else{self.omitted=add(self.omitted,1).unwrap_or_else(||{self.bad=true;u32::MAX});return;};
  let value=self.entries[index].get_or_insert(ElfControlSite{site,detail,spans:Some([0;3]),..Default::default()});
  value.calls=add(value.calls,1).unwrap_or_else(||{value.bad=true;u32::MAX});
  if failed{value.failures=add(value.failures,1).unwrap_or_else(||{value.bad=true;u32::MAX});}
  value.ticks=ticks.and_then(|v|value.ticks.checked_add(v)).filter(|v|*v!=u64::MAX).unwrap_or_else(||{value.bad=true;u64::MAX});
  value.spans=merge(value.spans,spans);
  value.bad|=site[1]==0||detail==u8::MAX;self.bad|=value.bad;
 }
}
#[cfg(feature="sunfish-elf-control-sites")]
const _:()=assert!(::core::mem::size_of::<ElfControlSites>()<=4096);
#[cfg(all(test,feature="sunfish-elf-control-sites"))]
mod control_site_tests {
 use super::*;
 #[test]fn elf_control_sites_keep_detail_identity_and_freeze(){let mut s=ElfControlSites::default();s.record([1,2],Some(4),Some(7),false);assert_eq!(s,Default::default());s.begin();s.record_with_spans([1,2],Some(4),Some(7),false,Some([1,2,3]));s.record_with_spans([1,2],Some(5),Some(11),false,Some([2,3,4]));s.record_with_spans([1,2],Some(4),Some(13),false,Some([3,4,5]));s.finish();assert_eq!((s.calls,s.ticks,s.failures,s.omitted),(3,31,0,0));assert_eq!(s.entries[0].unwrap().ticks,20);assert_eq!(s.spans,Some([6,9,12]));assert_eq!(s.entries[0].unwrap().spans,Some([4,6,8]));assert_eq!(s.entries[1].unwrap().detail,5);let old=s;s.record([1,2],Some(4),Some(1),true);assert_eq!(s,old);s.begin();assert_eq!(s.calls,0);assert!(s.entries.iter().all(Option::is_none));}
 #[test]fn elf_control_sites_bound_dictionary_without_losing_global_totals(){let mut s=ElfControlSites::default();s.begin();for i in 1..=54{s.record_with_spans([1,i],Some(4),Some(i as u64),false,Some([0,i as u64,0]));}assert_eq!((s.calls,s.omitted,s.ticks),(54,6,1485));assert_eq!(s.entries.iter().flatten().count(),48);assert_eq!(s.entries[47].unwrap().site,[1,48]);assert_eq!(s.spans,Some([0,1485,0]));assert!(!s.bad);}
 #[test]fn elf_control_sites_reject_unknown_clocks_overflow_and_bad_sites(){for parts in [None,Some([1,2,4]),Some([u64::MAX,0,0])]{let mut s=ElfControlSites::default();s.begin();s.record_with_spans([1,2],Some(4),Some(3),false,parts);assert_eq!(s.spans,None);assert_eq!(s.entries[0].unwrap().spans,None);assert!(!s.bad);}for mode in 0..5{let mut s=ElfControlSites::default();s.begin();if mode==0{s.calls=u32::MAX-1;}if mode==1{s.ticks=u64::MAX-1;}s.record([1,if mode==4{0}else{2}],if mode==3{None}else{Some(4)},if mode==2{None}else{Some(3)},true);assert!(s.bad);assert!(s.failures>0);s.finish();assert!(s.finished);}}
}
/* ELF_CONTROL_SITES_END */
