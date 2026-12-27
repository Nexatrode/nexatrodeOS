"""Reader inlining changes only compiler attributes; preserve complete snapshot ledgers."""
from pathlib import Path
import hashlib,json,os,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_smp2p_snapshot64_test as base
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
class Inline(unittest.TestCase):
 compile_run=base.Snapshot64.compile_run
 def capture(self,method):
  result={}
  def take(_self,code,name,flags,test=False):result.update(code=code,flags=flags);raise Captured()
  with patch.object(base.Snapshot64,'compile_run',take),self.assertRaises(Captured):getattr(base.Snapshot64(method),method)()
  return result
 def test_exact_parent_and_unchanged_bodies(self):
  p=ROOT/'.wifi/releases/native-elf-smp2p-snapshot64-v1';self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'23ba7d4d7ecc84898f8ef01a8c8d1f3b48e9d9f6b6611c898926aaa276a2ed38');m=json.loads((p/'manifest.json').read_text())
  from sunfish_elf_publication_receipt_source_test import without_snapshot_inline
  for n in ['rust/Cargo.toml','rust/src/sunfish_ipa_smem_native.rs','rust/src/pixel_mpss_elf_receipt_work.rs']:
   self.assertEqual(hashlib.sha256(without_snapshot_inline((ROOT/n).read_text()).encode()).hexdigest(),m['source_inputs'][str(ROOT/n)],n)
  for n in ['rust/src/qcom_modem_status.rs','rust/src/sunfish_mpss_linux_smp2p.rs','rust/src/sunfish_mpss_linux_glink.rs','rust/src/sunfish_mpss_linux_transport_native.rs','rust/src/sunfish_smmu_native.rs','rust/src/qcom_glink_fifo.rs','rust/src/qcom_modem_owner.rs']:
   self.assertEqual(hashlib.sha256((ROOT/n).read_bytes()).hexdigest(),m['source_inputs'][str(ROOT/n)],n)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g['sunfish-snapshot64-inline'],['sunfish-smp2p-snapshot64']);self.assertNotIn('sunfish-snapshot64-inline',g.get('default',[]))
 def test_parent_inline_semantics_bounds_faults_and_smp2p(self):
  code=self.capture('test_actual_copy_native_bounds_and_smp2p_regressions')['code']
  with tempfile.TemporaryDirectory()as temp:
   root=Path(os.getenv('SUNFISH_SNAPSHOT_INLINE_CAPTURE',temp)).resolve();root.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(root)}):
    for name,flags in [('parent',[]),('inline',['--cfg','feature="sunfish-snapshot64-inline"'])]:
     out=self.compile_run(code,name,['--cfg','mpss_smp2p_tests','--cfg','feature="sunfish-smp2p-snapshot64"',*flags],True);self.assertIn('test result: ok. 34 passed; 0 failed;',out)
   self.assertEqual((root/'parent/semantic-ledger.txt').read_bytes(),(root/'inline/semantic-ledger.txt').read_bytes());self.assertEqual((root/'parent/access-count.txt').read_text(),'43 340\n');self.assertEqual((root/'inline/access-count.txt').read_text(),'43 340\n');print('2728 matching parent/inline byte/decode/read-order cases; same43reads and340-byte coverage',flush=True)
 def test_selected_physical_panel(self):
  v=self.capture('test_selected_physical_panel');self.compile_run(v['code'].replace('ELF SMP2P SNAPSHOT64','ELF SNAPSHOT64 INLINE'),'panel',v['flags']+['--cfg','feature="sunfish-smp2p-snapshot64"','--cfg','feature="sunfish-snapshot64-inline"'])
if __name__=='__main__':unittest.main()
