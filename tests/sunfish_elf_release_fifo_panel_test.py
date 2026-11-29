"""Actual renderer: both retained windows, opaque exact identity and physical width."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_elf_admission_pool_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class ReleaseFifoPanel(unittest.TestCase):
 def test_actual_release_fifo_overlay(self):
  tree=ast.parse((ROOT/'tests/sunfish_elf_admission_pool_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_pool_overlay');prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'pool-fixture','exec'),base.__dict__,ns);code=ns['code'];code=code[:code.index('\n o.early=')]
  declarations=r'''
#[derive(Clone,Copy,Debug,Eq,PartialEq)]struct Token{owner:u64,sequence:u64}impl Token{fn sequence(self)->u64{self.sequence}}
#[derive(Clone,Copy)]struct Read{kind:u32,peer:Address,flags:u32,token:Option<Token>,received:Option<u64>,dispatched:Option<u64>,queued:Option<u64>,published:Option<u64>,done:Option<u64>,close:Option<u64>,opcode:u32,number:u32,reply_bytes:u32,local_port:u32,attempts:u32}
impl Read{fn diagnostic_reservation(self)->Option<Token>{self.token}fn record_sequence(self)->Option<u64>{self.token.map(|t|t.sequence)}}
struct Reads{reads:[Option<Read>;8]}
#[derive(Clone,Copy)]struct Efs{reservation:Option<Token>,record:u64,intent:u32,armed:Option<u64>,unread_at_arm:u32,unread_at_close:Option<u32>,fifo:Fifo}
'''
  code=code.replace('struct ModemOwner{','struct ModemOwner{reads:Reads,efs:[Option<Efs>;2],matched:Option<usize>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{reads:Reads{reads:[None;8]},efs:[None;2],matched:None,')
  code=code.replace('impl ModemOwner{','impl ModemOwner{fn startup_prerequisites(&self)->&Reads{&self.reads}fn elf_freed_read_index(&self)->Option<usize>{self.matched}fn first_efs_reply_fifo(&self)->Option<Efs>{self.efs[0]}fn efs_reply_fifo(&self)->Option<Efs>{self.efs[1]}')
  code=code.replace('struct Free{','struct Free{reservation:Option<Token>,').replace('struct RxDone{','struct RxDone{visible_at_close:Option<bool>,').replace('Some(RxDone{','Some(RxDone{visible_at_close:Some(false),')
  source=os.getenv('SUNFISH_ELF_RELEASE_FIFO_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_release_fifo.rs'))
  code=code.replace('fn main(){',declarations+'\n#[path='+json.dumps(source)+']mod release_fifo;\nfn main(){')
  code+=r'''
 let a=Token{owner:7,sequence:0x100000013};let b=Token{owner:7,sequence:0x100000014};
 let slots=std::array::from_fn(|i|qcom_glink_qmi::ElfTxSlot{kind:6,flags:0x77,op:5,len:52,sent:52,transaction:0xffff,message:0xffff,source:Address{node:1,port:0x5002+i as u32},destination:Address{node:0,port:0x22},remote:i as u32,qrtr_type:1});let full=Full{at:Some(160),slots};
 o.slots=Some(Slots{first:full,latest:Full{at:Some(170),..full},failures:3,first_free:Some(Free{reservation:Some(a),at:Some(290),slot:1,cause:1,empty_mask:2,original:slots[1]}),admitted:Some(300),admitted_slot:Some(1),admitted_empty:0,finished:true});o.matched=Some(2);
 for (i,t) in [a,b].into_iter().enumerate(){let base=120+i as u64*20;let r=Read{kind:2,peer:Address{node:0,port:0x22},flags:0xbf,token:Some(t),received:Some(base),dispatched:Some(base+1),queued:Some(base+2),published:Some(base+3),done:Some(290+i as u64),close:Some(240+i as u64),opcode:5,number:1,reply_bytes:19,local_port:0x5003,attempts:1+i as u32};o.reads.reads[2+i]=Some(r);o.efs[i]=Some(Efs{reservation:Some(t),record:t.sequence,intent:7+i as u32,armed:r.published,unread_at_arm:8+i as u32,unread_at_close:Some(16+i as u32),fifo:Fifo{peer_tail_at:Some(base+4),completion:Some(RxDone{last_absent:Some(280+i as u64),first_visible:Some(281+i as u64),bytes_ahead:Some(80+i as u32),visible_at_close:Some(false)}),finished:true,history_evictions:2+i as u32}});}
 d.rows.borrow_mut().clear();r.show_elf_release_fifo(&d,&o);
 assert_eq!(values(4),[60,70,3,190,1,1]);assert_eq!(values(5),[0x06770005,0x00340034,0x5003,0x22,1]);assert_eq!(values(6),[0x13,1,1,0,2]);
 for i in 0..2{let n=7+i*6;let base=20+i as u32*20;assert_eq!(values(n),[0x22,0xbf,0x13+i as u32,1,u32::from(i==0)]);assert_eq!(values(n+1),[base,base+1,base+2,base+3,190+i as u32,140+i as u32]);assert_eq!(values(n+2),[7+i as u32,base+3,8+i as u32,16+i as u32,1,2+i as u32]);assert_eq!(values(n+3),[base+4,180+i as u32,181+i as u32,80+i as u32,0]);assert_eq!(values(n+4),[5,1,19,0x5003,1+i as u32]);assert_eq!(values(n+5),[1,166-i as u32*19,116-i as u32*19]);}
 assert_eq!(values(19),[2,0x22,0xbf,0x13,1]);assert_eq!(values(20),[20,21,22,23,190,140]);assert_eq!(values(28),[1,0,0,1]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_RELEASE_FIFO_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.slots.as_mut().unwrap().first_free.as_mut().unwrap().reservation=Some(b);o.matched=Some(3);r.show_elf_release_fifo(&d,&o);assert_eq!(values(7)[4],0);assert_eq!(values(13)[4],1);assert_eq!(values(28),[0,1,0,1]);
 // Same displayed sequence and port, foreign opaque owner: no false correlation.
 o.efs[1].as_mut().unwrap().reservation=Some(Token{owner:8,..b});r.show_elf_release_fifo(&d,&o);assert_eq!(values(13)[2],u32::MAX);assert_eq!(values(13)[4],0);assert_eq!(values(15),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,0,0]);
 o.matched=None;r.show_elf_release_fifo(&d,&o);assert_eq!(values(19),[u32::MAX,u32::MAX,0,u32::MAX,u32::MAX]);assert_eq!(values(28),[0,0,1,1]);
 r.hz=0;r.show_elf_release_fifo(&d,&o);assert_eq!(values(8),[u32::MAX;6]);assert_eq!(values(7),[0x22,0xbf,0x13,1,0]);
 r.hz=1000000;o.reads.reads=[None;8];o.efs=[None;2];o.slots=None;r.show_elf_release_fifo(&d,&o);for n in [7,13]{assert_eq!(values(n),[u32::MAX,0,u32::MAX,u32::MAX,0]);assert_eq!(values(n+1),[u32::MAX;6]);}assert_eq!(values(6),[u32::MAX;5]);assert_eq!(values(28),[0,0,1,0]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Both EFS FIFO windows, exact opaque identity, absent/foreign/reused identities, clockless rows and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
