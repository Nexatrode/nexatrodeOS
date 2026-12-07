"""Actual profiling helper covers publication inside a service call."""
from pathlib import Path
import os,json,hashlib,shlex,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_elf_service_io_test as base
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Scope(unittest.TestCase):
 def test_actual_full_service_scope(self):
  captured={}
  def intercept(args,*a,**kw):
   if args[0]=='rustc':captured.update(code=next(Path(x)for x in args if str(x).endswith('/fixture.rs')).read_text());raise Stop()
   raise AssertionError(args)
  with patch.dict(os.environ,{'SUNFISH_ELF_SERVICE_SOURCE':os.getenv('SUNFISH_FULL_SERVICE_SCOPE_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_service_io.rs'))}):
   try:
    with patch.object(base.subprocess,'run',intercept):base.Scope('test_actual_scope_and_native_counters').test_actual_scope_and_native_counters()
   except Stop:pass
  code=captured['code'].split('#[test]')[0].replace('complete_inside:bool','complete_inside:bool,publish_inside:bool').replace('complete_inside:false','complete_inside:false,publish_inside:false').replace('self.seen.push(o.io.timing.enabled());','self.seen.push(o.io.timing.enabled());if self.publish_inside{o.elf=Some(Elf{published:Some(100),done:None});}')+r'''
#[test]fn publication_inside_initially_unpublished_absent_or_unmatched_pass_is_measured(){for mode in 0..3{let mut r=runtime();if let Some(Stage::Services(o))=r.stage.as_mut(){match mode{0=>o.elf.as_mut().unwrap().published=None,1=>o.elf=None,_=>o.matched=false}}r.publish_inside=true;r.service_pass_with_elf_io(&mut Startup).unwrap();assert_eq!(owner(&r).io.timing.total[0],27,"publication-inside-pass must not leave receive operations untimed");assert_eq!(r.seen,[true]);assert_eq!(r.elf_service_io,[1,1,0,0]);assert_eq!(owner(&r).io.toggles,[true,false]);assert_eq!(r.wire,["status","cursor","barrier"]);assert_eq!(r.calls,1);r.complete_inside=true;r.service_pass_with_elf_io(&mut Startup).unwrap();assert_eq!(owner(&r).io.timing.total[0],54);assert_eq!(r.calls,2);assert!(!owner(&r).io.timing.enabled());r.service_pass_with_elf_io(&mut Startup).unwrap();assert_eq!(owner(&r).io.timing.total[0],54);assert_eq!(r.elf_service_io,[2,2,0,0]);assert_eq!(r.seen,[true,true,false]);}}
#[test]fn prior_enabled_and_errors_preserve_scope_and_result(){for prior in [false,true]{for error in [None,Some(0x55)]{let mut a=runtime();let mut b=runtime();a.error=error;b.error=error;a.publish_inside=true;b.publish_inside=true;if let Some(Stage::Services(o))=a.stage.as_mut(){o.elf=None;o.io.timing.enable(prior)}if let Some(Stage::Services(o))=b.stage.as_mut(){o.elf=None;o.io.timing.enable(prior)}let original=b.service_pass(&mut Startup);let measured=a.service_pass_with_elf_io(&mut Startup);assert_eq!(original,measured);assert_eq!(a.wire,b.wire);assert_eq!(a.calls,b.calls);assert_eq!(owner(&a).io.timing.enabled(),prior);assert_eq!(owner(&a).io.toggles,if prior{vec![]}else{vec![true,false]});assert_eq!(a.elf_service_io,[1,u32::from(!prior),u32::from(prior),u32::from(error.is_some())]);}}}
#[test]fn missing_stage_and_completed_trace_do_not_open(){for stage in [None,Some(Stage::Other)]{let mut r=runtime();r.stage=stage;assert_eq!(r.service_pass_with_elf_io(&mut Startup),Err(0x50));assert_eq!(r.calls,1);assert_eq!(r.elf_service_io,[0;4]);}let mut r=runtime();if let Some(Stage::Services(o))=r.stage.as_mut(){o.elf.as_mut().unwrap().done=Some(200)}r.service_pass_with_elf_io(&mut Startup).unwrap();assert_eq!(r.seen,[false]);assert!(owner(&r).io.toggles.is_empty());assert_eq!(r.elf_service_io,[0;4]);}
#[test]fn counters_saturate_without_skipping_the_handler(){let mut r=runtime();r.elf_service_io=[u32::MAX;4];r.error=Some(0x55);assert_eq!(r.service_pass_with_elf_io(&mut Startup),Err(0x55));assert_eq!(r.calls,1);assert_eq!(r.elf_service_io,[u32::MAX;4]);assert!(!owner(&r).io.timing.enabled());}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_FULL_SERVICE_SCOPE_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True);f=p/'fixture.rs';f.write_text(code);args=['rustc','+nightly-2026-09-25','--edition=2024','--test','-Adead_code','--cfg','feature="sunfish-elf-full-service-costs"',str(f),'--emit',f'link,dep-info={p/"fixture.d"}','-o',str(p/'fixture')]
   if os.getenv('SUNFISH_FULL_SERVICE_SCOPE_DISABLE_FEATURE'):
    i=args.index('--cfg');del args[i:i+2]
   pre=args.copy();pre[pre.index('--emit')+1]=f'dep-info={p/"fixture-pre.d"}';z=subprocess.run(pre,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr)
   def inputs(dep):
    paths={Path(x).resolve()for x in shlex.split(dep.read_text().splitlines()[0].split(': ',1)[1])};return {str(x):hashlib.sha256(x.read_bytes()).hexdigest()for x in paths}
   before=inputs(p/'fixture-pre.d')
   z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);self.assertEqual(before,inputs(p/'fixture.d'));paths={Path(x).resolve()for x in shlex.split((p/'fixture.d').read_text().splitlines()[0].split(': ',1)[1])};(p/'compiler.json').write_text(json.dumps({'args':args,'binary_sha256':hashlib.sha256((p/'fixture').read_bytes()).hexdigest(),'dependencies':{str(x):hashlib.sha256(x.read_bytes()).hexdigest()for x in paths}},indent=2)+'\n');z=subprocess.run([str(p/'fixture'),'--test-threads=1'],capture_output=True,text=True);print(z.stdout,flush=True);self.assertEqual(z.returncode,0,z.stdout+z.stderr)
if __name__=='__main__':unittest.main()
