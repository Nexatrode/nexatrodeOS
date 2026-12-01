from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='6f83e936'
def without_state(path,s):
 from sunfish_elf_prior_publication_source_test import without_prior
 s=without_prior(path,s)
 s=re.sub(r'/\* ELF_OWN_STATE_BEGIN \*/\n.*?/\* ELF_OWN_STATE_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_OWN_STATE_BEGIN\n.*?# ELF_OWN_STATE_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_and_passive_boundaries(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_state(e.name,(ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  s=(ROOT/'rust/src/qcom_elf_own_state.rs').read_text();self.assertNotRegex(s,r'\b(unsafe|observe|read_rx|descriptor|cursor_snapshot|clock|notify_peer|now|publish_next)\s*\(');self.assertNotIn('alloc::',s)
  core=(ROOT/'rust/src/qcom_glink_qmi.rs').read_text();self.assertEqual(core.count('let result = writer(&record[..size]);'),1)
if __name__=='__main__':unittest.main()
