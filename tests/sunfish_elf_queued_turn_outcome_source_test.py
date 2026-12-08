"""Exact immediate-parent recovery; the new leaf has no hidden dependencies."""
from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='607afae588d940b87d6e15742832d5768dc49030'
def inverse(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_RECEIPT_LEDGER_BEGIN \*/\n.*?/\* ELF_RECEIPT_LEDGER_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_RECEIPT_LEDGER_BEGIN\n.*?# ELF_RECEIPT_LEDGER_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_SECOND_BEGIN \*/\n.*?/\* ELF_SECOND_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_SECOND_BEGIN\n.*?# ELF_SECOND_END\n','',s,flags=re.S)
 s=s.replace('   let unused=!t.elf_normal_announcement_used;\n','').replace('t.elf_ready_credit_target&&unused&&','t.elf_ready_credit_target&&!t.elf_normal_announcement_used&&')
 s=re.sub(r'/\* ELF_FULL_OUTCOME_BEGIN \*/\n.*?/\* ELF_FULL_OUTCOME_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_OUTCOME_BEGIN\n.*?# ELF_FULL_OUTCOME_END\n','',s,flags=re.S)
 for pat in [r'/\* ELF_QUEUED_OUTCOME_BEGIN \*/\n.*?/\* ELF_QUEUED_OUTCOME_END \*/\n',r'# ELF_QUEUED_OUTCOME_BEGIN\n.*?# ELF_QUEUED_OUTCOME_END\n']:s=re.sub(pat,'',s,flags=re.S)
 return s
class Source(unittest.TestCase):
 def test_parent_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.endswith('.rs')or e.name=='rust/Cargo.toml'):self.assertEqual(inverse((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  for n in ['rust/src/pixel_mpss_elf_queued_turn_outcome.rs']:self.assertEqual(inverse((ROOT/n).read_text()),'')
 def test_leaf(self):self.assertEqual(tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']['sunfish-elf-queued-turn-outcome'],['sunfish-tx4-ordinary-credit-turn'])
if __name__=='__main__':unittest.main()
