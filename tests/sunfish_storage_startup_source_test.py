"""Additive observer recovers the exact parent with the leaf disabled."""
from pathlib import Path
import io,re,subprocess,tarfile,tempfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1]
from sunfish_storage_costs_source_test import COST_PATHS,without_costs
BASE='49cf8e55c931be7f7b55899da3cdc1dfcfa94778'
STORAGE_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_elf_writer_receipt.rs',
 'rust/src/pixel_mpss_storage_startup_ledger.rs','rust/src/qcom_owner_storage_trace.rs',
 'rust/src/qcom_modem_owner.rs','rust/src/sunfish_ipa_linux_qmi_owner.rs',
 'rust/src/sunfish_linux_rmtfs_owner.rs','rust/src/sunfish_linux_rmtfs_server.rs',
 'rust/src/pixel_mpss_runtime.rs','rust/src/pixel_mpss_storage_stage.rs',
 'tests/sunfish_linux_rmtfs_fixture.rs','tests/sunfish_storage_startup_cases.rs'}
STORAGE_PATHS |= COST_PATHS
def without_storage(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 s=without_costs(s)
 s=re.sub(r'/\* STORAGE_LEDGER_BEGIN \*/\n.*?/\* STORAGE_LEDGER_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STORAGE_LEDGER_BEGIN\n.*?# STORAGE_LEDGER_END\n','',s,flags=re.S)
class Contract(unittest.TestCase):
 def test_owner_without_linux_rmtfs_still_compiles(self):
  with tempfile.TemporaryDirectory(prefix='storage-owner-minimal-')as d:
   result=subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test','--emit=metadata','tests/sunfish_modem_owner_test.rs','-o',str(Path(d)/'owner.rmeta')],cwd=ROOT,capture_output=True,text=True)
   self.assertEqual(result.returncode,0,result.stderr[-5000:])
 def test_parent_production_and_fixture_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.startswith('rust/')or e.name.endswith('.rs')):
     self.assertEqual(without_storage((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_leaf_and_exact_rust_inventory(self):
  self.assertEqual(tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']['sunfish-storage-startup-ledger'],['sunfish-fast-startup-outcome'])
  parent=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml'
  changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-parent if is_rust(f)}
  self.assertEqual(changed,STORAGE_PATHS);self.assertFalse({f for f in parent-current if is_rust(f)})
 def test_core_fifo_native_backends_and_mapping_bytes_unchanged(self):
  for n in ['rust/src/qcom_glink_qmi.rs','rust/src/qcom_glink_fifo.rs','rust/src/pixel_probe_display.rs','rust/src/pixel_mpss_runtime.rs',
    'rust/src/sunfish_linux_rmtfs_native.rs','rust/src/sunfish_linux_rmtfs.rs','rust/src/qcom_modem_ram_storage.rs',
    'rust/src/sunfish_ipa_smem_native.rs','rust/src/sunfish_smmu_native.rs','rust/src/sunfish_mpss_linux_transport_native.rs']:
   self.assertEqual(without_storage((ROOT/n).read_text()).encode(),subprocess.check_output(['git','show',BASE+':'+n]),n)
if __name__=='__main__':unittest.main()
