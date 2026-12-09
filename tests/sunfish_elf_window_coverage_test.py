from pathlib import Path
import subprocess,tempfile,unittest,os,json,hashlib,shlex
ROOT=Path(__file__).resolve().parents[1]
class Model(unittest.TestCase):
 def test_actual_window_model(self):
  with tempfile.TemporaryDirectory()as t:
   p=Path(os.getenv('SUNFISH_WINDOW_COVERAGE_CAPTURE',t)).resolve();p.mkdir(parents=True,exist_ok=True)
   code='#[derive(Clone,Copy,Debug,PartialEq,Eq)]pub struct RegistryWireHeader{pub at:Option<u64>}\n#[path='+json.dumps(str(ROOT/'rust/src/qcom_elf_transmit_work.rs'))+']mod model;use model::*;\n#[path='+json.dumps(str(ROOT/'tests/sunfish_elf_window_coverage_cases.rs'))+']mod cases;'
   (p/'model.rs').write_text(code);args=['rustc','--edition=2024','--test','--cfg','feature="sunfish-elf-window-coverage"','--emit',f'link,dep-info={p/"model.d"}',str(p/'model.rs'),'-o',str(p/'model')]
   subprocess.run(args,check=True,capture_output=True);z=subprocess.run([str(p/'model')],check=True,capture_output=True,text=True);self.assertIn('4 passed; 0 failed',z.stdout)
   paths={Path(v).resolve()for v in shlex.split((p/'model.d').read_text().splitlines()[0].split(': ',1)[1])};sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();(p/'compiled-source.json').write_text(json.dumps({'args':args,'dependencies':{str(q):sha(q)for q in sorted(paths)},'binary_sha256':sha(p/'model')},indent=2)+'\n')
if __name__=='__main__':unittest.main()
