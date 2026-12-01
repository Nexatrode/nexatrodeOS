from pathlib import Path
import re,subprocess,unittest,io,tarfile
from sunfish_return_callers_source_test import without_callers
ROOT=Path(__file__).resolve().parents[1];BASE='6036be29'
def without_work(path,s):
 s=without_callers(path,s)
 s=re.sub(r'/\* ORDINARY_WORK_BEGIN \*/\n.*?/\* ORDINARY_WORK_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ORDINARY_WORK_BEGIN\n.*?# ORDINARY_WORK_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_exact_parent_sources_and_rust_fixtures(self):
  archive=subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])
  with tarfile.open(fileobj=io.BytesIO(archive))as t:
   for m in t.getmembers():
    if not m.isfile():continue
    f=m.name
    if f.startswith('tests/')and not f.endswith('.rs'):continue
    self.assertEqual(without_work(f,(ROOT/f).read_text()),t.extractfile(m).read().decode(),f)
if __name__=='__main__':unittest.main()
