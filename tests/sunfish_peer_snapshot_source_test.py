"""Exact parent recovery and the only permitted new no-op boundary."""
from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='9ec5b440'
PEER_PATHS={'rust/Cargo.toml','rust/src/qcom_glink_fifo.rs','rust/src/qcom_glink_qmi.rs','rust/src/qcom_modem_owner.rs','rust/src/qcom_elf_sample_costs.rs','rust/src/qcom_fifo_peer_snapshot.rs','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_elf_peer_snapshot.rs','tests/sunfish_tftp_peer_metadata_test.rs','tests/sunfish_tftp_peer_snapshot_cases.rs','tests/sunfish_elf_sample_adapter_cases.rs','tests/sunfish_peer_snapshot_scope_cases.rs','tests/sunfish_elf_sample_cost_model_test.rs'}
from sunfish_skip_elf_startup_source_test import STARTUP_PATHS,without_skip_startup
PEER_PATHS |= STARTUP_PATHS
def without_peer_snapshot(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=without_skip_startup(s)
 s=re.sub(r'/\* PEER_SNAPSHOT_BEGIN \*/\n.*?/\* PEER_SNAPSHOT_END \*/\n','',s,flags=re.S)
 return re.sub(r'# PEER_SNAPSHOT_BEGIN\n.*?# PEER_SNAPSHOT_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_parent_exact_transport_sources_recovered(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_peer_snapshot((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/qcom_fifo_peer_snapshot.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|cursor_snapshot|clock|notify_peer|read_rx|store_rx_tail|store_tx_head|sample|barrier|poll_receive|publish_next)\s*\(');self.assertNotIn('.io.',s);self.assertNotIn('alloc::',s)
 def test_exact_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,PEER_PATHS);self.assertFalse({f for f in base-current if is_rust(f)})
if __name__=='__main__':unittest.main()
