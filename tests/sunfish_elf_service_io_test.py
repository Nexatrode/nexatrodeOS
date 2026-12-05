"""Real scoped helper + real IoTiming; service handler is a controlled boundary."""
from pathlib import Path
import os,json,subprocess,tempfile,unittest,hashlib
ROOT=Path(__file__).resolve().parents[1]
class Scope(unittest.TestCase):
 def test_actual_scope_and_native_counters(self):
  source=Path(os.getenv('SUNFISH_ELF_SERVICE_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_service_io.rs')))
  helper=('#[path='+json.dumps(str(source))+']mod helper;')if source.exists()else'impl RuntimeDomain{fn service_pass_with_elf_io(&mut self,s:&mut Startup)->Result<(),u32>{self.service_pass(s)}}'
  code=r'''
#[path=TIMING]mod native_timing;
#[derive(Default)]struct Io{timing:native_timing::IoTiming,toggles:Vec<bool>}
impl Io{fn owner_timing(&self)->native_timing::IoTiming{self.timing}fn owner_timing_enable(&mut self,b:bool){self.toggles.push(b);self.timing.enable(b);}}
#[derive(Clone,Copy)]struct Elf{published:Option<u64>,done:Option<u64>}
struct Trace{elf:Option<Elf>}
struct Owner{io:Io,elf:Option<Elf>,matched:bool}
impl Owner{fn with_io<T>(&mut self,f:impl FnOnce(&mut Io)->T)->T{f(&mut self.io)}fn service_registry_trace(&self)->Trace{Trace{elf:self.elf}}fn elf_bounded_trace_matches(&self)->bool{self.matched}}
enum Stage{Services(Owner),Other}
struct Startup;
struct RuntimeDomain{stage:Option<Stage>,elf_service_io:[u32;4],calls:u32,seen:Vec<bool>,wire:Vec<&'static str>,error:Option<u32>,complete_inside:bool}
impl RuntimeDomain{
 fn service_pass(&mut self,_:&mut Startup)->Result<(),u32>{self.calls+=1;let Some(Stage::Services(o))=self.stage.as_mut()else{return Err(0x50)};self.seen.push(o.io.timing.enabled());for op in ["status","cursor","barrier"]{self.wire.push(op);o.io.timing.record(0,9);}if self.complete_inside{if let Some(e)=o.elf.as_mut(){e.done=Some(200)}}self.error.map_or(Ok(()),Err)}
}
HELPER
fn runtime()->RuntimeDomain{RuntimeDomain{stage:Some(Stage::Services(Owner{io:Io::default(),elf:Some(Elf{published:Some(100),done:None}),matched:true})),elf_service_io:[0;4],calls:0,seen:vec![],wire:vec![],error:None,complete_inside:false}}
fn owner(r:&RuntimeDomain)->&Owner{let Some(Stage::Services(o))=r.stage.as_ref()else{panic!()};o}
#[test]fn pending_exact_reply_profiles_service_once_and_restores(){let mut r=runtime();assert_eq!(r.service_pass_with_elf_io(&mut Startup),Ok(()));assert_eq!(r.calls,1);assert_eq!(r.seen,[true]);assert_eq!(owner(&r).io.timing.total[0],27);assert_eq!(owner(&r).io.timing.calls[0],3);assert_eq!(owner(&r).io.toggles,[true,false]);assert!(!owner(&r).io.timing.enabled());assert_eq!(r.elf_service_io,[1,1,0,0]);}
#[test]fn fault_preserves_error_and_closes_diagnostic_scope(){let mut r=runtime();r.error=Some(0x55);assert_eq!(r.service_pass_with_elf_io(&mut Startup),Err(0x55));assert_eq!(r.calls,1);assert!(!owner(&r).io.timing.enabled());assert_eq!(owner(&r).io.toggles,[true,false]);assert_eq!(r.elf_service_io,[1,1,0,1]);}
#[test]fn completion_inside_handler_still_closes_original_scope(){let mut r=runtime();r.complete_inside=true;r.service_pass_with_elf_io(&mut Startup).unwrap();assert!(owner(&r).elf.unwrap().done.is_some());assert!(!owner(&r).io.timing.enabled());assert_eq!(owner(&r).io.toggles,[true,false]);}
#[test]fn prior_enabled_flag_is_retained_without_extra_toggles(){let mut r=runtime();if let Some(Stage::Services(o))=r.stage.as_mut(){o.io.timing.enable(true)}r.service_pass_with_elf_io(&mut Startup).unwrap();assert!(owner(&r).io.timing.enabled());assert!(owner(&r).io.toggles.is_empty());assert_eq!(r.elf_service_io,[1,0,1,0]);assert_eq!(r.calls,1);}
#[test]fn inactive_unpublished_completed_missing_and_mismatched_do_not_toggle(){for mode in 0..4{let mut r=runtime();if let Some(Stage::Services(o))=r.stage.as_mut(){match mode{0=>o.elf.as_mut().unwrap().published=None,1=>o.elf.as_mut().unwrap().done=Some(200),2=>o.elf=None,_=>o.matched=false}}r.service_pass_with_elf_io(&mut Startup).unwrap();assert_eq!(r.calls,1);assert_eq!(r.seen,[false]);assert!(owner(&r).io.toggles.is_empty());assert_eq!(owner(&r).io.timing.total[0],0);assert_eq!(r.elf_service_io,[0;4]);}}
#[test]fn absent_stage_preserves_one_service_error(){for s in [None,Some(Stage::Other)]{let mut r=runtime();r.stage=s;assert_eq!(r.service_pass_with_elf_io(&mut Startup),Err(0x50));assert_eq!(r.calls,1);assert_eq!(r.elf_service_io,[0;4]);}}
#[test]fn counter_saturation_does_not_wrap_or_skip_service(){let mut r=runtime();r.elf_service_io=[u32::MAX;4];r.error=Some(0x55);assert_eq!(r.service_pass_with_elf_io(&mut Startup),Err(0x55));assert_eq!(r.elf_service_io,[u32::MAX;4]);assert_eq!(r.calls,1);assert_eq!(owner(&r).io.toggles,[true,false]);}
#[test]fn wire_operation_order_equals_unwrapped_service(){for error in [None,Some(0x55)]{let mut a=runtime();let mut b=runtime();a.error=error;b.error=error;let x=a.service_pass(&mut Startup);let y=b.service_pass_with_elf_io(&mut Startup);assert_eq!(x,y);assert_eq!(a.calls,b.calls);assert_eq!(a.wire,b.wire);}}
'''.replace('TIMING',json.dumps(str(ROOT/'rust/src/sunfish_mpss_io_timing.rs'))).replace('HELPER',helper)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_ELF_SERVICE_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);f=p/'fixture.rs';f.write_text(code);args=['rustc','+nightly-2026-09-25','--edition=2024','--test','-Adead_code',str(f),'--emit',f'link,dep-info={p/"fixture.d"}','-o',str(p/'fixture')];(p/'compiler.json').write_text(json.dumps({'args':args,'input':str(f)}));subprocess.run(args,check=True);subprocess.run([str(p/'fixture'),'--test-threads=1'],check=True)
 def test_actual_native_plain_and_profiled_gate_order(self):
  from sunfish_efs_close_fifo_capture_test import item
  source=ROOT/'rust/src/sunfish_smmu_native.rs';text=source.read_text();methods=''.join(item(text,n)for n in ['fn with_retained_modem<T>','fn with_glink<T>','fn with_glink_observed<T>'])
  code=r'''
use std::{cell::{Cell,RefCell},rc::Rc,marker::PhantomData};
#[derive(Debug,PartialEq,Eq)]enum Error{State,Validation,SharedMemory(u8)}
#[derive(Clone,Copy)]enum RetainedDomainStage{Entry,Complete}
mod sunfish_mpss_linux_smp2p{pub type GlinkError=u8;}
mod sunfish_ipa_shared_memory{
 pub type Error=u8;pub struct Smp<'a>{pub log:std::rc::Rc<std::cell::RefCell<Vec<&'static str>>>,pub marker:std::marker::PhantomData<&'a ()>}
 pub struct SharedMemory<'a>{pub smp:Smp<'a>}
 impl<'a>SharedMemory<'a>{pub fn glink<T>(&mut self,f:impl FnOnce(&mut Smp<'a>)->Result<T,u8>)->Result<T,u8>{f(&mut self.smp)}}
}
struct Native<'a>{modem_quarantined:bool,shared_memory:Option<sunfish_ipa_shared_memory::SharedMemory<'a>>,checks:Cell<u8>,fault:Option<u8>,log:Rc<RefCell<Vec<&'static str>>>}
impl<'a>Native<'a>{
 fn retained_receive_domain(&self)->Result<(),Error>{self.retained_receive_domain_with(|_,_|{})}
 fn retained_receive_domain_with(&self,mut stage:impl FnMut(RetainedDomainStage,usize))->Result<(),Error>{self.log.borrow_mut().push("domain");let n=self.checks.get()+1;self.checks.set(n);stage(RetainedDomainStage::Entry,0);if self.fault==Some(n){return Err(Error::Validation)}stage(RetainedDomainStage::Complete,0);Ok(())}
 METHODS
}
fn native(mode:u8)->Native<'static>{let log=Rc::new(RefCell::new(vec![]));Native{modem_quarantined:mode==1,shared_memory:if mode==3{None}else{Some(sunfish_ipa_shared_memory::SharedMemory{smp:sunfish_ipa_shared_memory::Smp{log:log.clone(),marker:PhantomData}})},checks:Cell::new(0),fault:match mode{2=>Some(1),5=>Some(2),_=>None},log}}
#[test]fn actual_native_paths_match_success_pre_post_fault_quarantine_missing_memory_and_action_failure(){
 for mode in 0..6{let mut a=native(mode);let mut b=native(mode);let mut observed=vec![];let mut stages=0;
 let x=a.with_glink(|s|{s.log.borrow_mut().push("action");if mode==4{Err(9)}else{Ok(7)}});
 let y=b.with_glink_observed(|s|{s.log.borrow_mut().push("action");if mode==4{Err(9)}else{Ok(7)}},|n|observed.push(n),|_,_,_|stages+=1);
 assert_eq!(x,y,"mode{mode}");assert_eq!(a.modem_quarantined,b.modem_quarantined);assert_eq!(a.checks.get(),b.checks.get());assert_eq!(*a.log.borrow(),*b.log.borrow());
 assert_eq!(a.modem_quarantined,mode!=0);assert_eq!(a.checks.get(),match mode{1=>0,2|3|4=>1,_=>2});assert_eq!(a.log.borrow().iter().filter(|x|**x=="action").count(),usize::from([0,4,5].contains(&mode)));
 assert_eq!(observed,match mode{1=>vec![],2|3|4=>vec![0,1],_=>vec![0,1,2,3]});assert_eq!(stages,match mode{1=>0,2=>1,3|4=>2,5=>3,_=>4});
 }
}
'''.replace('METHODS',methods)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.environ['SUNFISH_ELF_SERVICE_CAPTURE'])/'native-gate'if os.getenv('SUNFISH_ELF_SERVICE_CAPTURE')else Path(tmp);p.mkdir(parents=True,exist_ok=True);f=p/'gate.rs';f.write_text(code)
   args=['rustc','+nightly-2026-09-25','--edition=2024','--test','-Adead_code','--cfg','feature="sunfish-tftp-barrier-domain-observer"','--cfg','feature="sunfish-wrq-domain-costs"',str(f),'--emit',f'link,dep-info={p/"gate.d"}','-o',str(p/'gate')]
   (p/'compiler.json').write_text(json.dumps({'args':args,'input':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'extracted_source':str(source),'extracted_source_sha256':hashlib.sha256(source.read_bytes()).hexdigest()}));subprocess.run(args,check=True);subprocess.run([str(p/'gate'),'--test-threads=1'],check=True)
if __name__=='__main__':unittest.main()
