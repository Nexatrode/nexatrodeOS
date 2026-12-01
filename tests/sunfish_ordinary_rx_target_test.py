from pathlib import Path
import os,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Target(unittest.TestCase):
 def test_harness_fixture_is_excluded_from_regular_library_test_target(self):
  s=(ROOT/'rust/src/sunfish_mpss_linux_transport.rs').read_text();block=s[s.rindex('/* ORDINARY_RX_BEGIN */'):s.rindex('/* ORDINARY_RX_END */')];block=block.replace('"../../tests/sunfish_ordinary_early.rs"','"'+str(ROOT/'tests/sunfish_ordinary_early.rs')+'"')
  if os.getenv('SUNFISH_ORDINARY_RX_LEAK_FIXTURE'):block=block.replace('all(test,mpss_glink_transport_tests)','test')
  with tempfile.TemporaryDirectory()as d:
   p=Path(d);(p/'lib.rs').write_text(block);z=subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test','--emit=metadata',str(p/'lib.rs'),'-o',str(p/'lib.rmeta')],capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr)
if __name__=='__main__':unittest.main()
