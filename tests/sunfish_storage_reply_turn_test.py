"""One ordinary checked pass only after successful storage queueing."""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_smem_halfwords_test as halfwords
import sunfish_storage_step_boundaries_test as parent
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
def inverse(s):
 from sunfish_elf_publication_receipt_source_test import without_storage_reply_followup
 s=without_storage_reply_followup(s)
 s=re.sub(r'/\* STORAGE_REPLY_TURN_BEGIN \*/\n.*?/\* STORAGE_REPLY_TURN_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STORAGE_REPLY_TURN_BEGIN\n.*?# STORAGE_REPLY_TURN_END\n','',s,flags=re.S)
class ReplyTurn(unittest.TestCase):
 compile_run=halfwords.Halfwords.compile_run
 def test_exact_parent_and_default_off(self):
  p=ROOT/'.wifi/releases/native-storage-step-boundaries-v1';self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'cf9e6ba02642f183b9180b4c016b1fb330852393bc2ddc9d0f3351e163a810ad')
  for name,h in json.loads((p/'manifest.json').read_text())['source_inputs'].items():
   if '/rust/'not in name:continue
   b=Path(name).read_bytes()
   if b'STORAGE_REPLY_TURN_BEGIN'in b or b'STORAGE_REPLY_FOLLOWUP_BEGIN'in b or b'ELF_WAIT_STARTUP_BEGIN'in b or b'REGISTRY_GRANT_HEADERS_BEGIN'in b:b=inverse(b.decode()).encode()
   self.assertEqual(hashlib.sha256(b).hexdigest(),h,name)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g.get('sunfish-storage-reply-turn'),['sunfish-storage-step-boundaries']);self.assertNotIn('sunfish-storage-reply-turn',g.get('default',[]))
 def test_actual_runtime_queue_gate_and_terminal_boundaries(self):
  s=(ROOT/'rust/src/pixel_mpss_runtime.rs').read_text();blocks=re.findall(r'/\* STORAGE_REPLY_TURN_BEGIN \*/\n(.*?)/\* STORAGE_REPLY_TURN_END \*/\n',s,re.S)
  pre=next((b for b in blocks if 'let storage_reply_queued='in b),'')
  post=next((b for b in blocks if 'if storage_reply_queued'in b),'')
  code=r'''
mod qcom_modem_owner{#[derive(Clone,Copy,Debug,Eq,PartialEq)]pub enum ServiceProgress{Idle,Progress,ReplyQueued,WaitingReply}}
use qcom_modem_owner::ServiceProgress as SP;
#[derive(Default)]struct Owner{pending:[bool;3],fail:Option<usize>,clean:Vec<usize>}
impl Owner{fn pending_mcfg_close(&self)->Option<()>{self.pending[0].then_some(())}fn pending_firmware_close(&self)->Option<()>{self.pending[1].then_some(())}fn pending_tftp_close(&self)->Option<()>{self.pending[2].then_some(())}fn resolve_mcfg_close(&mut self,_:&mut())->Result<(),()>{self.resolve(0)}fn resolve_firmware_close(&mut self,_:&mut())->Result<(),()>{self.resolve(1)}fn resolve_pending_tftp_close(&mut self,_:&mut())->Result<(),()>{self.resolve(2)}fn resolve(&mut self,i:usize)->Result<(),()>{self.clean.push(i);if self.fail==Some(i){return Err(());}self.pending[i]=false;Ok(())}}
#[derive(Default)]struct Router{calls:u32,fail:bool,deferred:bool}
impl Router{fn dispatch(&mut self,_:&mut Owner)->Result<(),()>{self.calls+=1;if self.fail{Err(())}else{Ok(())}}}
#[derive(Default)]struct Runtime{router:Router,server_check:(),firmware:(),storage_reply_turn:[u32;2]}
impl Runtime{fn run(&mut self,rmtfs_result:Result<SP,()>,owner:&mut Owner)->Result<(),u32>{
'''+pre+'\n rmtfs_result.map_err(|_|0x53u32)?;\n'+post+r'''
 Ok(())}}
#[test]fn only_successful_queue_gets_one_normal_turn(){for p in [SP::Idle,SP::Progress,SP::WaitingReply]{let mut r=Runtime::default();r.run(Ok(p),&mut Owner::default()).unwrap();assert_eq!(r.router.calls,0);assert_eq!(r.storage_reply_turn,[0;2]);}for deferred in [false,true]{let mut r=Runtime::default();r.router.deferred=deferred;r.run(Ok(SP::ReplyQueued),&mut Owner::default()).unwrap();assert_eq!(r.router.calls,1);assert_eq!(r.storage_reply_turn,[1,1]);}}
#[test]fn storage_and_router_errors_do_not_retry(){let mut r=Runtime::default();assert_eq!(r.run(Err(()),&mut Owner::default()),Err(0x53));assert_eq!(r.router.calls,0);r.router.fail=true;let mut o=Owner{pending:[true;3],..Default::default()};assert_eq!(r.run(Ok(SP::ReplyQueued),&mut o),Err(0x61));assert_eq!(r.router.calls,1);assert_eq!(r.storage_reply_turn,[1,0]);assert!(o.clean.is_empty());}
#[test]fn closes_resolve_in_existing_order_and_fail_terminally(){for failure in [None,Some(0),Some(1),Some(2)]{let mut o=Owner{pending:[true;3],fail:failure,clean:vec![]};let mut r=Runtime::default();let result=r.run(Ok(SP::ReplyQueued),&mut o);assert_eq!(result,match failure{None=>Ok(()),Some(0)=>Err(0x64),Some(1)=>Err(0x63),_=>Err(0x62)});assert_eq!(o.clean,match failure{Some(0)=>vec![0],Some(1)=>vec![0,1],_=>vec![0,1,2]});assert_eq!(r.storage_reply_turn,[1,u32::from(failure.is_none())]);}}
#[test]fn diagnostic_saturation_does_not_change_turns(){let mut r=Runtime{storage_reply_turn:[u32::MAX;2],..Default::default()};r.run(Ok(SP::ReplyQueued),&mut Owner::default()).unwrap();assert_eq!(r.router.calls,1);assert_eq!(r.storage_reply_turn,[u32::MAX;2]);}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_STORAGE_REPLY_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True)
   flags=[v for f in ['sunfish-storage-reply-turn','sunfish-mcfg-close-cleanup','sunfish-tftp-wlan-close-handoff','sunfish-tftp-close-handoff-prototype']for v in ['--cfg',f'feature="{f}"']]
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(p)}):out=self.compile_run(code,'hook',flags,True)
   self.assertIn('4 passed; 0 failed',out)
 def test_selected_panel_retains_storage_boundaries_and_turn_counts(self):
  cap={}
  def capture(_self,code,name,flags,*a):cap.update(code=code,flags=flags);raise Captured()
  with patch.object(parent.Boundaries,'compile_run',capture),self.assertRaises(Captured):parent.Boundaries('test_actual_selector_intervals_unknowns_and_framebuffers').test_actual_selector_intervals_unknowns_and_framebuffers()
  code=cap['code'].replace('STORAGE STEP BOUNDARIES','STORAGE REPLY TURN')
  code=code.replace('assert!(!self.rows.borrow().iter().any(|(i,_)|*i==n*5+4));','')
  code=code.replace('struct RuntimeDomain{','struct RuntimeDomain{storage_reply_turn:[u32;2],',1).replace('let r=RuntimeDomain{runtime_started:','let r=RuntimeDomain{storage_reply_turn:[3,2],runtime_started:',1)
  code=code.replace(' draw(&r,&o);',' draw(&r,&o);assert_eq!(values(28,4),[3,2]);',1)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_STORAGE_REPLY_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(p)}):self.compile_run(code,'panel',cap['flags']+['--cfg','feature="sunfish-storage-reply-turn"'])
if __name__=='__main__':unittest.main()
