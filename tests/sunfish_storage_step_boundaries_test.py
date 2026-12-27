"""Existing dispatch/start/ready clocks must separate checked work and reply waits."""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_storage_costs_panel_test as base
import sunfish_smem_halfwords_test as halfwords
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
def inverse(s):
 from sunfish_elf_publication_receipt_source_test import without_storage_reply_turn
 s=without_storage_reply_turn(s)
 s=re.sub(r'/\* STORAGE_STEP_BOUNDARIES_BEGIN \*/\n.*?/\* STORAGE_STEP_BOUNDARIES_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STORAGE_STEP_BOUNDARIES_BEGIN\n.*?# STORAGE_STEP_BOUNDARIES_END\n','',s,flags=re.S)
class Boundaries(unittest.TestCase):
 compile_run=halfwords.Halfwords.compile_run
 def test_exact_parent_and_feature(self):
  p=ROOT/'.wifi/releases/native-startup-storage-work-v1';self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'4e10849dd5ecc9b2687c12a5ff474cba8bdac47cdaadf475ca018f968d2c9768')
  for name,h in json.loads((p/'manifest.json').read_text())['source_inputs'].items():
   if '/rust/'not in name:continue
   b=Path(name).read_bytes()
   if b'STORAGE_STEP_BOUNDARIES_BEGIN'in b or b'STORAGE_REPLY_TURN_BEGIN'in b or b'STORAGE_REPLY_FOLLOWUP_BEGIN'in b or b'ELF_WAIT_STARTUP_BEGIN'in b or b'REGISTRY_GRANT_HEADERS_BEGIN'in b:b=inverse(b.decode()).encode()
   self.assertEqual(hashlib.sha256(b).hexdigest(),h,name)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g.get('sunfish-storage-step-boundaries'),['sunfish-startup-storage-work']);self.assertNotIn('sunfish-storage-step-boundaries',g.get('default',[]))
 def test_actual_selector_intervals_unknowns_and_framebuffers(self):
  cap={}
  def capture(args,*a,**kw):
   f=next(Path(a)for a in args if str(a).endswith('/panel.rs'));cap.update(code=f.read_text(),args=args);raise Captured()
  with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):base.Panel('test_physical_costs_and_admission').test_physical_costs_and_admission()
  code=cap['code'].split(' let values=',1)[0]
  code=code.replace('assert!(!self.rows.borrow().iter().any(|(i,_)|*i==n*5+lane));','')
  route=(ROOT/'rust/src/pixel_mpss_elf_retry_work.rs').read_text().split('pub(super)fn show_elf_retry_work(&self,d:&Display,owner:&ModemOwner){',1)[1].split('/* AUTH_STARTUP_GAP_BEGIN */',1)[0]
  code+=r'''
 for (i,slot) in o.storage.records.iter_mut().enumerate(){let v=slot.as_mut().unwrap();let i=i as u64;v.received=Some(150+i);v.dispatched=Some(250+i);v.ready=Some(950+i);v.queued=Some(1000+i);v.published=Some(1100+i);v.done=Some(1300+i);}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();r.show_selected(&d,o);assert_eq!(*d.title.borrow(),"STORAGE STEP BOUNDARIES");};
 let values=|row:usize,lane:usize|d.rows.borrow().iter().rev().find(|(key,_)|*key==row*5+lane).unwrap().1.clone();
 draw(&r,&o);
 for i in 0..12{assert_eq!(values(7+i,1),[50+i as u32,150+i as u32,850+i as u32,900+i as u32,1000+i as u32,1200+i as u32]);assert_eq!(values(7+i,2),[50,700,50,100,200,1150]);assert_eq!(values(7+i,3),[100+i as u32,800+i as u32,700,600,100,41,47]);}
 assert_eq!(values(18,0)[0],12);assert_eq!(values(27,4),[0,0x7fffffff,0,1]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 let before=pixels.clone();o.storage.records[11].as_mut().unwrap().done=Some(0x12345678);draw(&r,&o);assert_eq!(values(18,1)[5],0x12345614);assert_eq!(values(18,2)[4],0x12345221);assert!(before!=pixels);
 let saved=o.storage.records[0].unwrap();
 for mode in 0..4{o.storage.records[0]=Some(saved);let v=o.storage.records[0].as_mut().unwrap();match mode{0=>v.dispatched=None,1=>v.dispatched=Some(199),2=>v.dispatched=Some(u64::MAX),_=>v.ready=None};draw(&r,&o);if mode<3{assert_eq!(values(7,2)[0],u32::MAX);}else{assert_eq!(values(7,2)[1],u32::MAX);assert_eq!(values(7,2)[2],u32::MAX);}assert_eq!(values(7,2)[3],100);}
 o.storage.records[0]=Some(saved);o.storage.records[0].as_mut().unwrap().received=Some(0);draw(&r,&o);assert_eq!(values(7,2)[5],1300);
 o.storage.records[0]=None;draw(&r,&o);assert_eq!(values(7,1),[u32::MAX;6]);assert_eq!(values(7,2),[u32::MAX;6]);assert_eq!(values(8,2),[50,700,50,100,200,1150]);
 let r=RuntimeDomain{hz:0,..r};draw(&r,&o);assert_eq!(values(8,1),[u32::MAX;6]);assert_eq!(values(8,2),[u32::MAX;6]);assert_eq!(values(8,3),[u32::MAX;7]);assert_eq!(values(8,0)[0],2);
 let clean=pixels.clone();pixels.fill(0);draw(&r,&o);assert_eq!(clean,pixels);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 println!("storage step boundaries twelve slots, checked deltas, missing/reversed/MAX/zero clocks and bothframe clearing PASS");
 }
 '''
  code+='\n'+base.EXTRA+'\n#[path=\"'+str(ROOT/'rust/src/sunfish_rmtfs_startup_costs.rs')+'\"]mod costs;\n'
  code+='\nimpl RuntimeDomain{fn show_selected(&self,d:&Display,owner:&ModemOwner){'+route+'}fn show_startup_prequeue(&self,_:&Display,_:&ModemOwner){panic!("old startup view selected");}}'
  flags=[a for i,a in enumerate(cap['args'])if i>0 and cap['args'][i-1]=='--cfg'];flags=[a for f in flags for a in ['--cfg',f]]+['--cfg','feature="sunfish-startup-prequeue"','--cfg','feature="sunfish-startup-storage-work"','--cfg','feature="sunfish-storage-step-boundaries"']
  with tempfile.TemporaryDirectory()as temp:
   root=Path(os.getenv('SUNFISH_STORAGE_BOUNDARIES_CAPTURE',temp)).resolve();root.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(root)}):self.compile_run(code,'panel',flags)
if __name__=='__main__':unittest.main()
