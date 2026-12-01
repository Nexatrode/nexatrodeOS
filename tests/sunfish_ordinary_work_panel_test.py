from pathlib import Path
import os,subprocess,unittest
from unittest.mock import patch
import sunfish_ordinary_rx_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_independent_calls_covered_times_and_both_sparse_buffers(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    args=list(args)+['--cfg','feature="sunfish-ordinary-return-work"'];p=next(Path(x)for x in args if str(x).endswith('/panel.rs'));s=p.read_text();s=s.replace('show_ordinary_rx','show_ordinary_work')
    s=s.replace('o.cycles.record(n,snap(t),snap(t+1));','o.cycles.record(n,snap(t),snap(t+1));o.ordinary.records[i as usize].as_mut().unwrap().work=[Some(std::array::from_fn(|k|t as u32*(k as u32+1))),Some(std::array::from_fn(|k|(t as u32+1)*(k as u32+1))),Some(std::array::from_fn(|k|(t as u32+10)*(k as u32+1))),Some(std::array::from_fn(|k|(t as u32+30)*(k as u32+1)))];')
    s=s.replace('values(26),[12,12,12,12,0,0]','values(26),[12,12,12,12,12,12]')
    marker=' r.hz=0;';assert marker in s
    s=s.replace(marker,''' let saved=o.cycles;o.cycles=Default::default();draw(&r,&o);assert_eq!(wire(6,2),[2,u32::MAX,u32::MAX,u32::MAX,u32::MAX,240,480,720,960]);assert_eq!(values(26),[0,0,0,12,12,12]);assert_eq!(wire(9,1),[1,15,14,u32::MAX,10,u32::MAX,90,u32::MAX,200]);o.cycles=saved;let end=o.ordinary.records[0].unwrap().work[3];o.ordinary.records[0].as_mut().unwrap().work[3]=None;draw(&r,&o);assert_eq!(values(26),[12,12,12,12,12,11]);assert_eq!(wire(9,1)[8],u32::MAX);o.ordinary.records[0].as_mut().unwrap().work[3]=end;draw(&r,&o);
'''+marker)
    s=s.replace('assert_eq!(wire(9,0),[1,0x3ff8,', 'assert_eq!(wire(6,0),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(17,0),[1,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(9,0),[1,0x3ff8,')
    p.write_text(s)
   return original(args,*a,**kw)
  source=os.getenv('SUNFISH_ORDINARY_WORK_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_ordinary_work.rs'))
  with patch.dict(os.environ,SUNFISH_ORDINARY_RX_PANEL_SOURCE=source),patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_actual_ordinary_view').test_actual_ordinary_view()
if __name__=='__main__':unittest.main()
