//! Passive pre-publication physical consumption and existing writer evidence.
use super::*;
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct ElfBetweenWriter{pub pass:u32,pub start:u64,pub end:u64,pub parameter:u32,pub command:u16,pub transaction:u16,pub kind:u8,pub flags:u8,pub result:u8}
impl ElfBetweenWriter{pub const EMPTY:Self=Self{pass:0,start:u64::MAX,end:u64::MAX,parameter:u32::MAX,command:u16::MAX,transaction:u16::MAX,kind:u8::MAX,flags:0,result:0};}
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct ElfBetweenRx{pub ordinal:u32,pub pass:u32,pub position:u32,pub head:[u32;6]}
impl ElfBetweenRx{pub const EMPTY:Self=Self{ordinal:0,pass:0,position:u32::MAX,head:[u32::MAX;6]};}
#[derive(Clone,Debug,PartialEq,Eq)]
pub struct ElfBetweenTrace{
 target:core::RequestHandle,pub writers:[ElfBetweenWriter;16],pub rx:[ElfBetweenRx;16],pub writer_count:u32,pub writer_omitted:u32,pub rx_count:u32,pub rx_omitted:u32,pub last_pass:u32,pub lost_passes:u32,pub finished:bool,pub invalidated:bool,pub failed:bool,pub overflow:bool,pub io_arm:Option<[u32;4]>,pub io_end:Option<[u32;4]>,
}
impl ElfBetweenTrace {
 fn new(target:core::RequestHandle,io_arm:Option<[u32;4]>)->Self {
  Self{target,writers:[ElfBetweenWriter::EMPTY;16],rx:[ElfBetweenRx::EMPTY;16],writer_count:0,writer_omitted:0,rx_count:0,rx_omitted:0,last_pass:0,lost_passes:0,finished:false,invalidated:false,failed:false,overflow:false,io_arm,io_end:None}
 }
 fn inc(&mut self,value:u32)->u32 {match value.checked_add(1){Some(n) if n!=u32::MAX=>n,_=>{self.overflow=true;u32::MAX}}}
 fn writer(&mut self,pass:u32,r:core::ElfWriterRecord){
  if pass<=self.last_pass{return;}
  self.lost_passes=self.lost_passes.saturating_add(pass.saturating_sub(self.last_pass).saturating_sub(1));
  if pass==u32::MAX||self.lost_passes==u32::MAX{self.overflow=true;}
  self.last_pass=pass;let n=self.writer_count as usize;
  self.writer_count=self.inc(self.writer_count);
  let at=if n<16{n}else{self.writers.copy_within(5..16,4);self.writer_omitted=self.inc(self.writer_omitted);15};
  self.writers[at]=ElfBetweenWriter{pass,start:r.start.unwrap_or(u64::MAX),end:r.end.unwrap_or(u64::MAX),parameter:r.parameter,command:r.command,transaction:r.transaction,kind:r.kind,flags:r.flags,result:r.result};
 }
 fn consumed(&mut self,position:u32,record:&[u8]){
  if self.finished||self.invalidated{return;}
  let n=self.rx_count as usize;self.rx_count=self.inc(self.rx_count);
  let at=if n<16{n}else{self.rx.copy_within(5..16,4);self.rx_omitted=self.inc(self.rx_omitted);15};
  let mut head=[u32::MAX;6];for(i,v)in head.iter_mut().enumerate(){if let Some(b)=record.get(i*4..i*4+4){*v=u32::from_le_bytes(b.try_into().unwrap());}}
  self.rx[at]=ElfBetweenRx{ordinal:self.rx_count,pass:self.last_pass,position,head};
 }
}
impl<I:Io> Adapter<I>{
 pub fn elf_between_trace(&self)->Option<&ElfBetweenTrace>{self.ring.elf_between.as_ref()}
 pub(super) fn sync_between(&mut self,failed:bool){
  let state=self.session.elf_between_state();
  if self.ring.elf_between.is_none(){if let Some((target,..))=state{self.ring.elf_between=Some(ElfBetweenTrace::new(target,self.ring.io.ordinary_return_io_calls()));}}
  let Some(t)=self.ring.elf_between.as_mut().filter(|t|!t.finished&&!t.invalidated)else{return;};
  let Some((target,pass,active,finished,last))=state else{t.invalidated=true;return;};
  if target!=t.target{t.invalidated=true;return;}
  t.failed|=failed;
  if !active{if let Some(r)=last{t.writer(pass,r);}}
  if finished{t.finished=true;t.io_end=self.ring.io.ordinary_return_io_calls();}
 }
 }
impl<I:Io> Ring<I>{
 pub(super) fn capture_between_rx(&mut self,position:u32,size:usize){
  if let Some(t)=self.elf_between.as_mut(){t.consumed(position,&self.record[..size]);}
 }
}
const _:()={assert!(::core::mem::size_of::<ElfBetweenTrace>()<=1536);};

#[cfg(test)]
mod tests {
 use super::*;
 #[test]fn between_retention_and_unknown_header_never_fabricate_records(){
  // Obtain opaque identity through the real admitted request, rather than casting it.
  let (s,_,_)=super::super::tx4_reuse_ack_tests::between_prefix_for_observer();
  let target=s.elf_between_state().unwrap().0;let mut t=ElfBetweenTrace::new(target,None);
  for n in 1..=24{t.writer(n,core::ElfWriterRecord{parameter:n,..Default::default()});t.consumed(n,&[14,0,2,0,0x45,0,0,0]);}
  assert_eq!((t.writer_count,t.writer_omitted,t.rx_count,t.rx_omitted),(24,8,24,8));
  assert_eq!(t.writers.map(|w|w.pass),[1,2,3,4,13,14,15,16,17,18,19,20,21,22,23,24]);assert_eq!(t.rx.map(|r|r.ordinal),t.writers.map(|w|w.pass));assert_eq!(t.rx[0].head,[0x2000e,0x45,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(t.writers[0].start,u64::MAX);
  t.finished=true;let saved=t.clone();t.consumed(0,&[0;8]);assert_eq!(t,saved);
  t.finished=false;t.rx_count=u32::MAX-1;t.consumed(0,&[]);assert!(t.overflow);assert_eq!(t.rx_count,u32::MAX);
 }
}
