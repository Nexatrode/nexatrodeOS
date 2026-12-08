"""Exact default-off inverse and old contracts compose around the outer leaf."""
from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='3849d3f898b86d60e65a8e17c6ea3fe3df5ccd78'
from sunfish_storage_paint_source_test import without_paint,PAINT_PATHS
GAP_PATHS={'rust/Cargo.toml','rust/src/sunfish_linux_rmtfs.rs','rust/src/qcom_owner_storage_trace.rs','rust/src/qcom_modem_owner.rs','rust/src/sunfish_ipa_linux_qmi_owner.rs','rust/src/sunfish_linux_rmtfs_owner.rs','rust/src/pixel_mpss_runtime.rs','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/sunfish_storage_gap_work.rs','rust/src/pixel_mpss_storage_gap_tx4.rs','tests/sunfish_linux_rmtfs_fixture.rs','tests/sunfish_storage_gap_model_test.rs','tests/sunfish_storage_gap_cases.rs','tests/sunfish_storage_costs_cases.rs'}
GAP_PATHS |= PAINT_PATHS
def without_gaps(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 s=without_paint(s)
 s=re.sub(r'/\* STORAGE_GAP_BEGIN \*/\n.*?/\* STORAGE_GAP_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STORAGE_GAP_BEGIN\n.*?# STORAGE_GAP_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_exact_parent_rust_and_fixture_bytes(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as archive:
   for e in archive.getmembers():
    if e.isfile()and(e.name.startswith('rust/')or e.name.endswith('.rs')):self.assertEqual(without_gaps((ROOT/e.name).read_text()),archive.extractfile(e).read().decode(),e.name)
 def test_feature_closure_scope_and_no_device_clock_io_in_model(self):
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(graph['sunfish-storage-interburst-work'],['sunfish-startup-storage-costs'])
  parent=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-parent if is_rust(f)};self.assertEqual(changed,GAP_PATHS)
  s=(ROOT/'rust/src/sunfish_storage_gap_work.rs').read_text();self.assertIn('#![forbid(unsafe_code)]',s);self.assertNotIn('fn()->',s);self.assertNotIn('counter()',s)
 def test_minimal_owner_and_cost_only_parent_still_compile(self):
  import tempfile
  with tempfile.TemporaryDirectory()as d:
   z=subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test','--emit=metadata','tests/sunfish_modem_owner_test.rs','-o',str(Path(d)/'owner.rmeta')],cwd=ROOT,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr[-2000:])
 def test_linux_rmtfs_without_costs_still_compiles(self):
  import tempfile,os
  p=ROOT/'.cache/sunfish-native-wifi/private';env=dict(os.environ,RUST_MIN_STACK='16777216')
  for k,n in {'SUNFISH_GLK_MEMORY_C':'mpss-glink-memory-linux','SUNFISH_GLK_TRANSPORT_C':'mpss-glink-transport-linux','SUNFISH_LINUX_RMTFS_C':'linux-rmtfs/linux-scm.txt','SUNFISH_RMTFS_WIRE_C':'linux-rmtfs-server/wire.txt'}.items():env[k]=str(p/n)
  with tempfile.TemporaryDirectory()as d:
   graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];features=set((p/'native-startup-storage-costs-v1/features.txt').read_text().strip().split(','))-{'sunfish-startup-storage-costs','sunfish-storage-interburst-work'};todo=list(features)
   while todo:
    for feature in graph.get(todo.pop(),[]):
     if feature in graph and feature not in features:features.add(feature);todo.append(feature)
   self.assertNotIn('sunfish-startup-storage-costs',features)
   z=subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test','--emit=metadata','--cfg','mpss_glink_transport_tests',*[a for f in sorted(features)for a in ('--cfg',f'feature="{f}"')],os.getenv('SUNFISH_GAP_MINIMAL_HARNESS','tests/sunfish_mpss_linux_transport_test.rs'),'-o',str(Path(d)/'owner.rmeta')],cwd=ROOT,env=env,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr)
if __name__=='__main__':unittest.main()
