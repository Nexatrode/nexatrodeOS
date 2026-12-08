"""Exact default-off inverse and leaf-only source scope."""
from pathlib import Path
import re,subprocess,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='8ce5071d6cfdd59b42b3bef182d4ad9296367ea8'
from sunfish_tx4_ack_outcome_source_test import without_ack_outcome,ACK_RUST_PATHS
ADMISSION_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_elf_admission_between.rs'}|ACK_RUST_PATHS
def without_admission_between(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 s=without_ack_outcome(s)
 s=re.sub(r'/\* ELF_ADMISSION_BETWEEN_BEGIN \*/\n.*?/\* ELF_ADMISSION_BETWEEN_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_ADMISSION_BETWEEN_BEGIN\n.*?# ELF_ADMISSION_BETWEEN_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_parent_exact_inverse(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust'],text=True).splitlines():
   if f.endswith('.rs')or f=='rust/Cargo.toml':self.assertEqual(without_admission_between((ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
  self.assertEqual(without_admission_between((ROOT/'rust/src/pixel_mpss_elf_admission_between.rs').read_text()),'')
 def test_scope_and_parent(self):
  self.assertEqual(tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']['sunfish-elf-admission-between'],['sunfish-elf-queue-phases'])
  self.assertEqual(set(subprocess.check_output(['git','diff','--name-only',BASE,'--','rust'],text=True).splitlines()),ADMISSION_PATHS)
if __name__=='__main__':unittest.main()
