"""Expose all retained grant-window headers without changing transport scheduling."""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_elf_wait_startup_test as parent
import sunfish_smem_halfwords_test as halfwords
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
def inverse(s):
 s=re.sub(r'/\* REGISTRY_GRANT_HEADERS_BEGIN \*/\n.*?/\* REGISTRY_GRANT_HEADERS_END \*/\n','',s,flags=re.S)
 return re.sub(r'# REGISTRY_GRANT_HEADERS_BEGIN\n.*?# REGISTRY_GRANT_HEADERS_END\n','',s,flags=re.S)
class GrantHeaders(unittest.TestCase):
 compile_run=halfwords.Halfwords.compile_run
 def test_exact_parent_and_default_off(self):
  p=ROOT/'.wifi/releases/native-elf-wait-startup-v1';self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'8a532464cb3c0a3e1989a15a9945a73b0fc5e4fb9429d1147d2148588101204c')
  for name,h in json.loads((p/'manifest.json').read_text())['source_inputs'].items():
   if '/rust/'not in name:continue
   b=Path(name).read_bytes()
   if b'REGISTRY_GRANT_HEADERS_BEGIN'in b:b=inverse(b.decode()).encode()
   self.assertEqual(hashlib.sha256(b).hexdigest(),h,name)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g.get('sunfish-registry-grant-headers'),['sunfish-elf-wait-startup']);self.assertNotIn('sunfish-registry-grant-headers',g.get('default',[]))
 def test_selected_all40_headers_grant_gates_and_framebuffers(self):
  cap={}
  def capture(_self,code,name,flags):cap.update(code=code,flags=flags);raise Captured()
  with patch.object(parent.WaitStartup,'compile_run',capture),self.assertRaises(Captured):parent.WaitStartup('test_selected_prerequisites_post_elf_identity_and_framebuffers').test_selected_prerequisites_post_elf_identity_and_framebuffers()
  src=cap['code'];code=src.split(' let draw=|r:&RuntimeDomain,o:&ModemOwner|',1)[0]
  glyph=src[src.index(' const GLYPHS:'):src.index(' let n=1080*2340;')]
  code+=r'''
 o.work=Some(Work{peer:Address{node:0,port:9},start:Some(150),end:Some(166),finished:true,headers:[None;40],rx:21,tx:19,omitted:17,unparsed:2,unknown_times:3,other_commands:4,rx_commands:std::array::from_fn(|i|100+i as u32),tx_commands:std::array::from_fn(|i|200+i as u32)});
 for i in 0..40{let mode=i%4;o.work.as_mut().unwrap().headers[i]=Some(WorkHeader{at:Some(150+i as u64),tx:i%2!=0,command:if i%3==0{7}else{9},channel:2,parameter:0xf1230000+i as u32,bytes:72,qrtr:if mode==0{None}else{Some([4,0x12340000+i as u32,0xabc00000+i as u32])},qmi:if mode==3{Some((2,0x1234,0x5678))}else{None},del_client:if mode==2{Some([0,0x4a])}else{None},tftp:if mode==1{Some([0x100ffff,0x8000050])}else{None}});}
 {let p=o.old.target.as_mut().unwrap().publication.as_mut().unwrap();p.grant_gates=std::array::from_fn(|i|20+i as u32);p.ack=PubAck{sent:31,blocked:32,done_ahead:33,ads_ahead:34,max_age:Some(35)};}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.show_elf_admission_domain(&d,o);assert_eq!(d.titles.borrow().last().map(|s|s.as_str()),Some("REGISTRY GRANT HEADERS"));};
 let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();
 draw(&r,&o);
 assert_eq!(values(2),[0,1,0,9,150,166]);assert_eq!(wire(2,3),[1,17,2,3,4]);
 assert_eq!(values(3),[120,190,210,220]);assert_eq!(values(4),[135,140,145,176,180,96]);assert_eq!(values(5),[130,150,165,200,11,0x24ac]);
 assert_eq!(wire(6,2),[0,9,105,13,4,5,6,7]);assert_eq!(wire(6,3),[8,7,6,5,4,3,2,1]);assert_eq!(wire(7,2),[20,21,22,23,24,25]);assert_eq!(wire(7,3),[26,27,28,29,30,31]);
 assert_eq!(values(8),[31,32,33,34,35,155]);assert_eq!(wire(8,3),[10,0x122e,10,156,8,1,1]);assert_eq!(values(9),[21,19,40,17,2,3]);
 for i in 0..40{let mode=i%4;let qt=if mode==0{u32::MAX}else{4};let src=if mode==0{u32::MAX}else{0x12340000+i as u32};let dst=if mode==0{u32::MAX}else{0xabc00000+i as u32};let(tag,a,b)=match mode{0=>(15,u32::MAX,u32::MAX),1=>(10,0x100ffff,0x8000050),2=>(13,0,0x4a),_=>(2,0x1234,0x5678)};assert_eq!(wire(11+i/4,i%4),[150+i as u32,(i%2)as u32,if i%3==0{7}else{9},2,0xf1230000+i as u32,72,qt,src,dst,tag,a,b]);}
 assert_eq!(values(21),[106,107,108,109,105,104]);assert_eq!(wire(21,3),[206,207,208,209,205,204]);
 assert_eq!(wire(22,0),[3,180,3,7,1,1,0,0]);assert_eq!(wire(22,2),[6,220,5,7,0,0,1,0]);
 assert_eq!(values(23),[300,330,340,370,6,7]);assert_eq!(wire(23,3),[0x4a,0x5009,8,1,0x55667788,0x11223344]);
 assert_eq!(wire(24,2),[0x17,0,7680,1000,10,u32::MAX,0,u32::MAX,u32::MAX]);assert_eq!(wire(24,3),[0x7f,4,4096,2000,2,100,9,11,12]);
 assert_eq!(wire(25,2),[150,1,1,2,25,0x33b04,7,0x42804,u32::MAX]);assert_eq!(wire(25,3),[190,4,0,1,0,0x43b04,8,u32::MAX,u32::MAX]);
 assert_eq!(values(26),[31,90,105,111,115,117]);assert_eq!(values(27),[1,0x7fffffff,0,0,1,7]);assert_eq!(values(28),[9,9,8,9,1,1]);
 GLYPH
 let n=1080*2340;
 let physical=|pixels:&[u32],row:usize,lane:usize,widths:&[usize],fields:&[u32]|{let y=180+row*72+lane*18;let text=fields.iter().zip(widths).map(|(v,w)|format!("{:0w$X} ",if *w<8{v&((1u32<<(*w*4))-1)}else{*v})).collect::<String>();let expected=expected_pixels(&text,2,18,row);for b in 0..2{assert!(&pixels[b*n+y*1080..b*n+(y+18)*1080]==expected,"row={row} lane={lane} frame={b}");}};
 let primary=|pixels:&[u32],row:usize,fields:&[u32]|{let y=180+row*72+27;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,3,27,row);for b in 0..2{assert!(&pixels[b*n+y*1080..b*n+(y+27)*1080]==expected,"primary row={row} frame={b}");}};
 for row in [2,3,4,5,8,9,21,23,26,27,28]{primary(&pixels,row,&values(row));}
 for row in 11..21{for lane in 0..4{physical(&pixels,row,lane,&[8,1,4,4,8,4,2,8,8,1,8,8],&wire(row,lane));}}
 for(row,lane)in[(2,3),(6,2),(6,3),(7,2),(7,3),(8,3),(21,3),(23,3),(24,2),(24,3),(25,2),(25,3)]{let v=wire(row,lane);physical(&pixels,row,lane,&vec![8;v.len()],&v);}
 for lane in 0..4{let v=wire(22,lane);physical(&pixels,22,lane,&vec![8;v.len()],&v);}
 let expected=expected_pixels("REGISTRY GRANT HEADERS",7,72,1);for b in 0..2{assert!(&pixels[b*n+252*1080..b*n+324*1080]==expected,"title raster");}
 let save=o.work;let target=o.old.target;
 o.work.as_mut().unwrap().headers[1]=None;draw(&r,&o);assert_eq!(wire(11,1),[u32::MAX;12]);assert_eq!(wire(11,2)[0],152);assert_eq!(values(9)[2],39);
 o.work.as_mut().unwrap().peer.port=10;draw(&r,&o);assert_eq!(values(2),[0,1,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(9),[u32::MAX;6]);assert_eq!(wire(11,0),[u32::MAX;12]);
 o.work=save;o.old.target.as_mut().unwrap().peer.port=10;draw(&r,&o);assert_eq!(values(2)[1],0);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(wire(6,2),[u32::MAX;8]);assert_eq!(values(8),[u32::MAX;6]);
 o.old.target=target;o.old.target.as_mut().unwrap().publication.as_mut().unwrap().transaction=99;draw(&r,&o);assert_eq!(values(2)[1],0);
 o.old.target=target;o.old.predecessor.as_mut().unwrap().publication.as_mut().unwrap().transaction=99;draw(&r,&o);assert_eq!(wire(6,3),[u32::MAX;8]);assert_eq!(values(4),[u32::MAX;6]);
 o.old.target=target;o.work=None;o.window=None;o.cap=None;draw(&r,&o);assert_eq!(wire(22,0),[u32::MAX;8]);assert_eq!(values(23),[u32::MAX;6]);assert_eq!(wire(24,2),[u32::MAX;9]);
 o.work=save;o.work.as_mut().unwrap().headers[0].as_mut().unwrap().at=Some(u64::MAX);draw(&r,&o);assert_eq!(wire(11,0)[0],u32::MAX);
 r.hz=0;draw(&r,&o);assert_eq!(values(3),[u32::MAX;4]);assert_eq!(wire(11,1)[0],u32::MAX);
 let clean=pixels.clone();for b in 0..2{pixels[b*n+252*1080..b*n+2268*1080].fill(0xff0000);}draw(&r,&o);assert!(clean==pixels,"dirty viewport redraw differs");assert_eq!(&pixels[..n],&pixels[n..]);
 println!("all40 grant-window headers, exact pair and owner gates, missing holes, MAX clocks and bothframe redraw PASS");
 }
 '''.replace(' GLYPH',glyph)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_REGISTRY_GRANT_HEADERS_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(p)}):self.compile_run(code,'panel',cap['flags']+['--cfg','feature="sunfish-registry-grant-headers"'])
if __name__=='__main__':unittest.main()
