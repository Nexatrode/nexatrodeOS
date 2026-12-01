//! Bounded CPU-only attribution; no clock, I/O or authority.
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]pub struct ReturnSampleSites{pub entries:[[u32;2];32],pub len:u8,pub active:u32,pub skipped:u32,pub other:u32}
impl ReturnSampleSites{pub fn index(&mut self,site:Option<[u32;2]>)->Option<usize>{self.active=self.active.saturating_add(1);if let Some(site)=site.filter(|s|s[1]!=0){if let Some(i)=self.entries[..usize::from(self.len)].iter().position(|s|*s==site){return Some(i);}if usize::from(self.len)<self.entries.len(){let i=usize::from(self.len);self.entries[i]=site;self.len+=1;return Some(i);}}self.other=self.other.saturating_add(1);None}}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]pub struct ReturnSampleHist{pub bins:[u16;32],pub total:u32,pub other:u16,pub saturated:bool}
impl ReturnSampleHist{
 pub fn note(&mut self,index:Option<usize>){self.total=self.total.saturating_add(1);if self.total==u32::MAX{self.saturated=true;}let n=index.and_then(|i|self.bins.get_mut(i)).unwrap_or(&mut self.other);if let Some(next)=n.checked_add(1){*n=next;}else{self.saturated=true;}}
 pub fn cell(&self,i:usize)->Option<u32>{if self.saturated{return None;}self.bins.get(i).copied().map(u32::from)}
 pub fn total_count(&self)->Option<u32>{(self.total!=u32::MAX).then_some(self.total)}
 pub fn other_count(&self)->Option<u32>{(!self.saturated).then_some(u32::from(self.other))}
}
#[cfg(feature="sunfish-return-sample-callers")]
fn pending(r:&super::OrdinaryRecord)->bool{r.ordinal!=u32::MAX&&r.flags&6==6&&r.flags&24==0}
#[cfg(feature="sunfish-return-sample-callers")]
impl super::OrdinaryRx{
 pub(crate)fn record_return_sample(&mut self,site:Option<[u32;2]>,catalog:&mut ReturnSampleSites){if !self.records.iter().flatten().any(pending){catalog.skipped=catalog.skipped.saturating_add(1);return;}let index=catalog.index(site);for r in self.records.iter_mut().flatten().filter(|r|pending(r)){r.sample_calls.note(index);}}
 pub fn return_sample_selection(&self)->([Option<usize>;5],u32){let(mut out,mut total)=([None;5],0u32);for(i,r)in self.records.iter().enumerate(){if r.is_some_and(|r|r.ordinal!=u32::MAX&&r.flags&6==6&&r.flags&16==0){if total<5{out[total as usize]=Some(i);}else{out.rotate_left(1);out[4]=Some(i);}total+=1;}}(out,total)}
}
