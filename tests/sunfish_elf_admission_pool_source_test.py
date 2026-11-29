from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='c89d40c5'
from sunfish_elf_release_fifo_source_test import without_release_fifo
def without_admission_pool(path,s):
 s=without_release_fifo(path,s)
 s=re.sub(r'/\* ELF_ADMISSION_POOL_BEGIN \*/\n.*?/\* ELF_ADMISSION_POOL_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-admission-pool-panel = ["sunfish-elf-queued-writer-panel"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_outside_renderer(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_admission_pool(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_reuses_exact_slots_and_keeps_writer_outcome(self):
  s=(ROOT/'rust/src/pixel_mpss_elf_admission_pool.rs').read_text()
  for token in ['counter(', 'set_', 'dispatch(', 'publish_next(', 'poll_receive(', 'unsafe', 'revalidate(']:self.assertNotIn(token,s)
  for token in ['self.show_elf_queued_writer','c.latest.slots[i]','f.original','c.first.slots.iter().zip(c.latest.slots.iter())','elf_capacity_turn_trace','elf_full_rx_trace','w.writer','elf_reply_fifo']:self.assertIn(token,s)
if __name__=='__main__':unittest.main()
