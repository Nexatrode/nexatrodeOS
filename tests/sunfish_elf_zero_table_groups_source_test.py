"""Exact new-leaf recovery preserves the complete old Native validator."""
from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='88e2167be7425edad765e97250d40c424c9b5be2'
def inverse(s):
 from sunfish_elf_admission_domain_source_test import inverse as without_admission
 s=without_admission(s)
 s=re.sub(r'/\* ZERO_TABLE_GROUPS_BEGIN \*/\n.*?/\* ZERO_TABLE_GROUPS_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ZERO_TABLE_GROUPS_BEGIN\n.*?# ZERO_TABLE_GROUPS_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_parent_recovers_byte_exactly(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.endswith('.rs')or e.name=='rust/Cargo.toml'):self.assertEqual(inverse((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_leaf_dependencies_and_defaults(self):
  features=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']
  self.assertEqual(features.get('sunfish-smmu-zero-table-groups'),['sunfish-smmu-normal-nc-table-bursts','sunfish-smmu-retained-table-expectation'])
  self.assertEqual(features.get('sunfish-elf-zero-table-groups'),['sunfish-elf-validation-phases','sunfish-smmu-zero-table-groups'])
  self.assertNotIn('sunfish-elf-zero-table-groups',features.get('default',[]));self.assertNotIn('sunfish-smmu-zero-table-groups',features.get('default',[]))
 def test_new_module_and_cases_vanish(self):
  for n in ['rust/src/sunfish_smmu_zero_table_groups.rs','tests/sunfish_smmu_zero_table_groups_cases.rs']:self.assertEqual(inverse((ROOT/n).read_text()),'')
if __name__=='__main__':unittest.main()
