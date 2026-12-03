"""Exercise scoped phases and full-width QRTR counts on both real framebuffers."""
from pathlib import Path
import os,subprocess,unittest,json
from unittest.mock import patch
import sunfish_registry_table_bursts_panel_test as base
import sunfish_skip_registry_flow_panel_test as common
from sunfish_panel_compile_capture import capture_final
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_registry_phases(self):
  original=subprocess.run
  def compile_child(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();view=Path(os.getenv('SUNFISH_PHASE_VIEW',str(ROOT/'rust/src/pixel_mpss_registry_validation_phases.rs')))
    code=code.replace('struct Work{','struct Work{qrtr_rx:[u16;8],qrtr_rx_other:u32,qrtr_rx_unknown:u32,').replace('rx_commands:[0;16],tx_commands:[0;16]','rx_commands:[0;16],tx_commands:[0;16],qrtr_rx:[0;8],qrtr_rx_other:0,qrtr_rx_unknown:0')
    defs='#[path='+json.dumps(str(ROOT/'rust/src/qcom_registry_domain_costs.rs'))+']mod phase_model;\n#[path='+json.dumps(str(view.resolve()))+']mod phase_view;\nstd::thread_local!{static PHASE:std::cell::RefCell<Option<phase_model::RegistryDomainCosts>>=const{std::cell::RefCell::new(None)};}\nimpl ModemOwner{fn registry_domain_costs(&self)->Option<phase_model::RegistryDomainCosts>{PHASE.with(|p|*p.borrow())}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    extra=r'''
 {let mut p=startup_old.target.unwrap();p.older_transaction=3;p.newer_transaction=4;p.peer=Address{node:0,port:9};p.publication=None;o.old.target=Some(p);o.ops_calls=Some([1,0,0,0,0,0,0,0,0,0,0]);o.prearmio=Some(IoTrace{queued_at:Some(180),first_enter_at:Some(190),first_end_at:Some(210),arm_at:Some(230),first_parts:Some([1,2,3,4]),arm_parts:Some([11,12,13,14])});
 let mut c=phase_model::RegistryDomainCosts::default();c.begin();c.record([10,20,23,35].map(Some),[Some([11,12,13,14,15,16,19]),Some([25,26,27,28,29,30,34])]);c.finish();PHASE.with(|p|*p.borrow_mut()=Some(c));
 o.work=Some(Work{peer:Address{node:0,port:9},start:Some(180),end:Some(280),finished:true,headers:[None;40],rx:20,tx:27,omitted:7,unparsed:0,unknown_times:0,other_commands:0,rx_commands:[0;16],tx_commands:[0;16],qrtr_rx:std::array::from_fn(|i|0x8000+i as u16),qrtr_rx_other:0x89abcdef,qrtr_rx_unknown:0xfedcba98});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_registry_validation_phases(&d,o);};draw(&r,&o);
 assert_eq!(wire(8,2),[1,0,0,1,1,1],"exact complete phase scope and operation coverage");assert_eq!(wire(8,3),[10,3,12]);assert_eq!(wire(9,2),[2,2,2,2,2,7]);assert_eq!(wire(9,3),[17,22,5],"phase sum remains nested with explicit residual");assert_eq!(wire(10,2),(0x8000..0x8008).collect::<Vec<_>>(),"QRTR raw kinds full width even after header eviction");assert_eq!(wire(10,3),[0x89abcdef,0xfedcba98,0]);assert_eq!(wire(11,2),[1,0,0,0]);
 for (row,lane)in[(8,2),(8,3),(9,2),(9,3),(10,2),(10,3),(11,2)]{let v=wire(row,lane);let y=180+row*72+lane*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(row,lane,&v.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(&before[b],&pixels[b*n+y*1080..b*n+(y+18)*1080],"phase/QRTR actual physical pixels");}draw(&r,&o);}
 o.work.as_mut().unwrap().qrtr_rx[7]=u16::MAX;draw(&r,&o);assert_eq!(wire(10,2)[7],u32::MAX,"saturated bounded kind count is unknown, never an exact65535");o.work.as_mut().unwrap().qrtr_rx[7]=0x8007;
 o.ops_calls.as_mut().unwrap()[0]=2;draw(&r,&o);assert_eq!(wire(8,2),[1,0,0,1,0,0]);assert_eq!(wire(9,2),[u32::MAX;6],"mismatched operation coverage cannot label timings");o.ops_calls.as_mut().unwrap()[0]=1;
 let mut fault=c;fault.begin();fault.note_fault();fault.record([10,20,23,35].map(Some),[Some([11,12,13,14,15,16,19]),Some([25,26,27,28,29,30,34])]);fault.finish();PHASE.with(|p|*p.borrow_mut()=Some(fault));draw(&r,&o);assert_eq!(wire(8,3),[u32::MAX;3]);assert_eq!(wire(9,2),[u32::MAX;6],"faulted capture stays unavailable");
 let mut zero=c;zero.begin();zero.record([Some(1);4],[Some([1;7]);2]);zero.finish();PHASE.with(|p|*p.borrow_mut()=Some(zero));draw(&r,&o);assert_eq!(wire(9,2),[0;6]);r.hz=0;draw(&r,&o);assert_eq!(wire(9,2),[u32::MAX;6]);r.hz=1000000;
 PHASE.with(|p|*p.borrow_mut()=Some(c));o.old.target.as_mut().unwrap().peer.node=1;draw(&r,&o);assert_eq!(wire(8,2),[u32::MAX;6]);assert_eq!(wire(9,2),[u32::MAX;6]);assert_eq!(wire(10,3)[0],0x89abcdef,"work histogram is independently scoped");o.old.target.as_mut().unwrap().peer.node=0;o.prearmio=None;draw(&r,&o);assert_eq!(wire(9,2),[u32::MAX;6],"missing exact arm has no completed phase authority");
 PHASE.with(|p|*p.borrow_mut()=None);o.work=None;draw(&r,&o);assert_eq!(wire(10,2),[u32::MAX;8]);let before=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(before,pixels,"missing costs clear stale pixels");assert_eq!(&pixels[..n],&pixels[n..]);}
'''
    code=common.base.insert_startup_checks(code,extra);path.write_text(code)
   capture_final(args)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_child):base.Panel('test_table_bursts_panel').test_table_bursts_panel()
if __name__=='__main__':unittest.main()
