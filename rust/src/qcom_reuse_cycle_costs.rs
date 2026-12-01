//! Bounded CPU-counter evidence; no protocol authority, I/O or clocks.
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]pub struct CostSnapshot{/* ORDINARY_RX_BEGIN */
#[cfg(feature="sunfish-ordinary-rx-return")]pub epoch:Option<u64>,
/* ORDINARY_RX_END */
pub totals:Option<[u64;4]>,pub calls:Option<[u32;4]>}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]pub struct CostDelta{pub time:[u64;4],pub calls:[u32;4]}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]pub struct CycleRecord{pub ordinal:u32,pub points:[CostSnapshot;4],pub accepted:bool,pub consumed:bool}
#[derive(Clone,Copy,Debug,Default,Eq,PartialEq)]pub struct CycleCosts{pub total:u32,pub omitted:u32,pub records:[Option<CycleRecord>;12]}
impl CostSnapshot{
 fn delta(self,b:Self)->Option<CostDelta>{/* ORDINARY_RX_BEGIN */
#[cfg(feature="sunfish-ordinary-rx-return")]
{let epoch=self.epoch?;if epoch==u64::MAX||b.epoch!=Some(epoch){return None;}}
/* ORDINARY_RX_END */
let (a_t,b_t,a_n,b_n)=(self.totals?,b.totals?,self.calls?,b.calls?);let mut d=CostDelta::default();for i in 0..4{if a_t[i]==u64::MAX||b_t[i]==u64::MAX||a_n[i]==u32::MAX||b_n[i]==u32::MAX{return None;}d.time[i]=b_t[i].checked_sub(a_t[i])?;d.calls[i]=b_n[i].checked_sub(a_n[i])?;}Some(d)}
}
impl CycleCosts{
 pub(crate) fn record(&mut self,ordinal:u32,a:CostSnapshot,b:CostSnapshot){
  if ordinal==0||(ordinal<=self.total&&ordinal!=u32::MAX){return;}self.total=ordinal;
  let r=CycleRecord{ordinal,points:[a,b,CostSnapshot::default(),CostSnapshot::default()],..Default::default()};
  if let Some(slot)=self.records.iter_mut().find(|r|r.is_none()){*slot=Some(r);}else{self.records[4..].rotate_left(1);self.records[11]=Some(r);self.omitted=self.omitted.saturating_add(1);}
 }
 pub(crate) fn accept(&mut self,ordinal:u32,s:CostSnapshot){if ordinal==u32::MAX{return;}if let Some(r)=self.records.iter_mut().flatten().find(|r|r.ordinal==ordinal&&!r.accepted){r.accepted=true;r.points[2]=s;}}
 pub(crate) fn consume(&mut self,ordinal:u32,s:CostSnapshot){if ordinal==u32::MAX{return;}if let Some(r)=self.records.iter_mut().flatten().find(|r|r.ordinal==ordinal&&r.accepted&&!r.consumed){r.consumed=true;r.points[3]=s;}}
 pub fn phase(&self,i:usize,p:usize)->Option<CostDelta>{
  let r=self.records.get(i)?.as_ref()?;
  match p{0=>r.points[0].delta(r.points[1]),1 if r.accepted=>r.points[1].delta(r.points[2]),2 if r.consumed=>r.points[2].delta(r.points[3]),3 if r.consumed=>{let ordinal=r.ordinal.checked_add(1)?;if ordinal==u32::MAX{return None;}let next=self.records.iter().flatten().find(|n|n.ordinal==ordinal)?;r.points[3].delta(next.points[0])},_=>None}
 }
 pub fn aggregate(&self,p:usize)->(Option<CostDelta>,u32){
  let mut sum=CostDelta::default();let mut valid=0;let mut overflow=false;
  for i in 0..12{if let Some(d)=self.phase(i,p){valid+=1;for k in 0..4{match(sum.time[k].checked_add(d.time[k]),sum.calls[k].checked_add(d.calls[k])){(Some(t),Some(n))if t!=u64::MAX&&n!=u32::MAX=>{sum.time[k]=t;sum.calls[k]=n;},_=>overflow=true}}}}
  (if valid!=0&&!overflow{Some(sum)}else{None},valid)
 }
}
const _:()={assert!(::core::mem::size_of::<CycleCosts>()<=4096);};
