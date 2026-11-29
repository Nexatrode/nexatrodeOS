"""Actual combined pool/writer renderer, opaque identities and both buffers."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_elf_queued_writer_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class AdmissionPoolPanel(unittest.TestCase):
 def test_actual_pool_overlay(self):
  tree=ast.parse((ROOT/'tests/sunfish_elf_queued_writer_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_queued_writer_overlay');prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'writer-fixture','exec'),base.__dict__,ns);code=ns['code'];code=code[:code.index('\n r.router.t.flags=')]
  # 1080-pixel surface, 48-pixel left margin, six-column glyphs at scale3.
  code=code.replace('sum::<usize>()<=64','sum::<usize>()<=(1080-48)/(6*3)')
  tree=ast.parse((ROOT/'tests/sunfish_elf_tx_slots_panel_test.py').read_text());slots=next(n.value for n in ast.walk(tree)if isinstance(n,ast.Constant)and isinstance(n.value,str)and 'pub mod qcom_glink_qmi{'in n.value)
  definitions=slots[slots.index('pub mod qcom_glink_qmi{'):slots.index('struct ModemOwner{')]
  definitions+=slots[slots.index('#[derive(Clone,Copy,Default)]struct CapTurn'):slots.index('impl ModemOwner{')]
  source=os.getenv('SUNFISH_ELF_ADMISSION_POOL_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_admission_pool.rs'))
  code=code.replace('fn main(){',definitions+'\n#[path='+json.dumps(source)+']mod admission_pool;\nfn main(){').replace('struct ModemOwner{','struct ModemOwner{slots:Option<Slots>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{slots:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_tx_slots(&self)->Option<&Slots>{self.slots.as_ref()}fn elf_capacity_turn_trace(&self)->CapTurn{if self.trace.elf.is_some(){CapTurn{armed:Some(160),entered:Some(185),ended:Some(190),flags:15,free_slot:Some(3),result:1,arms:1,full_skips:2}}else{CapTurn::default()}}')
  code=code.replace('#[derive(Clone,Copy)]struct Address{','#[derive(Clone,Copy,Eq,PartialEq)]struct Address{')
  code+=r'''
 o.early=[3,5,7];r.router.t=FullTrace{flags:7,received:13,published:2,acknowledged:1,retry:5};
 let first_slots=std::array::from_fn(|i|qcom_glink_qmi::ElfTxSlot{kind:i as u8+1,flags:0x51+i as u8,op:0x10+i as u16,len:52+i as u16*4,sent:i as u16*4,transaction:0x20+i as u16,message:0x30+i as u16,source:Address{node:0xf0000000+i as u32,port:0x4000+i as u32},destination:Address{node:0xe0000000+i as u32,port:0x70+i as u32},remote:0x90+i as u32,qrtr_type:1});
 let first=Full{at:Some(160),slots:first_slots};let mut latest=Full{at:Some(170),slots:first_slots};latest.slots[3].remote=0xdeadbeef;latest.slots[3].sent=latest.slots[3].len;latest.slots[6].op=5;
 let original=first.slots[3];o.slots=Some(Slots{first,latest,failures:6,first_free:Some(Free{at:Some(180),slot:3,cause:1,empty_mask:8,original}),admitted:Some(190),admitted_slot:Some(6),admitted_empty:2,finished:true});
 o.window.as_mut().unwrap().writer=Writer{first:Some(192),last:Some(207),passes:2,total:Some(101),max_gap:Some(202),publication:Some(Pub{mask:0xa8,..Pub::default()}),finished:true,..Writer::default()};
 d.rows.borrow_mut().clear();r.show_elf_admission_pool(&d,&o);
 assert_eq!(values(3),[20,90,110,120]);assert_eq!(values(4),[60,70,6,0x701,13,2]);assert_eq!(values(5),[80,3,1,8,5,2]);
 let packet=|r:qcom_glink_qmi::ElfTxSlot|vec![((r.kind as u32)<<24)|((r.flags as u32)<<16)|r.op as u32,r.source.port,r.destination.port,r.remote];
 let extra=|r:qcom_glink_qmi::ElfTxSlot|vec![((r.len as u32)<<16)|r.sent as u32,((r.transaction as u32)<<16)|r.message as u32,r.source.node,r.destination.node];
 assert_eq!(values(6),packet(original));assert_eq!(values(7),extra(original));assert_ne!(values(6),packet(latest.slots[3]));
 for i in 0..8{assert_eq!(values(8+i*2),packet(latest.slots[i]));assert_eq!(values(9+i*2),extra(latest.slots[i]));}
 assert_eq!(values(24),[0x48,90,6,2,3,3]);assert_eq!(values(25),[60,85,90,15,3,1]);assert_eq!(values(26),[92,107,2,0xa8,101,202]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[112,118,15,30,35,40]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_ADMISSION_POOL_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;d.rows.borrow_mut().clear();r.show_elf_admission_pool(&d,&o);assert_eq!(values(4),[u32::MAX,u32::MAX,6,0x701,13,2]);assert_eq!(values(6),packet(original));assert_eq!(values(26),[u32::MAX,u32::MAX,2,0xa8,u32::MAX,u32::MAX]);
 r.hz=1000000;o.slots.as_mut().unwrap().first_free=None;d.rows.borrow_mut().clear();r.show_elf_admission_pool(&d,&o);assert_eq!(values(6),[u32::MAX;4]);assert_eq!(values(5),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,5,2]);
 o.slots=None;o.window=None;o.trace.elf=None;o.trace.elf_exchange=None;o.ef=None;o.turn=Turn::default();d.rows.borrow_mut().clear();r.show_elf_admission_pool(&d,&o);assert_eq!(values(4),[u32::MAX,u32::MAX,0,0x700,13,0]);assert_eq!(values(24),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,0,3]);for i in 0..8{assert_eq!(values(8+i*2),[u32::MAX;4]);assert_eq!(values(9+i*2),[u32::MAX;4]);}assert_eq!(values(28),[u32::MAX,u32::MAX,15,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual admission-pool overlay: eight distinct full-width identities, opening vs latest, first release vs admitted slot, retry paths, writer/read clocks, absence and both buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
