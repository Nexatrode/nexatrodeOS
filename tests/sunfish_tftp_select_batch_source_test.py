from pathlib import Path
import re,subprocess,unittest,io,tarfile
ROOT=Path(__file__).resolve().parents[1];BASE='8f9235ef'
def without_select(path,s):
 from sunfish_elf_scheduling_rx_source_test import without_sched
 s=without_sched(path,s)
 s=re.sub(r'/\* TFTP_SELECT_BATCH_BEGIN \*/\n.*?/\* TFTP_SELECT_BATCH_END \*/\n','',s,flags=re.S)
 return re.sub(r'# TFTP_SELECT_BATCH_BEGIN\n.*?# TFTP_SELECT_BATCH_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_sources(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as t:
   for m in t.getmembers():
    if not m.isfile()or(m.name.startswith('tests/')and not m.name.endswith('.rs')):continue
    self.assertEqual(without_select(m.name,(ROOT/m.name).read_text()),t.extractfile(m).read().decode(),m.name)
if __name__=='__main__':unittest.main()
