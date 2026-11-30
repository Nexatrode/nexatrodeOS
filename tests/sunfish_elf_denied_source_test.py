from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='26eba19d'
def without_denied(path,s):
 from sunfish_elf_startup_chain_source_test import without_startup_chain
 s=without_startup_chain(path,s)
 s=re.sub(r'/\* ELF_DENIED_RETURN_BEGIN \*/\n.*?/\* ELF_DENIED_RETURN_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_DENIED_RETURN_BEGIN\n.*?# ELF_DENIED_RETURN_END\n','',s,flags=re.S)
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_sources_and_old_rust_fixtures(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src','rust/Cargo.toml','tests'],text=True).splitlines():
   if f.startswith('tests/')and not f.endswith('.rs'):continue
   self.assertEqual(without_denied(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
if __name__=='__main__':unittest.main()
