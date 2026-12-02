from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='c8b2b43a'
def without_prior(path,s):
 from sunfish_elf_queued_control_source_test import without_control
 s=without_control(path,s)
 s=re.sub(r'/\* ELF_PRIOR_BEGIN \*/\n.*?/\* ELF_PRIOR_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_PRIOR_BEGIN\n.*?# ELF_PRIOR_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_pure_display(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_prior(e.name,(ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/pixel_mpss_elf_prior_publication.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|descriptor|cursor_snapshot|clock|notify_peer|now|publish_next|queue_reply)\s*\(');self.assertNotIn('alloc::',s);self.assertNotIn('Vec',s)
if __name__=='__main__':unittest.main()
