"""Real read-only overlay on the existing two-framebuffer native display fixture."""
from pathlib import Path
import json,os,shutil,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_between_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_own_return_overlay(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text().split(' let draw=',1)[0]
    code=code.replace('struct ModemOwner{','struct ModemOwner{own:Option<Own>,own_enabled:bool,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{own:None,own_enabled:true,').replace('impl ModemOwner{','impl ModemOwner{fn elf_own_return_trace(&self)->Option<&Own>{self.own.as_ref()}fn elf_own_return_enabled(&self)->bool{self.own_enabled}')
    defs='struct Own{intent:u32,gates:[u32;8],attempts:u32,committed:u32,result:u32}\n'
    source=Path(os.getenv('SUNFISH_ELF_OWN_RETURN_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_own_return.rs')))
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod own_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_own_return(&self,d:&Display,o:&ModemOwner){self.show_elf_between(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 o.own=Some(Own{intent:0xabcdef26,gates:std::array::from_fn(|i|0x12340000+i as u32),attempts:1,committed:1,result:1});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_own_return(&d,o);};draw(&r,&o);
 assert_eq!(values(25),[1,1,0xabcdef26,1,1,1]);let wire=||d.wires.borrow().iter().rev().find(|r|r.0==26&&r.1==2).unwrap().2.clone();assert_eq!(wire(),(0x12340000..0x12340008).collect::<Vec<u32>>());
 let y=180+26*72;let n=1080*2340;let head=[pixels[y*1080..(y+24)*1080].to_vec(),pixels[n+y*1080..n+(y+24)*1080].to_vec()];d.real.header_label(26,"OWN GATES 0 1 2 3 4 5 6 7");for b in 0..2{assert_eq!(head[b],pixels[b*n+y*1080..b*n+(y+24)*1080],"exact own gate label glyph pixels");}draw(&r,&o);
 let y=180+26*72+2*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(26,2,&(0x12340000..0x12340008).map(|v|(v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"full-width gates in both buffers");}draw(&r,&o);
 for result in [0,2,3]{let t=o.own.as_mut().unwrap();t.result=result;t.committed=0;draw(&r,&o);assert_eq!(values(25),[1,1,0xabcdef26,1,0,result]);}
 if let Ok(p)=std::env::var("SUNFISH_ELF_OWN_RETURN_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.own=None;draw(&r,&o);assert_eq!(values(25),[1,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(),[u32::MAX;8]);o.own_enabled=false;draw(&r,&o);assert_eq!(values(25),[0,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..n],&pixels[n..]);println!("Own return status, exact glyphs/full widths, disabled/absent/blocked/uncertain and both physical buffers passed");
}
'''
    path.write_text(code)
    if capture:=os.getenv('SUNFISH_ELF_OWN_RETURN_CAPTURE'):
     saved=Path(capture);saved.mkdir(parents=True,exist_ok=True);shutil.copy2(path,saved/'panel.rs');args=list(args)+['--emit',f'link,dep-info={saved/"panel.d"}']
   result=original(args,*a,**kw)
   if args[0]=='rustc'and os.getenv('SUNFISH_ELF_OWN_RETURN_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_ELF_OWN_RETURN_CAPTURE'])/'panel')
   return result
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_between_writers_physical_view').test_between_writers_physical_view()
if __name__=='__main__':unittest.main()
