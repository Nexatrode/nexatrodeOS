//! Same bytewise native operations with optional wall-time metadata.
use super::*;
impl<G:Gate,S:Smc> Native<G,S>{
 pub(super) fn profiled_observe(&mut self)->Result<Observation,Fault>{
  let token=self.costs.begin(0,0);let result=self.gate.observe();self.costs.end(token,result.is_ok());result
 }
 pub(super) fn profiled_read(&mut self,offset:u32,out:&mut[u8])->Result<(),Fault>{
  let token=self.costs.begin(1,out.len()as u64);
  let result=(||{
        let p = self.span(offset, out.len())?;
        sync();
        for (i, byte) in out.iter_mut().enumerate() {
            *byte = unsafe { core::ptr::read_volatile(p.add(i)) };
        }
        sync();
        Ok(())
  })();self.costs.end(token,result.is_ok());result
 }
 pub(super) fn profiled_write(&mut self,offset:u32,bytes:&[u8])->Result<(),Fault>{
  let token=self.costs.begin(2,bytes.len()as u64);
  let result=(||{
        let p = self.span(offset, bytes.len())?;
        sync();
        for (i, byte) in bytes.iter().enumerate() {
            unsafe {
                core::ptr::write_volatile(p.add(i), *byte);
            }
        }
        sync();
        Ok(())
  })();self.costs.end(token,result.is_ok());result
 }
}
