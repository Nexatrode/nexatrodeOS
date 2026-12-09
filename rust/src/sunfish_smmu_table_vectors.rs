/* TABLE_VECTORS_BEGIN */
//! Exact bitwise comparison of four ordered16-byte Normal-NC RAM reads.
use super::PreparedPage;
use core::arch::aarch64::*;
#[inline(always)]
pub(in super::super)fn verify_pairs(expected:&PreparedPage,mut read:impl FnMut(usize)->uint64x2_t)->bool{
 for group in 0..64{
  let pair=group*4;
  let a=read(pair);let b=read(pair+1);let c=read(pair+2);let d=read(pair+3);
  if expected.zero_groups&(1u64<<group)!=0{
   // SAFETY: this module requires AArch64NEON. OR retains every live bit.
   let mismatch=unsafe{vorrq_u64(vorrq_u64(a,b),vorrq_u64(c,d))};
   if unsafe{vmaxvq_u32(vreinterpretq_u32_u64(mismatch))}!=0{return false;}
  }else{
   let at=group*8;
   if !equal(a,&expected.words,at)||!equal(b,&expected.words,at+2)
    ||!equal(c,&expected.words,at+4)||!equal(d,&expected.words,at+6){return false;}
  }
 }
 true
}
// Keep the original eight-byte expectation alignment. Extracting scalar
// halves avoids a temporary aligned vector reconstruction under strict-align.
#[inline(always)]
fn equal(value:uint64x2_t,words:&[u64;512],at:usize)->bool{
 // SAFETY: AArch64NEON is enabled and both lane indices are in0..2.
 unsafe{vgetq_lane_u64::<0>(value)==words[at]&&vgetq_lane_u64::<1>(value)==words[at+1]}
}
#[cfg(test)]
#[path="../../tests/sunfish_smmu_table_vectors_cases.rs"]mod tests;
/* TABLE_VECTORS_END */
