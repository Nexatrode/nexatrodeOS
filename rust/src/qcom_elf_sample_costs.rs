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
