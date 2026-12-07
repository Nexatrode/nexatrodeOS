"""Current source IDs preserve every basename collision and reject omissions."""
from pathlib import Path
import hashlib,json,unittest,os,subprocess,tempfile,shlex
ROOT=Path(__file__).resolve().parents[1]
def source_map():
 out={}
 for f in sorted([*Path('rust/src').rglob('*.rs'),*Path('tests').rglob('*.rs')]):
  h=2166136261
  for b in f.name.encode():h=((h^b)*16777619)&0xffffffff
  out.setdefault(f'{h:08X}',[]).append({'file':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'lines':len(f.read_text().splitlines())})
 return {'algorithm':'FNV1a32 UTF8 basename; line is actual compiled caller Location','by_file_id':out,'collision_ids':[k for k,v in out.items()if len(v)>1]}
class SourceMap(unittest.TestCase):
 def test_complete_current_sources_and_explicit_collisions(self):
  value=source_map();self.assertGreater(sum(map(len,value['by_file_id'].values())),100);self.assertEqual(sum(map(len,value['by_file_id'].values())),len([*Path('rust/src').rglob('*.rs'),*Path('tests').rglob('*.rs')]));self.assertEqual(value['collision_ids'],[k for k,v in value['by_file_id'].items()if len(v)>1]);self.assertEqual(len({f['file']for v in value['by_file_id'].values()for f in v}),sum(map(len,value['by_file_id'].values())))
 def test_actual_native_basename_ids_match_every_mapped_source(self):
  paths=sorted([*Path('rust/src').rglob('*.rs'),*Path('tests').rglob('*.rs')]);names=[str(f)for f in paths];expected=[]
  for name in names:
   h=2166136261
   for b in Path(name).name.encode():h=((h^b)*16777619)&0xffffffff
   expected.append(f'{h:08X}')
  origin=ROOT/'rust/src/qcom_glink_wrq_callsite.rs';prefix=origin.read_text().split('#[derive(Clone,Copy,Default)]')[0].replace('//!','//');code='#[allow(unused_imports,dead_code)]mod actual{'+prefix+'}fn main(){for name in '+json.dumps(names)+'{println!("{:08X}",actual::SampleSite::file_id(name));}}'
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_CHECKED_MAP_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True);f=p/'ids.rs';f.write_text(code);args=['rustc','+nightly-2026-09-25','--edition=2024',str(f),'--emit',f'link,dep-info={p/"ids.d"}','-o',str(p/'ids')];z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);z=subprocess.run([str(p/'ids')],capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);self.assertEqual(z.stdout.splitlines(),expected);(p/'compile.json').write_text(json.dumps({'origin':str(origin),'origin_sha256':hashlib.sha256(origin.read_bytes()).hexdigest(),'prefix_sha256':hashlib.sha256(prefix.encode()).hexdigest(),'args':args,'source_sha256':hashlib.sha256(code.encode()).hexdigest(),'binary_sha256':hashlib.sha256((p/'ids').read_bytes()).hexdigest()},indent=2)+'\n')
if __name__=='__main__':unittest.main()
