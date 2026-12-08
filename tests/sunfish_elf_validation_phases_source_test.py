"""Leaf-off source recovery and unchanged native validation/order boundaries."""
from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='c97223762920f3fb6561847ebaf4a8f8078842ba'
def inverse(s):
 from sunfish_elf_zero_table_groups_source_test import inverse as without_zero_groups
 s=without_zero_groups(s)
 s=re.sub(r'/\* ELF_DOMAIN_PHASES_BEGIN \*/\n.*?/\* ELF_DOMAIN_PHASES_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_DOMAIN_PHASES_BEGIN\n.*?# ELF_DOMAIN_PHASES_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_exact_parent_source_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.endswith('.rs')or e.name=='rust/Cargo.toml'):self.assertEqual(inverse((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_leaf_and_unchanged_native_validation(self):
  self.assertEqual(tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']['sunfish-elf-validation-phases'],['sunfish-elf-checked-sample-costs'])
  for n in ['sunfish_smmu_native.rs','sunfish_mpss_live_domain.rs','qcom_registry_domain_costs.rs']:
   f='rust/src/'+n;from sunfish_elf_zero_table_groups_source_test import inverse as without_zero_groups;self.assertEqual(without_zero_groups((ROOT/f).read_text()).encode(),subprocess.check_output(['git','show',BASE+':'+f]))
 def test_new_view_and_lifecycle_fixture_vanish(self):
  for f in ['rust/src/pixel_mpss_elf_validation_phases.rs','tests/sunfish_elf_domain_lifecycle_cases.rs']:self.assertEqual(inverse((ROOT/f).read_text()),'')
if __name__=='__main__':unittest.main()
