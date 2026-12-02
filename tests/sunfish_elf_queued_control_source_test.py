from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='15568a8b'
def without_control(path,s):
 from sunfish_elf_normal_announcement_source_test import without_normal
 s=without_normal(path,s)
 s=re.sub(r'/\* ELF_CONTROL_BEGIN \*/\n.*?/\* ELF_CONTROL_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_CONTROL_BEGIN\n.*?# ELF_CONTROL_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_repository_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines())
  current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines())
  is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml'
  additions={f for f in current-base if is_rust(f)}
  changes={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}
  from sunfish_elf_normal_announcement_source_test import NORMAL_PATHS
  self.assertEqual(changes|additions,NORMAL_PATHS|{'rust/Cargo.toml','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_elf_queued_control.rs'},'repository Rust inventory changed outside pure overlay')
  self.assertEqual({f for f in base-current if is_rust(f)},set(),'repository Rust inventory removed source')
 def test_pure_parent_projection(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_control(e.name,(ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/pixel_mpss_elf_queued_control.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|cursor_snapshot|clock|notify_peer|now|publish_next|queue_reply)\s*\(');self.assertNotIn('alloc::',s);self.assertNotIn('Vec',s)
if __name__=='__main__':unittest.main()
