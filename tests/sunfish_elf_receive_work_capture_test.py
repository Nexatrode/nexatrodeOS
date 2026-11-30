from pathlib import Path
import json,os,subprocess,tempfile,unittest
from sunfish_efs_close_fifo_capture_test import item
ROOT=Path(__file__).resolve().parents[1]
class Capture(unittest.TestCase):
 def test_actual_bounded_producer(self):
  header=item((ROOT/'rust/src/qcom_glink_fifo.rs').read_text(),'pub struct RegistryWireHeader',True)
  source=Path(os.getenv('SUNFISH_ELF_RECEIVE_WORK_SOURCE',str(ROOT/'rust/src/qcom_elf_receive_work.rs')))
  code=header+'\n#[path='+json.dumps(str(source.resolve()))+']mod work;\n'
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'case.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test','--cfg','feature="sunfish-registry-tftp-wire"',str(p/'case.rs'),'-o',str(p/'case')],check=True);subprocess.run([str(p/'case'),'--test-threads=1'],check=True)
if __name__=='__main__':unittest.main()
