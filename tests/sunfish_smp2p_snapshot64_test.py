"""Complete SMP2P snapshot copy: exact bytes/order, tail, native bounds and old protocol fixtures."""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_smem_halfwords_test as base
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
class Snapshot64(unittest.TestCase):
 compile_run=base.Halfwords.compile_run
 def test_exact_parent_and_unchanged_outer_boundaries(self):
  p=ROOT/'.wifi/releases/native-elf-metadata-pairs-v1';self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'9e3cc4512705decade0ed59bc6675ea14de2ac453d35dfac94ae00ed28509e97');m=json.loads((p/'manifest.json').read_text())
  from sunfish_elf_publication_receipt_source_test import without_snapshot64
  for n in ['rust/Cargo.toml','rust/src/qcom_modem_status.rs','rust/src/sunfish_ipa_smem_native.rs','rust/src/sunfish_mpss_linux_smp2p.rs','rust/src/pixel_mpss_elf_receipt_work.rs']:
   self.assertEqual(hashlib.sha256(without_snapshot64((ROOT/n).read_text()).encode()).hexdigest(),m['source_inputs'][str(ROOT/n)],n)
  for n in ['rust/src/sunfish_mpss_linux_glink.rs','rust/src/sunfish_mpss_linux_transport_native.rs','rust/src/sunfish_smmu_native.rs','rust/src/qcom_glink_fifo.rs','rust/src/qcom_modem_owner.rs']:
   self.assertEqual(hashlib.sha256((ROOT/n).read_bytes()).hexdigest(),m['source_inputs'][str(ROOT/n)],n)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g['sunfish-smp2p-snapshot64'],[]);self.assertNotIn('sunfish-smp2p-snapshot64',g.get('default',[]))
 def test_actual_copy_native_bounds_and_smp2p_regressions(self):
  s=(ROOT/'tests/sunfish_ipa_smem_test.rs').read_text();s=re.sub(r'#\[path = "([^"]+)"\]',lambda m:'#[path = '+json.dumps(str((ROOT/'tests'/m[1]).resolve()))+']',s)
  s+=r'''
use sunfish_mpss_linux_smp2p as snap;
struct SnapInput{bytes:RefCell<Vec<u8>>,reads:RefCell<Vec<(usize,usize)>>,fault:Option<usize>,flip:std::cell::Cell<bool>,start:usize}
impl SnapInput{
 fn field(&self,at:usize,width:usize)->Vec<u8>{self.reads.borrow_mut().push((at,width));assert_ne!(self.fault,Some(at),"injected snapshot access fault");if at==self.start&&self.flip.replace(false){self.bytes.borrow_mut()[self.start+36]^=2;}self.bytes.borrow()[at..at+width].to_vec()}
}
impl Read for SnapInput{
 fn read8(&self,at:usize)->u8{self.field(at,1)[0]}
 fn read_le32(&self,at:usize)->u32{if at%4==0{u32::from_le_bytes(self.field(at,4).try_into().unwrap())}else{u32::from_le_bytes(core::array::from_fn(|i|self.read8(at+i)))}}
 #[cfg(feature="sunfish-smp2p-snapshot64")]
 fn read_le64(&self,at:usize)->u64{if at%8==0{u64::from_le_bytes(self.field(at,8).try_into().unwrap())}else{u64::from(self.read_le32(at))|(u64::from(self.read_le32(at+4))<<32)}}
}
fn snap_input(bytes:Vec<u8>,start:usize)->SnapInput{SnapInput{bytes:RefCell::new(bytes),reads:RefCell::new(vec![]),fault:None,flip:std::cell::Cell::new(false),start}}
fn snap_peer()->[u8;340]{let mut p=[0;340];word(&mut p,0,0x504d5324);word(&mut p,4,0x102);word(&mut p,8,1);word(&mut p,12,0x20010);p[20..32].copy_from_slice(b"slave-kernel");word(&mut p,36,6);p[40..43].copy_from_slice(b"ipa");word(&mut p,56,3);p}
fn snap_coverage(m:&SnapInput)->Vec<usize>{m.reads.borrow().iter().flat_map(|(a,n)|*a..*a+*n).collect()}
#[test]fn snapshot64_alignment_coverage_tail_and_canary(){
 for start in 0..16{let bytes:Vec<u8>=(0..start+340).map(|i|(i%251)as u8).collect();let m=snap_input(bytes.clone(),start);let mut guarded=[0xc5;342];snap::read_item(&m,start,(&mut guarded[1..341]).try_into().unwrap());assert_eq!(&guarded[1..341],&bytes[start..]);assert_eq!((guarded[0],guarded[341]),(0xc5,0xc5));assert_eq!(snap_coverage(&m),(start..start+340).collect::<Vec<_>>());
 let expected=if start%4!=0{340}else if cfg!(feature="sunfish-smp2p-snapshot64")&&start%8==0{43}else{85};assert_eq!(m.reads.borrow().len(),expected);assert_eq!(m.reads.borrow().last(),Some(&(if start%4==0{start+336}else{start+339},if start%4==0{4}else{1})));
 }
}
#[test]fn snapshot64_all_bits_match_parent_bytes_decode_and_logical_order(){
 let mut hash=14695981039346656037u64;let mut cases=0;
 let mut record=|p:[u8;340],start:usize|{let mut bytes=vec![0;start+340];bytes[start..].copy_from_slice(&p);let m=snap_input(bytes,start);let mut out=[0;340];snap::read_item(&m,start,&mut out);assert_eq!(out,p);let data=format!("{:?}|{:?}|{:?}",out,snap::decode(&out),snap_coverage(&m));for b in data.bytes(){hash=(hash^u64::from(b)).wrapping_mul(1099511628211);}cases+=1;};
 for start in 0..8{record(snap_peer(),start);}for bit in 0..340*8{let mut p=snap_peer();p[bit/8]^=1<<(bit%8);record(p,0);}
 assert_eq!(cases,2728);let root=std::path::Path::new(file!()).parent().unwrap();std::fs::write(root.join("semantic-ledger.txt"),format!("{cases} {hash:016x}\n")).unwrap();
 let m=snap_input(snap_peer().to_vec(),0);let mut out=[0;340];snap::read_item(&m,0,&mut out);std::fs::write(root.join("access-count.txt"),format!("{} {}\n",m.reads.borrow().len(),snap_coverage(&m).len())).unwrap();
}
#[test]fn snapshot64_each_access_fault_stops_and_keeps_output_canaries(){
 for start in [0,1,4]{let reference=snap_input(vec![0;start+340],start);snap::read_item(&reference,start,&mut[0;340]);let fields=reference.reads.borrow().clone();for(at,width)in fields{let mut m=snap_input(vec![0;start+340],start);m.fault=Some(at);let mut out=[0xc5;342];assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||snap::read_item(&m,start,(&mut out[1..341]).try_into().unwrap()))).is_err());assert_eq!(m.reads.borrow().last(),Some(&(at,width)));assert_eq!((out[0],out[341]),(0xc5,0xc5));}}
}
#[test]fn snapshot64_fresh_second_copy_and_default_word_order(){
 let m=snap_input(snap_peer().to_vec(),0);let mut a=[0;340];let mut b=[0;340];snap::read_item(&m,0,&mut a);m.flip.set(true);snap::read_item(&m,0,&mut b);assert_ne!(a,b);assert_eq!(m.reads.borrow().len(),if cfg!(feature="sunfish-smp2p-snapshot64"){86}else{170});assert_eq!(snap_coverage(&m),(0..340).chain(0..340).collect::<Vec<_>>());
 #[cfg(feature="sunfish-smp2p-snapshot64")]{struct DefaultWords(RefCell<Vec<usize>>);impl Read for DefaultWords{fn read8(&self,_:usize)->u8{panic!("word accessor expected");}fn read_le32(&self,at:usize)->u32{self.0.borrow_mut().push(at);if at==0{0x76543210}else{0xfedcba98}}}let d=DefaultWords(RefCell::new(vec![]));assert_eq!(d.read_le64(0),0xfedcba9876543210);assert_eq!(*d.0.borrow(),[0,4]);}
}
#[test]fn snapshot64_native_complete_span_all_offsets_bounds_and_no_stores(){
 let mut memory=vec![Page([0;4096]);512];let mut lock=Box::new(Page([0;4096]));let base=memory.as_mut_ptr().cast::<u8>();let bytes=unsafe{std::slice::from_raw_parts_mut(base,SIZE)};for(at,b)in bytes.iter_mut().enumerate(){*b=(at%251)as u8;}let before=bytes.to_vec();let w=unsafe{sunfish_ipa_smem_native::Window::new(base,0x86000000,base.add(PART).cast::<u32>(),0x8611d000,lock.0.as_mut_ptr().cast::<u32>(),0x01f43000)}.unwrap();
 for at in (0..16).chain([4092,4096,PART,SIZE-340]){let mut out=[0;340];snap::read_item(&w,at,&mut out);assert_eq!(&out[..],&before[at..at+340]);}
 #[cfg(feature="sunfish-smp2p-snapshot64")]{for at in 0..SIZE-7{assert_eq!(w.read_le64(at),u64::from_le_bytes(before[at..at+8].try_into().unwrap()));}for at in [SIZE-7,SIZE-1,SIZE,usize::MAX]{assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||w.read_le64(at))).is_err());}}
 assert_eq!(unsafe{std::slice::from_raw_parts(base,SIZE)},before);assert_eq!(lock.0,[0;4096]);
}
'''
  # Each misaligned span ends at its own final byte; aligned spans use one 32-bit tail.
  with tempfile.TemporaryDirectory()as temp:
   root=Path(os.getenv('SUNFISH_SNAPSHOT64_CAPTURE',temp)).resolve();root.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(root)}):
    for name,flags in [('parent',[]),('snapshot64',['--cfg','feature="sunfish-smp2p-snapshot64"'])]:
     out=self.compile_run(s,name,['--cfg','mpss_smp2p_tests',*flags],True);self.assertIn('test result: ok. 34 passed; 0 failed;',out)
   self.assertEqual((root/'parent/semantic-ledger.txt').read_bytes(),(root/'snapshot64/semantic-ledger.txt').read_bytes());self.assertEqual((root/'parent/access-count.txt').read_text(),'85 340\n');self.assertEqual((root/'snapshot64/access-count.txt').read_text(),'43 340\n');print('2728 parent/candidate snapshot ledgers match; 85 -> 43 accesses, all340bytes and exact4byte tail retained',flush=True)
 def test_selected_physical_panel(self):
  result={}
  def take(_self,code,name,flags,test=False):result.update(code=code,flags=flags);raise Captured()
  with patch.object(base.Halfwords,'compile_run',take),self.assertRaises(Captured):base.Halfwords('test_selected_physical_panel').test_selected_physical_panel()
  self.compile_run(result['code'].replace('ELF METADATA HALFWORDS','ELF SMP2P SNAPSHOT64'),'panel',result['flags']+['--cfg','feature="sunfish-smp2p-snapshot64"'])
if __name__=='__main__':unittest.main()
