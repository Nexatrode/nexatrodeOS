"""Catch accepted post-reply work losing its next bounded service turn."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_storage_reply_turn_test as parent
import sunfish_smem_halfwords_test as halfwords
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
def inverse(s):
 from sunfish_elf_publication_receipt_source_test import without_elf_wait_startup
 s=without_elf_wait_startup(s)
 s=re.sub(r'/\* STORAGE_REPLY_FOLLOWUP_BEGIN \*/\n.*?/\* STORAGE_REPLY_FOLLOWUP_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STORAGE_REPLY_FOLLOWUP_BEGIN\n.*?# STORAGE_REPLY_FOLLOWUP_END\n','',s,flags=re.S)
CASES=r'''
fn queued_storage_followup(r:&mut SrRig<'_>)->super::qcom_modem_owner::Progress{r.turn.METHOD(&mut r.t.owner).unwrap()}
#[test]fn accepted_request_keeps_service_turn_ahead_of_paint(){
 let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);
 r.t.enqueue(&lo_packet(1,9,0x4000,false,&lo_message(0,1,500,&[(1,b"/boot/modem_fs1")])));
 assert_eq!(r.turn.dispatch(&mut r.t.owner).unwrap().requests,1);
 assert_eq!(r.t.owner.dispatch_linux_rmtfs_burst(&mut r.s,&mut r.turn).unwrap(),SP::ReplyQueued);
 r.t.enqueue(&lo_packet(1,10,0x4000,false,&lo_message(0,1,501,&[(1,b"/boot/modem_fs2")])));
 let p=queued_storage_followup(&mut r);assert_eq!(p.requests,1);assert!(r.t.owner.pending_request().is_some());assert!(!r.s.report().active_request);
 let busy=r.turn.report().continuation_pending||r.s.report().active_request;
 let mut gate=super::storage_paint::Gate::default();assert!(!gate.full(0,busy,true),"accepted storage work must defer full redraw until service pass");
 assert!(p.deferred);assert!(r.turn.report().continuation_pending);
 // Next ordinary owner pass and bounded storage burst service the accepted
 // request; the special turn did not recursively dispatch or run the handler.
 r.turn.dispatch(&mut r.t.owner).unwrap();assert_eq!(r.s.report().requests,1);
 assert_eq!(r.t.owner.dispatch_linux_rmtfs_burst(&mut r.s,&mut r.turn).unwrap(),SP::ReplyQueued);assert_eq!(r.s.report().requests,2);
 r.drive().unwrap();r.turn.dispatch(&mut r.t.owner).unwrap();assert!(!r.turn.report().continuation_pending);assert!(gate.full(0,false,false));assert!(!gate.full(0,false,false));
}
#[test]fn empty_and_deferred_turns_do_not_invent_service_work(){
 let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);
 // Drain the earned initialization continuation first.
 r.turn.dispatch(&mut r.t.owner).unwrap();let p=queued_storage_followup(&mut r);assert_eq!(p.requests,0);assert!(!r.turn.report().continuation_pending);
 r.turn.capture(1<<2).unwrap();let p=queued_storage_followup(&mut r);assert!(p.deferred);assert_eq!(p.requests,0);assert_eq!(r.turn.take_other(),1<<2);assert!(!r.turn.report().continuation_pending);
}
#[test]fn failed_turn_never_recovers_quarantined_router(){
 let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);r.turn.quarantine();assert!(r.turn.METHOD(&mut r.t.owner).is_err());assert!(r.t.owner.error().is_some());assert!(r.turn.report().error.is_some());assert!(r.turn.METHOD(&mut r.t.owner).is_err());
}
'''
class Followup(unittest.TestCase):
 compile_run=halfwords.Halfwords.compile_run
 def test_exact_parent_and_default_off(self):
  p=ROOT/'.wifi/releases/native-storage-reply-turn-v1';self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'4dad9fef934de4bbe5f1a7dbbaaebefc3928e238cb4d78ce2c9e15f9839f0c60')
  for name,h in json.loads((p/'manifest.json').read_text())['source_inputs'].items():
   if '/rust/'not in name:continue
   b=Path(name).read_bytes()
   if b'STORAGE_REPLY_FOLLOWUP_BEGIN'in b or b'ELF_WAIT_STARTUP_BEGIN'in b or b'REGISTRY_GRANT_HEADERS_BEGIN'in b:b=inverse(b.decode()).encode()
   self.assertEqual(hashlib.sha256(b).hexdigest(),h,name)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g.get('sunfish-storage-reply-followup'),['sunfish-storage-reply-turn']);self.assertNotIn('sunfish-storage-reply-followup',g.get('default',[]))
 def test_actual_owner_router_accepted_work_and_faults(self):
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_STORAGE_FOLLOWUP_CAPTURE',tmp)).resolve()/'owner';p.mkdir(parents=True,exist_ok=True);t=p/'tests';shutil.copytree(ROOT/'tests',t,ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)
   if not(p/'rust').exists():(p/'rust').symlink_to(ROOT/'rust',target_is_directory=True)
   f=t/'sunfish_mpss_linux_transport_test.rs';s=f.read_text();s+='\n#[path="'+str(ROOT/'rust/src/pixel_mpss_runtime_irq.rs')+'"]mod storage_router;\n#[path="'+str(ROOT/'rust/src/pixel_mpss_registry_paint.rs')+'"]mod storage_paint;\n';f.write_text(s)
   method='dispatch_storage_reply_followup'if 'pub fn dispatch_storage_reply_followup'in(ROOT/'rust/src/pixel_mpss_runtime_irq.rs').read_text()else'dispatch'
   f=t/'sunfish_linux_rmtfs_server_cases.rs';s=f.read_text().replace("struct SrRig<'a> {","struct StorageKernel;impl super::storage_router::Kernel for StorageKernel{fn acknowledge(&mut self,_:u8)->Result<(),()>{panic!(\"software storage turn cannot invent a physical IRQ\");}}\nstruct SrRig<'a> {turns:u32,turn:super::storage_router::Router<StorageKernel>,")
   s=s.replace('let mut this = Self {','let mut this = Self {turns:0,turn:super::storage_router::Router::new(StorageKernel,1),',1)
   needle='            let registry = self\n';self.assertEqual(s.count(needle),1)
   s=s.replace(needle,'            if service==SP::ReplyQueued{self.turns+=1;super::qcom_modem_owner::Interrupts::schedule(&mut self.turn).unwrap();self.turn.'+method+'(&mut self.t.owner).unwrap();assert!(self.turn.report().error.is_none());}\n'+needle)
   s+='\n#[test]fn storage_reply_ordinary_turn_replay_is_exercised(){let sim=Sim::new();let(c,src,mut dst)=shadows();let mut r=SrRig::new(&sim,c,&src,&mut dst);let before=r.turns;r.open(b"/boot/modem_fs1");assert_eq!(r.turns-before,1);}\n'+CASES.replace('METHOD',method);f.write_text(s)
   g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];features=set((ROOT/'.wifi/releases/native-storage-reply-turn-v1/features.txt').read_text().strip().split(','))|{'sunfish-storage-reply-followup'};todo=list(features)
   while todo:
    for v in g.get(todo.pop(),[]):
     if v in g and v not in features:features.add(v);todo.append(v)
   args=['rustc','+nightly-2026-09-25','--edition=2024','--test','--emit',f'link,dep-info={p/"replay.d"}','--cfg','mpss_glink_transport_tests','-A','dead_code','-A','deprecated',*[v for f in sorted(features)for v in ['--cfg',f'feature="{f}"']],str(t/'sunfish_mpss_linux_transport_test.rs'),'-o',str(p/'replay')]
   env=dict(os.environ,RUST_MIN_STACK='16777216');env.update(SUNFISH_LINUX_RMTFS_C=str(ROOT/'.wifi/evidence/sunfish-native-wifi/private/linux-rmtfs/linux-scm.txt'),SUNFISH_RMTFS_WIRE_C=str(ROOT/'.wifi/evidence/sunfish-native-wifi/private/linux-rmtfs-server/wire.txt'))
   z=subprocess.run(args,env=env,capture_output=True,text=True);(p/'compile.log').write_text(z.stdout+z.stderr);self.assertEqual(z.returncode,0,z.stderr[-5000:])
   z=subprocess.run([str(p/'replay'),'linuxrmtfs::','--test-threads=1'],env=env,capture_output=True,text=True);(p/'result.log').write_text(z.stdout+z.stderr)
   deps={str(Path(x).resolve()):hashlib.sha256(Path(x).resolve().read_bytes()).hexdigest()for x in __import__('shlex').split((p/'replay.d').read_text().splitlines()[0].split(': ',1)[1])}
   (p/'compiled-source.json').write_text(json.dumps({'args':args,'dependencies':deps,'binary_sha256':hashlib.sha256((p/'replay').read_bytes()).hexdigest(),'source_sha256':hashlib.sha256((t/'sunfish_linux_rmtfs_server_cases.rs').read_bytes()).hexdigest()},indent=2)+'\n')
   print(z.stdout[-3500:]);self.assertEqual(z.returncode,0,z.stdout+z.stderr);self.assertIn('68 passed; 0 failed;',z.stdout)
 def test_actual_runtime_hook_preserves_gate_errors_and_counts(self):
  cap={}
  def capture(_self,code,name,flags,*a):cap.update(code=code,flags=flags);raise Captured()
  with patch.object(parent.ReplyTurn,'compile_run',capture),self.assertRaises(Captured):parent.ReplyTurn('test_actual_runtime_queue_gate_and_terminal_boundaries').test_actual_runtime_queue_gate_and_terminal_boundaries()
  code=cap['code'].replace('struct Router{','struct Progress{requests:u32}\n#[derive(Default)]struct Router{requests:u32,',1).replace('#[derive(Default)]struct Progress{','struct Progress{',1)
  code=code.replace('impl Router{','impl Router{fn dispatch_storage_reply_followup(&mut self,o:&mut Owner)->Result<Progress,()>{self.dispatch(o)?;Ok(Progress{requests:self.requests})}',1)
  code=code.replace('struct Runtime{','struct Runtime{storage_reply_followup:[u32;2],',1)
  code+=r'''
#[test]fn runtime_counts_accepted_work_without_inventing_it(){let mut r=Runtime::default();let mut o=Owner::default();for requests in [0,2,3]{r.router.requests=requests;r.run(Ok(SP::ReplyQueued),&mut o).unwrap();}assert_eq!(r.storage_reply_followup,[2,5]);assert_eq!(r.storage_reply_turn,[3,3]);assert_eq!(r.router.calls,3);}
#[test]fn followup_count_saturation_never_repeats_router_work(){let mut r=Runtime::default();r.storage_reply_followup=[u32::MAX;2];r.router.requests=2;r.run(Ok(SP::ReplyQueued),&mut Owner::default()).unwrap();assert_eq!(r.storage_reply_followup,[u32::MAX;2]);assert_eq!(r.router.calls,1);}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_STORAGE_FOLLOWUP_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(p)}):out=self.compile_run(code,'hook',cap['flags']+['--cfg','feature="sunfish-storage-reply-followup"'],True)
   self.assertIn('6 passed; 0 failed;',out)
 def test_selected_panel_retains_boundaries_and_followup_counts(self):
  cap={}
  def capture(_self,code,name,flags,*a):cap.update(code=code,flags=flags);raise Captured()
  with patch.object(parent.ReplyTurn,'compile_run',capture),self.assertRaises(Captured):parent.ReplyTurn('test_selected_panel_retains_storage_boundaries_and_turn_counts').test_selected_panel_retains_storage_boundaries_and_turn_counts()
  code=cap['code'].replace('STORAGE REPLY TURN','STORAGE REPLY FOLLOWUP').replace('struct RuntimeDomain{','struct RuntimeDomain{storage_reply_followup:[u32;2],',1).replace('let r=RuntimeDomain{','let r=RuntimeDomain{storage_reply_followup:[5,7],',1).replace('values(28,4),[3,2]','values(28,4),[3,2,5,7]')
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_STORAGE_FOLLOWUP_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(p)}):self.compile_run(code,'panel',cap['flags']+['--cfg','feature="sunfish-storage-reply-followup"'])
if __name__=='__main__':unittest.main()
