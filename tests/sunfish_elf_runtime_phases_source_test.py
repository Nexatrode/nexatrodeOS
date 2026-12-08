"""Default-off inverse and the two outer call sites remain exact."""
from pathlib import Path
import re,subprocess,tomllib,unittest
from sunfish_elf_queue_phases_source_test import QUEUE_PATHS
ROOT=Path(__file__).resolve().parents[1];BASE='bd6716c21d10aa59e9d5be6073152046963b6caf'
PHASE_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_runtime.rs','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_elf_runtime_phases.rs','rust/src/pixel_mpss_elf_phase_ledger.rs'}|QUEUE_PATHS
def without_phases(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 from sunfish_elf_queue_phases_source_test import without_queue
 s=without_queue(s)
 s=re.sub(r'/\* ELF_RUNTIME_PHASES_BEGIN \*/\n.*?/\* ELF_RUNTIME_PHASES_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_RUNTIME_PHASES_BEGIN\n.*?# ELF_RUNTIME_PHASES_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_exact_parent(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust'],text=True).splitlines():
   if f.endswith('.rs')or f=='rust/Cargo.toml':self.assertEqual(without_phases((ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
  for f in PHASE_PATHS:
   if f not in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust'],text=True).splitlines():self.assertEqual(without_phases((ROOT/f).read_text()),'')
 def test_scope_and_parent_closure(self):
  self.assertEqual(tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']['sunfish-elf-runtime-phases'],['sunfish-elf-service-io'])
  self.assertEqual(set(subprocess.check_output(['git','diff','--name-only',BASE,'--','rust'],text=True).splitlines()),PHASE_PATHS)
if __name__=='__main__':unittest.main()
