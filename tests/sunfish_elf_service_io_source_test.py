"""Exact source inverse, bounded call site and diagnostic-only implementation."""
from pathlib import Path
import re,subprocess,tomllib,unittest
from sunfish_elf_runtime_phases_source_test import PHASE_PATHS
ROOT=Path(__file__).resolve().parents[1];BASE='00dd545375cad13545352c9d56d116976a93a1e4'
SERVICE_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_runtime.rs','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_elf_service_io.rs'}|PHASE_PATHS
def without_service(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 from sunfish_elf_runtime_phases_source_test import without_phases
 s=without_phases(s)
 s=re.sub(r'/\* SERVICE_IO_BEGIN \*/\n.*?/\* SERVICE_IO_END \*/\n','',s,flags=re.S)
 return re.sub(r'# SERVICE_IO_BEGIN\n.*?# SERVICE_IO_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_exact_parent_bytes_and_added_helper_disappears(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust'],text=True).splitlines():
   if f.endswith('.rs')or f=='rust/Cargo.toml':self.assertEqual(without_service((ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
  self.assertEqual(without_service((ROOT/'rust/src/pixel_mpss_elf_service_io.rs').read_text()),'')
 def test_closure_and_exact_scope(self):
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(graph['sunfish-elf-service-io'],['sunfish-fast-storage-rx-work'])
  self.assertEqual(set(subprocess.check_output(['git','diff','--name-only',BASE,'--','rust'],text=True).splitlines()),SERVICE_PATHS)
 def test_wrapper_replaces_only_service_owner_call_after_existing_disable(self):
  s=(ROOT/'rust/src/pixel_mpss_runtime.rs').read_text();a=s.index('    fn service_owner(');b=s.index('\n    fn ',a+1);part=s[a:b];self.assertEqual(part.count('self.service_pass_with_elf_io(state)?;'),1);self.assertLess(part.index('io.owner_timing_enable(false)'),part.index('self.service_pass_with_elf_io(state)?;'))
  a=s.index('    fn service_pass(');b=s.index('\n    fn ',a+1);body=s[a:b];self.assertNotIn('self.stage =',body);self.assertNotIn('self.stage.take()',body)
if __name__=='__main__':unittest.main()
