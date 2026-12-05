"""Actual fixed ledger: clipping, disjoint wall intervals and invalid evidence."""
from pathlib import Path
import os,subprocess,tempfile,json,unittest
ROOT=Path(__file__).resolve().parents[1]
class Phases(unittest.TestCase):
 def test_actual_phase_ledger(self):
  src=Path(os.getenv('SUNFISH_ELF_PHASE_SOURCE',ROOT/'rust/src/pixel_mpss_elf_phase_ledger.rs'))
  implementation=src.read_text() if src.exists() else '#[derive(Default,Clone,Debug,PartialEq)]struct PhaseLedger{total:[u64;2],calls:[u32;2],invalid:bool}impl PhaseLedger{fn record(&mut self,_:usize,_:u64,_:u64,_:Option<(u64,Option<u64>)>){}fn summary(&self)->Option<[u64;4]>{None}}'
  code=implementation+r'''
#[test]fn clips_first_and_last_and_retains_interphase_gap(){let mut x=PhaseLedger::default();x.record(0,80,130,Some((100,None)));x.record(1,140,180,Some((100,None)));assert_eq!(x.summary(),None);x.record(0,190,240,Some((100,Some(220))));assert_eq!(x.summary(),Some([60,40,20,120]));assert_eq!(x.calls,[2,1]);assert!(!x.invalid);}
#[test]fn finished_window_freezes_against_late_traffic(){let mut x=PhaseLedger::default();x.record(1,80,230,Some((100,Some(200))));let old=x.clone();x.record(0,240,300,Some((100,Some(200))));x.record(0,240,300,Some((240,Some(300))));assert_eq!(x,old);assert_eq!(x.summary(),Some([0,100,0,100]));}
#[test]fn missing_and_prepublication_samples_do_not_count(){let mut x=PhaseLedger::default();x.record(0,10,20,None);x.record(1,20,40,Some((100,None)));assert_eq!(x.calls,[0,0]);assert_eq!(x.summary(),None);assert!(!x.invalid);}
#[test]fn overlap_clock_regression_and_publication_mismatch_are_unknown(){for mode in 0..4{let mut x=PhaseLedger::default();x.record(0,100,130,Some((100,None)));match mode{0=>x.record(1,120,160,Some((100,Some(160)))),1=>x.record(1,180,170,Some((100,Some(170)))),2=>x.record(1,140,160,Some((101,Some(160)))),_=>x.record(1,140,160,Some((100,Some(90))))}assert!(x.invalid,"mode{mode}");assert_eq!(x.summary(),None);}}
#[test]fn completion_after_sample_end_is_invalid(){let mut x=PhaseLedger::default();x.record(0,100,150,Some((100,Some(200))));assert!(x.invalid);assert_eq!(x.summary(),None);}
#[test]fn earlier_pending_sample_cannot_be_after_later_completion(){let mut x=PhaseLedger::default();x.record(0,140,160,Some((100,None)));x.record(1,180,190,Some((100,Some(120))));assert!(x.invalid);assert_eq!(x.summary(),None);}
#[test]fn empty_regression_is_not_a_valid_gap(){let mut x=PhaseLedger::default();x.record(0,140,160,Some((100,None)));x.record(1,130,130,Some((100,None)));assert!(x.invalid);assert_eq!(x.summary(),None);}
#[test]fn losing_an_established_window_invalidates_coverage(){let mut x=PhaseLedger::default();x.record(0,100,130,Some((100,None)));x.record(1,140,160,None);x.record(0,170,200,Some((100,Some(200))));assert!(x.invalid);assert_eq!(x.summary(),None);}
#[test]fn checked_sum_and_call_overflow_cannot_wrap(){let mut x=PhaseLedger::default();x.record(0,1,2,Some((1,None)));x.total[0]=u64::MAX;x.record(0,2,3,Some((1,Some(3))));assert!(x.invalid);assert_eq!(x.summary(),None);let mut x=PhaseLedger::default();x.calls[0]=u32::MAX;x.record(0,1,2,Some((1,Some(2))));assert!(x.invalid);assert_eq!(x.summary(),None);}
#[test]fn nested_router_work_is_attributed_once_to_outer_service(){let mut x=PhaseLedger::default();x.record(0,100,120,Some((100,None)));x.record(1,120,180,Some((100,None)));x.record(0,190,220,Some((100,Some(200))));assert_eq!(x.summary(),Some([30,60,10,100]));}
#[test]fn no_positive_intersection_means_no_calls(){let mut x=PhaseLedger::default();x.record(0,50,100,Some((100,None)));x.record(1,200,250,Some((100,Some(200))));assert_eq!(x.calls,[0,0]);assert_eq!(x.summary(),Some([0,0,100,100]));}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_ELF_PHASE_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);f=p/'ledger.rs';f.write_text(code);args=['rustc','+nightly-2026-09-25','--edition=2024','--test',str(f),'--emit',f'link,dep-info={p/"ledger.d"}','-o',str(p/'ledger')];(p/'compiler.json').write_text(json.dumps({'args':args,'input':str(src)}));subprocess.run(args,check=True);subprocess.run([str(p/'ledger')],check=True)
 def test_actual_wrapper_preserves_parent_and_records_completion_or_fault(self):
  from sunfish_efs_close_fifo_capture_test import item
  source=Path(os.getenv('SUNFISH_ELF_PHASE_WRAPPER_SOURCE',ROOT/'rust/src/pixel_mpss_elf_runtime_phases.rs'))
  methods=''.join(item(source.read_text(),n)for n in ['fn record_elf_phase','fn service_pass_with_elf_phases'])if source.exists()else 'fn service_pass_with_elf_phases(&mut self,s:&mut Startup)->Result<(),u32>{self.service_pass_with_elf_io(s)}'
  window=item(source.read_text(),'fn elf_phase_window')if source.exists()else''
  ledger=ROOT/'rust/src/pixel_mpss_elf_phase_ledger.rs'
  pure=ledger.read_text()if ledger.exists()else '#[derive(Default)]struct PhaseLedger{calls:[u32;2]}impl PhaseLedger{fn summary(&self)->Option<[u64;4]>{None}}'
  code=pure+r'''
use std::sync::atomic::{AtomicU64,Ordering};static CLOCK:AtomicU64=AtomicU64::new(100);fn counter()->u64{CLOCK.fetch_add(100,Ordering::SeqCst)}
#[derive(Clone,Copy)]struct Elf{published:Option<u64>,done:Option<u64>}struct Trace{elf:Option<Elf>}
struct Owner{matched:bool,elf:Option<Elf>}impl Owner{fn elf_bounded_trace_matches(&self)->bool{self.matched}fn service_registry_trace(&self)->Trace{Trace{elf:self.elf}}}
enum Stage{Services(Owner)}type ModemOwner=Owner;WINDOW
struct Startup;struct RuntimeDomain{stage:Option<Stage>,elf_runtime_phases:PhaseLedger,calls:u32,error:bool}
impl RuntimeDomain{METHODS
fn service_pass_with_elf_io(&mut self,_:&mut Startup)->Result<(),u32>{self.calls+=1;if self.error{return Err(0x55)}if let Some(Stage::Services(o))=self.stage.as_mut(){o.elf.as_mut().unwrap().done=Some(180);}Ok(())}}
#[test]fn parent_result_and_one_call_survive_complete_error_mismatch_and_no_stage(){for mode in 0..4{CLOCK.store(100,Ordering::SeqCst);let mut r=RuntimeDomain{stage:Some(Stage::Services(Owner{matched:mode!=2,elf:Some(Elf{published:Some(120),done:None})})),elf_runtime_phases:Default::default(),calls:0,error:mode==1};if mode==3{r.stage=None}assert_eq!(r.service_pass_with_elf_phases(&mut Startup),if mode==1{Err(0x55)}else{Ok(())});assert_eq!(r.calls,1);assert_eq!(r.elf_runtime_phases.calls,if mode<2{[0,1]}else{[0,0]});assert_eq!(r.elf_runtime_phases.summary(),if mode==0{Some([0,60,0,60])}else{None});}}
'''.replace('METHODS',methods).replace('WINDOW',window)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_ELF_PHASE_CAPTURE',tmp))/'wrapper';p.mkdir(parents=True,exist_ok=True);f=p/'wrapper.rs';f.write_text(code);args=['rustc','+nightly-2026-09-25','--edition=2024','--test',str(f),'--emit',f'link,dep-info={p/"wrapper.d"}','-o',str(p/'wrapper')];(p/'compiler.json').write_text(json.dumps({'args':args,'input':str(source)}));subprocess.run(args,check=True);subprocess.run([str(p/'wrapper'),'--test-threads=1'],check=True)
if __name__=='__main__':unittest.main()
