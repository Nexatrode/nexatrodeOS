"""Actual zero-group kernel: complete corruption and ordered-read contracts."""
from pathlib import Path
import hashlib,json,os,shlex,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Kernel(unittest.TestCase):
 def test_actual_prepared_kernel(self):
  view=Path(os.getenv('SUNFISH_ZERO_TABLE_VIEW',str(ROOT/'rust/src/sunfish_smmu_zero_table_groups.rs'))).resolve()
  self.assertTrue(view.is_file(),'zero-group production module missing')
  with tempfile.TemporaryDirectory(prefix='sunfish-zero-table-')as temp:
   p=Path(os.getenv('SUNFISH_ZERO_TABLE_CAPTURE',temp)).resolve();p.mkdir(parents=True,exist_ok=True)
   code='#[path='+json.dumps(str(ROOT/'rust/src/sunfish_smmu_table_bursts.rs'))+']mod table_bursts;\n#[path='+json.dumps(str(view))+']mod candidate;\n'
   f=p/'fixture.rs';f.write_text(code);binary=p/'fixture';args=['rustc','+nightly-2026-09-25','--edition=2024','--test',str(f),'--emit',f'link,dep-info={p/"fixture.d"}','-o',str(binary)]
   def inputs(d):return{str(q):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted({Path(s).resolve()for s in shlex.split(d.read_text().splitlines()[0].split(': ',1)[1])})}
   pre=args.copy();pre[pre.index('--emit')+1]=f'dep-info={p/"fixture-pre.d"}';z=subprocess.run(pre,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);before=inputs(p/'fixture-pre.d')
   z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);after=inputs(p/'fixture.d');self.assertEqual(before,after)
   (p/'compiled-source.json').write_text(json.dumps({'compiler_args':args,'source_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'dependencies':after},indent=2)+'\n')
   z=subprocess.run([str(binary),'--test-threads=1'],capture_output=True,text=True);(p/'result.log').write_text(z.stdout+z.stderr);self.assertEqual(z.returncode,0,z.stdout+z.stderr);self.assertIn('10 passed; 0 failed',z.stdout)
if __name__=='__main__':unittest.main()
