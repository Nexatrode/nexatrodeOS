"""Current bounded admission model with independent interval/count oracles."""
from pathlib import Path
import hashlib,json,os,shlex,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Model(unittest.TestCase):
 def test_actual_admission_model(self):
  view=Path(os.getenv('SUNFISH_ELF_ADMISSION_MODEL_VIEW',str(ROOT/'rust/src/qcom_elf_admission_domain.rs'))).resolve();self.assertTrue(view.is_file(),'admission model missing')
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_ELF_ADMISSION_MODEL_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True);f=p/'model.rs';f.write_text('#[path='+json.dumps(str(ROOT/'rust/src/qcom_registry_domain_costs.rs'))+']mod registry;pub use registry::RegistryDomainCosts;\n#[path='+json.dumps(str(view))+']mod admission;\n');args=['rustc','+nightly-2026-09-25','--edition=2024','--test',str(f),'--emit',f'link,dep-info={p/"model.d"}','-o',str(p/'model')]
   def deps(d):return{str(q):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted({Path(x).resolve()for x in shlex.split(d.read_text().splitlines()[0].split(': ',1)[1])})}
   pre=args.copy();pre[pre.index('--emit')+1]=f'dep-info={p/"model-pre.d"}';z=subprocess.run(pre,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);before=deps(p/'model-pre.d');z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);after=deps(p/'model.d');self.assertEqual(before,after)
   (p/'compiled-source.json').write_text(json.dumps({'compiler_args':args,'source_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'binary_sha256':hashlib.sha256((p/'model').read_bytes()).hexdigest(),'dependencies':after},indent=2)+'\n');z=subprocess.run([str(p/'model'),'--test-threads=1'],capture_output=True,text=True);(p/'result.log').write_text(z.stdout+z.stderr);self.assertEqual(z.returncode,0,z.stdout+z.stderr);self.assertIn('12 passed; 0 failed',z.stdout)
if __name__=='__main__':unittest.main()
