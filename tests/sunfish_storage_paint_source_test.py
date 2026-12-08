"""Exact default-off source recovery for the presentation-only child leaf."""
from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
from sunfish_elf_service_io_source_test import SERVICE_PATHS
ROOT=Path(__file__).resolve().parents[1];BASE='05afdc4bce9f5319835580bd127bcaf15d730b09'
from sunfish_storage_begin_source_test import without_begin
PAINT_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_runtime.rs','rust/src/pixel_mpss_storage_gap_tx4.rs','rust/src/pixel_mpss_registry_paint.rs','rust/src/pixel_mpss_elf_writer_receipt.rs'}
from sunfish_tx4_ack_outcome_source_test import ACK_PATHS,ACK_RUST_PATHS
PAINT_PATHS |= SERVICE_PATHS | (ACK_PATHS-ACK_RUST_PATHS)
def without_paint(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 s=without_begin(s)
 s=re.sub(r'/\* STORAGE_PAINT_BEGIN \*/\n.*?/\* STORAGE_PAINT_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STORAGE_PAINT_BEGIN\n.*?# STORAGE_PAINT_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_exact_parent_rust_and_fixture_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as archive:
   for e in archive.getmembers():
    if e.isfile()and(e.name.startswith('rust/')or e.name.endswith('.rs')):self.assertEqual(without_paint((ROOT/e.name).read_text()),archive.extractfile(e).read().decode(),e.name)
 def test_leaf_closure_and_exact_rust_scope(self):
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(graph.get('sunfish-storage-defer-paint'),['sunfish-storage-interburst-work'])
  changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if f.endswith('.rs')or Path(f).name=='Cargo.toml'};self.assertEqual(changed,PAINT_PATHS)
if __name__=='__main__':unittest.main()
