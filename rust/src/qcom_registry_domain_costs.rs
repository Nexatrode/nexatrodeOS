//! Observer-only aggregate for the exact registry queue-to-arm window.
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub struct RegistryDomainCosts {
 pub phases:[u64;6],pub spans:[u64;3],pub operations:u32,pub bad:bool,pub faults:bool,
 pub seen:bool,pub finished:bool,
}
impl RegistryDomainCosts {
 pub fn begin(&mut self){*self=Self{seen:true,..Self::default()};}
 pub fn active(&self)->bool{self.seen&&!self.finished}
 pub fn finish(&mut self){if self.seen{self.finished=true;}}
 pub fn valid(&self)->bool{self.seen&&self.finished&&self.operations>0&&!self.bad&&!self.faults}
 pub fn note_fault(&mut self){if self.active(){self.faults=true;}}
 pub fn record(&mut self,bounds:[Option<u64>;4],parts:[Option<[u64;7]>;2]){
  if !self.active(){return;}
  let Some(n)=self.operations.checked_add(1)else{self.bad=true;return;};self.operations=n;
  let delta=(||{
   let [Some(a),Some(b),Some(c),Some(d)]=bounds else{return None;};
   let spans=[b.checked_sub(a)?,c.checked_sub(b)?,d.checked_sub(c)?];
   let [Some(pre),Some(post)]=parts else{return None;};
   if pre[0]<a||pre[6]>b||post[0]<c||post[6]>d{return None;}
   let mut phases=[0u64;6];for i in 0..6{phases[i]=pre[i+1].checked_sub(pre[i])?.checked_add(post[i+1].checked_sub(post[i])?)?;}
   let mut next_phases=self.phases;for i in 0..6{next_phases[i]=next_phases[i].checked_add(phases[i])?;}
   let mut next_spans=self.spans;for i in 0..3{next_spans[i]=next_spans[i].checked_add(spans[i])?;}
   // Sum checks prevent a display-time aggregate overflow as well.
   next_phases.into_iter().try_fold(0u64,u64::checked_add)?;
   next_spans.into_iter().try_fold(0u64,u64::checked_add)?;
   Some((next_phases,next_spans))
  })();
  if let Some((p,s))=delta{self.phases=p;self.spans=s;}else{self.bad=true;}
 }

}
#[cfg(test)]mod tests{
 use super::*;
 fn bounds()->[Option<u64>;4]{[10,20,23,35].map(Some)}
 fn parts()->[Option<[u64;7]>;2]{[Some([11,12,13,14,15,16,19]),Some([25,26,27,28,29,30,34])]}
 #[test]fn registry_phases_partition_and_freeze(){let mut c=RegistryDomainCosts::default();assert!(!c.valid());c.record(bounds(),parts());assert_eq!(c,RegistryDomainCosts::default());c.begin();c.record(bounds(),parts());assert!(!c.valid());c.finish();assert!(c.valid());assert_eq!(c.operations,1);assert_eq!(c.spans,[10,3,12]);assert_eq!(c.phases,[2,2,2,2,2,7]);let frozen=c;c.record(bounds(),parts());c.note_fault();c.finish();assert_eq!(c,frozen);c.begin();assert!(c.active());assert_eq!(c.operations,0);}
 #[test]fn registry_phases_missing_regression_and_outside_bounds_stay_unknown(){
  for n in 0..9 {let mut c=RegistryDomainCosts::default();c.begin();let mut b=bounds();let mut p=parts();match n{0=>b[0]=None,1=>b[1]=Some(9),2=>b[2]=Some(19),3=>p[0]=None,4=>p[1]=None,5=>p[0].as_mut().unwrap()[0]=9,6=>p[1].as_mut().unwrap()[6]=36,7=>p[0].as_mut().unwrap()[3]=12,_=>p[1].as_mut().unwrap()[0]=22};c.record(b,p);c.finish();assert!(!c.valid(),"bad case{n}");assert!(c.bad);assert_eq!(c.operations,1);}
 }
 #[test]fn registry_phases_fault_is_sticky_and_clockless_empty_is_unknown(){let mut c=RegistryDomainCosts::default();c.begin();c.note_fault();c.record(bounds(),parts());c.finish();assert!(!c.valid());assert!(c.faults);c.begin();c.finish();assert!(!c.valid());c.begin();c.record([None;4],[None;2]);c.finish();assert!(!c.valid());}
 #[test]fn registry_phases_overflow_never_wraps_to_valid(){let mut c=RegistryDomainCosts::default();c.begin();c.phases[0]=u64::MAX;c.record(bounds(),parts());c.finish();assert!(!c.valid());c.begin();c.spans[2]=u64::MAX;c.record(bounds(),parts());c.finish();assert!(!c.valid());c.begin();c.operations=u32::MAX;c.record(bounds(),parts());c.finish();assert!(!c.valid());}
 #[test]fn registry_phases_zero_duration_is_known_when_complete(){let mut c=RegistryDomainCosts::default();c.begin();c.record([Some(1);4],[Some([1;7]);2]);c.finish();assert!(c.valid());assert_eq!(c.phases,[0;6]);assert_eq!(c.spans,[0;3]);}
}

const _:()=assert!(core::mem::size_of::<RegistryDomainCosts>()<=80);
