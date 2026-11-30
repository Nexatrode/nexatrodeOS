from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_queue_io_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_denied_return_panel(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();code=code[:code.index(' let draw=')]
    code=code.replace('struct Window{','struct Window{denied:denied_model::ElfDeniedTrace,')
    # The ancestor fixture creates the single observed window inline.
    code=code.replace('let window=Window{','let window=Window{denied:Default::default(),')
    defs='#[path='+json.dumps(str(ROOT/'rust/src/qcom_elf_denied_trace.rs'))+']mod denied_model;\n'
    source=Path(os.getenv('SUNFISH_ELF_DENIED_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_denied_return.rs')))
    defs+='#[path='+json.dumps(str(source.resolve()))+']mod denied_view;\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 let mut trace=denied_model::ElfDeniedTrace::default();
 for n in 0..20{trace.record(denied_model::ElfDeniedReturn{pass:n+1,start:Some(250+n as u64),intent:0xf0000100+n,requested:Some(108),before:0x6b,returned:Some(11),after:12,promotion:n%3,revokes:n,free:2,eligible:3,next:0xf0000200+n,backing_before:None,backing_after:Some(0xf0000300+n),reused_after:Some(0xf0000400+n),state_before:4,state_returned:Some(2),state_after:2});}
 trace.revoke(denied_model::ElfDeniedRevoke{intent:0xfedcba98,command:9,chunk:8,remaining:44,after_pass:19});o.window.as_mut().unwrap().denied=trace;
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_denied_return(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(3),[20,90,110,120,70,20]);assert_eq!(values(4),[10,9,2,3,25,8]);assert_eq!(values(5),[102,201,210,211,303,301]);assert_eq!(values(6),[20,8,1,0,4096,1]);
 for i in 0..12{let n=if i<4{i}else{i+8};assert_eq!(wire(7+i/2,i%2*2),[n as u32+1,150+n as u32,0xf0000100+n as u32,108,0x6b,11,12,n as u32%3,n as u32]);assert_eq!(wire(7+i/2,i%2*2+1),[2,3,0xf0000200+n as u32,u32::MAX,0xf0000300+n as u32,0xf0000400+n as u32,4,2,2]);}
 assert_eq!(values(13),[0xfedcba98,9,8,44,19]);assert_eq!(values(14),[7,7,6]);for i in 0..6{assert_eq!(values(15+i),[108+i as u32*2,10+i as u32*3]);}assert_eq!(values(21),[678,678,105,105]);assert_eq!(values(22),[112,115,118,0x70,119,120]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_DENIED_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;draw(&r,&o);assert_eq!(wire(7,0)[1],u32::MAX);assert_eq!(wire(7,0)[2],0xf0000100);r.hz=1000000;o.window=None;o.costs=None;draw(&r,&o);assert_eq!(wire(7,0),[u32::MAX;9]);assert_eq!(wire(12,3),[u32::MAX;9]);assert_eq!(values(6),[0,0,0,0,4096,0]);assert_eq!(values(13),[u32::MAX;5]);assert_eq!(values(14),[u32::MAX;3]);assert_eq!(values(15),[u32::MAX;2]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual denied-return panel: full-width IDs, first4/latest8, exact predicates/states, revocation pass, unknowns, costs and both buffers passed");
}
'''
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_actual_queue_io_panel').test_actual_queue_io_panel()
if __name__=='__main__':unittest.main()
