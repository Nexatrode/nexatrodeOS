"""The observation leaf restores every exact parent Rust source byte."""
from pathlib import Path
import re,subprocess,tomllib,unittest
from sunfish_elf_service_io_source_test import SERVICE_PATHS
ROOT=Path(__file__).resolve().parents[1];BASE="d975962ae2247d6fc1f27df16f9d704c6709a462"
def without_rx_work(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 from sunfish_elf_service_io_source_test import without_service
 s=without_service(s)
 s=re.sub(r'/\* FAST_RX_WORK_BEGIN \*/\n.*?/\* FAST_RX_WORK_END \*/\n','',s,flags=re.S)
 return re.sub(r'# FAST_RX_WORK_BEGIN\n.*?# FAST_RX_WORK_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_exact_parent_source(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust'],text=True).splitlines():
   if f.endswith('.rs')or f=='rust/Cargo.toml':self.assertEqual(without_rx_work((ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_scope_and_closure(self):
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(graph['sunfish-fast-storage-rx-work'],['sunfish-fast-storage-receipt'])
  self.assertEqual(set(subprocess.check_output(['git','diff','--name-only',BASE,'--','rust'],text=True).splitlines()),({'rust/Cargo.toml','rust/src/pixel_mpss_elf_writer_receipt.rs'}|SERVICE_PATHS))
if __name__=='__main__':unittest.main()
