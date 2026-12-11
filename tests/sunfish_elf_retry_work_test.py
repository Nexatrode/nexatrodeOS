from pathlib import Path
import os,json,hashlib,subprocess,tempfile,unittest,shlex
ROOT=Path(__file__).resolve().parents[1]
class Model(unittest.TestCase):
 def test_actual_retry_model(self):
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_RETRY_WORK_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True);f=p/'model.rs';f.write_text('#[path='+json.dumps(str(ROOT/'rust/src/qcom_elf_retry_work.rs'))+']mod model;\n');args=['rustc','+nightly-2026-09-25','--edition=2024','--test',str(f),'--emit',f'link,dep-info={p/"model.d"}','-o',str(p/'model')];z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);deps={str(q):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted({Path(x).resolve()for x in shlex.split((p/'model.d').read_text().splitlines()[0].split(': ',1)[1])})};(p/'compiled-source.json').write_text(json.dumps({'args':args,'binary_sha256':hashlib.sha256((p/'model').read_bytes()).hexdigest(),'dependencies':deps},indent=2)+'\n');z=subprocess.run([str(p/'model')],capture_output=True,text=True);print(z.stdout,flush=True);self.assertEqual(z.returncode,0,z.stdout+z.stderr)
if __name__=='__main__':unittest.main()
