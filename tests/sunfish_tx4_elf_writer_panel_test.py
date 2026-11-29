"""Actual combined renderer retains the complete scoped history in either mode."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_tx4_control_work_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class CombinedPanel(unittest.TestCase):
 def test_actual_combined_panel(self):
  tree=ast.parse((ROOT/'tests/sunfish_tx4_control_work_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_control_work_panel');prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'work-fixture','exec'),base.__dict__,ns);code=ns['code'];code=code[:code.index('o.work=Some(work);o.ops_calls=Some')];code=code.replace('(17..=26).contains(&n)','(16..=25).contains(&n)')
  source=os.getenv('SUNFISH_TX4_ELF_SOURCE',str(ROOT/'rust/src/pixel_mpss_tx4_elf_writer.rs'));code=code.replace('fn main(){','#[path='+json.dumps(source)+']mod combined;\nfn main(){')
  code+=r'''
 o.work=Some(work);o.ops_calls=Some([1,2,3,7,1,1,1,1,1,1,1]);
 let ep=Pub{transaction:5,bytes:88,calls:55,mask:0xdeadbeef,turn_gates:std::array::from_fn(|i|100+i as u32),grant_gates:std::array::from_fn(|i|200+i as u32),ack:PubAck{sent:301,blocked:302,done_ahead:303,ads_ahead:304,max_age:Some(19)}};
 o.window.as_mut().unwrap().writer=Writer{first:Some(170),last:Some(208),total:Some(25),max_gap:Some(8),passes:10,timed:9,omitted:2,finished:true,active:true,regressed:false,publication:Some(ep),records:std::array::from_fn(|i|Some(Rec{start:Some(171+i as u64*4),end:Some(174+i as u64*4),command:9,kind:4,flags:3,transaction:5,parameter:0x100+i as u32,result:1}))};
 d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_tx4_elf_writer(&d,&o);
 assert_eq!(values(2),[0,20,20,40,0,1]);assert_eq!(values(3),[20,40,350,380,40,350]);assert_eq!(values(4),[110,13,3,210,310]);assert_eq!(values(5),[20,90,110,120,70,20]);assert_eq!(values(6),[70,108,10,9,2,3]);assert_eq!(values(7),[25,8,u32::MAX,2]);assert_eq!(values(8),[55,0xdeadbeef,5,88,19]);assert_eq!(values(9),[100,101,102,103,104,105]);assert_eq!(values(10),[106,107,200,201,202,203]);assert_eq!(values(11),[204,205,206,207,208,209]);assert_eq!(values(12),[210,211,301,302,303,304]);assert_eq!(values(13),[90,91,111,31,1,1]);assert_eq!(values(14),[101,1,0x19,u32::MAX,u32::MAX,90]);assert_eq!(values(26),[30,35,40,90]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[0,40,0,0,8]);assert_eq!(d.wires.borrow().len(),40);assert_eq!(d.wires.borrow()[39].0,25);assert!(!d.rows.borrow().iter().any(|(n,_,_)|(18..=25).contains(n)));assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_TX4_ELF_LONG_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.work.as_mut().unwrap().headers[8..].fill(None);o.work.as_mut().unwrap().rx=4;o.work.as_mut().unwrap().tx=4;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_tx4_elf_writer(&d,&o);assert_eq!(values(28),[1,8,0,0,8]);assert_eq!(d.wires.borrow().len(),8);assert_eq!(d.wires.borrow()[7].0,17);
 for i in 0..8{assert_eq!(values(18+i),[71+i as u32*4,74+i as u32*4,0x09430005,0x100+i as u32,1]);}assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_TX4_ELF_SHORT_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.work.as_mut().unwrap().headers[8]=Some(h);d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_tx4_elf_writer(&d,&o);assert_eq!(values(28)[0],0);assert_eq!(d.wires.borrow().len(),9);assert!(!d.rows.borrow().iter().any(|(n,_,_)|(18..=25).contains(n)));
 o.work.as_mut().unwrap().headers[8]=None;o.work.as_mut().unwrap().omitted=1;r.show_tx4_elf_writer(&d,&o);assert_eq!(values(28)[0],0);o.work.as_mut().unwrap().omitted=0;o.work.as_mut().unwrap().finished=false;r.show_tx4_elf_writer(&d,&o);assert_eq!(values(28)[0],0);o.work.as_mut().unwrap().finished=true;
 r.hz=0;d.rows.borrow_mut().clear();r.show_tx4_elf_writer(&d,&o);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(values(18),[u32::MAX,u32::MAX,0x09430005,0x100,1]);r.hz=1000000;
 o.work=None;o.window=None;o.trace.elf=None;o.old.target=None;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_tx4_elf_writer(&d,&o);assert_eq!(values(8),[u32::MAX;5]);assert_eq!(values(2),[0,u32::MAX,u32::MAX,0,u32::MAX,0]);assert_eq!(values(28),[0,0,u32::MAX,u32::MAX,0]);assert!(d.wires.borrow().is_empty());assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual combined panel: full40/short8/boundary9 modes, publication identity, all writer gates/records, visible incomplete/frozen flags, missing/clockless evidence and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
