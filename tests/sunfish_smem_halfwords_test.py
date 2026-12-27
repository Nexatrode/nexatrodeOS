"""Aligned metadata halfwords preserve field coverage, independent scans and native bounds."""
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_elf_control_sites_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
class Halfwords(unittest.TestCase):
 def compile_run(self,code,name,flags,test=False):
  with tempfile.TemporaryDirectory()as temp:
   p=Path(os.getenv('SUNFISH_SMEM_HALFWORDS_CAPTURE',temp)).resolve()/name;p.mkdir(parents=True,exist_ok=True);f=p/'model.rs';f.write_text(code)
   args=['rustc','+nightly-2026-09-25','--edition=2024',*(['--test']if test else []),*flags,str(f),'--emit',f'link,dep-info={p/"model.d"}','-o',str(p/'model')]
   z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr[-8000:])
   deps={str(q):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted({Path(x).resolve()for x in shlex.split((p/'model.d').read_text().splitlines()[0].split(': ',1)[1])})}
   (p/'compiled-source.json').write_text(json.dumps({'args':args,'dependencies':deps,'source_sha256':hashlib.sha256(code.encode()).hexdigest(),'binary_sha256':hashlib.sha256((p/'model').read_bytes()).hexdigest()},indent=2)+'\n')
   z=subprocess.run([str(p/'model'),*(['--test-threads=1']if test else [])],capture_output=True,text=True);(p/'result.log').write_text(z.stdout+z.stderr);self.assertEqual(z.returncode,0,z.stdout+z.stderr);print(z.stdout,flush=True)
   if name=='native':
    count=subprocess.run([str(p/'model'),'halfwords_reduce_accesses_without_changing_logical_fields','--exact','--nocapture'],capture_output=True,text=True);self.assertEqual(count.returncode,0,count.stdout+count.stderr);(p/'field-access-count.log').write_text(count.stdout+count.stderr);print(count.stdout,flush=True)
   return z.stdout
 def test_exact_parent_and_scope(self):
  p=ROOT/'.wifi/releases/native-elf-caller-phases-v1';self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'7d6451b115e0afd499076b9b94c9e66be2e81fb062193f5d7d5269d26c3cda79');m=json.loads((p/'manifest.json').read_text())
  from sunfish_elf_publication_receipt_source_test import without_halfwords,without_snapshot64
  for n in ['rust/Cargo.toml','rust/src/qcom_modem_status.rs','rust/src/sunfish_ipa_smem_native.rs','rust/src/pixel_mpss_elf_receipt_work.rs']:
   self.assertEqual(hashlib.sha256(without_halfwords((ROOT/n).read_text()).encode()).hexdigest(),m['source_inputs'][str(ROOT/n)],n)
  for n in ['rust/src/sunfish_mpss_linux_glink.rs','rust/src/sunfish_mpss_linux_smp2p.rs','rust/src/sunfish_mpss_linux_transport_native.rs','rust/src/sunfish_smmu_native.rs','rust/src/qcom_glink_fifo.rs','rust/src/qcom_modem_owner.rs']:
   self.assertEqual(hashlib.sha256(without_snapshot64((ROOT/n).read_text()).encode()).hexdigest(),m['source_inputs'][str(ROOT/n)],n)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g['sunfish-smem-metadata-halfwords'],[]);self.assertNotIn('sunfish-smem-metadata-halfwords',g.get('default',[]))
 def test_real_directory_and_native_reader(self):
  s=(ROOT/'tests/sunfish_ipa_smem_test.rs').read_text();s=re.sub(r'#\[path = "([^"]+)"\]',lambda m:'#[path = '+json.dumps(str((ROOT/'tests'/m[1]).resolve()))+']',s)
  s+=r'''
struct HalfInput<const W:bool>{bytes:Vec<u8>,reads:RefCell<Vec<(usize,usize)>>,fault:Option<usize>}
impl<const W:bool> Read for HalfInput<W>{
 fn read8(&self,at:usize)->u8{self.reads.borrow_mut().push((at,1));self.bytes[at]}
 fn read_le32(&self,at:usize)->u32{if at%4==0{self.reads.borrow_mut().push((at,4));u32::from_le_bytes(self.bytes[at..at+4].try_into().unwrap())}else{u32::from_le_bytes(core::array::from_fn(|i|self.read8(at+i)))}}
 fn read_le16(&self,at:usize)->u16{if W&&at%2==0{assert!(at<=SIZE-2);self.reads.borrow_mut().push((at,2));assert_ne!(self.fault,Some(at),"injected halfword fault");u16::from_le_bytes(self.bytes[at..at+2].try_into().unwrap())}else{u16::from_le_bytes([self.read8(at),self.read8(at+1)])}}
}
fn half_input<const W:bool>(bytes:Vec<u8>)->HalfInput<W>{HalfInput{bytes,reads:RefCell::new(Vec::new()),fault:None}}
fn half_fixture()->Vec<u8>{let mut b=fixture();let mut cursor=32;
 for(id,size)in[(497u16,8192usize),(478,32),(480,4096)]{let at=PART+cursor;half(&mut b,at,0xa5a5);half(&mut b,at+2,id);word(&mut b,at+4,size as u32);half(&mut b,at+8,0);half(&mut b,at+10,0);cursor+=16+size;}
 word(&mut b,PART+12,cursor as u32);let entry=0x7c000-32;let at=PART+entry;half(&mut b,at,0xa5a5);half(&mut b,at+2,777);word(&mut b,at+4,64);half(&mut b,at+8,0);word(&mut b,PART+16,(entry-64-32)as u32);b}
fn half_scan<const W:bool>(m:&HalfInput<W>)->Result<[qcom_modem_status::Directory;4],qcom_modem_status::Error>{qcom_modem_status::allocation_directories(m,[497,478,480,777])}
fn half_coverage<const W:bool>(m:&HalfInput<W>)->Vec<usize>{m.reads.borrow().iter().flat_map(|(a,n)|*a..*a+*n).collect()}
#[test]fn halfwords_reduce_accesses_without_changing_logical_fields(){
 let a=half_input::<true>(half_fixture());let b=half_input::<false>(a.bytes.clone());let result=half_scan(&a).unwrap();assert!(result.iter().all(|d|d.item.is_some()));assert_eq!(Ok(result),half_scan(&b));assert_eq!(half_coverage(&a),half_coverage(&b));
 let halves=a.reads.borrow().iter().filter(|(_,n)|*n==2).count();assert!(halves>30);assert_eq!(b.reads.borrow().len()-a.reads.borrow().len(),halves);assert_eq!(a.reads.borrow().iter().filter(|(_,n)|*n==4).count(),b.reads.borrow().iter().filter(|(_,n)|*n==4).count());println!("halfword reads {halves}, accesses {} -> {}, identical logical byte coverage",b.reads.borrow().len(),a.reads.borrow().len());
}
#[test]fn halfwords_every_field_bit_preserves_decode_rejection_and_stop_order(){
 let reference=half_input::<true>(half_fixture());half_scan(&reference).unwrap();let mut fields:Vec<_>=reference.reads.borrow().iter().filter(|(_,n)|*n==2).map(|(a,_)|*a).collect();fields.sort_unstable();fields.dedup();assert!(fields.len()>30);
 for at in fields{for bit in 0..16{let mut bytes=half_fixture();bytes[at+bit/8]^=1<<(bit%8);let a=half_input::<true>(bytes.clone());let b=half_input::<false>(bytes);assert_eq!(half_scan(&a),half_scan(&b),"field{at:x}bit{bit}");assert_eq!(half_coverage(&a),half_coverage(&b));}}
}
#[test]fn halfwords_access_fault_stops_at_each_exact_field(){
 let reference=half_input::<true>(half_fixture());half_scan(&reference).unwrap();let fields:Vec<_>=reference.reads.borrow().iter().filter(|(_,n)|*n==2).map(|(a,_)|*a).collect();
 for at in fields{let mut a=half_input::<true>(half_fixture());let before=a.bytes.clone();a.fault=Some(at);assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||half_scan(&a))).is_err());assert_eq!(a.reads.borrow().last(),Some(&(at,2)));assert_eq!(a.bytes,before);}
}
#[test]fn halfwords_independent_scan_observes_changed_headers_and_duplicates(){
 for at in [TOC+32+7*48+14,PART+4,PART+32+2,PART+32+8,PART+32+10]{let mut a=half_input::<true>(half_fixture());let before=half_scan(&a).unwrap();half(&mut a.bytes,at,0xffff);let after=half_scan(&a);assert_ne!(after,Ok(before),"second scan must not reuse first field{at:x}");}
 let mut bytes=half_fixture();let second=PART+32+16+8192;half(&mut bytes,second+2,497);assert_eq!(half_scan(&half_input::<true>(bytes)),Err(qcom_modem_status::Error::Duplicate));
}
#[test]fn halfwords_native_all_offsets_bounds_and_default_fallback(){
 let mut memory=vec![Page([0;4096]);512];let mut lock=Box::new(Page([0;4096]));let base=memory.as_mut_ptr().cast::<u8>();let bytes=unsafe{std::slice::from_raw_parts_mut(base,SIZE)};for(at,b)in bytes.iter_mut().enumerate(){*b=(at%251)as u8;}let before=bytes.to_vec();
 let window=unsafe{sunfish_ipa_smem_native::Window::new(base,0x86000000,base.add(PART).cast::<u32>(),0x8611d000,lock.0.as_mut_ptr().cast::<u32>(),0x01f43000)}.unwrap();
 for at in 0..SIZE-1{assert_eq!(window.read_le16(at),u16::from_le_bytes([before[at],before[at+1]]));}
 for at in [SIZE-1,SIZE,usize::MAX]{assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||window.read_le16(at))).is_err());}
 assert_eq!(unsafe{std::slice::from_raw_parts(base,SIZE)},before);assert_eq!(lock.0,[0;4096]);
 struct ByteOnly(RefCell<Vec<usize>>);impl Read for ByteOnly{fn read8(&self,at:usize)->u8{self.0.borrow_mut().push(at);[0x12,0x34,0x56][at]}}
 let d=ByteOnly(RefCell::new(vec![]));assert_eq!(d.read_le16(0),0x3412);assert_eq!(d.read_le16(1),0x5634);assert_eq!(*d.0.borrow(),[0,1,1,2]);
}
'''
  out=self.compile_run(s,'native',['--cfg','feature="sunfish-smem-metadata-halfwords"'],True);self.assertIn('test result: ok. 18 passed; 0 failed;',out)
 def test_selected_physical_panel(self):
  cap={}
  def capture(args,**kw):
   f=next(Path(a)for a in args if str(a).endswith('/panel.rs'));cap.update(args=args,code=f.read_text(),root=f.parent);raise Captured()
  with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):base.ControlSites('test_ranked_control_sites').test_ranked_control_sites()
  code=cap['code'].replace('ELF CALLER PHASES','ELF METADATA HALFWORDS').replace('for row in 14..26{primary','for row in 13..26{primary')
  # Retain every inherited selected feature, but not temporary input/output paths.
  flags=[a for i,a in enumerate(cap['args'])if i>0 and cap['args'][i-1]=='--cfg'];flags=[a for f in flags for a in ['--cfg',f]]+['--cfg','feature="sunfish-smem-metadata-halfwords"']
  self.compile_run(code,'panel',flags)
if __name__=='__main__':unittest.main()
