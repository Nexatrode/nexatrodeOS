from pathlib import Path
import hashlib,json,os,platform,shlex,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Model(unittest.TestCase):
 @unittest.skipUnless(platform.machine()in('arm64','aarch64'),'AArch64 NEON fixture requires an AArch64 host')
 def test_actual_table_vectors(self):
  view=Path(os.getenv('SUNFISH_TABLE_VECTOR_MODEL',str(ROOT/'rust/src/sunfish_smmu_table_vectors.rs'))).resolve();self.assertTrue(view.is_file(),'vector comparator missing')
  with tempfile.TemporaryDirectory()as temp:
   p=Path(os.getenv('SUNFISH_TABLE_VECTOR_CAPTURE',temp)).resolve();p.mkdir(parents=True,exist_ok=True)
   zero=(ROOT/'rust/src/sunfish_smmu_zero_table_groups.rs').read_text().replace('#[path="sunfish_smmu_table_vectors.rs"]','#[path='+json.dumps(str(view))+']').replace('"../../tests/sunfish_smmu_zero_table_groups_cases.rs"',json.dumps(str(ROOT/'tests/sunfish_smmu_zero_table_groups_cases.rs')))
   (p/'zero-view.rs').write_text(zero);f=p/'model.rs';f.write_text('#[path='+json.dumps(str(ROOT/'rust/src/sunfish_smmu_table_bursts.rs'))+']mod table_bursts;\n#[path='+json.dumps(str(p/'zero-view.rs'))+']mod candidate;\n')
   args=['rustc','+nightly-2026-09-25','--edition=2024','--test','--cfg','feature="sunfish-smmu-table-vectors"',str(f),'--emit',f'link,dep-info={p/"model.d"}','-o',str(p/'model')]
   z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);deps={str(q):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted({Path(x).resolve()for x in shlex.split((p/'model.d').read_text().splitlines()[0].split(': ',1)[1])})};(p/'compiled-source.json').write_text(json.dumps({'args':args,'dependencies':deps,'binary_sha256':hashlib.sha256((p/'model').read_bytes()).hexdigest()},indent=2)+'\n');z=subprocess.run([str(p/'model'),'--test-threads=1'],capture_output=True,text=True);(p/'result.log').write_text(z.stdout+z.stderr);self.assertEqual(z.returncode,0,z.stdout+z.stderr);self.assertEqual(sum('table_vectors_'in line and line.endswith(' ... ok')for line in z.stdout.splitlines()),6,z.stdout)
if __name__=='__main__':unittest.main()
