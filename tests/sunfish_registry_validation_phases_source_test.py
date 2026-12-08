"""Exact recovery of delivered native checks and scope-only diagnostic feature."""
from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1]
from sunfish_registry_metadata_words_source_test import WORD_PATHS, without_words
BASE='8e34ef167797c0ce461ecfbe43a5aac952b1ec00'
PHASE_PATHS={'rust/Cargo.toml','rust/src/qcom_registry_domain_costs.rs','rust/src/qcom_glink_fifo.rs','rust/src/qcom_modem_owner.rs','rust/src/sunfish_mpss_linux_transport_native.rs','rust/src/qcom_tx4_control_work.rs','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_registry_validation_phases.rs'} | WORD_PATHS
def without_phases(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=without_words(s)
 s=re.sub(r'/\* REGISTRY_PHASES_BEGIN \*/\n.*?/\* REGISTRY_PHASES_END \*/\n','',s,flags=re.S)
 return re.sub(r'# REGISTRY_PHASES_BEGIN\n.*?# REGISTRY_PHASES_END\n','',s,flags=re.S)
class Contract(unittest.TestCase):
 def test_exact_parent_source_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_phases((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,PHASE_PATHS);self.assertFalse({f for f in base-current if is_rust(f)})
 def test_native_capture_preserves_original_clock_and_only_observes(self):
  s=(ROOT/'rust/src/sunfish_mpss_linux_transport_native.rs').read_text()
  self.assertIn('let validation_clock=validation_clock.or(registry_phase_clock);',s)
  self.assertIn('registry_clocks_match(registry_phase_clock,validation_clock)',s)
  self.assertIn('self.prearm_domain.record([None;4],[None;2])',s)
  for n in ['rust/src/sunfish_smmu_native.rs','rust/src/sunfish_mpss_live_domain.rs']:
   self.assertEqual((ROOT/n).read_bytes(),subprocess.check_output(['git','show',BASE+':'+n]))
if __name__=='__main__':unittest.main()
