"""Exact feature-off source recovery and leaf composition."""
from pathlib import Path
import re,subprocess,tarfile,io,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='5df2b380200167794e5c2083ff84d5bc36178cce'
def without_fallback(s):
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
 s=re.sub(r'/\* ELF_QUEUED_OUTCOME_BEGIN \*/\n.*?/\* ELF_QUEUED_OUTCOME_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_QUEUED_OUTCOME_BEGIN\n.*?# ELF_QUEUED_OUTCOME_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_ORDINARY_CREDIT_BEGIN \*/\n.*?/\* TX4_ORDINARY_CREDIT_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# TX4_ORDINARY_CREDIT_BEGIN\n.*?# TX4_ORDINARY_CREDIT_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_CREDIT_PREDECESSORS_BEGIN \*/\n.*?/\* TX4_CREDIT_PREDECESSORS_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# TX4_CREDIT_PREDECESSORS_BEGIN\n.*?# TX4_CREDIT_PREDECESSORS_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_POST_BURST_GATES_BEGIN \*/\n.*?/\* TX4_POST_BURST_GATES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# TX4_POST_BURST_GATES_BEGIN\n.*?# TX4_POST_BURST_GATES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_RETURN_BURST_BEGIN \*/\n.*?/\* TX4_RETURN_BURST_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# TX4_RETURN_BURST_BEGIN\n.*?# TX4_RETURN_BURST_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_VETO_FALLBACK_BEGIN \*/\n.*?/\* TX4_VETO_FALLBACK_END \*/\n','',s,flags=re.S)
 return re.sub(r'# TX4_VETO_FALLBACK_BEGIN\n.*?# TX4_VETO_FALLBACK_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_exact_inverse(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.endswith('.rs')or e.name=='rust/Cargo.toml'):self.assertEqual(without_fallback((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  self.assertEqual(without_fallback((ROOT/'rust/src/qcom_fifo_tx4_veto_fallback.rs').read_text()),'')
 def test_leaf(self):self.assertEqual(tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']['sunfish-tx4-veto-fallback'],['sunfish-tx4-ack-outcome'])
if __name__=='__main__':unittest.main()
