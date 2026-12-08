"""Recover exact parent checks; reuse existing native metadata interface only."""
from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
from sunfish_elf_prerequisite_chain_source_test import CHAIN_PATHS, without_chain
BASE='d1d8059564fffed1a4d1fe74d91e93f0393a88b9'
WORD_PATHS={'rust/Cargo.toml','rust/src/sunfish_mpss_linux_smem.rs','rust/src/pixel_mpss_registry_validation_phases.rs','tests/sunfish_mpss_linux_transport_test.rs','tests/sunfish_metadata_word_cases.rs','tests/sunfish_metadata_words_test.rs'} | CHAIN_PATHS
def without_words(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=without_chain(s)
 s=re.sub(r'/\* METADATA_WORDS_BEGIN \*/\n.*?/\* METADATA_WORDS_END \*/\n','',s,flags=re.S)
 return re.sub(r'# METADATA_WORDS_BEGIN\n.*?# METADATA_WORDS_END\n','',s,flags=re.S)
class Contract(unittest.TestCase):
 def test_exact_parent_source_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_words((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,WORD_PATHS);self.assertFalse({f for f in base-current if is_rust(f)})
 def test_native_reader_smmu_glink_boundaries_unchanged(self):
  for n in ['rust/src/sunfish_ipa_smem_native.rs','rust/src/sunfish_smmu_native.rs','rust/src/sunfish_mpss_linux_glink.rs','rust/src/sunfish_mpss_linux_smp2p.rs','rust/src/sunfish_mpss_linux_transport_native.rs','rust/src/qcom_modem_status.rs']:
   self.assertEqual((ROOT/n).read_bytes(),subprocess.check_output(['git','show',BASE+':'+n]),n)
  s=(ROOT/'rust/src/sunfish_mpss_linux_smem.rs').read_text();self.assertIn('{ m.read_le32(at) }',s);self.assertIn('#![forbid(unsafe_code)]',s)
if __name__=='__main__':unittest.main()
