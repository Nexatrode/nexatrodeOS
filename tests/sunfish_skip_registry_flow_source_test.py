"""Exact parent transport/capture recovery for registry-only projection."""
from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='6d0a7fc7'
FLOW_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_skip_registry_flow.rs'}
from sunfish_registry_burst_costs_source_test import BURST_PATHS,without_burst
FLOW_PATHS |= BURST_PATHS
def without_registry_flow(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=without_burst(s)
 s=re.sub(r'/\* REGISTRY_FLOW_BEGIN \*/\n.*?/\* REGISTRY_FLOW_END \*/\n','',s,flags=re.S)
 return re.sub(r'# REGISTRY_FLOW_BEGIN\n.*?# REGISTRY_FLOW_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_and_no_new_observation(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_registry_flow((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/pixel_mpss_skip_registry_flow.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|cursor_snapshot|clock|notify_peer|now|publish_next|queue_reply|sample|barrier)\s*\(');self.assertNotIn('alloc::',s)
  self.assertEqual(set(re.findall(r'owner\.(\w+)\(',s)),{'service_registry_trace','registry_window_trace','registry_reply_fifo','registry_wire_headers','tftp_wire_counts','remote_server'})
 def test_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,FLOW_PATHS);self.assertFalse({f for f in base-current if is_rust(f)})
if __name__=='__main__':unittest.main()
