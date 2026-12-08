"""Exact f2 leaf-off recovery; no validation or protocol policy drift."""
from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='f2c2eefb069ac3306580dee4f5803a35b3ff82e6'
def inverse(s):
 from sunfish_smmu_prepared_registers_source_test import without_prepared
 s=without_prepared(s)
 s=re.sub(r'/\* RECEIPT_OPERATIONS_BEGIN \*/\n.*?/\* RECEIPT_OPERATIONS_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# RECEIPT_OPERATIONS_BEGIN\n.*?# RECEIPT_OPERATIONS_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_ADMISSION_DOMAIN_BEGIN \*/\n.*?/\* ELF_ADMISSION_DOMAIN_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_ADMISSION_DOMAIN_BEGIN\n.*?# ELF_ADMISSION_DOMAIN_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_parent_source_recovers_exactly(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.endswith('.rs')or e.name=='rust/Cargo.toml'):self.assertEqual(inverse((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_leaf_default_off_and_no_native_validator_changes(self):
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g.get('sunfish-elf-admission-domain-phases'),['sunfish-elf-zero-table-groups']);seen=set(g.get('default',[]));todo=list(seen)
  while todo:
   for f in g.get(todo.pop(),[]):
    if f in g and f not in seen:seen.add(f);todo.append(f)
  self.assertNotIn('sunfish-elf-admission-domain-phases',seen)
  for n in ['sunfish_smmu_native.rs','sunfish_smmu_zero_table_groups.rs','sunfish_mpss_live_domain.rs']:
   p='rust/src/'+n;self.assertEqual(inverse((ROOT/p).read_text()).encode(),subprocess.check_output(['git','show',BASE+':'+p]))
 def test_new_helpers_and_cases_are_only_new_leaf(self):
  for n in ['rust/src/qcom_elf_admission_domain.rs','rust/src/qcom_fifo_elf_admission_domain.rs','tests/sunfish_elf_admission_domain_cases.rs','tests/sunfish_elf_admission_lifecycle_cases.rs']:self.assertEqual(inverse((ROOT/n).read_text()),'')
if __name__=='__main__':unittest.main()
