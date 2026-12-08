/* PREPARED_REGISTERS_BEGIN */
//! Immutable install-plan selection only; never a successful live validation.
#![forbid(unsafe_code)]
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub(super) struct WriteKey {pub block:u8,pub index:usize,pub offset:u32,pub width:u8}
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub(super) struct PreparedRegisters {mask:u32}
impl PreparedRegisters {
 pub(super) const LIMIT:usize=20;
 pub(super) fn new(keys:&[Option<WriteKey>])->Option<Self>{
  if keys.len()>Self::LIMIT{return None;}
  let mut mask=0;
  for(at,key)in keys.iter().enumerate(){
   if let Some(key)=key{if !keys[at+1..].contains(&Some(*key)){mask|=1u32<<at;}}
  }
  Some(Self{mask})
 }
 pub(super) fn includes(&self,at:usize)->bool{at<Self::LIMIT&&self.mask&(1u32<<at)!=0}
}
#[cfg(test)]
#[path="../../tests/sunfish_smmu_prepared_registers_cases.rs"]mod tests;
/* PREPARED_REGISTERS_END */
