//! Passive normal-decoder records. Never used for transport decisions.
use super::RegistryWireHeader;
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct ElfReceiveRecord {pub ordinal:u32,pub size:u32,pub bytes_end:Option<u64>,pub header:Option<RegistryWireHeader>,pub io:Option<[u64;4]>}
#[derive(Debug)]
pub struct ElfReceiveWork {pub records:[Option<ElfReceiveRecord>;24],pub count:u32,pub omitted:u32,pub unparsed:u32,pub unknown_samples:u32,pub bytes:Option<u64>,pub overflow:bool,pub finished:bool,pub arm_io:Option<[u64;4]>}
impl Default for ElfReceiveWork{fn default()->Self{Self{records:[None;24],count:0,omitted:0,unparsed:0,unknown_samples:0,bytes:Some(0),overflow:false,finished:false,arm_io:None}}}
impl ElfReceiveWork{
 pub(super) fn record(&mut self,header:Option<RegistryWireHeader>,size:usize,io:Option<[u64;4]>,matching:bool){
  if self.finished{return;}
  self.count=match self.count.checked_add(1){Some(n)=>n,None=>{self.overflow=true;u32::MAX}};
  self.bytes=self.bytes.and_then(|n|n.checked_add(size as u64));if self.bytes.is_none(){self.overflow=true;}
  if header.is_none(){self.unparsed=self.unparsed.saturating_add(1);}
  if header.and_then(|h|h.at).is_none(){self.unknown_samples=self.unknown_samples.saturating_add(1);}
  let r=Some(ElfReceiveRecord{ordinal:self.count,size:u32::try_from(size).unwrap_or(u32::MAX),bytes_end:self.bytes,header,io});
  if let Some(slot)=self.records.iter_mut().find(|s|s.is_none()){*slot=r;}else{self.records.copy_within(5..24,4);self.records[23]=r;self.omitted=self.omitted.saturating_add(1);}
  self.finished=matching;
 }
}
#[cfg(test)]mod tests{
 use super::*;
 fn header(n:u32)->RegistryWireHeader{RegistryWireHeader{at:Some(n as u64*10),tx:false,command:6,channel:2,parameter:n,bytes:8,qrtr:None,qmi:None,del_client:None,#[cfg(feature="sunfish-registry-tftp-wire")]tftp:None}}
 #[test]fn work_retains_all_prefix_bytes_and_matching_record_then_freezes(){let mut w=ElfReceiveWork::default();for n in 0..17{w.record(Some(header(n)),8,Some([n as u64;4]),false);}w.record(Some(header(7)),8,Some([99;4]),true);assert!(w.finished);assert_eq!((w.count,w.omitted,w.bytes),(18,0,Some(144)));let last=w.records[17].unwrap();assert_eq!((last.ordinal,last.bytes_end,last.header.unwrap().parameter),(18,Some(144),7));w.record(Some(header(88)),8,None,false);assert_eq!(w.count,18);}
 #[test]fn work_retains_first_four_and_latest_twenty_with_explicit_omissions(){let mut w=ElfReceiveWork::default();for n in 0..40{w.record(Some(header(n)),8,None,n==39);}assert_eq!((w.count,w.omitted,w.bytes),(40,16,Some(320)));let kept:std::vec::Vec<_>=w.records.iter().flatten().map(|r|r.ordinal).collect();assert_eq!(kept,(1..=4).chain(21..=40).collect::<std::vec::Vec<_>>());assert!(w.finished);}
 #[test]fn work_preserves_unknown_sample_and_saturated_byte_count(){let mut w=ElfReceiveWork::default();w.bytes=Some(u64::MAX-3);w.count=u32::MAX;w.record(None,8,None,false);assert_eq!(w.bytes,None);assert!(w.overflow);assert_eq!((w.count,w.unparsed,w.unknown_samples),(u32::MAX,1,1));w.record(Some(RegistryWireHeader{at:None,..header(1)}),8,None,true);assert_eq!((w.bytes,w.unknown_samples,w.finished),(None,2,true));}
}

const _:()={assert!(::core::mem::size_of::<ElfReceiveWork>()<=6144);};
