"""Durable Wi-Fi material survives cache loss without rewriting sealed bytes."""
from pathlib import Path
import hashlib, importlib.util, json, shutil, subprocess, tempfile, unittest
ROOT=Path(__file__).resolve().parents[1]
MODULE=ROOT/'platforms/sunfish/wifi-workspace.py'

class Workspace(unittest.TestCase):
 def load(self):
  self.assertTrue(MODULE.is_file(),'tracked durable workspace implementation is missing')
  spec=importlib.util.spec_from_file_location('wifi_workspace',MODULE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 def fixture(self,r):
  p=r/'.cache/sunfish-native-wifi/private/example';p.mkdir(parents=True);(p/'fastboot.img').write_bytes(b'independent-image-bytes')
  source=r/'source.rs';source.write_bytes(b'original source');sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
  (p/'source-bindings.json').write_text(json.dumps({str(source):sha(source)}));(p/'manifest.json').write_text(json.dumps({'verification_complete':True,'device_actions':[],'source_revision':'a'*40,'artifacts':{'fastboot.img':{'bytes':len(b'independent-image-bytes'),'sha256':sha(p/'fastboot.img')},'source-bindings.json':{'bytes':(p/'source-bindings.json').stat().st_size,'sha256':sha(p/'source-bindings.json')}}}));return p
 def test_archive_is_self_contained_after_cache_and_current_source_change(self):
  m=self.load()
  with tempfile.TemporaryDirectory()as t:
   r=Path(t);p=self.fixture(r);index=m.snapshot(r,p);expected=(p/'manifest.json').read_bytes();m.prepare(r);self.assertEqual((r/'.wifi/evidence/sunfish-native-wifi/private/example/manifest.json').read_bytes(),expected)
   self.assertTrue((r/'.cache/sunfish-native-wifi').is_symlink());(r/'.cache/sunfish-native-wifi').unlink();shutil.rmtree(r/'.cache');(r/'source.rs').write_text('new source')
   self.assertTrue(m.verify_snapshot(r,index));m.prepare(r);self.assertTrue((r/'.cache/sunfish-native-wifi/private/example/fastboot.img').is_file());self.assertTrue(m.verify_snapshot(r,index))
 def test_atomic_rename_refuses_even_an_existing_empty_destination(self):
  m=self.load()
  with tempfile.TemporaryDirectory()as t:
   r=Path(t);src=r/'source';dst=r/'destination';src.mkdir();dst.mkdir();(src/'keep').write_text('data');before=dst.stat().st_ino
   with self.assertRaises(FileExistsError):m.rename_noreplace(src,dst)
   self.assertEqual(dst.stat().st_ino,before);self.assertEqual((src/'keep').read_text(),'data')
 def test_resume_after_rename_before_link_and_idempotence(self):
  m=self.load()
  with tempfile.TemporaryDirectory()as t:
   r=Path(t);p=self.fixture(r);dst=r/'.wifi/evidence/sunfish-native-wifi';dst.parent.mkdir(parents=True);(r/'.cache/sunfish-native-wifi').rename(dst);m.prepare(r);m.prepare(r);self.assertEqual((r/'.cache/sunfish-native-wifi/private/example/fastboot.img').read_bytes(),b'independent-image-bytes')
 def test_conflicting_real_directory_and_escape_link_are_not_overwritten(self):
  m=self.load()
  for mode in ['real','escape']:
   with self.subTest(mode=mode),tempfile.TemporaryDirectory()as t:
    r=Path(t);cache=r/'.cache/sunfish-native-wifi';cache.parent.mkdir();dest=r/'.wifi/evidence/sunfish-native-wifi';dest.mkdir(parents=True);(dest/'keep').write_text('durable')
    if mode=='real':cache.mkdir();(cache/'keep').write_text('unrelated')
    else:cache.symlink_to(r/'outside',target_is_directory=True)
    with self.assertRaises((ValueError,FileExistsError)):m.prepare(r)
    self.assertEqual((dest/'keep').read_text(),'durable');self.assertTrue(cache.exists()or cache.is_symlink())
 def test_missing_changed_objects_and_stale_digest_reject(self):
  m=self.load()
  for mutation in ['missing','changed','index']:
   with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as t:
    r=Path(t);index=m.snapshot(r,self.fixture(r));v=json.loads(index.read_text());digest=next(iter(v['objects']));f=r/'.wifi/objects/sha256'/digest
    if mutation=='missing':f.unlink()
    elif mutation=='changed':f.chmod(0o600);f.write_bytes(b'corrupt')
    else:v['objects'][digest]['bytes']+=1;index.write_text(json.dumps(v))
    with self.assertRaises((ValueError,FileNotFoundError)):m.verify_snapshot(r,index)
 def test_omitting_binding_and_object_together_cannot_hide_required_source(self):
  m=self.load()
  with tempfile.TemporaryDirectory()as t:
   r=Path(t);index=m.snapshot(r,self.fixture(r));v=json.loads(index.read_text());key=str(r/'source.rs');h=v['bindings'].pop(key)
   if h not in v['bindings'].values():del v['objects'][h]
   index.write_text(json.dumps(v))
   with self.assertRaises(ValueError):m.verify_snapshot(r,index)
 def test_snapshot_index_cannot_be_replaced_by_changed_release(self):
  m=self.load()
  with tempfile.TemporaryDirectory()as t:
   r=Path(t);p=self.fixture(r);index=m.snapshot(r,p);original=index.read_bytes();v=json.loads((p/'manifest.json').read_text());v['source_revision']='b'*40;(p/'manifest.json').write_text(json.dumps(v))
   with self.assertRaises(FileExistsError):m.snapshot(r,p)
   self.assertEqual(index.read_bytes(),original)
 def test_tracked_baseline_anchors_an_internally_valid_index(self):
  m=self.load()
  with tempfile.TemporaryDirectory()as t:
   r=Path(t);index=m.snapshot(r,self.fixture(r));v=json.loads(index.read_text());p=Path(v['profile']);pin={'version':1,'profile':p.name,'source_revision':v['source_revision'],'image_sha256':v['bindings'][str(p/'fastboot.img')],'manifest_sha256':v['manifest_sha256'],'snapshot_index_sha256':hashlib.sha256(index.read_bytes()).hexdigest()};d=r/'platforms/sunfish';d.mkdir(parents=True);(d/'wifi-storage-baseline.json').write_text(json.dumps(pin));self.assertTrue(m.verify_baseline(r));index.write_text(json.dumps(v,indent=4));self.assertTrue(m.verify_snapshot(r,index))
   with self.assertRaises(ValueError):m.verify_baseline(r)
 def test_artifact_traversal_and_changed_source_reject_before_snapshot(self):
  m=self.load()
  for mutation in ['artifact','source']:
   with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as t:
    r=Path(t);p=self.fixture(r)
    if mutation=='artifact':v=json.loads((p/'manifest.json').read_text());v['artifacts']['../../outside']={'bytes':0,'sha256':'0'*64};(p/'manifest.json').write_text(json.dumps(v))
    else:(r/'source.rs').write_text('changed')
    with self.assertRaises((ValueError,FileNotFoundError)):m.snapshot(r,p)
 def test_protected_data_is_ignored_and_future_targets_are_disposable(self):
  m=self.load();self.assertEqual(subprocess.run(['git','check-ignore','-q','.wifi/inputs/private-modem.mbn'],cwd=ROOT).returncode,0)
  with tempfile.TemporaryDirectory()as t:
   r=Path(t);self.assertEqual(m.release_path(r,'test-v1'),r/'.wifi/releases/test-v1');self.assertEqual(m.target_path(r,'test-v1'),r/'.cache/sunfish-wifi-build/test-v1')
   for label in ['../escape','/absolute','a/b','']:
    with self.assertRaises(ValueError):m.release_path(r,label)
 def test_unrelated_journal_is_never_overwritten(self):
  m=self.load()
  with tempfile.TemporaryDirectory()as t:
   r=Path(t);d=r/'.wifi';d.mkdir();f=d/'storage-registry.json';f.write_bytes(b'unrelated user data')
   with self.assertRaises((ValueError,FileExistsError,json.JSONDecodeError)):m.prepare(r)
   self.assertEqual(f.read_bytes(),b'unrelated user data')
 def test_snapshot_refuses_symlinked_index_directory_before_writing(self):
  m=self.load()
  with tempfile.TemporaryDirectory()as t:
   r=Path(t);p=self.fixture(r);outside=r/'outside';outside.mkdir();(r/'.wifi').mkdir();(r/'.wifi/snapshots').symlink_to(outside,target_is_directory=True)
   with self.assertRaises(ValueError):m.snapshot(r,p)
   self.assertEqual(list(outside.iterdir()),[])
 def test_racing_snapshot_index_install_cannot_replace_other_bytes(self):
  from unittest.mock import patch
  m=self.load()
  with tempfile.TemporaryDirectory()as t:
   r=Path(t);p=self.fixture(r);original=m.atomic_json;victim=r/'.wifi/snapshots/example.json'
   def race(f,value,*a,**kw):
    if Path(f).resolve()==victim.resolve():victim.parent.mkdir(parents=True,exist_ok=True);victim.write_bytes(b'concurrent user data')
    return original(f,value,*a,**kw)
   with patch.object(m,'atomic_json',race),self.assertRaises(FileExistsError):m.snapshot(r,p)
   self.assertEqual(victim.read_bytes(),b'concurrent user data')
if __name__=='__main__':unittest.main()
