"""Execute actual service_pass against deterministic clock/operation fixtures."""
from pathlib import Path
import os,subprocess,tempfile,json,unittest
from sunfish_runtime_handoff_test import body
ROOT=Path(__file__).resolve().parents[1]
HARNESS=r'''
use std::cell::RefCell;
thread_local!{static EVENTS:RefCell<Vec<String>>=const{RefCell::new(Vec::new())};static TIME:std::cell::Cell<u64>=const{std::cell::Cell::new(100)};static PAINT:std::cell::Cell<u8>=const{std::cell::Cell::new(0)};static COLD_CALLS:std::cell::Cell<u8>=const{std::cell::Cell::new(0)};static FAIL:std::cell::Cell<u8>=const{std::cell::Cell::new(0)};}
fn event(s:&str){EVENTS.with_borrow_mut(|v|v.push(s.into()));}fn counter()->u64{event("clock");TIME.replace(TIME.get()+10)}
#[path=MODEL]mod gap;
#[derive(Clone,Copy)]struct Report{protocol_complete:bool}
struct Owner{snapshot:Option<gap::Snapshot>}
impl Owner{
 fn dispatch_service_registry_step(&mut self,_:&mut Router)->Result<(),()>{event("registry");if FAIL.get()==1{Err(())}else{Ok(())}}
 fn dispatch_linux_rmtfs_burst(&mut self,_:&mut Server,_:&mut Router)->Result<(),()>{if cfg!(feature="sunfish-storage-interburst-work"){let s=self.snapshot.expect("snapshot must precede native storage");assert_eq!(s.calls,[0,2,if cfg!(cold_second){2}else{u32::from(cfg!(feature="sunfish-ipa-registration-early-turn"))},u32::from(cfg!(shipping)),0]);}event("storage");if FAIL.get()==2{Err(())}else{Ok(())}}
 fn service_ipa_registration_early(&mut self,_:u64,_:&mut Router)->Result<bool,()>{event("ipa_probe");Ok(cfg!(early_taken))}
 fn service_linux_ipa_step(&mut self,_:u64,_:&mut Router)->Result<(),()>{event("ipa");Ok(())}
 fn linux_ipa_report(&self)->Option<Report>{Some(Report{protocol_complete:true})}
 fn ipa_registration_trace(&self){event("trace_read");}
 fn set_storage_runtime_snapshot(&mut self,s:Option<gap::Snapshot>){self.snapshot=s;}
 fn service_tftp_server_check_step(&mut self,_:&mut Check,_:&mut Router)->Result<TftpServiceProgress,()>{event("tftp");if FAIL.get()==3{Err(())}else{Ok(TftpServiceProgress::ResponseQueued)}}
}
impl Owner{
 fn dispatch_service_registry_bounded(&mut self,_:&mut Router)->Result<(ServiceProgress,Option<ServiceProgress>),()>{event("registry_bounded");if FAIL.get()==1{Err(())}else{Ok((ServiceProgress::Progress,Some(ServiceProgress::ReplyQueued)))}}
 fn service_combined_tftp_step(&mut self,_:&mut Check,_:&mut Firmware,_:&mut Router)->Result<TftpServiceProgress,()>{event("tftp_mux");if FAIL.get()==3{Err(())}else{Ok(TftpServiceProgress::ResponseQueued)}}
 fn service_efs_handoff(&mut self,_:&mut Check,_:Option<&mut Firmware>,_:&mut Router)->Result<Option<TftpServiceProgress>,()>{event("efs_handoff");Ok(Some(TftpServiceProgress::ResponseQueued))}
 fn service_ruleset_handoff(&mut self,_:&mut Check,_:Option<&mut Firmware>,_:&mut Router)->Result<Option<TftpServiceProgress>,()>{event("ruleset_handoff");Ok(Some(TftpServiceProgress::Ignored(0)))}
}
impl Router{
 fn service_cold_ipa_registration(&mut self,_:&mut Owner,_:fn()->u64)->Result<bool,()>{event("cold_probe");COLD_CALLS.set(COLD_CALLS.get()+1);Ok((cfg!(cold_first)&&COLD_CALLS.get()==1)||(cfg!(cold_second)&&COLD_CALLS.get()==2))}
 fn service_elf_capacity_retry(&mut self,_:&mut Owner)->Result<(),()>{event("elf_retry");Ok(())}
 fn dispatch_registry_handoff(&mut self,_:&mut Owner)->Result<(),()>{event("registry_handoff");if FAIL.get()==4{Err(())}else{Ok(())}}
 fn dispatch_queued_elf_mcfg_handoff(&mut self,_:&mut Owner,_:&mut Check)->Result<(),()>{event("queued_elf_handoff");if FAIL.get()==5{Err(())}else{Ok(())}}
}
mod qcom_modem_owner{pub use super::{TftpServiceProgress,ServiceProgress};}
pub enum ServiceProgress{Idle,Progress,ReplyQueued,WaitingReply}
pub enum TftpServiceProgress{ResponseQueued,Ignored(u32),Other}
#[derive(Clone,Copy)]struct StorageReport{chunks:u64}
struct Progress{phase:u32,wake_sent:u32,wake_received:u32}impl Progress{fn checkpoint(&mut self,p:u32){event("checkpoint");self.phase=p;}}
struct PaintGate;impl PaintGate{fn progress(&mut self,_:u32,b:bool)->bool{event("paint_gate");!b}}
struct Display;impl Display{fn runtime_progress(&self,_:bool,_:u32,_:u32,_:u32,_:u32){event("paint");}fn flush(&self){event("flush");}}
struct Firmware;struct FakeIo;impl FakeIo{fn owner_timing_enable(&mut self,_:bool){event("timing_enable");}}
impl Owner{fn with_io<T>(&mut self,f:impl FnOnce(&mut FakeIo)->T)->T{f(&mut FakeIo)}}
struct Router;impl Router{fn dispatch(&mut self,_:&mut Owner)->Result<(),()>{event("router");Ok(())}}struct Server;impl Server{fn report(&self)->StorageReport{StorageReport{chunks:2}}}
struct Boot{server:Server}impl Boot{fn server(&mut self)->Result<&mut Server,()>{Ok(&mut self.server)}}
struct Startup;enum Stage{Services(Owner),Other}struct Check;
struct Schedule;impl Schedule{fn observe(&mut self,_:u64,_:usize,_:u32){}}fn ipa_schedule_milestones(_:&Owner)->u32{0}
struct Timing;impl Timing{fn record(&mut self,_:usize,_:u64){}}
fn record_registration_prep_work(_:&mut u64,_:(),_:u64,_:u64){event("prep_record");}
struct RuntimeDomain{firmware:Firmware,registry_extra_attempts:u32,registry_extra_outcome:u32,progress_trace:Progress,registry_paint:PaintGate,error:u32,ipa_schedule:Schedule,stage:Option<Stage>,boot:std::mem::ManuallyDrop<Boot>,router:Router,server_check:Check,server_check_queued:u32,server_check_ignored:u32,timing:Timing,rmtfs_report:Option<StorageReport>,ipa_report:Option<Report>,ipa_complete_seen:bool,registration_prep_work:[u64;6],storage_gap_counters:gap::Counters}
impl RuntimeDomain{fn awaiting_first_oack_completion(&self)->bool{event("await_oack");PAINT.get()==1}fn registry_display_busy(&self)->bool{event("display_busy");PAINT.get()==2}fn record_registry_paint(&mut self,_:u64,_:u64){event("paint_record");}fn show(&self,_:&Display){event("show");}fn schedule_sample(&mut self,_:usize){event("sample_scope");}BODY}
fn main(){
 for failure in 0..=5{FAIL.set(failure);COLD_CALLS.set(0);PAINT.set(0);TIME.set(100);EVENTS.with_borrow_mut(|v|v.clear());let mut boot=Boot{server:Server};let mut r=RuntimeDomain{firmware:Firmware,registry_extra_attempts:0,registry_extra_outcome:0,progress_trace:Progress{phase:0,wake_sent:0,wake_received:0},registry_paint:PaintGate,error:0,ipa_schedule:Schedule,stage:Some(Stage::Services(Owner{snapshot:None})),boot:std::mem::ManuallyDrop::new(boot),router:Router,server_check:Check,server_check_queued:0,server_check_ignored:0,timing:Timing,rmtfs_report:None,ipa_report:None,ipa_complete_seen:false,registration_prep_work:[0;6],storage_gap_counters:gap::Counters::default()};let result=r.service_pass(&mut Startup);

 if cfg!(feature="sunfish-storage-interburst-work"){
  if failure==0{let s=r.storage_gap_counters.snapshot();let early=cfg!(feature="sunfish-ipa-registration-early-turn");let probes=if cfg!(shipping){if cfg!(cold_first)||cfg!(early_taken){1}else{2}}else{if early&&!cfg!(early_taken){2}else{1}};assert_eq!(s.calls,[0,2,probes,1,0]);let Some(Stage::Services(o))=&r.stage else{panic!()};assert_eq!(o.snapshot.unwrap().calls,[0,2,if cfg!(cold_second){2}else{u32::from(early)},u32::from(cfg!(shipping)),0]);assert_eq!(s.since(gap::Snapshot::default()).unwrap().unknown_mask(),0);}
  if failure==1{let Some(Stage::Services(o))=&r.stage else{panic!()};assert_eq!(o.snapshot,None);assert_eq!(r.storage_gap_counters.snapshot().calls[1],1);}
 }
 if failure==0{r.timed_show(&Display);r.router_once().unwrap();r.paint_progress(&Display,9);if cfg!(feature="sunfish-storage-interburst-work"){let s=r.storage_gap_counters.snapshot();assert_eq!(s.calls[0],1);assert_eq!(s.calls[4],2);}
 if cfg!(shipping){for mode in [1,2]{PAINT.set(mode);r.paint_progress(&Display,10);if cfg!(feature="sunfish-storage-interburst-work"){assert_eq!(r.storage_gap_counters.snapshot().calls[4],2);}}PAINT.set(0);}}

 println!("TRACE {} {:?} {:?}",failure,result,EVENTS.with_borrow(|v|v.clone()));
 }
}
'''
class Runtime(unittest.TestCase):
 def test_actual_service_order_clocks_scope_and_fault_paths(self):
  source=Path(os.getenv('SUNFISH_GAP_RUNTIME_SOURCE',str(ROOT/'rust/src/pixel_mpss_runtime.rs'))).read_text();text=body(source,'service_pass')+'\n'+body(source,'timed_show')+'\n'+body(source,'paint_progress')
  router=body(source,'service_owner');a=router.index('            let Some(Stage::Services(owner))');b=router.index('            self.timing.record(0, ended.wrapping_sub(started));',a);b=router.index('/* STORAGE_GAP_END */',b)+len('/* STORAGE_GAP_END */');text+='\nfn router_once(&mut self)->Result<(),u32>{'+router[a:b]+'\ndispatched.map_err(|_|0x61u32)?;Ok(())}' 
  code=HARNESS.replace('MODEL',json.dumps(str(ROOT/'rust/src/sunfish_storage_gap_work.rs'))).replace('BODY',text)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'runtime.rs').write_text(code);traces={}
   for early in range(7):
    for enabled in [False,True]:
     args=['rustc','+nightly-2026-09-25','--edition=2024','-Adead_code','-Aunused_imports','--cfg','feature="sunfish-native-tftp-server-check"','--cfg','feature="sunfish-ipa-registration-prep-trace"']
     if early:args+=['--cfg','feature="sunfish-ipa-registration-early-turn"','--cfg','feature="sunfish-ipa-schedule-trace"']
     if early in [2,6]:args+=['--cfg','early_taken']
     if early>=3:
      args+=['--cfg','shipping']
      for feature in ['sunfish-ipa-registration-cold-handoff','sunfish-tftp-wlan-mux','sunfish-tftp-early-service-experiment','sunfish-tftp-early-dispatch-experiment','sunfish-efs-service-handoff','sunfish-ruleset-service-handoff','sunfish-servreg-bounded-second-turn','sunfish-registry-handoff-turn','sunfish-mcfg-close-handoff','sunfish-elf-capacity-retry','sunfish-tftp-quiet-oack-experiment','sunfish-registry-defer-paint']:
       args+=['--cfg',f'feature="{feature}"']
     if early==4:args+=['--cfg','cold_first']
     if early==5:args+=['--cfg','cold_second']
     if enabled:args+=['--cfg','feature="sunfish-storage-interburst-work"']
     args +=['--emit',f'link,dep-info={p/"runtime.d"}',str(p/'runtime.rs'),'-o',str(p/'runtime')]
     if dest:=os.getenv('SUNFISH_GAP_RUNTIME_CAPTURE'):
      d=Path(dest)/f'{early}-{int(enabled)}';d.mkdir(exist_ok=True,parents=True);(d/'runtime.rs').write_bytes((p/'runtime.rs').read_bytes());(d/'compiler.json').write_text(json.dumps({'input':str(p/'runtime.rs'),'sha256':__import__('hashlib').sha256(code.encode()).hexdigest(),'args':args},indent=2)+'\n')
     z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr[-4000:]);z=subprocess.run([str(p/'runtime')],capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stdout+z.stderr);traces[(early,enabled)]=z.stdout
     if dest:=os.getenv('SUNFISH_GAP_RUNTIME_CAPTURE'):
      d=Path(dest)/f'{early}-{int(enabled)}'
      for name in ['runtime','runtime.d']:__import__('shutil').copy2(p/name,d/name)
      (d/'run.log').write_text(z.stdout)
   for early in range(7):self.assertEqual(traces[(early,False)],traces[(early,True)]);self.assertEqual(traces[(early,True)].count('TRACE '),6)
   if dest:=os.getenv('SUNFISH_GAP_RUNTIME_CAPTURE'):
    d=Path(dest);d.mkdir(exist_ok=True,parents=True)
    for f in p.iterdir():__import__('shutil').copy2(f,d/f.name)
    (d/'comparison.json').write_text(json.dumps({str(k):v for k,v in traces.items()},indent=2)+'\n')
if __name__=='__main__':unittest.main()
