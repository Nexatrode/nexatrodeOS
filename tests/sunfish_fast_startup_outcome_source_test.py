"""Read-only display leaf recovers every parent production byte exactly."""
from pathlib import Path
import io,re,subprocess,tarfile,unittest,tomllib
ROOT=Path(__file__).resolve().parents[1]
BASE='844e24789d0872c6a245380374dc5c96c4735788'
FAST_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_fast_startup_outcome.rs'}
from sunfish_storage_startup_source_test import STORAGE_PATHS,without_storage
FAST_PATHS |= STORAGE_PATHS
def without_fast(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 s=without_storage(s)
 s=re.sub(r'/\* FAST_OUTCOME_BEGIN \*/\n.*?/\* FAST_OUTCOME_END \*/\n','',s,flags=re.S)
 return re.sub(r'# FAST_OUTCOME_BEGIN\n.*?# FAST_OUTCOME_END\n','',s,flags=re.S)
class Contract(unittest.TestCase):
 def test_exact_parent_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml'])))as archive:
   for entry in archive.getmembers():
    if entry.isfile():self.assertEqual(without_fast((ROOT/entry.name).read_text()),archive.extractfile(entry).read().decode(),entry.name)
 def test_display_leaf_and_inventory(self):
  self.assertEqual(tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'].get('sunfish-fast-startup-outcome'),['sunfish-tx4-credit-ack-turn'])
  parent=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml'
  changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-parent if is_rust(f)};self.assertEqual(changed,FAST_PATHS);self.assertFalse({f for f in parent-current if is_rust(f)})
 def test_transport_and_native_sources_identical(self):
  files=subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()
  for name in files:
   if name in FAST_PATHS:continue
   self.assertEqual((ROOT/name).read_bytes(),subprocess.check_output(['git','show',BASE+':'+name]),name)
if __name__=='__main__':unittest.main()
