"""Actual retained RX/TX/cost renderer under the fast-storage display leaf."""
from pathlib import Path
import subprocess,unittest,os,json
from unittest.mock import patch
import sunfish_elf_completion_work_panel_test as parent
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_fast_storage_completion_work_projection(self):
  original=subprocess.run
  def selected(args,*a,**kw):
   if args and args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text()
    code=code.replace('struct Display{','struct Display{title:RefCell<String>,').replace('let d=Display{','let d=Display{title:RefCell::new(String::new()),').replace('self.real.replace_line(n,s);','if n==1{*self.title.borrow_mut()=s.to_string();}self.real.replace_line(n,s);')
    code=code.replace('draw(&r,&o);','draw(&r,&o);assert_eq!(d.title.borrow().as_str(),"FAST STORAGE RX WORK");',1)
    source=Path(os.getenv('SUNFISH_FAST_RX_DISPATCH_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs')))
    code=code.replace('fn main(){','#[path='+json.dumps(str(source.resolve()))+']mod selected_receipt;\nfn main(){',1).replace('r.show_elf_completion_work(&d,o);','r.show_elf_writer_receipt(&d,o);')
    # Preserve a positive rich framebuffer before the parent's later missing-data cases.
    code=code.replace('assert_eq!(d.title.borrow().as_str(),"FAST STORAGE RX WORK");','assert_eq!(d.title.borrow().as_str(),"FAST STORAGE RX WORK");if let Ok(f)=std::env::var("SUNFISH_FAST_RX_PPM"){let mut b=b"P6\\n1080 2340\\n255\\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(f,b).unwrap();}',1)
    if os.getenv('SUNFISH_ELF_SERVICE_PANEL'):
     code=code.replace('struct RuntimeDomain{','struct RuntimeDomain{elf_service_io:[u32;4],').replace('let mut r=RuntimeDomain{','let mut r=RuntimeDomain{elf_service_io:[11,9,2,1],')
     code=code.replace('"FAST STORAGE RX WORK"','"FAST STORAGE SERVICE IO"').replace('![5,6,7,8,9,15,26]','![4,5,6,7,8,9,15,26]')
     code=code.replace('assert_eq!(d.title.borrow().as_str(),"FAST STORAGE SERVICE IO");','assert_eq!(d.title.borrow().as_str(),"FAST STORAGE SERVICE IO");assert_eq!(values(4),[11,9,2,1]);',1)
    path.write_text(code);args=list(args)+['--cfg','feature="sunfish-fast-storage-rx-work"','--cfg','feature="sunfish-fast-storage-receipt"']
    if os.getenv('SUNFISH_ELF_SERVICE_PANEL'):args+=['--cfg','feature="sunfish-elf-service-io"']
    if capture:=os.getenv('SUNFISH_FAST_RX_CAPTURE'):
     from sunfish_panel_compile_capture import capture_final
     out=Path(capture).resolve();out.mkdir(parents=True,exist_ok=True);final=out/'panel.rs';final.write_text(code)
     args=[str(final)if str(x)==str(path)else x for x in args];args[args.index('-o')+1]=str(out/'panel');args+=['--emit',f'link,dep-info={out/"panel.d"}']
     with patch.dict(os.environ,SUNFISH_BURST_CAPTURE=str(out)):capture_final(args)
   elif os.getenv('SUNFISH_FAST_RX_CAPTURE')and len(args)==1 and str(args[0]).endswith('/panel'):args=[str(Path(os.environ['SUNFISH_FAST_RX_CAPTURE']).resolve()/'panel')]
   return original(args,*a,**kw)
  with patch.object(parent.subprocess,'run',side_effect=selected):parent.Panel('test_completion_work').test_completion_work()
if __name__=='__main__':unittest.main()
