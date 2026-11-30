//! Committed writes inside the exact ELF receipt window. Diagnostic only.
use super::RegistryWireHeader;
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct ElfTransmitRecord{pub ordinal:u32,pub size:u32,pub header:Option<RegistryWireHeader>,pub io:Option<[u64;4]>,pub calls:Option<[u32;4]>}
#[derive(Debug,Default)]
pub struct ElfTransmitWork{pub records:[Option<ElfTransmitRecord>;8],pub count:u32,pub omitted:u32,pub unparsed:u32,pub unknown_samples:u32,pub bytes:Option<u64>,pub overflow:bool,pub arm_calls:Option<[u32;4]>,pub last_rx_calls:Option<[u32;4]>}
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
