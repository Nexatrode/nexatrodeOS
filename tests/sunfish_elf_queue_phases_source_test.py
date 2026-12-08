"""Display-only delta and exact inverse for every parent Rust source byte."""
from pathlib import Path
import re,subprocess,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='43f0a4d09e8c7c28193b127de98823ea96e2a5ed'
from sunfish_elf_admission_between_source_test import without_admission_between,ADMISSION_PATHS
QUEUE_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_elf_queue_phases.rs'}|ADMISSION_PATHS
def without_queue(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 s=without_admission_between(s)
 s=re.sub(r'/\* ELF_QUEUE_PHASES_BEGIN \*/\n.*?/\* ELF_QUEUE_PHASES_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_QUEUE_PHASES_BEGIN\n.*?# ELF_QUEUE_PHASES_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_exact_parent_source_and_added_view_disappears(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust'],text=True).splitlines():
   if f.endswith('.rs')or f=='rust/Cargo.toml':self.assertEqual(without_queue((ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
  self.assertEqual(without_queue((ROOT/'rust/src/pixel_mpss_elf_queue_phases.rs').read_text()),'')
 def test_scope_and_feature_parent(self):
  self.assertEqual(tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']['sunfish-elf-queue-phases'],['sunfish-elf-runtime-phases'])
  self.assertEqual(set(subprocess.check_output(['git','diff','--name-only',BASE,'--','rust'],text=True).splitlines()),QUEUE_PATHS)
if __name__=='__main__':unittest.main()
