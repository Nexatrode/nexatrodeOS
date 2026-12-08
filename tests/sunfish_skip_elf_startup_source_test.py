"""Pure presentation change: exact full parent recovery."""
from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='8edc0ef6'
STARTUP_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_skip_elf_startup.rs'}
from sunfish_skip_registry_flow_source_test import FLOW_PATHS,without_registry_flow
STARTUP_PATHS |= FLOW_PATHS
def without_skip_startup(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=without_registry_flow(s)
 s=re.sub(r'/\* SKIP_STARTUP_BEGIN \*/\n.*?/\* SKIP_STARTUP_END \*/\n','',s,flags=re.S)
 return re.sub(r'# SKIP_STARTUP_BEGIN\n.*?# SKIP_STARTUP_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_and_no_new_observation(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_skip_startup((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/pixel_mpss_skip_elf_startup.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|cursor_snapshot|clock|notify_peer|now|publish_next|queue_reply|sample|barrier)\s*\(');self.assertNotIn('alloc::',s)
  self.assertEqual(set(re.findall(r'owner\.(\w+)\(',s)),{'service_registry_trace','registry_window_trace','registry_reply_fifo','elf_window_trace','elf_receive_work','elf_transmit_work'})
 def test_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,STARTUP_PATHS);self.assertFalse({f for f in base-current if is_rust(f)})
if __name__=='__main__':unittest.main()
