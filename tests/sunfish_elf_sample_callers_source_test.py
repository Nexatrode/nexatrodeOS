from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='e7d2de62'
SAMPLE_PATHS={'tests/sunfish_glink_fifo_test.rs','rust/Cargo.toml','rust/src/qcom_glink_fifo.rs','rust/src/qcom_fifo_elf_receipt.rs','rust/src/qcom_modem_owner.rs','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/qcom_elf_sample_costs.rs','rust/src/pixel_mpss_elf_sample_callers.rs','tests/sunfish_elf_receipt_fifo_cases.rs','tests/sunfish_elf_sample_adapter_cases.rs','tests/sunfish_elf_sample_cost_model_test.rs'}
from sunfish_peer_snapshot_source_test import PEER_PATHS,without_peer_snapshot
SAMPLE_PATHS |= PEER_PATHS
def without_samples(path,s):
 s=without_peer_snapshot(s)
 s=re.sub(r'/\* ELF_SAMPLES_BEGIN \*/\n.*?/\* ELF_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_SAMPLES_BEGIN\n.*?# ELF_SAMPLES_END\n','',s,flags=re.S)
 if path=='rust/src/qcom_glink_fifo.rs':s=s.replace('fn sample_inner(','fn sample(')
 return s
class Boundary(unittest.TestCase):
 def test_exact_checked_body_and_parent_sources(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_samples(e.name,(ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/qcom_elf_sample_costs.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|cursor_snapshot|clock|notify_peer|now|publish_next|queue_reply)\s*\(');self.assertNotIn('alloc::',s)
  s=(ROOT/'rust/src/pixel_mpss_elf_sample_callers.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|cursor_snapshot|clock|notify_peer|now|publish_next|queue_reply)\s*\(')
  s=(ROOT/'rust/src/qcom_glink_fifo.rs').read_text();body=s[s.index('fn sample(&mut self)'):s.index('fn sample_inner(')];self.assertEqual(re.findall(r'self\.io\.(\w+)\(',body),['elf_io_totals','elf_io_calls','elf_io_totals','elf_io_calls']);self.assertEqual(body.count('self.sample_inner()'),1)
 def test_repository_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,SAMPLE_PATHS);self.assertFalse({f for f in base-current if is_rust(f)})
if __name__=='__main__':unittest.main()
