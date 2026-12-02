"""Native two-framebuffer overlay for one normal announcement return."""
from pathlib import Path
import json,os,shutil,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_queued_control_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_normal_return_status_retains_all_journals(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text().split(' let draw=',1)[0]
    code=code.replace('struct ModemOwner{','struct ModemOwner{normal:Option<NormalReturn>,normal_enabled:bool,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{normal:None,normal_enabled:true,').replace('impl ModemOwner{','impl ModemOwner{fn elf_normal_announcement_trace(&self)->Option<&NormalReturn>{self.normal.as_ref()}fn elf_normal_announcement_enabled(&self)->bool{self.normal_enabled}')
    source=Path(os.getenv('SUNFISH_ELF_NORMAL_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_normal_announcement.rs')))
    defs='struct NormalReturn{control:u32,elf:u32,attempts:u32,committed:u32,result:u32,own_done:bool}\n'
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod normal_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_normal_announcement(&self,d:&Display,o:&ModemOwner){self.show_elf_queued_control(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 o.normal=Some(NormalReturn{control:0x12345678,elf:0xabcdef46,attempts:1,committed:1,result:1,own_done:false});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_normal_announcement(&d,o);};let wire=|n,lane|d.wires.borrow().iter().rev().find(|r|r.0==n&&r.1==lane).map(|r|r.2.clone()).unwrap_or_default();draw(&r,&o);assert_eq!(wire(25,3),[1,0x12345678,0xabcdef46,1,1,1,0]);assert_eq!(wire(25,2),(206..212).collect::<Vec<u32>>());let n=1080*2340;
 let parent=|r:&RuntimeDomain,o:&ModemOwner|r.show_elf_queued_control(&d,o);let fresh=pixels.to_vec();parent(&r,&o);for row in(2..=28).filter(|x|*x!=25){let y=180+row*72;for b in 0..2{assert_eq!(&fresh[b*n+y*1080..b*n+(y+72)*1080],&pixels[b*n+y*1080..b*n+(y+72)*1080],"all existing journal/receipt/gate/own rows unchanged");}}draw(&r,&o);
 let y=180+25*72+3*18;let expected=wire(25,3);let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(25,3,&expected.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"full32bit intent IDs both physical frames");}draw(&r,&o);
 for result in[0,2,3]{let t=o.normal.as_mut().unwrap();t.result=result;t.committed=0;draw(&r,&o);assert_eq!(wire(25,3),[1,0x12345678,0xabcdef46,1,0,result,0]);}
 o.normal.as_mut().unwrap().own_done=true;draw(&r,&o);assert_eq!(wire(25,3)[6],1);
 o.normal=None;draw(&r,&o);assert_eq!(wire(25,3),[1,u32::MAX,u32::MAX,0,0,0,u32::MAX]);o.normal_enabled=false;draw(&r,&o);assert_eq!(wire(25,3),[0,u32::MAX,u32::MAX,0,0,0,u32::MAX]);
 o.window=None;o.between=None;o.rx=None;draw(&r,&o);assert_eq!(wire(25,2),[u32::MAX;6]);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..n],&pixels[n..]);println!("Exact normal-return identity/outcome, all parent journals, disabled/absent/fault/sparse and both native frames passed");
}
'''
    path.write_text(code)
    if capture:=os.getenv('SUNFISH_ELF_NORMAL_CAPTURE'):
     d=Path(capture);d.mkdir(parents=True,exist_ok=True);shutil.copy2(path,d/'panel.rs');args=list(args)+['--emit',f'link,dep-info={d/"panel.d"}']
   z=original(args,*a,**kw)
   if args[0]=='rustc'and os.getenv('SUNFISH_ELF_NORMAL_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_ELF_NORMAL_CAPTURE'])/'panel')
   return z
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_complete_queued_control').test_complete_queued_control()
if __name__=='__main__':unittest.main()
