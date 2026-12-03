"""Actual word-profile title plus complete scoped phase/framebuffer fixture."""
from pathlib import Path
from unittest.mock import patch
import subprocess,unittest
import sunfish_registry_validation_phases_panel_test as base
from sunfish_panel_compile_capture import capture_final
class Panel(unittest.TestCase):
 def test_metadata_words_panel(self):
  original=subprocess.run
  def compile_child(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));s=path.read_text();s=s.replace('fn main(){','std::thread_local!{static TITLES:std::cell::RefCell<Vec<(usize,String)>>=const{std::cell::RefCell::new(Vec::new())};}\nfn main(){');s=s.replace('fn replace_line(&self,n:usize,s:&str){assert!','fn replace_line(&self,n:usize,s:&str){TITLES.with(|v|v.borrow_mut().push((n,s.to_owned())));assert!');needle='r.show_registry_validation_phases(&d,o);};draw(&r,&o);';assert needle in s;s=s.replace(needle,'TITLES.with(|v|v.borrow_mut().clear());r.show_registry_validation_phases(&d,o);assert!(TITLES.with(|v|v.borrow().iter().any(|(n,s)|*n==1&&s=="REGISTRY METADATA WORDS")),"actual metadata word title must be on row1");};draw(&r,&o);');path.write_text(s);args=list(args)+['--cfg','feature="sunfish-registry-metadata-words"']
   capture_final(args)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_child):base.Panel('test_registry_phases').test_registry_phases()
if __name__=='__main__':unittest.main()
