//! Partition existing elapsed observations; this module performs no device I/O.
use super::WindowTiming;
impl WindowTiming {
    pub fn record(&mut self,category:usize,ticks:u64){self.record_operation(category,None,ticks);}
    pub fn record_operation(&mut self,category:usize,detail:Option<usize>,ticks:u64){
        if !self.enabled{return;}
        if category>=4{self.invalid=true;return;}
        self.total[category]=self.total[category].saturating_add(ticks);
        self.operation_calls[category]=self.operation_calls[category].saturating_add(1);
        if category==3{
            let k=detail.filter(|i|*i<6).unwrap_or(6);
            self.operations[k]=self.operations[k].saturating_add(ticks);
            self.operation_calls[4+k]=self.operation_calls[4+k].saturating_add(1);
        }
    }
    pub fn snapshot(&self)->Option<[u64;12]>{
        if !self.seen||self.invalid{return None;}
        let mut v=[0;12];v[..4].copy_from_slice(&self.total);v[4..11].copy_from_slice(&self.operations);Some(v)
    }
    pub fn completed_operation_calls(&self)->Option<[u32;11]>{
        (self.seen&&!self.enabled&&!self.invalid
          &&!self.total.contains(&u64::MAX)&&!self.operations.contains(&u64::MAX)
          &&!self.operation_calls.contains(&u32::MAX)).then_some(self.operation_calls)
    }
}
#[cfg(test)]mod tests{
 use super::*;
 #[test]fn operation_partition_and_counts_share_one_window(){
  let mut w=WindowTiming::default();w.record_operation(3,Some(0),99);assert_eq!(w.snapshot(),None);assert_eq!(w.completed_operation_calls(),None);
  w.begin();for i in 0..3{w.record_operation(i,None,10+i as u64);}for i in 0..7{w.record_operation(3,Some(i),20+i as u64);}w.record_operation(3,None,7);
  assert_eq!(w.completed_operation_calls(),None);w.finish();let v=w.snapshot().unwrap();assert_eq!(&v[..4],&[10,11,12,168]);assert_eq!(&v[4..11],&[20,21,22,23,24,25,33]);assert_eq!(v[3],v[4..11].iter().sum());assert_eq!(w.completed_operation_calls(),Some([1,1,1,8,1,1,1,1,1,1,2]));
  w.record_operation(3,Some(0),999);assert_eq!(w.snapshot(),Some(v));w.begin();assert_eq!(w.snapshot(),Some([0;12]));w.finish();assert_eq!(w.completed_operation_calls(),Some([0;11]));
 }
 #[test]fn malformed_and_saturated_measurements_remain_unknown(){
  let mut w=WindowTiming::default();w.begin();w.record_operation(4,None,1);w.finish();assert_eq!(w.snapshot(),None);assert_eq!(w.completed_operation_calls(),None);
  w.begin();w.record_operation(3,Some(1),u64::MAX);w.record_operation(3,Some(1),1);w.finish();assert_eq!(w.snapshot().unwrap()[3],u64::MAX);assert_eq!(w.completed_operation_calls(),None);
  w.begin();w.operation_calls[0]=u32::MAX;w.record_operation(0,None,1);w.finish();assert_eq!(w.completed_operation_calls(),None);assert_eq!(w.operation_calls[0],u32::MAX);
  w.begin();w.finish();assert_eq!(w.completed_operation_calls(),Some([0;11]));
 }
}
