"""Expose retained ELF prerequisites and post-ELF MCFG outcome on one selected view."""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_elf_startup_receipt_panel_test as parent
import sunfish_smem_halfwords_test as halfwords
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
def inverse(s):
 from sunfish_elf_publication_receipt_source_test import without_registry_grant_headers
 s=without_registry_grant_headers(s)
 s=re.sub(r'/\* ELF_WAIT_STARTUP_BEGIN \*/\n.*?/\* ELF_WAIT_STARTUP_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_WAIT_STARTUP_BEGIN\n.*?# ELF_WAIT_STARTUP_END\n','',s,flags=re.S)
class WaitStartup(unittest.TestCase):
 compile_run=halfwords.Halfwords.compile_run
 def test_exact_parent_and_default_off(self):
  p=ROOT/'.wifi/releases/native-storage-reply-followup-v1';self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'75500cfa915179c9aacfe55ab2426edcc57004e3bddca4cd611cda414fc8cea0')
  for name,h in json.loads((p/'manifest.json').read_text())['source_inputs'].items():
   if '/rust/'not in name:continue
   b=Path(name).read_bytes()
   if b'ELF_WAIT_STARTUP_BEGIN'in b or b'REGISTRY_GRANT_HEADERS_BEGIN'in b:b=inverse(b.decode()).encode()
   self.assertEqual(hashlib.sha256(b).hexdigest(),h,name)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g.get('sunfish-elf-wait-startup'),['sunfish-storage-reply-followup']);self.assertNotIn('sunfish-elf-wait-startup',g.get('default',[]))
 def test_selected_prerequisites_post_elf_identity_and_framebuffers(self):
  cap={}
  def capture(args,*a,**kw):
   f=next(Path(a)for a in args if str(a).endswith('/panel.rs'));cap.update(code=f.read_text(),args=args);raise Captured()
  with patch.object(parent.subprocess,'run',capture),self.assertRaises(Captured):parent.StartupReceipt('test_selected_startup_and_receipt').test_selected_startup_and_receipt()
  src=cap['code'];code=src.split(' let draw=|r:&RuntimeDomain,o:&ModemOwner|',1)[0]
  code=code.replace('struct Prior{','struct Prior{publication:Option<Pub>,publication_frozen:bool,',1).replace('Some(Prior{queued_at:','Some(Prior{publication:None,publication_frozen:false,queued_at:')
  code=code.replace('struct RuntimeDomain{','struct RuntimeDomain{storage_reply_turn:[u32;2],storage_reply_followup:[u32;2],',1).replace('let mut r=RuntimeDomain{','let mut r=RuntimeDomain{storage_reply_turn:[9,9],storage_reply_followup:[8,9],',1)
  route=(ROOT/'rust/src/pixel_mpss_elf_retry_work.rs').read_text().split('pub(super)fn show_elf_retry_work(&self,d:&Display,owner:&ModemOwner){',1)[1].split('/* AUTH_STARTUP_GAP_BEGIN */',1)[0]
  glyph=src[src.index(' const GLYPHS:'):src.index(' let n=1080*2340;')]
  code+=r'''
 o.old.target=Some(Pair{older_transaction:3,newer_transaction:4,peer:Address{node:0,port:9},publication_frozen:true,publication:Some(Pub{transaction:4,calls:11,mask:0x24ac,bytes:88,turn_gates:[0,9,105,13,4,5,6,7],..Default::default()}),prearm:Pre{passes:10,first_flags:Some(0x122e),first_gate:Some(10),first_pass_at:Some(155),first_choice:Some(Choice{at:Some(156),command:8,parameter:1,result:1,..Default::default()}),..Default::default()},conversion:Conversion{arms:2,first:Some(Conv{intent:0x38,armed_at:Some(153),advertised_at:Some(154),ack_at:Some(155),..Default::default()})}});
 {let p=o.old.predecessor.as_mut().unwrap();p.publication_frozen=true;p.publication=Some(Pub{transaction:3,calls:12,mask:0x1234,bytes:80,turn_gates:[8,7,6,5,4,3,2,1],..Default::default()});}
 {let m=o.cap.as_mut().unwrap().mcfg.as_mut().unwrap();m.reply_options.present=0x7f;m.reply_options.flags=4;m.reply_options.values=[4096,2000,2,100,9,11,12];m.reply_options.unknown_count=2;m.reply_options.unknown_key=0xabcdef01;}
 for i in 0..16{o.cap.as_mut().unwrap().journal[i]=Some(Header{at:Some(400+i as u64),tx:i%2!=0,kind:1,source:0x4a+i as u32,destination:0x5000+i as u32,tag:10,a:0x50001+i as u32,b:0x2000049+i as u32});}
 {let w=o.window.as_mut().unwrap();w.first_failure.as_mut().unwrap().at=Some(150);w.last_failure.as_mut().unwrap().at=Some(170);w.admitted.as_mut().unwrap().at=Some(190);}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.show_elf_admission_domain(&d,o);assert_eq!(d.titles.borrow().last().map(|s|s.as_str()),Some("ELF WAIT AND STARTUP"));};
 let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();
 draw(&r,&o);
 assert_eq!(values(2),[0,1,9,9,8,9]);assert_eq!(values(3),[120,190,210,220]);
 assert_eq!(values(4),[130,135,140,3,0,2]);assert_eq!(wire(4,3),[30,30,u32::MAX,25,20,10]);
 assert_eq!(values(5),[135,140,145,180,176,96]);assert_eq!(values(14),[130,150,165,200,15,1]);
 assert_eq!(values(15),[2,11,0x24ac,4,88]);assert_eq!(wire(15,3),[0,9,105,13,4,5,6,7]);
 assert_eq!(values(16),[0x38,153,154,155,155,10]);assert_eq!(wire(16,3),[0x122e,10,8,1,1]);
 assert_eq!(values(17),[2,12,0x1234,3,80]);assert_eq!(wire(17,3),[8,7,6,5,4,3,2,1]);
 assert_eq!(wire(18,2),[150,1,1,2,25]);assert_eq!(wire(18,3),[0x33b04,7,0x42804,u32::MAX]);
 assert_eq!(wire(20,2),[190,4,0,1,0]);assert_eq!(wire(20,3),[0x43b04,8,u32::MAX,u32::MAX]);
 assert_eq!(wire(21,0),[3,180,3,7,1,1,0,0]);assert_eq!(wire(21,2),[6,220,5,7,0,0,1,0]);
 for i in 0..16{assert_eq!(wire(22+i/4,i%4),[400+i as u32,u32::from(i%2!=0),1,0x4a+i as u32,0x5000+i as u32,10,0x50001+i as u32,0x2000049+i as u32]);}
 assert_eq!(values(6),[31,90,105,111,115,117]);assert_eq!(values(10),[300,310,330,340,370,379]);assert_eq!(wire(10,3),[0x55667788,0x11223344,2,6,7,8,0x5009,0x46]);
 assert_eq!(wire(26,2),[0x17,0,7680,1000,10,u32::MAX,0,u32::MAX,u32::MAX]);assert_eq!(wire(26,3),[0x7f,4,4096,2000,2,100,9,11,12]);assert_eq!(wire(27,3),[0,u32::MAX,2,0xabcdef01,6,7,8,1]);assert_eq!(values(27),[1,0x7fffffff,0,0,1,7]);assert_eq!(values(28),[44,28,0,1,1,0]);assert_eq!(wire(28,3),[8,0x4e,93,1]);
 GLYPH
 let n=1080*2340;
 let physical=|pixels:&[u32],row:usize,lane:usize,fields:&[u32]|{let y=180+row*72+lane*18;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,2,18,row);for b in 0..2{assert!(&pixels[b*n+y*1080..b*n+(y+18)*1080]==expected,"wire row={row} lane={lane} frame={b}");}};
 let primary=|pixels:&[u32],row:usize,fields:&[u32]|{let y=180+row*72+27;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,3,27,row);for b in 0..2{assert!(&pixels[b*n+y*1080..b*n+(y+27)*1080]==expected,"primary row={row} frame={b}");}};
 for row in [2,3,4,5,6,9,10,11,14,15,16,17,27,28]{primary(&pixels,row,&values(row));}
 for(row,lane)in[(4,3),(15,3),(16,3),(17,3),(18,2),(18,3),(20,2),(20,3),(26,2),(26,3),(27,3),(28,3)]{physical(&pixels,row,lane,&wire(row,lane));}
 for row in 21..26{for lane in 0..4{physical(&pixels,row,lane,&wire(row,lane));}}
 let before=pixels.clone();o.old.predecessor.as_mut().unwrap().done_at=Some(160);draw(&r,&o);assert_eq!(wire(4,3),[30,10,5,25,20,10]);assert_ne!(before,pixels);
 let saved=o.old.target;
 o.old.target.as_mut().unwrap().peer.port=10;draw(&r,&o);assert_eq!(values(2)[1],0);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(wire(4,3)[1..4],[u32::MAX;3]);assert_eq!(values(15),[u32::MAX;5]);assert_eq!(values(14)[..4],[130,150,165,200]);
 o.old.target=saved;o.old.target.as_mut().unwrap().publication.as_mut().unwrap().transaction=99;draw(&r,&o);assert_eq!(values(2)[1],0);
 o.old.target=saved;o.old.predecessor.as_mut().unwrap().publication.as_mut().unwrap().transaction=99;draw(&r,&o);assert_eq!(values(5),[u32::MAX;6]);
 o.cap.as_mut().unwrap().mcfg=None;o.cap.as_mut().unwrap().journal[15]=None;o.window=None;draw(&r,&o);assert_eq!(values(10),[u32::MAX;6]);assert_eq!(wire(10,3),[u32::MAX;8]);assert_eq!(wire(25,3),[u32::MAX;8]);assert_eq!(wire(18,2),[u32::MAX;5]);assert_eq!(wire(21,0),[u32::MAX;8]);
 o.trace.elf=None;draw(&r,&o);assert_eq!(values(3),[u32::MAX;4]);assert_eq!(wire(4,3),[u32::MAX;6]);r.hz=0;draw(&r,&o);assert_eq!(values(14)[..5],[u32::MAX;5]);
 let clean=pixels.clone();for b in 0..2{pixels[b*n+252*1080..b*n+2268*1080].fill(0xff0000);}draw(&r,&o);assert!(clean==pixels,"dirty viewport redraw differs");assert_eq!(&pixels[..n],&pixels[n..]);
 println!("ELF prerequisites, guarded joins, full16 MCFG journal, missing identities/clocks and bothframe redraw PASS");
 }
 '''.replace(' GLYPH',glyph)
  flags=[a for i,a in enumerate(cap['args'])if i>0 and cap['args'][i-1]=='--cfg'];flags=[a for f in flags for a in ['--cfg',f]]+['--cfg','feature="sunfish-elf-wait-startup"']
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_ELF_WAIT_STARTUP_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(p)}):self.compile_run(code,'panel',flags)
if __name__=='__main__':unittest.main()
