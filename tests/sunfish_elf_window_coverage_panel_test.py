from pathlib import Path
import os,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_admission_domain_panel_test as base
class Panel(unittest.TestCase):
 def test_selected_window_and_admission(self):
  run=subprocess.run
  def selected(args,*a,**kw):
   if args[0]=='rustc':
    p=next(Path(v)for v in args if str(v).endswith('/panel.rs'));s=p.read_text().replace('ELF ADMISSION PHASES','ELF WINDOW AND ADMISSION')
    s=s.replace('operations:8,..valid','operations:11,..valid');s=s if 'window_calls:[Some' in s else s.replace('arm_calls:Some([10,20,30,40]),','window_calls:[Some([10,20,30,40]),Some([13,23,32,43])],arm_calls:Some([10,20,30,40]),')
    s=s.replace('[8,0,0,1,1,1,1]','[11,0,0,1,1,1,1]').replace('wire(19,3),[2;4]','wire(19,3),[3,3,2,3,8,11,3,1]').replace('physical(&pixels,19,3,&[2;4])','physical(&pixels,19,3,&[3,3,2,3,8,11,3,1])')
    needle=' o.admission=None;draw(&r,&o);'
    extra='\n assert_eq!(wire(22,3),[1,1,0,1]);physical(&pixels,22,3,&[1,1,0,1]);\n for mode in 0..4{let good=o.tx.as_ref().unwrap().window_calls;match mode{0=>o.tx.as_mut().unwrap().window_calls[0]=None,1=>o.tx.as_mut().unwrap().window_calls[1]=None,2=>o.tx.as_mut().unwrap().window_calls[1]=Some([0;4]),_=>o.tx.as_mut().unwrap().window_calls[1]=Some([u32::MAX;4])}draw(&r,&o);assert_eq!(wire(18,2),[u32::MAX;6]);assert_eq!(wire(19,3),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,8,u32::MAX,u32::MAX,0]);assert_eq!(values(4),[500,273,227,100,23,150]);physical(&pixels,22,3,&[u32::MAX;4]);o.tx.as_mut().unwrap().window_calls=good;}\n'
    if 'let saved=(o.tx.as_ref()' not in s:extra+='\n let saved=(o.tx.as_ref().unwrap().window_calls,o.tx.as_ref().unwrap().arm_calls,o.tx.as_ref().unwrap().last_rx_calls,o.domain);o.tx.as_mut().unwrap().window_calls=[Some([0;4]),Some([u32::MAX-1,1,0,0])];o.tx.as_mut().unwrap().arm_calls=Some([0;4]);o.tx.as_mut().unwrap().last_rx_calls=Some([0;4]);o.domain.as_mut().unwrap().operations=u32::MAX;draw(&r,&o);assert_eq!(wire(18,2),[u32::MAX;6]);assert_eq!(wire(19,3),[u32::MAX-1,1,0,0,0,u32::MAX,u32::MAX,0]);physical(&pixels,18,2,&[u32::MAX;6]);o.tx.as_mut().unwrap().window_calls=saved.0;o.tx.as_mut().unwrap().arm_calls=saved.1;o.tx.as_mut().unwrap().last_rx_calls=saved.2;o.domain=saved.3;\n'
    assert needle in s;s=s if 'let good=o.tx.as_ref().unwrap().window_calls' in s else s.replace(needle,extra+needle);p.write_text(s);args+=[] if 'feature="sunfish-elf-window-coverage"' in args else ['--cfg','feature="sunfish-elf-window-coverage"'];args+=[] if 'feature="sunfish-elf-receipt-operations"' in args else ['--cfg','feature="sunfish-elf-receipt-operations"']
   return run(args,*a,**kw)
  changes={}
  if value:=os.getenv('SUNFISH_WINDOW_COVERAGE_PANEL_CAPTURE'):changes['SUNFISH_ELF_ADMISSION_CAPTURE']=value
  if value:=os.getenv('SUNFISH_WINDOW_COVERAGE_PPM'):changes['SUNFISH_ELF_ADMISSION_PPM']=value
  with patch.dict(os.environ,changes),patch.object(base.subprocess,'run',selected):base.Panel('test_selected_elf_admission_domain').test_selected_elf_admission_domain()
if __name__=='__main__':unittest.main()
