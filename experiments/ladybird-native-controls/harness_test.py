#!/usr/bin/env python3
"""Exercise real result persistence; substitute only the external UTM boundary."""
import hashlib,json,plistlib,subprocess,sys,tempfile,unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import utm
from contract import SYSTEM

class ResultPersistence(unittest.TestCase):
 def run_fixture(self,registration_times_out,start_times_out=False,start_transition=False,stop_transition=False,start_status="running",exercise_failed=False,console_locked=False,qmp_only=False,delete_mode=None):
  with tempfile.TemporaryDirectory(prefix='ladybird-harness-test-') as directory,ExitStack() as stack:
   stage=Path(directory);loader=stage/'loader.img';loader.write_bytes(b'disposable-not-booted')
   (stage/'input.system').write_text(SYSTEM)
   manifest=dict(inputs={},port_sources={},artifacts={'loader.img':hashlib.sha256(loader.read_bytes()).hexdigest()},saved_data_used=False,storage=False,network=True,certificate_verification=True,regular_vm_touched=False,pixel_wifi_touched=False)
   (stage/'build.json').write_text(json.dumps(manifest))
   template=stage/'template.plist';template.write_bytes(plistlib.dumps(dict(System=dict(Architecture='aarch64',CPUCount=4),QEMU=dict(Hypervisor=True),Information={},Display=[{}])))
   registered=[True];active=[False];transitions=[int(start_transition),0]
   def external_control(*args):
    if args==('list',):
     if registration_times_out:raise subprocess.TimeoutExpired(['utmctl','list'],40)
     return subprocess.CompletedProcess(args,0,json.loads((stage/'session.json').read_text())['uuid'] if registered[0] else '','')
    if args[0]=='start':
     if start_times_out:
      active[0]=True;raise subprocess.TimeoutExpired(['utmctl','start'],40)
     if exercise_failed:active[0]=True;return subprocess.CompletedProcess(args,0,'','')
     return subprocess.CompletedProcess(args,1,'','deliberate pre-boot rejection')
    if args[0]=='status':
     if active[0] and transitions[0]:transitions[0]-=1;return subprocess.CompletedProcess(args,0,'starting\n','')
     if not active[0] and transitions[1]:transitions[1]-=1;return subprocess.CompletedProcess(args,0,'stopping\n','')
     return subprocess.CompletedProcess(args,0,start_status+'\n' if active[0] else 'stopped\n','')
    if args[0]=='stop':active[0]=False;transitions[1]=int(stop_transition);return subprocess.CompletedProcess(args,0,'','')
    if args[0]=='delete':
     assert not active[0],'cannot delete a running fixture'
     if delete_mode!='registry':registered[0]=False
     if delete_mode!='bundle':__import__('shutil').rmtree(json.loads((stage/'session.json').read_text())['bundle'])
     return subprocess.CompletedProcess(args,0,'','')
    raise AssertionError(args)
   if exercise_failed:
    from types import SimpleNamespace
    def send(command,*args):
     if command=='quit':active[0]=False
    stack.enter_context(patch.object(utm,'QmpPipe',return_value=SimpleNamespace(connect=lambda:None,close=lambda:None,send=send)))
    def failed_exercise(q,trace,*args):trace.write_text('failed disposable exercise');return dict(passed=False)
    stack.enter_context(patch.object(utm,'exercise',side_effect=failed_exercise))
   if start_status=='started' or delete_mode:
    ticks=iter(range(0,10000,10))
    stack.enter_context(patch.object(utm.time,'monotonic',side_effect=lambda:next(ticks)))
    stack.enter_context(patch.object(utm.time,'sleep'))
   stack.enter_context(patch.object(utm,'serving',lambda _:__import__('contextlib').nullcontext()));stack.enter_context(patch.object(utm,'STAGE',stage));stack.enter_context(patch.object(utm,'locked',return_value=console_locked));stack.enter_context(patch.object(utm,'ctl',side_effect=external_control))
   stack.enter_context(patch.object(utm.subprocess,'run',return_value=subprocess.CompletedProcess(['open'],0)))
   stack.enter_context(patch.object(sys,'argv',['utm.py','--template',str(template),'--boots','1']+(['--qmp-only'] if qmp_only else [])))
   with self.assertRaises((subprocess.TimeoutExpired,AssertionError,TimeoutError)):utm.main()
   return json.loads((stage/'validation.json').read_text())
 def test_failed_exercise_never_passes(self):
  result=self.run_fixture(False,exercise_failed=True)
  self.assertFalse(result['passed']);self.assertEqual(result['boots'],[])
 def test_unknown_registration_does_not_claim_deletion(self):
  result=self.run_fixture(True)
  self.assertFalse(result['passed']);self.assertFalse(result.get('disposable_fixture_deleted',False))
  self.assertTrue(result.get('cleanup_pending'))
  self.assertEqual(result['boots'],[])
 def test_confirmed_delete_clears_the_fixture(self):
  result=self.run_fixture(False)
  self.assertFalse(result['passed']);self.assertTrue(result['disposable_fixture_deleted'])
  self.assertFalse(result.get('cleanup_pending'))
  self.assertEqual(result['boots'],[])
 def test_start_timeout_after_side_effect_stops_and_deletes(self):
  result=self.run_fixture(False,True)
  self.assertFalse(result['passed']);self.assertTrue(result.get('disposable_fixture_deleted',False))
  self.assertFalse(result.get('cleanup_pending'));self.assertFalse(result.get('cleanup_error'))
  self.assertEqual(result['boots'],[])
 def test_timed_out_start_waits_for_stable_state(self):
  result=self.run_fixture(False,True,start_transition=True)
  self.assertTrue(result.get('disposable_fixture_deleted',False));self.assertFalse(result.get('cleanup_error'))
 def test_forced_stop_waits_for_confirmed_stop(self):
  result=self.run_fixture(False,True,stop_transition=True)
  self.assertTrue(result.get('disposable_fixture_deleted',False));self.assertFalse(result.get('cleanup_error'))
 def test_actual_utm_started_status_is_active(self):
  result=self.run_fixture(False,True,start_status='started')
  self.assertTrue(result.get('disposable_fixture_deleted',False));self.assertFalse(result.get('cleanup_error'))
 def test_qmp_only_cleans_up_while_console_locked(self):
  result=self.run_fixture(False,exercise_failed=True,console_locked=True,qmp_only=True)
  self.assertTrue(result['qmp_only']);self.assertFalse(result['passed']);self.assertTrue(result['disposable_fixture_deleted']);self.assertFalse(result.get('cleanup_error'))
 def test_locked_default_stops_before_external_control(self):
  with patch.object(sys,'argv',['utm.py','--template','unused.plist']),patch.object(utm,'locked',return_value=True),patch.object(utm,'ctl') as control:
   with self.assertRaises(RuntimeError):utm.main()
   control.assert_not_called()
 def test_delete_success_with_bundle_remaining_is_not_confirmed(self):
  result=self.run_fixture(False,delete_mode='bundle')
  self.assertFalse(result.get('disposable_fixture_deleted',False));self.assertTrue(result.get('cleanup_error'));self.assertFalse(result['passed'])
 def test_delete_success_with_registry_remaining_is_not_confirmed(self):
  result=self.run_fixture(False,delete_mode='registry')
  self.assertFalse(result.get('disposable_fixture_deleted',False));self.assertTrue(result.get('cleanup_error'));self.assertFalse(result['passed'])
if __name__=='__main__':unittest.main()
