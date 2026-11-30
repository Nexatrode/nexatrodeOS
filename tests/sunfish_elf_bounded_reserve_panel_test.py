"""Run the actual physical close-panel fixture through the bounded-reserve view."""
from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_efs_close_fifo_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class ReservePanel(unittest.TestCase):
 def test_actual_bounded_reserve_view_preserves_close_and_live_state(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text()
    code=code.replace('struct ModemOwner{','struct ModemOwner{reserve_match:bool,reserve_status:[u32;4],').replace('let mut o=ModemOwner{','let mut o=ModemOwner{reserve_match:true,reserve_status:[1,1,1,9],').replace('impl ModemOwner{','impl ModemOwner{fn elf_bounded_trace_matches(&self)->bool{self.reserve_match&&self.window.is_some()}fn elf_bounded_reserve_status(&self)->[u32;4]{self.reserve_status}')
    source=Path(os.getenv('SUNFISH_ELF_RESERVE_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_bounded_reserve.rs')))
    renderer='#[path='+json.dumps(str(source))+']mod bounded_panel;\n'if source.exists()else'impl RuntimeDomain{fn show_elf_bounded_reserve(&self,d:&Display,o:&ModemOwner){self.show_efs_close_fifo(d,o);}}\n'
    code=code.replace('fn main(){',renderer+'fn main(){').replace('r.show_efs_close_fifo(&d,o)','r.show_elf_bounded_reserve(&d,o)')
    code=code.replace('assert_eq!(values(10),[1,1,3,1,1]);','assert_eq!(values(10),[1,1,1,9,1,1,3,1],"bounded reserve view must identify enable/spent/use/index");').replace('assert_eq!(values(10)[4],0);','').replace('assert_eq!(values(10)[3],0);','')
    code=code.replace('assert_eq!(values(11),[20,21,22,23,190,140]);', 'assert_eq!(values(11),[20,21,22,23,190,140]);o.window.as_mut().unwrap().writer.regressed=true;draw(&r,&o);assert_eq!(values(10)[6],7);o.window.as_mut().unwrap().writer.active=false;draw(&r,&o);assert_eq!(values(10)[6],5);o.window.as_mut().unwrap().writer.finished=false;draw(&r,&o);assert_eq!(values(10)[6],4);o.window.as_mut().unwrap().writer.finished=true;o.window.as_mut().unwrap().writer.active=true;o.window.as_mut().unwrap().writer.regressed=false;draw(&r,&o);o.reserve_match=false;draw(&r,&o);assert_eq!(values(10)[7],0);o.reserve_match=true;draw(&r,&o);',1)
    code=code.replace('println!("Actual EFS close panel:', 'o.reserve_status=[1,1,0,9];draw(&r,&o);assert_eq!(&values(10)[..4],&[1,1,0,9]);o.reserve_status=[0,0,0,9];draw(&r,&o);assert_eq!(&values(10)[..4],&[0,0,0,9]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual bounded reserve and EFS close panel:')
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.ClosePanel('test_actual_close_panel').test_actual_close_panel()
if __name__=='__main__':unittest.main()
