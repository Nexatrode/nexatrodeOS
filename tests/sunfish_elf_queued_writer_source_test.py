from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='606c7705'
from sunfish_elf_admission_pool_source_test import without_admission_pool
def without_queued_writer(path,s):
 s=without_admission_pool(path,s)
 s=re.sub(r'/\* ELF_QUEUED_WRITER_BEGIN \*/\n.*?/\* ELF_QUEUED_WRITER_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-queued-writer-panel = ["sunfish-elf-early-service"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_outside_renderer(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_queued_writer(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_reuses_existing_records_without_io_or_clocks(self):
  s=(ROOT/'rust/src/pixel_mpss_elf_queued_writer.rs').read_text()
  for token in ['counter(', 'set_', 'dispatch(', 'publish_next(', 'poll_receive(', 'unsafe', 'revalidate(']:self.assertNotIn(token,s)
  for token in ['self.show_elf_early_service','w.writer','turn_gates','grant_gates','writer.and_then(|w|w.records[i])','elf_queued_turn_trace','max_gap','ack.max_age']:self.assertIn(token,s)
if __name__=='__main__':unittest.main()
