from pathlib import Path
import os,subprocess,unittest,json
from unittest.mock import patch
import sunfish_elf_window_coverage_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_selected_queued_work(self):
  run=subprocess.run
  def selected(args,*a,**kw):
   if args[0]=='rustc':
    p=next(Path(v)for v in args if str(v).endswith('/panel.rs'));s=p.read_text().replace('ELF WINDOW AND ADMISSION','ELF QUEUE WORK')
    if 'mod queue_model;'not in s:s=s.replace('fn main(){','#[path='+json.dumps(str(ROOT/'rust/src/qcom_elf_queued_work.rs'))+']mod queue_model;\nfn main(){',1)
    if 'queue:Option<queue_model::QueuedWork>'not in s:s=s.replace('struct ModemOwner{','struct ModemOwner{queue:Option<queue_model::QueuedWork>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{queue:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_queued_work(&self)->Option<&queue_model::QueuedWork>{self.queue.as_ref()}')
    s=s.replace('(10..18).flat_map','[10,17].into_iter().flat_map')
    s='\n'.join(l for l in s.split('\n')if not l.startswith(' for i in 0..8{assert_eq!(wire(10+i,2)'))
    if '// QUEUED_FIXTURE'not in s:s=s.replace(' let draw=|r:&RuntimeDomain,o:&ModemOwner|',' let mut queued=queue_model::QueuedWork::begin(Some(0),queue_model::Snapshot{all:Some([0;4]),profile:Some([0;4]),ticks:Some([0;4])},true);queued.finish(Some(100),queue_model::Snapshot{all:Some([2,3,4,5]),profile:Some([2,3,4,5]),ticks:Some([7,11,13,17])},true);o.queue=Some(queued); // QUEUED_FIXTURE\n let draw=|r:&RuntimeDomain,o:&ModemOwner|',1)
    extra='\n assert_eq!(values(11),[0,100,1,1,1,1]);assert_eq!(values(12),[2,3,4,5]);assert_eq!(values(13),[2,3,4,5]);assert_eq!(wire(13,3),[0;4]);assert_eq!(values(14),[100,48,52]);assert_eq!(values(15),[7,11,13,17]);assert_eq!(values(16),[14,14,0]);physical(&pixels,13,3,&[0;4]);for row in 11..17{primary(&pixels,row,&values(row));}\n for mode in 0..4{o.queue=Some(queued);match mode{0=>o.queue=None,1=>o.queue.as_mut().unwrap().finished=false,2=>o.queue.as_mut().unwrap().compatible=false,_=>o.queue.as_mut().unwrap().end=Some(0)}draw(&r,&o);assert_eq!(values(14),[u32::MAX;3]);primary(&pixels,14,&[u32::MAX;3]);}o.queue=Some(queued);\n'
    extra+='\n let ledger=o.window.as_ref().unwrap().ledger;o.window.as_mut().unwrap().ledger=[None;8];o.window.as_mut().unwrap().ledger[0]=ledger[0];o.window.as_mut().unwrap().ledger[1]=ledger[1];draw(&r,&o);assert_eq!(wire(10,2),[80,1,0,2,0x8000]);assert_eq!(wire(17,2),[81,2,1,2,0x8001]);physical(&pixels,17,2,&[81,2,1,2,0x8001]);physical(&pixels,17,3,&[0x3a502,0xf1230001,0x45a01,0xe2340001]);o.window.as_mut().unwrap().ledger=ledger;draw(&r,&o);\n'
    extra+='\n let mut partial=queue_model::QueuedWork::begin(Some(0),queue_model::Snapshot{all:Some([0;4]),profile:Some([0;4]),ticks:Some([0;4])},true);partial.finish(Some(100),queue_model::Snapshot{all:Some([2,3,4,5]),profile:Some([1;4]),ticks:Some([7,11,13,17])},true);o.queue=Some(partial);draw(&r,&o);assert_eq!(values(12),[2,3,4,5]);assert_eq!(values(13),[1;4]);assert_eq!(wire(13,3),[1,2,3,4]);assert_eq!(values(11)[4..],[0,0]);assert_eq!(values(14),[u32::MAX;3]);assert_eq!(values(15),[u32::MAX;4]);assert_eq!(values(16),[14,4,10]);for row in 11..17{primary(&pixels,row,&values(row));}physical(&pixels,13,3,&[1,2,3,4]);o.queue=Some(queued);\n'
    extra+='\n o.queue=Some(queued);r.hz=0;draw(&r,&o);assert_eq!(values(11)[5],0);assert_eq!(values(14),[u32::MAX;3]);assert_eq!(values(15),[u32::MAX;4]);primary(&pixels,14,&[u32::MAX;3]);r.hz=1000000;let mut huge=queued;huge.end=Some(u64::from(u32::MAX)+1);o.queue=Some(huge);draw(&r,&o);assert_eq!(values(11)[5],0);assert_eq!(values(14),[u32::MAX;3]);o.queue=Some(queued);\n'
    if '// QUEUE_ASSERTS'not in s:s=s.replace(' o.admission=None;draw(&r,&o);',extra+'// QUEUE_ASSERTS\n o.admission=None;draw(&r,&o);')
    p.write_text(s);args+=[]if 'feature="sunfish-elf-queued-work"'in args else['--cfg','feature="sunfish-elf-queued-work"']
   return run(args,*a,**kw)
  changes={}
  if value:=os.getenv('SUNFISH_QUEUED_WORK_PANEL_CAPTURE'):changes['SUNFISH_WINDOW_COVERAGE_PANEL_CAPTURE']=value
  if value:=os.getenv('SUNFISH_QUEUED_WORK_PPM'):changes['SUNFISH_WINDOW_COVERAGE_PPM']=value
  with patch.dict(os.environ,changes),patch.object(base.subprocess,'run',selected):base.Panel('test_selected_window_and_admission').test_selected_window_and_admission()
if __name__=='__main__':unittest.main()
