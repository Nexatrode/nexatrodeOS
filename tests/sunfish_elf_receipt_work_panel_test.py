"""Actual selected receipt work view: phase guards, caller identities, RX intervals."""
from pathlib import Path
import hashlib,json,os,shlex,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_elf_startup_receipt_panel_test as base
import tomllib

class Captured(Exception):pass

class ReceiptWork(unittest.TestCase):
 def test_default_off_read_only_and_first_mcfg_scope(self):
  root=Path(__file__).resolve().parents[1]
  graph=tomllib.loads((root/'rust/Cargo.toml').read_text())['features']
  self.assertEqual(graph['sunfish-elf-receipt-work'],['sunfish-elf-startup-receipt'])
  self.assertNotIn('sunfish-elf-receipt-work',graph.get('default',[]))
  seen=set();todo=['sunfish-elf-receipt-work']
  while todo:
   feature=todo.pop()
   if feature in seen:continue
   seen.add(feature);todo.extend(graph.get(feature,[]))
  self.assertIn('sunfish-first-mcfg-response',seen)
  view=(root/'rust/src/pixel_mpss_elf_receipt_work.rs').read_text()
  for forbidden in ['clock()', 'revalidate(', 'unsafe', 'write_volatile', 'read_volatile', 'mut ModemOwner', 'queue_reply(', 'Vec<']:
   self.assertNotIn(forbidden,view)
 def test_selected_receipt_work_split(self):
  cap={}
  def capture(args,**kwargs):
   source=next(Path(arg)for arg in args if str(arg).endswith('/panel.rs'))
   cap.update(args=args,code=source.read_text(),root=source.parent);raise Captured()
  with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):
   base.StartupReceipt('test_selected_startup_and_receipt').test_selected_startup_and_receipt()
  source=cap['code'];code=source.split(' let draw=|r:&RuntimeDomain,o:&ModemOwner|',1)[0]
  glyph=source[source.index(' const GLYPHS:'):source.index(' let n=1080*2340;')]
  code+=r'''
 let mut samples=sample_model::ElfSampleCosts::default();
 let zero=sample_model::ElfSampleCounters{ticks:Some([0;3]),calls:Some([0;3])};
 for i in 0..32u32{let key=samples.begin(Some([0xabcdef00+i,0x12340000+i])).unwrap();
  samples.end(key,zero,sample_model::ElfSampleCounters{ticks:Some([1+i as u64,2+i as u64,3+i as u64]),calls:Some([4+i,5+i,6+i])},false);}
 let key=samples.begin(None).unwrap();samples.end(key,zero,sample_model::ElfSampleCounters{ticks:Some([11,22,33]),calls:Some([7,8,9])},false);
 o.samples=Some(samples);
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.show_elf_admission_domain(&d,o);assert_eq!(d.titles.borrow().last().map(|v|v.as_str()),Some("ELF RECEIPT WORK SPLIT"));};
 let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();
 draw(&r,&o);assert_eq!(values(4),[1,2,3,4,5,6]);assert_eq!(values(5),[500,0,500,21,1000,979]);
 assert_eq!(wire(4,3),[1,0,7,8,9,66,0]);assert_eq!(wire(5,3),[8,1,1,33,0,u32::MAX,0,0]);
 assert_eq!(&wire(2,3)[..6],&[24,0,1,0,0,0]);assert_eq!(wire(2,3)[8],32);
 for i in 0..32{assert_eq!(wire(6+i/4,i%4),[0xabcdef00+i as u32,0x12340000+i as u32,1,0,4+i as u32,5+i as u32,6+i as u32,6+3*i as u32,0]);}
 for i in 0..24{let n=i as u32+1;assert_eq!(wire(14+i/2,i%2*2)[0],n);assert_eq!(wire(14+i/2,i%2*2+1),[n,1,2,3,4,n,n*2,n*3,n*4]);}
 GLYPH
 let n=1080*2340;
 let physical=|pixels:&[u32],row:usize,lane:usize,fields:&[u32]|{let y=180+row*72+lane*18;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,2,18,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+18)*1080],expected);}};
 let primary=|row:usize,fields:&[u32]|{let y=180+row*72+27;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,3,27,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+27)*1080],expected);}};
 for row in [2,3,4,5,26,27,28]{primary(row,&values(row));}
 for row in [2,4,5,26,28]{physical(&pixels,row,3,&wire(row,3));}
 for row in 6..26{for lane in 0..4{physical(&pixels,row,lane,&wire(row,lane));}}
 let expected=expected_pixels("ELF RECEIPT WORK SPLIT",7,72,1);for b in 0..2{assert_eq!(&pixels[b*n+252*1080..b*n+324*1080],expected);}
 // An open caller is not a completed timing sample; another closed caller remains usable.
 o.samples.as_mut().unwrap().begin(Some([0xabcdef00,0x12340000]));draw(&r,&o);assert_eq!(wire(6,0)[7],u32::MAX);assert_eq!(wire(6,0)[8],0x100);assert_eq!(wire(6,1)[7],9);
 o.samples.as_mut().unwrap().pending=None;
 for mode in 0..4{let sample=o.samples.as_mut().unwrap();sample.invalid=false;sample.overflow=false;sample.entries[1].as_mut().unwrap().flags=0;sample.entries[1].as_mut().unwrap().failures=0;
  match mode{0=>sample.invalid=true,1=>sample.overflow=true,2=>sample.entries[1].as_mut().unwrap().flags=1,_=>sample.entries[1].as_mut().unwrap().failures=1};
  draw(&r,&o);assert_eq!(wire(6,1)[7],u32::MAX);physical(&pixels,6,1,&wire(6,1));}
 o.samples.as_mut().unwrap().invalid=false;o.samples.as_mut().unwrap().overflow=false;
 // Invalid independent receipt coverage suppresses phase, envelope AND all RX interval costs.
 o.tx.as_mut().unwrap().arm_calls=None;draw(&r,&o);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(wire(5,3)[2],0);assert_eq!(&wire(14,1)[1..],&[u32::MAX;8]);
 o.tx.as_mut().unwrap().arm_calls=Some([0;4]);o.domain.as_mut().unwrap().phases=[9999;6];draw(&r,&o);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(values(5),[u32::MAX;6]);
 o.domain.as_mut().unwrap().phases=[1,2,3,4,5,6];o.rx.as_mut().unwrap().records[1]=None;draw(&r,&o);assert_eq!(wire(14,3),[3,u32::MAX,u32::MAX,u32::MAX,u32::MAX,3,6,9,12]);
 o.rx.as_mut().unwrap().records[2].as_mut().unwrap().io=Some([99,106,109,112]);draw(&r,&o);assert_eq!(wire(14,3)[5],u32::MAX);assert_eq!(wire(15,1)[5],u32::MAX);
 r.hz=0;draw(&r,&o);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(wire(6,0)[7],u32::MAX);r.hz=1000000;
 o.samples=None;o.domain=None;o.rx=None;o.tx=None;draw(&r,&o);assert_eq!(wire(4,3),[u32::MAX;7]);assert_eq!(wire(6,0),[u32::MAX;9]);assert_eq!(wire(14,0),[u32::MAX;9]);assert_eq!(wire(5,3),[u32::MAX,u32::MAX,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);
 let clean=pixels.to_vec();for b in 0..2{pixels[b*n+252*1080..b*n+2268*1080].fill(0xff0000);}draw(&r,&o);assert_eq!(clean,pixels);assert_eq!(&pixels[..n],&pixels[n..]);
 println!("32 receipt callers, guarded phases, 24 RX pairs, unknowns, bothframes and dirty redraw passed");
 }
 '''.replace(' GLYPH',glyph)
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(os.getenv('SUNFISH_RECEIPT_WORK_CAPTURE',temporary)).resolve();root.mkdir(parents=True,exist_ok=True);(root/'panel.rs').write_text(code)
   args=[arg.replace(str(cap['root']),str(root))for arg in cap['args']]+['--cfg','feature="sunfish-elf-receipt-work"']
   result=subprocess.run(args,capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)
   deps={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted({Path(x).resolve()for x in shlex.split((root/'panel.d').read_text().splitlines()[0].split(': ',1)[1])})}
   (root/'compiled-source.json').write_text(json.dumps({'compiler_args':args,'source_sha256':hashlib.sha256(code.encode()).hexdigest(),'binary_sha256':hashlib.sha256((root/'panel').read_bytes()).hexdigest(),'dependency_inputs':deps},indent=2)+'\n')
   result=subprocess.run([str(root/'panel')],capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stdout+result.stderr);print(result.stdout,flush=True)

if __name__=='__main__':unittest.main()
