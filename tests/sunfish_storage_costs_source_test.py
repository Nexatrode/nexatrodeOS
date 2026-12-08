"""The measurement leaf recovers its exact parent and preserves native bodies."""
from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1]
from sunfish_storage_gap_source_test import GAP_PATHS,without_gaps
BASE='ce9a90ef5b9df5b1d469ae2f0bfeb6f3c0d531a0'
COST_PATHS={'rust/Cargo.toml','rust/src/sunfish_linux_rmtfs.rs','rust/src/sunfish_linux_rmtfs_native.rs','rust/src/sunfish_linux_rmtfs_server.rs','rust/src/sunfish_linux_rmtfs_owner.rs','rust/src/qcom_owner_storage_trace.rs','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_storage_costs.rs','rust/src/sunfish_rmtfs_native_costs.rs','rust/src/sunfish_rmtfs_startup_costs.rs','tests/sunfish_linux_rmtfs_fixture.rs','tests/sunfish_rmtfs_startup_costs_test.rs','tests/sunfish_storage_costs_cases.rs'}
COST_PATHS |= GAP_PATHS
def without_costs(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 s=without_gaps(s)
 s=re.sub(r'/\* STARTUP_COSTS_BEGIN \*/\n.*?/\* STARTUP_COSTS_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STARTUP_COSTS_BEGIN\n.*?# STARTUP_COSTS_END\n','',s,flags=re.S)
def body(s,key):
 a=s.index(key);a=s.index('{',a)+1;depth=1;b=a
 while depth:
  depth+=(s[b]=='{')-(s[b]=='}');b+=1
 return s[a:b-1]
class Source(unittest.TestCase):
 def test_exact_parent_rust_and_fixture_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as archive:
   for e in archive.getmembers():
    if e.isfile()and(e.name.startswith('rust/')or e.name.endswith('.rs')):self.assertEqual(without_costs((ROOT/e.name).read_text()),archive.extractfile(e).read().decode(),e.name)
 def test_exact_rust_change_inventory_and_parent_closure(self):
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(graph['sunfish-startup-storage-costs'],['sunfish-storage-startup-ledger'])
  parent=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml'
  changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-parent if is_rust(f)};self.assertEqual(changed,COST_PATHS)
 def test_wrapped_native_byte_access_and_barrier_bodies_are_exact_parent(self):
  parent=subprocess.check_output(['git','show',BASE+':rust/src/sunfish_linux_rmtfs_native.rs'],text=True);wrapped=(ROOT/'rust/src/sunfish_rmtfs_native_costs.rs').read_text()
  for name in ['read','write']:
   original=body(parent,'fn '+name+'(').strip();scope=body(wrapped,'fn profiled_'+name+'(');inside=body(scope,'(||').strip();self.assertEqual(inside,original)
  self.assertEqual(wrapped.count('core::ptr::read_volatile'),1);self.assertEqual(wrapped.count('core::ptr::write_volatile'),1);self.assertEqual(wrapped.count('sync();'),4);self.assertEqual(wrapped.count('self.gate.observe()'),1)
 def test_minimal_parent_owner_still_compiles(self):
  import tempfile
  with tempfile.TemporaryDirectory()as d:
   z=subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test','--emit=metadata','tests/sunfish_modem_owner_test.rs','-o',str(Path(d)/'owner.rmeta')],cwd=ROOT,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr[-2000:])
if __name__=='__main__':unittest.main()
