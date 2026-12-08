"""Selected direct view, physical both-buffer fields and preserved caller/RX oracle."""
from pathlib import Path
import os,subprocess,unittest,re
from unittest.mock import patch
import sunfish_elf_validation_phases_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_selected_receipt_operations(self):
  run=subprocess.run
  def selected(args,*a,**kw):
   if args[0]=='rustc':
    source=next(Path(x)for x in args if str(x).endswith('/panel.rs'))
    code=source.read_text().replace('ELF VALIDATION PHASES','ELF RECEIPT OPERATIONS').replace('23,24,25,26,27,28','23,24,26,27,28')
    if '// RECEIPT_OPS_STRONG_REFERENCE' not in code:
     start=code.index('mod checked_parent{');end=code.index('fn main(){',start)
     reference=re.sub(r'/\* ELF_ADMISSION_DOMAIN_BEGIN \*/\n.*?/\* ELF_ADMISSION_DOMAIN_END \*/\n','',code[start:end],flags=re.S)
     assert 'show_elf_validation_phases' not in reference and 'show_elf_admission_domain' not in reference and 'sunfish-elf-receipt-operations' not in reference
     code=code[:start]+reference+'// RECEIPT_OPS_STRONG_REFERENCE\nimpl RuntimeDomain{fn show_elf_admission_domain(&self,d:&Display,_owner:&ModemOwner){d.replace_line(1,"COMPETING ADMISSION BRANCH");}}\n'+code[end:]
    target=' o.samples=None;draw(&r,&o);'
    extra=r'''
 let mut ops=sample_model::ElfSampleCosts::default();let k=ops.begin(Some([0xabcdef01,42])).unwrap();ops.end(k,sample_model::ElfSampleCounters{ticks:Some([0;3]),calls:Some([0;3])},sample_model::ElfSampleCounters{ticks:Some([1;3]),calls:Some([132;3])},false);ops.count=132;ops.entries[0].as_mut().unwrap().attempts=100;ops.entries[0].as_mut().unwrap().calls=[100;3];ops.other.attempts=32;ops.other.calls=[32;3];o.samples=Some(ops);o.tx.as_mut().unwrap().last_rx_calls=Some([132,132,66,309]);o.rx.as_mut().unwrap().finished=true;o.costs=Some(cost_model::ElfCheckedCosts{arm_calls:Some([0;8]),last_calls:Some([0,15,15,14,250,15,250,250]),..Default::default()});draw(&r,&o);assert_eq!(wire(25,2),[639,396,66,118,59,132,132,132,132]);physical(&pixels,25,2,&[639,396,66,118,59,132,132,132,132]);
 for mode in 0..6{match mode{0=>o.samples.as_mut().unwrap().pending=Some(0),1=>{o.samples.as_mut().unwrap().pending=None;o.samples.as_mut().unwrap().invalid=true;},2=>{o.samples.as_mut().unwrap().invalid=false;o.samples.as_mut().unwrap().overflow=true;},3=>{o.samples.as_mut().unwrap().overflow=false;o.rx.as_mut().unwrap().finished=false;},4=>{o.rx.as_mut().unwrap().finished=true;o.costs.as_mut().unwrap().last_calls=Some([0;8]);},_=>o.costs=None}draw(&r,&o);assert_eq!(wire(25,2),[u32::MAX;9]);physical(&pixels,25,2,&[u32::MAX;9]);}
'''
    assert target in code
    if "let mut ops=sample_model" not in code:code=code.replace(target,extra+target)
    source.write_text(code)
    args+=['--cfg','feature="sunfish-elf-receipt-operations"','--cfg','feature="sunfish-elf-admission-domain-phases"','--cfg','feature="sunfish-elf-zero-table-groups"']
   return run(args,*a,**kw)
  with patch.dict(os.environ,{'SUNFISH_ELF_DOMAIN_CAPTURE':os.getenv('SUNFISH_RECEIPT_OPS_PANEL_CAPTURE',''),'SUNFISH_ELF_DOMAIN_PPM':os.getenv('SUNFISH_RECEIPT_OPS_PPM','')}):
   # Absent destinations must continue to use the parent's temporary directory.
   if not os.environ['SUNFISH_ELF_DOMAIN_CAPTURE']:del os.environ['SUNFISH_ELF_DOMAIN_CAPTURE']
   if not os.environ['SUNFISH_ELF_DOMAIN_PPM']:del os.environ['SUNFISH_ELF_DOMAIN_PPM']
   with patch.object(base.subprocess,'run',selected):base.Panel('test_selected_elf_validation_phases').test_selected_elf_validation_phases()
if __name__=='__main__':unittest.main()
