"""Compile the actual overlay and check attribution, absences and both buffers."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_elf_early_service_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class QueuedWriterPanel(unittest.TestCase):
 def test_actual_queued_writer_overlay(self):
  tree=ast.parse((ROOT/'tests/sunfish_elf_early_service_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_full_rx_overlay');prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'early-fixture','exec'),base.__dict__,ns);code=ns['code'];code=code[:code.index('\n r.router.t=')]
  code=code.replace('struct Window{','struct Window{writer:Writer,').replace('let window=Window{','let window=Window{writer:Writer::default(),')
  declarations=r'''
#[derive(Clone,Copy,Default)]struct Writer{first:Option<u64>,last:Option<u64>,total:Option<u64>,max_gap:Option<u64>,passes:u32,timed:u32,omitted:u32,finished:bool,active:bool,regressed:bool,publication:Option<Pub>,records:[Option<Rec>;8]}
#[derive(Clone,Copy,Default)]struct Rec{start:Option<u64>,end:Option<u64>,command:u16,kind:u8,flags:u8,transaction:u16,parameter:u32,result:u8}
#[derive(Clone,Copy,Default)]struct Pub{calls:u32,mask:u32,transaction:u16,bytes:u16,turn_gates:[u32;8],grant_gates:[u32;12],ack:PubAck}
#[derive(Clone,Copy,Default)]struct PubAck{sent:u32,blocked:u32,done_ahead:u32,ads_ahead:u32,max_age:Option<u64>}
'''
  source=os.getenv('SUNFISH_ELF_QUEUED_WRITER_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_queued_writer.rs'))
  code=code.replace('fn main(){',declarations+'\n#[path='+json.dumps(source)+']mod queued_writer;\nfn main(){')
  code+=r'''
 r.router.t.flags=0x41;o.early=[3,4,6];
 let mut writer=Writer{first:Some(192),last:Some(207),passes:13,timed:12,omitted:5,finished:true,active:false,regressed:false,total:Some(101),max_gap:Some(202),publication:Some(Pub{calls:29,mask:0x1234,transaction:5,bytes:88,turn_gates:std::array::from_fn(|i|10+i as u32),grant_gates:std::array::from_fn(|i|20+i as u32),ack:PubAck{sent:41,blocked:42,done_ahead:43,ads_ahead:44,max_age:Some(45)}}),..Writer::default()};
 for i in 0..8{writer.records[i]=Some(Rec{start:Some(192+i as u64*2),end:Some(193+i as u64*2),command:[0,5,8,9,6,9,9,9][i],kind:i as u8,flags:i as u8,transaction:0x30+i as u16,parameter:0x410+i as u32,result:(i%4)as u8});}o.window.as_mut().unwrap().writer=writer;
 d.rows.borrow_mut().clear();r.show_elf_queued_writer(&d,&o);
 assert_eq!(values(3),[20,90,110,120]);assert_eq!(values(4),[3,4,6,3,0x41]);assert_eq!(values(5),[90,91,111,31,1,1]);assert_eq!(values(6),[92,107,13,12,5,1]);assert_eq!(values(7),[101,202,2,3]);assert_eq!(values(8),[29,0x1234,5,88]);assert_eq!(values(9),[10,11,12,13]);assert_eq!(values(10),[14,15,16,17]);assert_eq!(values(11),[20,21,22,23]);assert_eq!(values(12),[24,25,26,27]);assert_eq!(values(13),[28,29,30,31]);assert_eq!(values(14),[41,42,43,44,45]);
 for i in 0..8{let a=writer.records[i].unwrap();assert_eq!(values(15+i),[92+i as u32*2,93+i as u32*2,((a.command as u32)<<24)|((a.kind as u32)<<20)|((a.flags as u32)<<16)|a.transaction as u32,a.parameter,a.result as u32]);}
 assert_eq!(values(23),[1,0x6000,0,0x55,0x1234,88]);assert_eq!(values(24),[0,1,1,1,1,7]);assert_eq!(values(25),[112,115,118,0x70,119,120]);assert_eq!(values(26),[10,5,5,50]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[5,5,0x75,0x75,15]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_QUEUED_WRITER_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 // No clocks must not invent latency, while opaque counters and identities remain.
 r.hz=0;d.rows.borrow_mut().clear();r.show_elf_queued_writer(&d,&o);assert_eq!(values(7),[u32::MAX;4]);assert_eq!(values(8),[29,0x1234,5,88]);assert_eq!(values(15),[u32::MAX,u32::MAX,0x30,0x410,0]);
 r.hz=1000000;o.window.as_mut().unwrap().writer=Writer{active:true,regressed:true,..Writer::default()};d.rows.borrow_mut().clear();r.show_elf_queued_writer(&d,&o);assert_eq!(values(6),[u32::MAX,u32::MAX,0,0,0,6]);assert_eq!(values(15),[u32::MAX;5]);assert_eq!(values(8),[0,0,u32::MAX,u32::MAX]);
 o.window=None;o.trace.elf=None;o.trace.elf_exchange=None;o.ef=None;o.turn=Turn::default();d.rows.borrow_mut().clear();r.show_elf_queued_writer(&d,&o);assert_eq!(values(6),[u32::MAX,u32::MAX,0,0,0,0]);assert_eq!(values(23),[u32::MAX;6]);assert_eq!(values(25),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual queued-writer overlay: distinct gate arrays, all eight retained records, blocked/uncertain/no-callback results, partial/absent clocks and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
