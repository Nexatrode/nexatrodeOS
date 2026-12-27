"""Selected startup view: exact identities, guarded receipt costs, both framebuffers."""
from pathlib import Path
import hashlib,json,os,shlex,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_elf_publication_receipt_panel_test as base

class Captured(Exception): pass

class StartupReceipt(unittest.TestCase):
 def test_selected_startup_and_receipt(self):
  captured={}
  def capture(args,**kwargs):
   source=next(Path(arg) for arg in args if str(arg).endswith('/panel.rs'))
   captured.update(args=args,code=source.read_text(),root=source.parent)
   raise Captured()
  with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):
   base.Panel('test_selected_publication_receipt').test_selected_publication_receipt()
  source=captured['code']
  code=source.split(' let draw=|r:&RuntimeDomain,o:&ModemOwner|',1)[0]
  glyph=source[source.index(' const GLYPHS:'):source.index(' let n=1080*2340;let physical=')]
  def replace(old,new):
   nonlocal code
   self.assertEqual(code.count(old),1,old)
   code=code.replace(old,new)
  replace('struct Ack{done_at:Option<u64>}', 'struct Ack{done_at:Option<u64>,published_at:Option<u64>,phase:u8}')
  replace('struct Write{ack:Ack}', 'struct Write{ack:Ack,peer:Address,received_at:Option<u64>,data:Option<StartupData>,oack:StartupOack,timing:StartupTiming,final_block:Option<u16>}')
  replace('struct Request{peer:', 'struct Request{sequence:Option<u64>,canceled_at:Option<u64>,peer:')
  replace('struct Read{kind:', 'struct Read{client:u32,result:u32,kind:')
  replace('struct Reads{reads:', 'struct Reads{total:[u32;2],omitted:[u32;2],digest_total:u32,digest_omitted:u32,reads:')
  replace('let m=Request{peer:', 'let m=Request{sequence:Some(0x1122334455667788),canceled_at:Some(379),peer:')
  replace('reads:Reads{reads:', 'reads:Reads{total:[3,4],omitted:[5,6],digest_total:7,digest_omitted:8,reads:')
  replace('Write{ack:Ack{done_at:Some(115)}}', 'Write{ack:Ack{done_at:Some(115),published_at:Some(111),phase:4},peer:Address{node:0,port:31},received_at:Some(90),data:Some(StartupData{received_at:Some(105)}),oack:StartupOack{published_at:Some(100)},timing:StartupTiming{first_close_at:Some(117)},final_block:Some(1)}')
  replace('fn main(){', '''#[derive(Clone,Copy)]struct StartupData{received_at:Option<u64>}
#[derive(Clone,Copy)]struct StartupOack{published_at:Option<u64>}
#[derive(Clone,Copy)]struct StartupTiming{first_close_at:Option<u64>}
impl Request{fn record_sequence(self)->Option<u64>{self.sequence}}
fn main(){''')
  code+=r'''
 for i in 0..8 {o.reads.reads[i]=Some(Read{kind:1+i as u32,peer:Address{node:0,port:0x21+i as u32},flags:0xbf,
  token:Some(Token{sequence:0x1234567800000100+i as u64,owner:1}),received:Some(200+i as u64),dispatched:Some(210+i as u64),queued:Some(220+i as u64),published:Some(230+i as u64),done:Some(240+i as u64),close:Some(250+i as u64),
  opcode:5,number:1,reply_bytes:19,local_port:0x5000+i as u32,attempts:1,client:0xf0+i as u32,result:2+i as u32});}
 let m=o.cap.as_mut().unwrap().mcfg.as_mut().unwrap();
 m.flags=0x1ff;m.queued=Some(310);m.published=Some(330);m.done=Some(340);m.close_at=Some(370);
 m.first_client=Some(3);m.last_client=Some(5);m.first_client_at=Some(350);m.last_client_at=Some(360);
 m.client_counts=[1,2,3];m.queue_waits=[4,5];m.reply_opcode=6;m.reply_number=7;m.reply_bytes=8;m.transfer_port=0x5009;m.remote_intent=0x46;
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.show_elf_admission_domain(&d,o);assert_eq!(d.titles.borrow().last().map(|s|s.as_str()),Some("ELF STARTUP AND RECEIPT"));};
 let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();
 draw(&r,&o);
 assert_eq!(values(6),[31,90,105,111,115,117]);assert!(values(6)[4]<values(3)[0]);
 assert_eq!(wire(6,3),[4,1,100,3,4,5,6,7,8]);
 for i in 0..8 {assert_eq!(wire(7+i/4,i%4),[1+i as u32,0x21+i as u32,0xbf,200+i as u32,220+i as u32,230+i as u32,240+i as u32,250+i as u32]);assert_eq!(wire(12+i/4,i%4),[1+i as u32,0x21+i as u32,5,1,0xf0+i as u32,2+i as u32,0x100+i as u32,0x12345678]);}
 assert_eq!(&values(9)[..4],&[2,2,0x4a,65]);assert_eq!(wire(9,3),[1,1,1,1,0x1ff,0x4a]);
 assert_eq!(values(10),[300,310,330,340,370,379]);assert_eq!(wire(10,3),[0x55667788,0x11223344,2,6,7,8,0x5009,0x46]);
 assert_eq!(values(11),[3,5,350,360,0x4a,44]);assert_eq!(wire(11,3),[1,2,3,4,5,28,0]);
 // Preserved receipt data retain all identities, adjacent deltas, cumulative costs.
 for i in 0..24{let n=i as u32+1;assert_eq!(wire(14+i/2,i%2*2),[n,500+n,0x20009,0xfedc0000+n,72,if i==0{6}else{4},if i==0{0x98765432}else{0x12345678},if i==0{0xfedcba98}else{0xabcdef12},n*72]);assert_eq!(wire(14+i/2,i%2*2+1),[n,1,2,3,4,n,n*2,n*3,n*4]);}
 GLYPH
 let n=1080*2340;
 let physical=|pixels:&[u32],row:usize,lane:usize,fields:&[u32]|{let y=180+row*72+lane*18;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,2,18,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+18)*1080],expected,"bothframe wire");}};
 let primary=|row:usize,fields:&[u32]|{let y=180+row*72+27;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,3,27,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+27)*1080],expected,"bothframe primary");}};
 for row in [6,9,10,11,26,27,28]{primary(row,&values(row));}
 for row in [6,9,10,11]{physical(&pixels,row,3,&wire(row,3));}
 for row in [7,8,12,13]{for lane in 0..4{physical(&pixels,row,lane,&wire(row,lane));}}
 for row in 14..26{for lane in 0..4{physical(&pixels,row,lane,&wire(row,lane));}}
 let expected=expected_pixels("ELF STARTUP AND RECEIPT",7,72,1);for b in 0..2{assert_eq!(&pixels[b*n+252*1080..b*n+324*1080],expected);}
 // Missing identity cannot borrow an earlier same-port reply or a neighboring read.
 o.cap.as_mut().unwrap().mcfg=None;o.reads.reads[2]=None;o.first=None;draw(&r,&o);
 assert_eq!(values(6),[u32::MAX;6]);assert_eq!(&wire(6,3)[..3],&[u32::MAX;3]);
 assert_eq!(values(10),[u32::MAX;6]);assert_eq!(wire(10,3),[u32::MAX;8]);
 assert_eq!(wire(7,2),[u32::MAX;8]);assert_eq!(wire(12,2),[u32::MAX;8]);assert_eq!(wire(12,3)[6],0x103);
 o.tx.as_mut().unwrap().arm_calls=None;draw(&r,&o);assert_eq!(&wire(14,1)[1..],&[u32::MAX;8]);assert_eq!(wire(26,3)[0],0);
 o.tx.as_mut().unwrap().arm_calls=Some([0;4]);o.rx.as_mut().unwrap().records[1]=None;draw(&r,&o);
 assert_eq!(wire(14,3),[3,u32::MAX,u32::MAX,u32::MAX,u32::MAX,3,6,9,12]);
 o.rx.as_mut().unwrap().records[2].as_mut().unwrap().io=Some([99,106,109,112]);draw(&r,&o);assert_eq!(wire(14,3)[5],u32::MAX);assert_eq!(wire(15,1)[5],u32::MAX);
 r.hz=0;draw(&r,&o);assert_eq!(values(3),[u32::MAX;4]);assert_eq!(wire(7,0)[3],u32::MAX);
 let clean=pixels.to_vec();for b in 0..2{pixels[b*n+252*1080..b*n+2268*1080].fill(0x00ff0000);}draw(&r,&o);assert_eq!(clean,pixels);assert_eq!(&pixels[..n],&pixels[n..]);
 println!("selected startup identities, missing records, 24 guarded intervals, bothframes and dirty redraw passed");
 }
 '''.replace(' GLYPH',glyph)
  with tempfile.TemporaryDirectory() as temporary:
   root=Path(os.getenv('SUNFISH_STARTUP_RECEIPT_CAPTURE',temporary)).resolve();root.mkdir(parents=True,exist_ok=True)
   (root/'panel.rs').write_text(code)
   args=[arg.replace(str(captured['root']),str(root)) for arg in captured['args']]
   args+=['--cfg','feature="sunfish-elf-startup-receipt"']
   result=subprocess.run(args,capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)
   deps={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted({Path(x).resolve() for x in shlex.split((root/'panel.d').read_text().splitlines()[0].split(': ',1)[1])})}
   (root/'compiled-source.json').write_text(json.dumps({'compiler_args':args,'source_sha256':hashlib.sha256(code.encode()).hexdigest(),'binary_sha256':hashlib.sha256((root/'panel').read_bytes()).hexdigest(),'dependency_inputs':deps},indent=2)+'\n')
   result=subprocess.run([str(root/'panel')],capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr+result.stdout)
   print(result.stdout,flush=True)

if __name__=='__main__':unittest.main()
