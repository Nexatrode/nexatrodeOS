"""Compile the actual operation renderer against the existing realistic panel fixture."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_tx4_publication_window_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class OperationPanel(unittest.TestCase):
 def test_actual_operation_panel(self):
  tree=ast.parse((ROOT/'tests/sunfish_tx4_publication_window_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_tx4_publication_window');prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'publication-fixture','exec'),base.__dict__,ns);code=ns['code'];code=code[:code.index(' d.rows.borrow_mut().clear();r.show_tx4_publication_window')]
  code=code.replace('struct ModemOwner{','struct ModemOwner{ops_calls:Option<[u32;11]>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{ops_calls:None,').replace('impl ModemOwner{','impl ModemOwner{fn registry_prearm_operations(&self)->Option<[u32;11]>{self.ops_calls}')
  code=code.replace('impl IoTrace{','impl IoTrace{fn operation_delta(&self)->Option<[u64;7]>{Some([1,2,3,4,5,6,23])}')
  source=os.getenv('SUNFISH_PREARM_OPS_SOURCE',str(ROOT/'rust/src/pixel_mpss_tx4_prearm_ops.rs'))
  code=code.replace('mod tx4_window;', 'mod tx4_window;\n#[path='+json.dumps(source)+']mod operations;')
  code+=r'''
 o.ops_calls=Some([1,2,3,7,1,1,1,1,1,1,1]);d.rows.borrow_mut().clear();r.show_tx4_prearm_ops(&d,&o);
 assert_eq!(values(2),[0,3,4,0x11111111,0x22222222,2]);assert_eq!(values(5),[40,80,84,90,60,210]);assert_eq!(values(7),[10,110,170,130,140]);
 assert_eq!(values(8),[11,1,11]);assert_eq!(values(9),[22,2,11]);assert_eq!(values(10),[33,3,11]);assert_eq!(values(11),[44,7,6]);
 for i in 0..7{let time=[1,2,3,4,5,6,23][i];assert_eq!(values(12+i),[time,1,time]);}
 assert_eq!(values(19),[44,1,17,0xaabbccdd,31,33]);assert_eq!(values(20),[7,210,250,260,0xffff0008,1]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(d.rows.borrow().len(),27);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_PREARM_OPS_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.ops_calls=None;r.show_tx4_prearm_ops(&d,&o);assert_eq!(values(12),[u32::MAX;3]);assert_eq!(values(19)[0..2],[u32::MAX;2]);
 o.ops_calls=Some([0;11]);r.show_tx4_prearm_ops(&d,&o);assert_eq!(values(8),[11,0,u32::MAX]);
 o.ops_calls=Some([u32::MAX;11]);r.show_tx4_prearm_ops(&d,&o);assert_eq!(values(8),[11,u32::MAX,u32::MAX]);
 r.hz=0;r.show_tx4_prearm_ops(&d,&o);assert_eq!(values(12),[u32::MAX;3]);r.hz=1000000;
 o.old.target.as_mut().unwrap().newer_transaction=9;r.show_tx4_prearm_ops(&d,&o);assert_eq!(values(12),[u32::MAX;3]);assert_eq!(values(5),[u32::MAX;6]);
 o.old.target=None;o.prearmio=None;o.trace.txn4=None;r.show_tx4_prearm_ops(&d,&o);assert_eq!(values(7),[u32::MAX;5]);assert_eq!(values(19),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Operation panel: exact pair, partition, counts, averages, missing/saturation/zero clock and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code)
   subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True)
   subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
