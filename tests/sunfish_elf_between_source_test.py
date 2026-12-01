"""Exact parent reversal, with one explicit observer-wrapper rename."""
from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='1a4e01d7'
def without_between(path,s):
 from sunfish_elf_own_return_source_test import without_own
 s=without_own(path,s)
 s=re.sub(r'/\* ELF_BETWEEN_BEGIN \*/\n.*?/\* ELF_BETWEEN_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_BETWEEN_BEGIN\n.*?# ELF_BETWEEN_END\n','',s,flags=re.S)
 if path=='rust/src/qcom_glink_fifo.rs' and 'fn publish_between_body(' in s:s=s.replace('fn publish_between_body(', 'fn publish_inner(').replace('    fn publish_inner(', '\n    fn publish_inner(')
 if path=='rust/src/qcom_glink_fifo.rs':s=s.replace('fn consume_between_body(','fn consume(')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_and_no_new_io_or_clock(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_between(e.name,(ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/qcom_fifo_elf_between.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|descriptor|cursor_snapshot|clock|notify_peer|now)\s*\(')
  self.assertNotIn('alloc::',s)
  s=(ROOT/'rust/src/pixel_mpss_elf_between.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|volatile|now|clock|publish|poll_receive|notify)\s*\(')
if __name__=='__main__':unittest.main()
