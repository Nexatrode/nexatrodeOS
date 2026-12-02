from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='15568a8b'
def without_control(path,s):
 s=re.sub(r'/\* ELF_CONTROL_BEGIN \*/\n.*?/\* ELF_CONTROL_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_CONTROL_BEGIN\n.*?# ELF_CONTROL_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_pure_parent_projection(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_control(e.name,(ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/pixel_mpss_elf_queued_control.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|cursor_snapshot|clock|notify_peer|now|publish_next|queue_reply)\s*\(');self.assertNotIn('alloc::',s);self.assertNotIn('Vec',s)
if __name__=='__main__':unittest.main()
