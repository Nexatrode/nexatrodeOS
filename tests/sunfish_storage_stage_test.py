"""Run actual outlined promotion bodies through every owner handoff failure."""
from pathlib import Path
import os,subprocess,tempfile,unittest,json
from sunfish_runtime_handoff_test import body
ROOT=Path(__file__).resolve().parents[1]
class Stage(unittest.TestCase):
 def test_actual_outlined_stage_preserves_operations_and_retained_failures(self):
  source=Path(os.getenv('SUNFISH_STORAGE_STAGE',str(ROOT/'rust/src/pixel_mpss_storage_stage.rs'))).read_text()
  prepare=body(source,'prepare_storage_startup_stage').replace('pub(super) ','')
  old=subprocess.check_output(['git','show','49cf8e55:rust/src/pixel_mpss_runtime.rs'],text=True)
  prior=body(old,'promote')
  current=body((ROOT/'rust/src/pixel_mpss_runtime.rs').read_text(),'promote')
  harness=r'''
use std::cell::RefCell;
thread_local!{static LOG:RefCell<Vec<&'static str>>=RefCell::new(vec![]);static FAIL:RefCell<u8>=const{RefCell::new(0)};}
fn event(s:&'static str){LOG.with_borrow_mut(|v|v.push(s));}fn failing(n:u8)->bool{FAIL.with_borrow(|v|*v==n)}
const GENERATION:u64=1;const IPA_SHARED_BYTES:u32=8192;
fn counter()->u64{1}
struct Startup;
struct Opening;struct Adapter;struct ModemOwner;
enum Stage{Opening(Opening),Adapter(Adapter),Services(ModemOwner)}
impl Opening{fn into_adapter(self)->Result<Adapter,Self>{event("adapter");if failing(1){Err(self)}else{Ok(Adapter)}}}
impl ModemOwner{
 fn attach_linux_ipa_retained(a:Adapter,_:u64,_:u32,_:u64)->Result<Self,((),Adapter)>{event("owner");if failing(2){Err(((),a))}else{Ok(Self)}}
 fn set_rmtfs_event_clock(&mut self,_:fn()->u64){event("clock");}
}
struct RuntimeDomain{stage:Option<Stage>,hz:u64}
impl RuntimeDomain{
 fn activate_services(&mut self,_:&mut Startup)->Result<(),u32>{event("activate");assert!(matches!(self.stage,Some(Stage::Services(_))));if failing(3){Err(0x44)}else{Ok(())}}
 fn service_owner(&mut self,_:&mut Startup)->Result<(),u32>{event("service");assert!(matches!(self.stage,Some(Stage::Services(_))));if failing(4){Err(0x53)}else{Ok(())}}
PREPARE
PROMOTE
}
fn main(){
 for fail in 0..=5{
  FAIL.with_borrow_mut(|f|*f=fail);LOG.with_borrow_mut(|v|v.clear());
  let mut r=RuntimeDomain{stage:if fail==5{None}else{Some(Stage::Opening(Opening))},hz:1000};
  let result=r.promote(&mut Startup);let state=match r.stage{Some(Stage::Opening(_))=>1,Some(Stage::Adapter(_))=>2,Some(Stage::Services(_))=>3,None=>0};
  let want=match fail{0=>(Ok(()),3,vec!["adapter","owner","clock","activate","service"]),1=>(Err(0x31),1,vec!["adapter"]),2=>(Err(0x33),2,vec!["adapter","owner"]),3=>(Err(0x44),3,vec!["adapter","owner","clock","activate"]),4=>(Err(0x53),3,vec!["adapter","owner","clock","activate","service"]),_=>(Err(0x30),0,vec![])};
  assert_eq!((result,state,LOG.with_borrow(|v|v.clone())),want);
  println!("STAGE {} {:?} {} {:?}",fail,result,state,LOG.with_borrow(|v|v.clone()));
 }
}
'''
  with tempfile.TemporaryDirectory()as temp:
   p=Path(os.getenv('SUNFISH_STORAGE_STAGE_CAPTURE',temp));p.mkdir(parents=True,exist_ok=True);outputs={}
   for name,methods in [('parent',prior),('current',current)]:
    f=p/(name+'.rs');f.write_text(harness.replace('PREPARE',prepare if name=='current'else'').replace('PROMOTE',methods))
    subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','-Adead_code','-Aunreachable_code',*(['--cfg','feature="sunfish-storage-startup-ledger"']if name=='current'else[]),str(f),'-o',str(p/name)],check=True)
    outputs[name]=subprocess.check_output([str(p/name)],text=True)
   self.assertEqual(outputs['parent'],outputs['current'])
   (p/'comparison.json').write_text(json.dumps(outputs,indent=2)+'\n')
  print('Actual parent/outlined promotion: six successful/failing paths preserve exact operations, statuses and retained owner stage.')
if __name__=='__main__':unittest.main()
