"""Recover the entire parent Rust tree and verify the explicit native setup."""
from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='c9190fe8'
def without_own(path,s):
 from sunfish_elf_own_state_source_test import without_state
 s=without_state(path,s)
 s=re.sub(r'/\* ELF_OWN_RETURN_BEGIN \*/\n.*?/\* ELF_OWN_RETURN_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_OWN_RETURN_BEGIN\n.*?# ELF_OWN_RETURN_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_and_existing_checked_callback(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_own(e.name,(ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/qcom_elf_own_return.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|descriptor|cursor_snapshot|clock|notify_peer|now|publish_next)\s*\(');self.assertNotIn('elf_window',s);self.assertNotIn('registry_window',s);self.assertNotIn('alloc::',s)
  native=(ROOT/'rust/src/pixel_mpss_runtime.rs').read_text();self.assertLess(native.index('owner.enable_elf_own_return_turn();'),native.index('owner.start_control()'))
  core=(ROOT/'rust/src/qcom_glink_qmi.rs').read_text();self.assertEqual(core.count('let result = writer(&record[..size]);'),1)
if __name__=='__main__':unittest.main()
