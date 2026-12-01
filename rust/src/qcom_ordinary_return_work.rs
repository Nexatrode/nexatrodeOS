//! Independent optional CPU operation counts; no authority, I/O or clocks.
pub fn call_delta(a:Option<[u32;4]>,b:Option<[u32;4]>)->Option<[u32;4]>{let(a,b)=(a?,b?);let mut d=[0;4];for k in 0..4{if a[k]==u32::MAX||b[k]==u32::MAX{return None;}d[k]=b[k].checked_sub(a[k])?;}Some(d)}
pub fn aggregate_calls(values:impl IntoIterator<Item=Option<[u32;4]>>)->(Option<[u32;4]>,u32){let(mut sum,mut valid,mut overflow)=([0u32;4],0u32,false);for d in values.into_iter().flatten(){valid+=1;for k in 0..4{match sum[k].checked_add(d[k]){Some(n)if n!=u32::MAX=>sum[k]=n,_=>overflow=true}}}(if valid!=0&&!overflow{Some(sum)}else{None},valid)}
#[cfg(feature="sunfish-ordinary-return-work")]
impl super::OrdinaryRecord{
 pub fn all_calls(&self,p:usize)->Option<[u32;4]>{if self.ordinal==u32::MAX{return None;}match p{0 if self.flags&1!=0=>call_delta(self.work[0],self.work[1]),1 if self.flags&4!=0=>call_delta(self.work[1],self.work[2]),2 if self.flags&14==14&&self.flags&16==0=>call_delta(self.work[2],self.work[3]),_=>None}}
}
#[cfg(feature="sunfish-ordinary-return-work")]
impl super::OrdinaryRx{pub fn all_call_totals(&self,p:usize)->(Option<[u32;4]>,u32){aggregate_calls(self.records.iter().flatten().map(|r|r.all_calls(p)))}}
