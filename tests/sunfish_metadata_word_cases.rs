//! CPU-only metadata reader equivalence and fault fixtures.
use crate::{qcom_modem_status::Read,sunfish_ipa_smem as ipa,sunfish_mpss_linux_smem::{Extension,Error,Payload,Store,PART,metadata_test_read_u32 as u32_at}};
 use std::cell::RefCell;
 struct Input<const WORDS:bool>{bytes:Vec<u8>,reads:RefCell<Vec<(usize,usize)>>,panic_word:Option<usize>}
 impl<const W:bool> Read for Input<W>{
  fn read8(&self,at:usize)->u8{self.reads.borrow_mut().push((at,1));self.bytes[at]}
  fn read_le32(&self,at:usize)->u32{
   if W&&at%4==0{assert!(at<=self.bytes.len()-4);self.reads.borrow_mut().push((at,4));assert_ne!(self.panic_word,Some(at),"injected word access fault");u32::from_le_bytes(self.bytes[at..at+4].try_into().unwrap())}
   else{u32::from_le_bytes(core::array::from_fn(|i|self.read8(at+i)))}
  }
 }
 // CPU-only read-only table fixture simulates the trusted metadata mapping.
 unsafe impl<const W:bool> ipa::Io for Input<W>{
  fn barrier(&mut self){panic!("table fixture must not alter barriers");}
  fn lock_write(&mut self,_:u32){panic!("table fixture must not write locks");}
  fn lock_read(&mut self)->u32{panic!("table fixture must not access locks");}
  fn store_metadata(&mut self,_:usize,_:u32)->Result<(),ipa::StoreError>{panic!("table fixture must not store");}
 }
 struct NoPayload;
 impl Payload for NoPayload{fn guard(&mut self,_:u64)->Result<(),Error>{panic!("no guard mutation");}fn store(&mut self,_:&Store)->Result<(),Error>{panic!("no payload store");}}
 fn put(b:&mut[u8],at:usize,v:u32){b[at..at+4].copy_from_slice(&v.to_le_bytes());}
 fn fixture()->Vec<u8>{
  let mut b=vec![0;ipa::SMEM_BYTES];let t=ipa::SMEM_BYTES-4096;
  put(&mut b,t+8,11);put(&mut b,t+32,t as u32);put(&mut b,t+36,4096);put(&mut b,t+44,u32::MAX);
  let info=t+32+11*48;put(&mut b,info,u32::from_le_bytes(*b"SIII"));b[info+16..info+18].copy_from_slice(&621u16.to_le_bytes());
  for i in 1..11{if i!=7{put(&mut b,t+32+i*48,(0x1000+i*0x1000)as u32);put(&mut b,t+36+i*48,4096);}}
  b
 }
 fn input<const W:bool>(bytes:Vec<u8>)->Input<W>{Input{bytes,reads:RefCell::new(Vec::new()),panic_word:None}}
 fn expanded<const W:bool>(m:&Input<W>)->Vec<usize>{m.reads.borrow().iter().flat_map(|(at,n)|*at..*at+*n).collect()}
 #[test]fn metadata_words_helper_uses_existing_word_reader_and_unaligned_fallback(){
  let mut m=input::<true>(vec![0;ipa::SMEM_BYTES]);
  for at in [0,4,PART+32,ipa::SMEM_BYTES-4,1,PART+33]{
   m.bytes[at..at+4].copy_from_slice(&0x89abcdefu32.to_le_bytes());m.reads.borrow_mut().clear();assert_eq!(u32_at(&m,at),0x89abcdef);
   assert_eq!(m.reads.borrow().as_slice(),if at%4==0{vec![(at,4)]}else{(at..at+4).map(|i|(i,1)).collect()}.as_slice(),"aligned metadata should use one existing word access");
  }
  struct DefaultRead<'a>(&'a[u8],RefCell<Vec<usize>>);impl Read for DefaultRead<'_>{fn read8(&self,at:usize)->u8{self.1.borrow_mut().push(at);self.0[at]}}
  let d=DefaultRead(&[0,0x78,0x56,0x34,0x12,0],RefCell::new(Vec::new()));assert_eq!(u32_at(&d,1),0x12345678);assert_eq!(*d.1.borrow(),[1,2,3,4]);
 }
 #[test]fn metadata_words_table_preserves_all_field_checks_and_byte_coverage(){
  let wide=input::<true>(fixture());let scalar=input::<false>(fixture());assert_eq!(Extension::<Input<true>,NoPayload>::table(&wide),Ok(()));assert_eq!(Extension::<Input<false>,NoPayload>::table(&scalar),Ok(()));assert_eq!(expanded(&wide),expanded(&scalar));
  let words:Vec<_>=wide.reads.borrow().iter().filter(|(_,n)|*n==4).map(|(at,_)|*at).collect();assert_eq!(words.len(),22,"complete table validation must retain all22word fields");
  for at in words{for bit in 0..32{let mut b=fixture();let v=u32::from_le_bytes(b[at..at+4].try_into().unwrap())^(1u32<<bit);put(&mut b,at,v);let w=input::<true>(b.clone());let s=input::<false>(b);assert_eq!(Extension::<Input<true>,NoPayload>::table(&w),Extension::<Input<false>,NoPayload>::table(&s),"word{at:x}bit{bit}");assert_eq!(expanded(&w),expanded(&s),"failure must retain logical field read order");}}
 }
 #[test]fn metadata_words_table_word_fault_stops_without_later_access(){
  let good=input::<true>(fixture());Extension::<Input<true>,NoPayload>::table(&good).unwrap();let words:Vec<_>=good.reads.borrow().iter().filter(|(_,n)|*n==4).map(|(at,_)|*at).collect();
  assert_eq!(words.len(),22,"fault coverage must not be vacuous");
  for at in words{let mut m=input::<true>(fixture());m.panic_word=Some(at);let fault=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||Extension::<Input<true>,NoPayload>::table(&m)));assert!(fault.is_err(),"native word fault must not be skipped");assert_eq!(m.reads.borrow().last(),Some(&(at,4)));}
 }
