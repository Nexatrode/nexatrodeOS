"""Default-off exact source recovery and RAM-only feature ancestry."""
from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1]
from sunfish_registry_validation_phases_source_test import PHASE_PATHS, without_phases
BASE='6322ed0a84147a34d230cc2fbf75cd9d9d57f485'
TABLE_PATHS={'rust/Cargo.toml','rust/src/sunfish_smmu_native.rs','rust/src/sunfish_smmu_table_bursts.rs','rust/src/pixel_mpss_registry_burst_costs.rs'} | PHASE_PATHS
def without_tables(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=without_phases(s)
 s=re.sub(r'/\* TABLE_BURSTS_BEGIN \*/\n.*?/\* TABLE_BURSTS_END \*/\n','',s,flags=re.S)
 return re.sub(r'# TABLE_BURSTS_BEGIN\n.*?# TABLE_BURSTS_END\n','',s,flags=re.S)
class Contract(unittest.TestCase):
 def test_exact_parent_source_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_tables((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,TABLE_PATHS);self.assertFalse({f for f in base-current if is_rust(f)})
 def test_feature_retains_normal_nc_ancestry_and_is_not_default(self):
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];seen=set();todo=['sunfish-registry-table-bursts']
  while todo:
   f=todo.pop()
   if f not in seen:seen.add(f);todo.extend(g.get(f,[]))
  self.assertTrue({'sunfish-registry-burst-costs','sunfish-smmu-normal-nc-table-pairs','sunfish-wrq-table-normal-nc','sunfish-runtime-handoff-stack-split'}<=seen)
  defaults=set();todo=list(g.get('default',[]))
  while todo:
   f=todo.pop()
   if f not in defaults:defaults.add(f);todo.extend(g.get(f,[]))
  self.assertNotIn('sunfish-smmu-normal-nc-table-bursts',defaults)
if __name__=='__main__':unittest.main()
