# SPDX-License-Identifier: BSD-2-Clause
"""Exercise the disposable runtime boundary, attestation and deletion policy."""
import copy,importlib.util,json,plistlib,subprocess,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
class RuntimeBoundary(unittest.TestCase):
 def api(self):
  path=HERE/'runtime_utm.py';self.assertTrue(path.exists(),'owned runtime harness missing')
  spec=importlib.util.spec_from_file_location('runtime_under_test',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 def fixture(self,m,stage):
  tag=str(uuid.uuid4()).upper();bundle=stage/('Runtime-'+tag);bundle.mkdir();launcher=stage/'runtime-tools/QEMULauncher';launcher.parent.mkdir();launcher.write_bytes(b'test launcher')
  engine=stage/'test-engine';engine.write_bytes(b'test engine');source=stage/'test-source';source.write_bytes(b'original launcher')
  commands=[m.command(launcher,engine,bundle,tag,i) for i in (1,2)]
  cfg=m.configuration(commands);(stage/'config-visible.plist').write_bytes(plistlib.dumps(cfg))
  for i,args in enumerate(commands,1):(stage/f'runtime-command-{i}.json').write_text(json.dumps(args))
  v=dict(passed=True,disposable_fixture_deleted=True,runtime_only=True,utm_application_used=False,utm_registered=False,uuid=tag,bundle=str(bundle),configuration_sha256=m.sha(stage/'config-visible.plist'),runtime_identity=dict(engine=str(engine),engine_sha256=m.sha(engine),launcher=str(launcher),launcher_sha256=m.sha(launcher),source_launcher=str(source),source_launcher_sha256=m.sha(source)),boots=[{},{}],process_cleanup=[dict(boot=i,pid=99999990+i,exited=True,exit_code=0) for i in (1,2)])
  return v,bundle,engine,source
 def test_command_has_only_the_disposable_profile(self):
  m=self.api();bundle=Path('/tmp/Runtime-test');args=m.command(Path('/tmp/launcher'),Path('/tmp/engine'),bundle,'TEST',1)
  self.assertEqual(args[args.index('-accel')+1],'hvf');self.assertEqual(args[args.index('-smp')+1],'cpus=4,sockets=1,cores=4,threads=1');self.assertEqual(args[args.index('-m')+1],'2048')
  m.validate_command(args,Path('/tmp/launcher'),Path('/tmp/engine'),bundle,'TEST',1)
  for extra in (['-drive','file=/tmp/private'],['-device','virtio-blk-device'],['-fsdev','local,path=/Users'],['-netdev','user,id=other,hostfwd=tcp::9000-:22']):
   with self.assertRaises(AssertionError):m.validate_command(args+extra,Path('/tmp/launcher'),Path('/tmp/engine'),bundle,'TEST',1)
  altered=args.copy();altered[altered.index('-accel')+1]='tcg'
  with self.assertRaises(AssertionError):m.validate_command(altered,Path('/tmp/launcher'),Path('/tmp/engine'),bundle,'TEST',1)
 def test_cleanup_keeps_live_process_and_non_owned_paths(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as d:
   stage=Path(d);tag=str(uuid.uuid4()).upper();bundle=stage/('Runtime-'+tag);bundle.mkdir();(bundle/'test').write_text('keep')
   p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'])
   try:
    with self.assertRaises(AssertionError):m.clean_bundle(stage,bundle,tag,[p])
    self.assertTrue((bundle/'test').exists());self.assertIsNone(p.poll())
   finally:p.terminate();p.wait(timeout=10)
   outside=stage/'regular-vm';outside.mkdir()
   with self.assertRaises(AssertionError):m.clean_bundle(stage,outside,tag,[p])
   self.assertTrue(outside.exists());m.clean_bundle(stage,bundle,tag,[p]);self.assertFalse(bundle.exists());self.assertTrue(stage.exists())
 def test_attestation_accepts_two_clean_runtime_boots(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as d:
   stage=Path(d);v,bundle,engine,source=self.fixture(m,stage);bundle.rmdir()
   with patch.object(m,'ENGINE',engine),patch.object(m,'SOURCE_LAUNCHER',source):m.require_runtime(v,stage)
 def test_attestation_rejects_bad_identity_or_incomplete_cleanup(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as d:
   stage=Path(d);v,bundle,engine,source=self.fixture(m,stage);bundle.rmdir()
   with patch.object(m,'ENGINE',engine),patch.object(m,'SOURCE_LAUNCHER',source):
    for path,value in ((('runtime_identity','engine_sha256'),'0'*64),(('runtime_identity','source_launcher_sha256'),'0'*64),(('runtime_only',),False),(('utm_registered',),True),(('boots',),[{}]),(('process_cleanup',),[dict(boot=1,pid=10,exited=False,exit_code=0)])):
     bad=copy.deepcopy(v);target=bad
     for name in path[:-1]:target=target[name]
     target[path[-1]]=value
     with self.assertRaises(AssertionError):m.require_runtime(bad,stage)
    bundle.mkdir()
    with self.assertRaises(AssertionError):m.require_runtime(v,stage)
 def test_command_or_configuration_tampering_is_rejected(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as d:
   stage=Path(d);v,bundle,engine,source=self.fixture(m,stage);bundle.rmdir()
   with patch.object(m,'ENGINE',engine),patch.object(m,'SOURCE_LAUNCHER',source):
    p=stage/'runtime-command-1.json';args=json.loads(p.read_text());p.write_text(json.dumps(args+['-drive','file=/tmp/wallet']))
    with self.assertRaises(AssertionError):m.require_runtime(v,stage)
    p.write_text(json.dumps(args));cfg=plistlib.loads((stage/'config-visible.plist').read_bytes());cfg['Drive']=['private'];(stage/'config-visible.plist').write_bytes(plistlib.dumps(cfg));v['configuration_sha256']=m.sha(stage/'config-visible.plist')
    with self.assertRaises(AssertionError):m.require_runtime(v,stage)
class FailureSnapshot(unittest.TestCase):
 def api(self):
  spec=importlib.util.spec_from_file_location('runtime_diagnostics',HERE/'runtime_utm.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  self.assertTrue(hasattr(m,'capture_failure'),'failure state is lost before disposable guest cleanup');return m
 def test_keeps_scanout_and_only_ring_counters(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as d:
   stage=Path(d);(stage/'normal-report.txt').write_text("9 - Page(4 KiB): 'frame_mr_input_handoff_000000000' @ 0x00004db31000\n")
   class Monitor:
    def send(self,name,args=None):
     if name=='query-status':return {'return':{'running':True,'singlestep':False,'status':'running'}}
     if name=='screendump':Path(args['filename']).write_bytes(b'P6\n1 1\n255\nabc');return {'return':{}}
     if name=='human-monitor-command':
      if args!={'command-line':'xp /3wx 0x4db31000'}:raise AssertionError('diagnostics read beyond counters')
      return {'return':'000000004db31000: 0x00000140 0x00000140 0x00000000'}
     raise AssertionError(name)
   m.capture_failure(Monitor(),stage,2)
   result=json.loads((stage/'boot-2-failure.json').read_text())
   self.assertEqual(result['status']['return']['status'],'running')
   self.assertEqual(result['input_ring']['return'],'000000004db31000: 0x00000140 0x00000140 0x00000000')
   self.assertEqual((stage/'boot-2-failure.ppm').read_bytes(),b'P6\n1 1\n255\nabc')
 def test_unavailable_diagnostics_preserve_other_evidence(self):
  m=self.api()
  with tempfile.TemporaryDirectory() as d:
   stage=Path(d);(stage/'normal-report.txt').write_text('no matching physical region')
   class Monitor:
    def send(self,name,args=None):
     if name=='query-status':return {'return':{'running':True,'singlestep':False,'status':'running'}}
     raise RuntimeError('deliberate QMP capture failure')
   m.capture_failure(Monitor(),stage,1)
   result=json.loads((stage/'boot-1-failure.json').read_text())
   self.assertEqual(result['status']['return']['status'],'running');self.assertIn('error',result['scanout']);self.assertIn('error',result['input_ring'])
if __name__=='__main__':unittest.main()
