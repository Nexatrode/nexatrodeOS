//! CPU-side snapshots only. Exact ELF watch owns lifetime/identity.
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub struct ElfCheckedCosts{pub arm:Option<[u64;8]>,pub arm_calls:Option<[u32;8]>,pub last:Option<[u64;8]>,pub last_calls:Option<[u32;8]>}
impl ElfCheckedCosts{
 pub(super) fn new(t:Option<[u64;12]>,n:Option<[u32;8]>)->Self{Self{arm:t.map(|t|core::array::from_fn(|i|t[i+4])),arm_calls:n,..Default::default()}}
 pub(super) fn observe(&mut self,t:Option<[u64;12]>,n:Option<[u32;8]>){self.last=t.map(|t|core::array::from_fn(|i|t[i+4]));self.last_calls=n;}
 pub fn time_delta(&self,i:usize)->Option<u64>{let(a,b)=(self.arm?.get(i).copied()?,self.last?.get(i).copied()?);if a==u64::MAX||b==u64::MAX{None}else{b.checked_sub(a)}}
 pub fn call_delta(&self,i:usize)->Option<u32>{let(a,b)=(self.arm_calls?.get(i).copied()?,self.last_calls?.get(i).copied()?);if a==u32::MAX||b==u32::MAX{None}else{b.checked_sub(a)}}
}
const _:()={assert!(core::mem::size_of::<ElfCheckedCosts>()<=256);};
