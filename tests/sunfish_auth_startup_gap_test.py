"""Preserve the existing auth-wait epoch and join it with read-only startup evidence."""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_elf_startup_receipt_panel_test as base
import sunfish_smem_halfwords_test as halfwords
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
class AuthStartup(unittest.TestCase):
 compile_run=halfwords.Halfwords.compile_run
 def test_parent_scope_and_no_new_clock_or_authority(self):
  p=ROOT/'.wifi/releases/native-elf-admission-costs-v1'
  self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'2a8a48802e0168266607fa7786eb7d5515c8c27c62f6462a5ab595c7be5d5b28')
  for name,h in json.loads((p/'manifest.json').read_text())['source_inputs'].items():
   if '/rust/'not in name:continue
   b=Path(name).read_bytes()
   if b'STORAGE_STEP_BOUNDARIES_BEGIN'in b or b'STORAGE_REPLY_TURN_BEGIN'in b or b'STORAGE_REPLY_FOLLOWUP_BEGIN'in b or b'ELF_WAIT_STARTUP_BEGIN'in b or b'REGISTRY_GRANT_HEADERS_BEGIN'in b:
    from sunfish_elf_publication_receipt_source_test import without_step_boundaries
    b=without_step_boundaries(b.decode()).encode()
   if b'STARTUP_PREQUEUE_BEGIN'in b:
    from sunfish_elf_publication_receipt_source_test import without_startup_prequeue
    b=without_startup_prequeue(b.decode()).encode()
   if b'AUTH_STARTUP_GAP_BEGIN'in b:
    s=b.decode();s=re.sub(r'/\* AUTH_STARTUP_GAP_BEGIN \*/\n.*?/\* AUTH_STARTUP_GAP_END \*/\n','',s,flags=re.S);s=re.sub(r'# AUTH_STARTUP_GAP_BEGIN\n.*?# AUTH_STARTUP_GAP_END\n','',s,flags=re.S);b=s.encode()
   self.assertEqual(hashlib.sha256(b).hexdigest(),h,name)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g.get('sunfish-auth-startup-gap'),['sunfish-elf-admission-costs']);self.assertNotIn('sunfish-auth-startup-gap',g.get('default',[]))
 def test_actual_epoch_and_hook(self):
  s=(ROOT/'rust/src/pixel_mpss_auth.rs').read_text();blocks=re.findall(r'/\* AUTH_STARTUP_GAP_BEGIN \*/\n(.*?)/\* AUTH_STARTUP_GAP_END \*/\n',s,re.S);self.assertEqual(len(blocks),2)
  code='mod epoch{use core::sync::atomic::{AtomicU64,Ordering};\n'+blocks[0]+'struct Existing{since:u64}\nfn actual_hook(t:u64){let r=Existing{since:t};'+blocks[1]+'}\n'+r'''
#[cfg(test)]mod tests{use super::*;
#[test]fn unknown_and_zero_are_distinct(){let e=AuthEpoch::new();assert_eq!(e.get(),None);e.note(u64::MAX);assert_eq!(e.get(),None);e.note(0);assert_eq!(e.get(),Some(0));e.note(1);assert_eq!(e.get(),Some(0));}
#[test]fn first_valid_epoch_never_rebinds(){for t in [1,123,u64::MAX-1]{let e=AuthEpoch::new();e.note(t);e.note(5);e.note(u64::MAX);assert_eq!(e.get(),Some(t));}assert_eq!(core::mem::size_of::<AuthEpoch>(),8);}
#[test]fn concurrent_records_retain_one_complete_epoch(){let e=std::sync::Arc::new(AuthEpoch::new());let threads:Vec<_>=(1..=8).map(|t|{let e=e.clone();std::thread::spawn(move||e.note(t))}).collect();for t in threads{t.join().unwrap();}let v=e.get().unwrap();assert!((1..=8).contains(&v));e.note(99);assert_eq!(e.get(),Some(v));}
#[test]fn actual_hook_exports_existing_since_without_a_clock(){assert_eq!(auth_wait_started(),None);actual_hook(0x1020304);assert_eq!(auth_wait_started(),Some(0x1020304));actual_hook(55);assert_eq!(auth_wait_started(),Some(0x1020304));}
}}
'''
  with tempfile.TemporaryDirectory()as temp:
   root=Path(os.getenv('SUNFISH_AUTH_GAP_CAPTURE',temp)).resolve();root.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(root)}):out=self.compile_run(code,'epoch',['--cfg','feature="sunfish-auth-startup-gap"'],True)
   self.assertIn('test result: ok. 4 passed; 0 failed;',out)
 def test_selected_startup_rows_and_auth_clock_unknowns(self):
  captured={}
  def capture(args,**kw):
   f=next(Path(a)for a in args if str(a).endswith('/panel.rs'));captured.update(args=args,code=f.read_text());raise Captured()
  with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):base.StartupReceipt('test_selected_startup_and_receipt').test_selected_startup_and_receipt()
  code=captured['code'].replace('ELF STARTUP AND RECEIPT','AUTH STARTUP GAP')
  provider='mod pixel_mpss_auth{std::thread_local!{pub static VALUE:std::cell::Cell<Option<u64>>=const{std::cell::Cell::new(Some(0))};}pub fn auth_wait_started()->Option<u64>{VALUE.with(|v|v.get())}}\n'
  code=provider+code
  mark=' let draw=|r:&RuntimeDomain,o:&ModemOwner|';self.assertEqual(code.count(mark),1)
  code=code.replace(mark,' o.trace.elf.as_mut().unwrap().received=Some(200);o.trace.elf.as_mut().unwrap().queued=Some(210);o.trace.elf.as_mut().unwrap().published=Some(220);o.trace.elf.as_mut().unwrap().done=Some(300);\n'+mark)
  # The full startup and 24-record independent glyph assertions remain.
  code=code.replace(' // Missing identity cannot borrow',r'''
 assert_eq!(values(4),[0,0,0,0,1000000,0]);assert_eq!(wire(4,3),[1,1,1,1]);assert_eq!(values(5),[0,90,100,115,200,300]);primary(4,&[0,0,0,0,1000000,0]);primary(5,&[0,90,100,115,200,300]);physical(&pixels,4,3,&[1,1,1,1]);
 for value in [None,Some(1),Some(u64::MAX)]{pixel_mpss_auth::VALUE.with(|v|v.set(value));draw(&r,&o);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(wire(4,3)[3],0);assert_eq!(values(6),[31,90,105,111,115,117]);primary(5,&[u32::MAX;6]);}
 pixel_mpss_auth::VALUE.with(|v|v.set(Some(0)));r.hz=0;draw(&r,&o);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(wire(4,3),[1,1,0,0]);r.hz=1000000;draw(&r,&o);
 pixel_mpss_auth::VALUE.with(|v|v.set(Some(0x100000000)));r.runtime_started=0x10000000a;draw(&r,&o);assert_eq!(values(4),[0,1,10,1,1000000,0]);assert_eq!(values(5),[10,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);primary(4,&[0,1,10,1,1000000,0]);r.runtime_started=0;pixel_mpss_auth::VALUE.with(|v|v.set(Some(0)));draw(&r,&o);
 // Missing identity cannot borrow''',1)
  flags=[a for i,a in enumerate(captured['args'])if i>0 and captured['args'][i-1]=='--cfg'];flags=[a for f in flags for a in ['--cfg',f]]+['--cfg','feature="sunfish-auth-startup-gap"']
  with tempfile.TemporaryDirectory()as temp:
   root=Path(os.getenv('SUNFISH_AUTH_GAP_CAPTURE',temp)).resolve();root.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(root)}):self.compile_run(code,'panel',flags)
if __name__=='__main__':unittest.main()
