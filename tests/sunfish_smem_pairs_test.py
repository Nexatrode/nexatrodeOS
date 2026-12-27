"""Pair only consecutive metadata fields; compare the complete logical read ledger."""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_smem_halfwords_test as base
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
class Pairs(unittest.TestCase):
 compile_run=base.Halfwords.compile_run
 def capture(self,method):
  result={}
  def take(_self,code,name,flags,test=False):result.update(code=code,flags=flags);raise Captured()
  with patch.object(base.Halfwords,'compile_run',take),self.assertRaises(Captured):getattr(base.Halfwords(method),method)()
  return result
 def test_exact_parent_and_unchanged_transport(self):
  p=ROOT/'.wifi/releases/native-elf-metadata-halfwords-v1';self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'bfabc8e84309107cd60242142ada5d2252eceb7e96efb7eebbfa9d29bd05bfb8');m=json.loads((p/'manifest.json').read_text())
  from sunfish_elf_publication_receipt_source_test import without_pairs,without_snapshot64
  for n in ['rust/Cargo.toml','rust/src/qcom_modem_status.rs','rust/src/pixel_mpss_elf_receipt_work.rs']:
   self.assertEqual(hashlib.sha256(without_pairs((ROOT/n).read_text()).encode()).hexdigest(),m['source_inputs'][str(ROOT/n)],n)
  for n in ['rust/src/sunfish_ipa_smem_native.rs','rust/src/sunfish_mpss_linux_glink.rs','rust/src/sunfish_mpss_linux_smp2p.rs','rust/src/sunfish_mpss_linux_transport_native.rs','rust/src/sunfish_smmu_native.rs','rust/src/qcom_glink_fifo.rs','rust/src/qcom_modem_owner.rs']:
   self.assertEqual(hashlib.sha256(without_snapshot64((ROOT/n).read_text()).encode()).hexdigest(),m['source_inputs'][str(ROOT/n)],n)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g['sunfish-smem-metadata-pairs'],['sunfish-smem-metadata-halfwords']);self.assertNotIn('sunfish-smem-metadata-pairs',g.get('default',[]))
 def test_production_parser_parent_candidate_ledgers_and_faults(self):
  s=self.capture('test_real_directory_and_native_reader')['code'].split('#[test]fn halfwords_reduce_accesses',1)[0]
  s=s.replace('self.reads.borrow_mut().push((at,4));u32::from_le_bytes','self.reads.borrow_mut().push((at,4));assert_ne!(self.fault,Some(at),"injected word fault");u32::from_le_bytes')
  s+=r'''
fn pair_mix(hash:&mut u64,bytes:&[u8]){for b in bytes{*hash=(*hash^u64::from(*b)).wrapping_mul(1099511628211);}}
fn pair_digest(bytes:Vec<u8>,hash:&mut u64){
 let a=half_input::<true>(bytes);let result=half_scan(&a);pair_mix(hash,format!("{result:?}|{:?}",half_coverage(&a)).as_bytes());a.reads.borrow_mut().clear();let result=qcom_modem_status::allocation_directory(&a,497);pair_mix(hash,format!("{result:?}|{:?}",half_coverage(&a)).as_bytes());
}
#[test]fn pairs_every_metadata_bit_matches_parent_result_and_logical_coverage(){
 let reference=half_input::<true>(half_fixture());half_scan(&reference).unwrap();let mut fields=half_coverage(&reference);fields.sort_unstable();fields.dedup();assert!(fields.len()>100);let mut digest=14695981039346656037u64;let mut cases=0;
 pair_digest(half_fixture(),&mut digest);cases+=1;
 for at in fields{for bit in 0..8{let mut bytes=half_fixture();bytes[at]^=1<<bit;pair_digest(bytes,&mut digest);cases+=1;}}
 for shift in 1..4{let mut bytes=half_fixture();bytes.copy_within(PART..PART+0x7c000,PART+shift);word(&mut bytes,TOC+32+7*48,(PART+shift)as u32);pair_digest(bytes,&mut digest);cases+=1;}
 let out=std::path::Path::new(file!()).parent().unwrap().join("semantic-ledger.txt");std::fs::write(out,format!("{cases} {digest:016x}\n")).unwrap();
}
#[test]fn pairs_access_count_reduction_preserves_every_covered_byte(){
 let a=half_input::<true>(half_fixture());half_scan(&a).unwrap();let accesses=a.reads.borrow().len();let bytes=half_coverage(&a);assert_eq!(bytes.len(),146);let expected=if cfg!(feature="sunfish-smem-metadata-pairs"){41}else{56};assert_eq!(accesses,expected);let out=std::path::Path::new(file!()).parent().unwrap().join("access-count.txt");std::fs::write(out,format!("{accesses} {}\n",bytes.len())).unwrap();
}
#[test]fn pairs_fault_at_each_exact_physical_field_stops_without_later_access(){
 let reference=half_input::<true>(half_fixture());half_scan(&reference).unwrap();let mut fields=reference.reads.borrow().clone();fields.sort_unstable();fields.dedup();
 for(at,width)in fields{if width==1{continue;}let mut a=half_input::<true>(half_fixture());let before=a.bytes.clone();a.fault=Some(at);assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||half_scan(&a))).is_err());assert_eq!(a.reads.borrow().last(),Some(&(at,width)));assert_eq!(a.bytes,before);}
}
#[test]fn pairs_second_scan_remains_independent_and_duplicate_sensitive(){
 for at in [TOC+32+7*48+14,PART+4,PART+32+2,PART+32+8,PART+32+10]{let mut a=half_input::<true>(half_fixture());let before=half_scan(&a).unwrap();half(&mut a.bytes,at,0xffff);assert_ne!(half_scan(&a),Ok(before));}
 let mut bytes=half_fixture();half(&mut bytes,PART+32+16+8192+2,497);assert_eq!(half_scan(&half_input::<true>(bytes)),Err(qcom_modem_status::Error::Duplicate));
}
#[test]fn pairs_native_window_matches_byte_backend_at_all_partition_alignments(){
 for shift in 0..4{let mut bytes=half_fixture();bytes.copy_within(PART..PART+0x7c000,PART+shift);word(&mut bytes,TOC+32+7*48,(PART+shift)as u32);let expected=half_scan(&half_input::<true>(bytes.clone()));assert!(expected.is_ok());
 let mut memory=vec![Page([0;4096]);512];let mut lock=Box::new(Page([0;4096]));let p=memory.as_mut_ptr().cast::<u8>();unsafe{std::ptr::copy_nonoverlapping(bytes.as_ptr(),p,SIZE)};let w=unsafe{sunfish_ipa_smem_native::Window::new(p,0x86000000,p.add(PART).cast::<u32>(),0x8611d000,lock.0.as_mut_ptr().cast::<u32>(),0x01f43000)}.unwrap();assert_eq!(qcom_modem_status::allocation_directories(&w,[497,478,480,777]),expected);assert_eq!(unsafe{std::slice::from_raw_parts(p,SIZE)},bytes);assert_eq!(lock.0,[0;4096]);}
}
'''
  with tempfile.TemporaryDirectory()as temp:
   root=Path(os.getenv('SUNFISH_SMEM_PAIRS_CAPTURE',temp)).resolve();root.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(root)}):
    for name,flags in [('parent',[]),('paired',['--cfg','feature="sunfish-smem-metadata-pairs"'])]:
     out=self.compile_run(s,name,['--cfg','feature="sunfish-smem-metadata-halfwords"',*flags],True);self.assertIn('test result: ok. 18 passed; 0 failed;',out)
   self.assertEqual((root/'parent/semantic-ledger.txt').read_bytes(),(root/'paired/semantic-ledger.txt').read_bytes());self.assertEqual((root/'parent/access-count.txt').read_text(),'56 146\n');self.assertEqual((root/'paired/access-count.txt').read_text(),'41 146\n');print('Parent/candidate semantic ledgers match; metadata reads 56 -> 41 over identical146-byte coverage',flush=True)
 def test_selected_physical_panel(self):
  v=self.capture('test_selected_physical_panel');self.compile_run(v['code'].replace('ELF METADATA HALFWORDS','ELF METADATA PAIRS'),'panel',v['flags']+['--cfg','feature="sunfish-smem-metadata-pairs"'])
if __name__=='__main__':unittest.main()
