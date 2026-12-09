//! Committed writes inside the exact ELF receipt window. Diagnostic only.
use super::RegistryWireHeader;
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct ElfTransmitRecord{pub ordinal:u32,pub size:u32,pub header:Option<RegistryWireHeader>,pub io:Option<[u64;4]>,pub calls:Option<[u32;4]>}
#[derive(Debug,Default)]
pub struct ElfTransmitWork{/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
pub window_calls:[Option<[u32;4]>;2],
/* ELF_WINDOW_COVERAGE_END */
pub records:[Option<ElfTransmitRecord>;8],pub count:u32,pub omitted:u32,pub unparsed:u32,pub unknown_samples:u32,pub bytes:Option<u64>,pub overflow:bool,pub arm_calls:Option<[u32;4]>,pub last_rx_calls:Option<[u32;4]>}
impl ElfTransmitWork{
 pub(super) fn record(&mut self,h:Option<RegistryWireHeader>,size:usize,io:Option<[u64;4]>,calls:Option<[u32;4]>){
  self.count=match self.count.checked_add(1){Some(n)=>n,None=>{self.overflow=true;u32::MAX}};
  self.bytes=self.bytes.and_then(|n|n.checked_add(size as u64));if self.bytes.is_none(){self.overflow=true;}
  if h.is_none(){self.unparsed=self.unparsed.saturating_add(1);}
  if h.and_then(|h|h.at).is_none(){self.unknown_samples=self.unknown_samples.saturating_add(1);}
  let r=Some(ElfTransmitRecord{ordinal:self.count,size:u32::try_from(size).unwrap_or(u32::MAX),header:h,io,calls});
  if let Some(slot)=self.records.iter_mut().find(|s|s.is_none()){*slot=r;}else{self.records.copy_within(3..8,2);self.records[7]=r;self.omitted=self.omitted.saturating_add(1);}
 }
}
const _:()={assert!(::core::mem::size_of::<ElfTransmitWork>()<=2048);};
/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
impl ElfTransmitWork{
 fn delta(a:Option<[u32;4]>,b:Option<[u32;4]>)->Option<[u32;4]>{let(a,b)=a.zip(b)?;let mut out=[0;4];for i in 0..4{if a[i]==u32::MAX||b[i]==u32::MAX{return None;}out[i]=b[i].checked_sub(a[i])?;}Some(out)}
 /// Existing always-on counters, sampled at publication and exact RX_DONE only.
 pub fn window_call_delta(&self)->Option<[u32;4]>{Self::delta(self.window_calls[0],self.window_calls[1])}
 /// Diagnostic gap only. Never used to repair or manufacture coverage.
 pub fn unprofiled_call_delta(&self)->Option<[u32;4]>{Self::delta(Some(Self::delta(self.arm_calls,self.last_rx_calls)?),Some(self.window_call_delta()?))}
}
/* ELF_WINDOW_COVERAGE_END */
