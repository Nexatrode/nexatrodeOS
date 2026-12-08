from pathlib import Path
import hashlib,json,os,shlex,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Model(unittest.TestCase):
 def test_actual_prepared_model(self):
  view=Path(os.getenv('SUNFISH_PREPARED_REGISTER_MODEL',str(ROOT/'rust/src/sunfish_smmu_prepared_registers.rs'))).resolve();self.assertTrue(view.is_file(),'prepared register model missing')
  with tempfile.TemporaryDirectory()as temp:
   p=Path(os.getenv('SUNFISH_PREPARED_REGISTER_CAPTURE',temp)).resolve();p.mkdir(parents=True,exist_ok=True);f=p/'model.rs';f.write_text('#[path='+json.dumps(str(view))+']mod candidate;\n');args=['rustc','+nightly-2026-09-25','--edition=2024','--test',str(f),'--emit',f'link,dep-info={p/"model.d"}','-o',str(p/'model')]
   z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);deps={str(q):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted({Path(x).resolve()for x in shlex.split((p/'model.d').read_text().splitlines()[0].split(': ',1)[1])})};(p/'compiled-source.json').write_text(json.dumps({'args':args,'dependencies':deps,'binary_sha256':hashlib.sha256((p/'model').read_bytes()).hexdigest()},indent=2)+'\n');z=subprocess.run([str(p/'model'),'--test-threads=1'],capture_output=True,text=True);(p/'result.log').write_text(z.stdout+z.stderr);self.assertEqual(z.returncode,0,z.stdout+z.stderr);self.assertIn('10 passed; 0 failed',z.stdout)
if __name__=='__main__':unittest.main()
