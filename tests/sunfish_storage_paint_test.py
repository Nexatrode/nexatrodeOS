"""Run actual runtime presentation predicate, paint methods and settled admission."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tempfile,unittest
from sunfish_runtime_handoff_test import body
ROOT=Path(__file__).resolve().parents[1]
HARNESS=r'''
use std::cell::{Cell,RefCell};
thread_local!{static EVENTS:RefCell<Vec<&'static str>>=const{RefCell::new(Vec::new())};static TIME:Cell<u64>=const{Cell::new(100)};}
fn event(v:&'static str){EVENTS.with_borrow_mut(|e|e.push(v));}fn counter()->u64{event("clock");TIME.replace(TIME.get()+5)}
#[path=GATE]mod gate;mod diagnostic{DIAGNOSTIC}#[path=GAP]mod gap;
#[derive(Clone,Copy)]REPORT
struct Router{busy:bool}struct RouterReport{continuation_pending:bool}impl Router{fn report(&self)->RouterReport{RouterReport{continuation_pending:self.busy}}}
enum Stage{Services(()),Opening}struct Display;impl Display{fn runtime_progress(&self,_:bool,_:u32,_:u32,_:u32,_:u32){event("paint");}fn flush(&self){event("flush");}}
struct Progress{phase:u32,wake_sent:u32,wake_received:u32}impl Progress{fn checkpoint(&mut self,p:u32){event("checkpoint");self.phase=p;}}
struct Timing;impl Timing{fn record(&mut self,_:usize,_:u64){event("timing_record");}}
struct RuntimeDomain{oack_paint_gate:diagnostic::OackPaintGate,hz:u64,stage:Option<Stage>,router:Router,rmtfs_report:Option<Report>,registry_paint:gate::Gate,error:u32,progress_trace:Progress,timing:Timing,storage_gap_counters:gap::Counters,await_oack:bool}
impl RuntimeDomain{fn awaiting_first_oack_completion(&self)->bool{event("quiet_gate");self.await_oack}fn schedule_sample(&mut self,_:usize){event("schedule");}fn record_registry_paint(&mut self,_:u64,_:u64){event("paint_record");}fn show(&self,_:&Display){event("show");}BODY
fn full_once(&mut self,display:&Display,repaint:bool){ADMISSION}
}
fn report(active:bool,failed:bool)->Report{Report{open_handles:4,requests:8,replies_queued:7,chunks:16,active_request:active,active_message:Some(3),active_write:Some(false),active_sectors_total:Some(4094),active_sectors_remaining:Some(3840),failed}}
fn runtime()->RuntimeDomain{RuntimeDomain{oack_paint_gate:diagnostic::OackPaintGate::default(),hz:1000,stage:Some(Stage::Services(())),router:Router{busy:false},rmtfs_report:Some(report(true,false)),registry_paint:gate::Gate::default(),error:0,progress_trace:Progress{phase:0,wake_sent:0,wake_received:0},timing:Timing,storage_gap_counters:gap::Counters::default(),await_oack:false}}
fn reset(){EVENTS.with_borrow_mut(|e|e.clear());}fn count(v:&str)->usize{EVENTS.with_borrow(|e|e.iter().filter(|x|**x==v).count())}
#[test]fn active_storage_postpones_paint_and_keeps_one_settled_redraw(){let mut r=runtime();reset();r.paint_progress(&Display,9);r.full_once(&Display,true);assert_eq!(r.progress_trace.phase,9);
 if cfg!(feature="sunfish-storage-defer-paint"){assert_eq!(count("paint"),0);assert_eq!(count("show"),0);assert_eq!(r.registry_paint.deferred,2);assert_eq!(count("clock"),2);assert_eq!(r.storage_gap_counters.snapshot().calls[4],0);}else{assert_eq!(count("paint"),1);assert_eq!(count("show"),1);}
 r.rmtfs_report=Some(report(false,false));reset();r.paint_progress(&Display,10);assert_eq!(count("paint"),1);r.full_once(&Display,false);assert_eq!(count("show"),usize::from(cfg!(feature="sunfish-storage-defer-paint")));r.full_once(&Display,false);assert_eq!(count("show"),usize::from(cfg!(feature="sunfish-storage-defer-paint")));}
#[test]fn stages_missing_report_and_existing_router_work_keep_their_meaning(){let mut r=runtime();for stage in [None,Some(Stage::Opening)]{r.stage=stage;assert!(!r.registry_display_busy());}r.stage=Some(Stage::Services(()));r.rmtfs_report=None;assert!(!r.registry_display_busy());r.rmtfs_report=Some(report(false,true));assert!(!r.registry_display_busy());r.rmtfs_report=Some(report(true,true));assert_eq!(r.registry_display_busy(),cfg!(feature="sunfish-storage-defer-paint"));r.router.busy=true;assert!(r.registry_display_busy());r.rmtfs_report=Some(report(false,false));reset();r.full_once(&Display,true);assert_eq!(count("show"),0);r.router.busy=false;r.full_once(&Display,false);assert_eq!(count("show"),1);}
#[test]fn errors_render_immediately_and_quiet_checkpoint_order_is_preserved(){let mut r=runtime();r.rmtfs_report=Some(report(true,true));r.router.busy=true;r.error=1;reset();r.paint_progress(&Display,11);r.full_once(&Display,false);assert_eq!(count("paint"),1);assert_eq!(count("show"),1);r.full_once(&Display,false);assert_eq!(count("show"),2);r.error=0;r.router.busy=false;r.rmtfs_report=Some(report(false,false));r.full_once(&Display,false);assert_eq!(count("show"),2);
 r.await_oack=true;reset();r.paint_progress(&Display,12);assert_eq!(r.progress_trace.phase,12);assert_eq!(count("quiet_gate"),1);assert_eq!(count("paint"),0);assert_eq!(count("flush"),0);let events=EVENTS.with_borrow(|e|e.clone());assert_eq!(events,vec!["schedule","clock","checkpoint","quiet_gate"]);}
#[test]fn storage_debt_waits_for_quiet_permission_without_another_change(){if !cfg!(feature="sunfish-storage-defer-paint"){return;}for origin in 0..2{for ending in 0..3{let mut r=runtime();if origin==0{r.paint_progress(&Display,9);}r.rmtfs_report=Some(report(false,false));r.await_oack=true;reset();r.full_once(&Display,origin==1);assert_eq!(count("show"),0,"stored debt bypassed first quiet refusal");r.full_once(&Display,false);assert_eq!(count("show"),0,"stored debt bypassed repeated quiet refusal");match ending{0=>r.await_oack=false,1=>TIME.set(TIME.get()+5000),_=>r.error=1};r.full_once(&Display,false);assert_eq!(count("show"),1,"debt not redrawn after quiet completion/expiry/error");r.error=0;r.await_oack=false;r.full_once(&Display,false);assert_eq!(count("show"),1,"debt rendered twice");}}}
'''
class Paint(unittest.TestCase):
 def test_actual_storage_presentation_lifecycle_on_and_off(self):
  source=Path(os.getenv('SUNFISH_STORAGE_PAINT_SOURCE',str(ROOT/'rust/src/pixel_mpss_runtime.rs'))).read_text()
  methods='\n'.join(body(source,n)for n in ['registry_display_busy','paint_progress','timed_show'])
  a=source.index('/* STORAGE_PAINT_BEGIN */',source.index('let repaint = diagnostic::should_repaint'));b=source.index('        if repaint { self.timed_show(display); }',a)+len('        if repaint { self.timed_show(display); }')
  server=(ROOT/'rust/src/sunfish_linux_rmtfs_server.rs').read_text();a_report=server.index('pub struct Report {');b_report=server.index('\n}',a_report)+2
  diagnostic=(ROOT/'rust/src/pixel_mpss_runtime_diagnostic.rs').read_text();da=diagnostic.index('#[derive(Default)]\npub(super) struct OackPaintGate');db=diagnostic.index('/// First host-observed WRQ',da)
  code=HARNESS.replace('GATE',json.dumps(os.getenv('SUNFISH_STORAGE_PAINT_GATE',str(ROOT/'rust/src/pixel_mpss_registry_paint.rs')))).replace('GAP',json.dumps(str(ROOT/'rust/src/sunfish_storage_gap_work.rs'))).replace('REPORT',server[a_report:b_report]).replace('BODY',methods).replace('DIAGNOSTIC',diagnostic[da:db]).replace('ADMISSION',source[a:b])
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'fixture.rs').write_text(code)
   for enabled in [False,True]:
    args=['rustc','+nightly-2026-09-25','--edition=2024','--test','-Adead_code']
    for f in ['sunfish-registry-defer-paint','sunfish-tftp-quiet-oack-experiment','sunfish-ipa-schedule-trace','sunfish-storage-interburst-work']+(['sunfish-storage-defer-paint']if enabled else[]):args+=['--cfg',f'feature="{f}"']
    args+=['--emit',f'link,dep-info={p/"fixture.d"}',str(p/'fixture.rs'),'-o',str(p/'fixture')]
    z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr)
    z=subprocess.run([str(p/'fixture'),'--test-threads=1'],capture_output=True,text=True)
    if dest:=os.getenv('SUNFISH_STORAGE_PAINT_CAPTURE'):
     d=Path(dest)/str(int(enabled));d.mkdir(parents=True,exist_ok=True)
     for f in p.iterdir():shutil.copy2(f,d/f.name)
     (d/'compiler.json').write_text(json.dumps({'input':str(p/'fixture.rs'),'sha256':hashlib.sha256(code.encode()).hexdigest(),'args':args},indent=2)+'\n');(d/'run.log').write_text(z.stdout+z.stderr)
    self.assertEqual(z.returncode,0,z.stdout+z.stderr)
if __name__=='__main__':unittest.main()
