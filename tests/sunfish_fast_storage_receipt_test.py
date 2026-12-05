"""Run existing physical receipt cases with the newer route also enabled."""
from pathlib import Path
import subprocess,unittest,os
from unittest.mock import patch
import sunfish_elf_writer_receipt_panel_test as parent
class Panel(unittest.TestCase):
 def test_fast_storage_selects_actual_receipt_with_gap_enabled(self):
  original=subprocess.run
  def selected(args,*a,**kw):
   if args and args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text()
    code=code.replace('struct Display{','struct Display{title:RefCell<String>,').replace('let d=Display{','let d=Display{title:RefCell::new(String::new()),').replace('self.real.replace_line(n,s);','if n==1{*self.title.borrow_mut()=s.to_string();}self.real.replace_line(n,s);')
    code=code.replace('fn main(){','impl RuntimeDomain{fn show_storage_gap_tx4(&self,_:&Display,_:&ModemOwner){panic!("newer gap dispatch must be bypassed");}}fn main(){',1)
    code=code.replace('};draw(&r,&o);','};draw(&r,&o);assert_eq!(d.title.borrow().as_str(),"FAST STORAGE ELF RECEIPT");',1)
    path.write_text(code)
    args=list(args)+['--cfg','feature="sunfish-fast-storage-receipt"','--cfg','feature="sunfish-storage-interburst-work"']
    if capture:=os.getenv('SUNFISH_FAST_RECEIPT_CAPTURE'):
     from sunfish_panel_compile_capture import capture_final
     out=Path(capture).resolve();out.mkdir(parents=True,exist_ok=True);final=out/'panel.rs';final.write_text(code)
     args=[str(final)if str(x)==str(path)else x for x in args];args[args.index('-o')+1]=str(out/'panel');args+=['--emit',f'link,dep-info={out/"panel.d"}']
     with patch.dict(os.environ,SUNFISH_BURST_CAPTURE=str(out)):capture_final(args)
   elif os.getenv('SUNFISH_FAST_RECEIPT_CAPTURE') and len(args)==1 and str(args[0]).endswith('/panel'):args=[str(Path(os.environ['SUNFISH_FAST_RECEIPT_CAPTURE']).resolve()/'panel')]
   return original(args,*a,**kw)
  with patch.object(parent.subprocess,'run',side_effect=selected):parent.WriterReceiptPanel('test_actual_writer_receipt_panel').test_actual_writer_receipt_panel()
if __name__=='__main__':unittest.main()
