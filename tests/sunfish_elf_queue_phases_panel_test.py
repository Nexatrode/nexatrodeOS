"""Actual entry and combined queue/receipt/phase output on both framebuffers."""
from pathlib import Path
import os,json,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_elf_writer_receipt_panel_test as parent
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_combined_projection(self):
  original=subprocess.run
  def selected(args,*a,**kw):
   if args and args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text()
    code=code.replace('struct Display{','struct Display{title:RefCell<String>,').replace('let d=Display{','let d=Display{title:RefCell::new(String::new()),').replace('self.real.replace_line(n,s);','if n==1{*self.title.borrow_mut()=s.to_string();}self.real.replace_line(n,s);')
    code=code.replace('struct RuntimeDomain{','struct RuntimeDomain{elf_runtime_phases:phase_ledger::PhaseLedger,elf_service_io:[u32;4],').replace('let mut r=RuntimeDomain{','let mut r=RuntimeDomain{elf_service_io:[11,9,2,1],elf_runtime_phases:{let mut x=phase_ledger::PhaseLedger::default();x.record(0,80,130,Some((100,None)));x.record(1,140,180,Some((100,None)));x.record(0,190,240,Some((100,Some(220))));x},')
    code=code.replace('fn main(){','#[path='+json.dumps(str(ROOT/'rust/src/pixel_mpss_elf_phase_ledger.rs'))+']mod phase_ledger;fn main(){',1)
    code=code.replace('};draw(&r,&o);','};draw(&r,&o);assert_eq!(d.title.borrow().as_str(),"ELF QUEUE AND PHASES");assert_eq!(values(23),[60,40,20,120]);assert_eq!(values(24),[2,1,0,11,1]);let saved=r.elf_runtime_phases;r.elf_runtime_phases.invalid=true;draw(&r,&o);assert_eq!(values(23),[u32::MAX;4]);assert_eq!(values(24),[2,1,1,11,1]);r.elf_runtime_phases=Default::default();draw(&r,&o);assert_eq!(values(23),[u32::MAX;4]);assert_eq!(values(24),[0,0,0,11,1]);r.elf_runtime_phases=saved;draw(&r,&o);',1)
    split=code.index(' let draw=|r:');prefix=code[:split];code=code[split:]
    code=code.replace('assert_eq!(values(23),[1,0x6000,0,0x55,0x1234,88]);','assert_eq!(values(23),[60,40,20,120]);').replace('assert_eq!(values(24),[0,1,1,1,1,7]);','assert_eq!(values(24),[2,1,0,11,1]);').replace('assert_eq!(values(23),[u32::MAX;6]);','assert_eq!(values(23),[60,40,20,120]);')
    code=code.replace('let saved_fifo=o.ef.take();draw(&r,&o);','o.ef.as_mut().unwrap().fifo.finished=false;draw(&r,&o);assert_eq!(values(5),[111,104,0x99,0,0,119]);o.ef.as_mut().unwrap().fifo.finished=true;draw(&r,&o);assert_eq!(values(5),[111,104,0x99,1,0,119]);let saved_fifo=o.ef.take();draw(&r,&o);assert_eq!(values(5),[u32::MAX;6]);',1)
    code=code.replace('assert_eq!(values(5),[u32::MAX,u32::MAX,u32::MAX,0,u32::MAX,u32::MAX]);','assert_eq!(values(5),[u32::MAX;6]);')
    code=prefix+code
    path.write_text(code);args=list(args)+['--cfg','feature="sunfish-elf-queue-phases"']
    if capture:=os.getenv('SUNFISH_ELF_QUEUE_PHASE_CAPTURE'):
     from sunfish_panel_compile_capture import capture_final
     out=Path(capture).resolve();out.mkdir(parents=True,exist_ok=True);final=out/'panel.rs';final.write_text(code);args=[str(final)if str(x)==str(path)else x for x in args];args[args.index('-o')+1]=str(out/'panel');args+=['--emit',f'link,dep-info={out/"panel.d"}']
     with patch.dict(os.environ,SUNFISH_BURST_CAPTURE=str(out)):capture_final(args)
   elif os.getenv('SUNFISH_ELF_QUEUE_PHASE_CAPTURE')and len(args)==1 and str(args[0]).endswith('/panel'):args=[str(Path(os.environ['SUNFISH_ELF_QUEUE_PHASE_CAPTURE']).resolve()/'panel')]
   return original(args,*a,**kw)
  with patch.object(parent.subprocess,'run',side_effect=selected):parent.WriterReceiptPanel('test_actual_writer_receipt_panel').test_actual_writer_receipt_panel()
if __name__=='__main__':unittest.main()
