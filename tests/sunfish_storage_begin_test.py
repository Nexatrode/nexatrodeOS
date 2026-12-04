"""Execute actual startup begin and full-paint paths with real presentation gates."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tempfile,unittest
from sunfish_runtime_handoff_test import body
from sunfish_storage_paint_test import HARNESS,ROOT
CASES=r'''
#[test]fn startup_promotion_with_active_storage_defers_until_one_settled_redraw(){let mut r=runtime();r.stage=Some(Stage::Opening);r.rmtfs_report=None;r.start_active=true;reset();r.begin(&Display,&mut Startup);assert_eq!(count("show"),usize::from(!cfg!(feature="sunfish-storage-begin-paint")),"startup bypassed storage gate");r.rmtfs_report=Some(report(false,false));reset();r.full_once(&Display,false);assert_eq!(count("show"),usize::from(cfg!(feature="sunfish-storage-begin-paint")));r.full_once(&Display,false);assert_eq!(count("show"),usize::from(cfg!(feature="sunfish-storage-begin-paint")));}
#[test]fn startup_keeps_quiet_debt_and_callback_permission_is_consumed_once(){if !cfg!(feature="sunfish-storage-begin-paint"){return;}for ending in 0..3{let mut r=runtime();r.stage=Some(Stage::Opening);r.start_active=false;r.await_oack=true;reset();r.begin(&Display,&mut Startup);assert_eq!(count("show"),0);r.full_once(&Display,false);assert_eq!(count("show"),0);match ending{0=>r.await_oack=false,1=>TIME.set(TIME.get()+5000),_=>r.error=1};r.full_once(&Display,false);assert_eq!(count("show"),1,"permission was checked twice or debt lost");r.error=0;r.await_oack=false;r.full_once(&Display,false);assert_eq!(count("show"),1);}}
#[test]fn opening_idle_and_both_error_paths_remain_visible(){let mut r=runtime();r.stage=Some(Stage::Opening);r.start_active=false;reset();r.begin(&Display,&mut Startup);assert_eq!(count("show"),1);let mut r=runtime();r.error=7;r.await_oack=true;reset();r.begin(&Display,&mut Startup);assert_eq!(count("show"),1);let mut r=runtime();r.stage=Some(Stage::Opening);r.pending=1<<5;r.fail_receive=true;r.await_oack=true;reset();r.begin(&Display,&mut Startup);assert_ne!(r.error,0);assert_eq!(count("show"),1);}
'''
class Begin(unittest.TestCase):
 def test_actual_startup_and_callback_admission(self):
  source=Path(os.getenv('SUNFISH_STORAGE_BEGIN_SOURCE',str(ROOT/'rust/src/pixel_mpss_runtime.rs'))).read_text()
  names=['registry_display_busy','paint_progress','timed_show','begin']
  if 'fn request_full_show('in source:names+=['request_full_show']
  methods='\n'.join(body(source,n)for n in names)
  origin=source.index('let repaint = diagnostic::should_repaint');a=source.index('report_changed);',origin)+len('report_changed);');b=source.index('        #[cfg(feature = "sunfish-wlan-elf-registry-gap")]',a)
  server=(ROOT/'rust/src/sunfish_linux_rmtfs_server.rs').read_text();ra=server.index('pub struct Report {');rb=server.index('\n}',ra)+2
  diagnostic=(ROOT/'rust/src/pixel_mpss_runtime_diagnostic.rs').read_text();da=diagnostic.index('#[derive(Default)]\npub(super) struct OackPaintGate');db=diagnostic.index('/// First host-observed WRQ',da)
  h=HARNESS[:HARNESS.index('#[test]fn active_storage_')]+CASES
  h=h.replace('struct RuntimeDomain{','struct RuntimeDomain{pending:u64,start_active:bool,fail_receive:bool,').replace('RuntimeDomain{oack_paint_gate:','RuntimeDomain{pending:0,start_active:true,fail_receive:false,oack_paint_gate:')
  h=h.replace('impl Router{fn report','impl Router{fn capture(&mut self,_:u64)->Result<(),()>{Ok(())}fn take_other(&mut self)->u64{1}fn report')
  h=h.replace('struct Display;','struct Startup;mod irq{pub const GLINK_CHANNEL:u8=5;}struct Display;')
  h=h.replace('impl RuntimeDomain{','impl RuntimeDomain{fn dispatch_receive(&mut self,_:&mut Startup,_:u64,_:bool)->Result<(),u32>{if self.fail_receive{Err(71)}else{Ok(())}}fn fail(&mut self,_:&mut Startup,e:u32){self.error=e;}fn step_opening(&mut self,_:&mut Startup,_:bool){self.stage=Some(Stage::Services(()));self.rmtfs_report=Some(report(self.start_active,false));}')
  # begin also preserves its existing error detail assignment.
  h=h.replace('fail_receive:bool,','fail_receive:bool,detail:u32,').replace('fail_receive:false,','fail_receive:false,detail:0,')
  code=h.replace('GATE',json.dumps(str(ROOT/'rust/src/pixel_mpss_registry_paint.rs'))).replace('GAP',json.dumps(str(ROOT/'rust/src/sunfish_storage_gap_work.rs'))).replace('DIAGNOSTIC',diagnostic[da:db]).replace('REPORT',server[ra:rb]).replace('BODY',methods).replace('ADMISSION',source[a:b])
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'fixture.rs').write_text(code)
   for enabled in [False,True]:
    args=['rustc','+nightly-2026-09-25','--edition=2024','--test','-Adead_code']
    for f in ['sunfish-registry-defer-paint','sunfish-tftp-quiet-oack-experiment','sunfish-ipa-schedule-trace','sunfish-storage-interburst-work','sunfish-storage-defer-paint']+(['sunfish-storage-begin-paint']if enabled else[]):args+=['--cfg',f'feature="{f}"']
    args+=['--emit',f'link,dep-info={p/"fixture.d"}',str(p/'fixture.rs'),'-o',str(p/'fixture')]
    z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr)
    z=subprocess.run([str(p/'fixture'),'--test-threads=1'],capture_output=True,text=True)
    if dest:=os.getenv('SUNFISH_STORAGE_BEGIN_CAPTURE'):
     d=Path(dest)/str(int(enabled));d.mkdir(parents=True,exist_ok=True)
     for f in p.iterdir():shutil.copy2(f,d/f.name)
     (d/'compiler.json').write_text(json.dumps({'input':str(p/'fixture.rs'),'sha256':hashlib.sha256(code.encode()).hexdigest(),'args':args},indent=2)+'\n');(d/'run.log').write_text(z.stdout+z.stderr)
    self.assertEqual(z.returncode,0,z.stdout+z.stderr)
if __name__=='__main__':unittest.main()
