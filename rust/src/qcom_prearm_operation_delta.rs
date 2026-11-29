//! Pure projection of the exact retained queue-to-arm observations.
use super::RegistryPrearmIo;
impl RegistryPrearmIo{
 pub fn operation_delta(&self)->Option<[u64;7]>{
  let a=self.queued?;let b=self.arm?;let mut out=[0;7];
  for i in 0..7{let k=4+i;if a[k]==u64::MAX||b[k]==u64::MAX{return None;}out[i]=b[k].checked_sub(a[k])?;}Some(out)
 }
}
#[cfg(test)]mod tests{
 use super::*;
 #[test]fn operation_delta_requires_both_valid_monotonic_snapshots(){
  let mut t=RegistryPrearmIo::default();assert_eq!(t.operation_delta(),None);t.queued=Some([1;12]);assert_eq!(t.operation_delta(),None);t.arm=Some([3;12]);assert_eq!(t.operation_delta(),Some([2;7]));t.arm.as_mut().unwrap()[7]=0;assert_eq!(t.operation_delta(),None);t.arm.as_mut().unwrap()[7]=u64::MAX;assert_eq!(t.operation_delta(),None);t.arm=Some([3;12]);t.queued.as_mut().unwrap()[4]=u64::MAX;assert_eq!(t.operation_delta(),None);
 }
}
