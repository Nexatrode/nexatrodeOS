from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='dc17ed9b'
COMPLETION_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_elf_completion_work.rs'}
from sunfish_elf_sample_callers_source_test import SAMPLE_PATHS,without_samples
COMPLETION_PATHS|=SAMPLE_PATHS
def without_completion(path,s):
 s=without_samples(path,s)
 s=re.sub(r'/\* ELF_COMPLETION_BEGIN \*/\n.*?/\* ELF_COMPLETION_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_COMPLETION_BEGIN\n.*?# ELF_COMPLETION_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_transport_and_runtime(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_completion(e.name,(ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/pixel_mpss_elf_completion_work.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|cursor_snapshot|clock|notify_peer|now|publish_next|queue_reply)\s*\(');self.assertNotIn('alloc::',s);self.assertNotIn('Vec',s)
 def test_repository_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,COMPLETION_PATHS);self.assertFalse({f for f in base-current if is_rust(f)})
if __name__=='__main__':unittest.main()
