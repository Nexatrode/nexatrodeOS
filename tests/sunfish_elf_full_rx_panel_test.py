"""Actual policy-outcome overlay on the exact ELF boundary renderer."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_elf_wlan_boundary_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_full_rx_overlay(self):
  tree=ast.parse((ROOT/'tests/sunfish_elf_wlan_boundary_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_renderer');prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'boundary-fixture','exec'),base.__dict__,ns);code=ns['code']
  code=code[:code.index(' if let Ok(p)=std::env::var("SUNFISH_ELF_BOUNDARY_PPM")')]
  code=code.replace('struct RuntimeDomain{','struct RuntimeDomain{router:FullRouter,').replace('let mut r=RuntimeDomain{','let mut r=RuntimeDomain{router:FullRouter::default(),').replace('.iter().find(|(row,second,_)|','.iter().rev().find(|(row,second,_)|')
  source=os.getenv('SUNFISH_ELF_FULL_RX_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_full_rx.rs'))
  code=code.replace('fn main(){',r'''#[derive(Clone,Copy,Default)]struct FullTrace{flags:u32,received:u32,published:u32,acknowledged:u32,retry:u32}#[derive(Default)]struct FullRouter{t:FullTrace}impl FullRouter{fn elf_full_rx_trace(&self)->FullTrace{self.t}}
#[path=FULL]mod full;
fn main(){'''.replace('FULL',json.dumps(source)))
  code+=r'''
 r.router.t=FullTrace{flags:15,received:14,published:2,acknowledged:1,retry:1};d.rows.borrow_mut().clear();r.show_elf_full_rx(&d,&o);assert_eq!(values(4),[15,14,2,1,1]);assert_eq!(values(23),[1,0x6000,0,0x55,0x1234,88]);assert_eq!(values(25),[112,115,118,0x70,119,120]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_FULL_RX_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.router.t=FullTrace::default();r.hz=0;o.trace.elf=None;o.trace.elf_exchange=None;o.window=None;o.ef=None;d.rows.borrow_mut().clear();r.show_elf_full_rx(&d,&o);assert_eq!(values(4),[0;5]);assert_eq!(values(23),[u32::MAX;6]);assert_eq!(values(25),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual full RX overlay, distinct policy outcome, inherited exact envelope, absent/clockless and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
