"""Actual framebuffer: TX4 history, accepted RX and committed TX/counters."""
from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_tx4_elf_writer_panel_test as base
from sunfish_efs_close_fifo_capture_test import item
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_tx4_io_panel(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    args=list(args);args[2:2]=['--cfg','feature="sunfish-registry-tftp-wire"']
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();code=code[:code.index(' o.work=Some(work);o.ops_calls=Some')]
    code=code.replace('(16..=25).contains(&n)','n<29')
    code=code.replace('struct ModemOwner{','struct ModemOwner{rx:Option<rx_model::ElfReceiveWork>,tx:Option<tx_model::ElfTransmitWork>,ipa:Option<LinuxIpaReport>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{rx:None,tx:None,ipa:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_receive_work(&self)->Option<&rx_model::ElfReceiveWork>{self.rx.as_ref()}fn elf_transmit_work(&self)->Option<&tx_model::ElfTransmitWork>{self.tx.as_ref()}fn linux_ipa_report(&self)->Option<LinuxIpaReport>{self.ipa}')
    defs=item((ROOT/'rust/src/qcom_glink_fifo.rs').read_text(),'pub struct RegistryWireHeader',True)+'\n'
    for m,f in [('rx_model','qcom_elf_receive_work.rs'),('tx_model','qcom_elf_transmit_work.rs')]:defs+='#[path='+json.dumps(str(ROOT/'rust/src'/f))+']mod '+m+';\n'
    defs+='mod ipa_model{'+item((ROOT/'rust/src/sunfish_ipa_linux_qmi.rs').read_text(),'pub struct State',True)+'}use ipa_model::State;\n#[derive(Default)]'+item((ROOT/'rust/src/sunfish_ipa_linux_qmi_owner.rs').read_text(),'pub struct LinuxIpaReport',True)
    source=Path(os.getenv('SUNFISH_ELF_TX4_IO_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_tx4_io.rs')))
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_tx4_io(&self,d:&Display,o:&ModemOwner){self.show_tx4_elf_writer(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 o.work=Some(work);o.ops_calls=Some([1,2,3,7,1,1,1,1,1,1,1]);
 let mut rx=rx_model::ElfReceiveWork{arm_io:Some([1000,2000,3000,4000]),..Default::default()};let mut tx=tx_model::ElfTransmitWork{bytes:Some(0),arm_calls:Some([10,20,30,40]),last_rx_calls:Some([21,42,63,84]),..Default::default()};
 for n in 0..24{let h=RegistryWireHeader{at:Some(300+n),tx:false,command:if n==23{14}else{9},channel:2,parameter:n as u32,bytes:8,qrtr:Some([6,0xfffffffe,0xfffffffe]),qmi:None,del_client:Some([0,0x22+n as u32]),tftp:None};rx.record(Some(h),8,Some([1000+n*10,2000+n*20,3000+n*30,4000+n*40]),n==23);}
 for n in 0..20{let h=RegistryWireHeader{at:Some(400+n),tx:true,command:8,channel:1,parameter:n as u32,bytes:8,qrtr:None,qmi:None,del_client:None,tftp:None};tx.record(Some(h),8,Some([1000+n*10,2000+n*20,3000+n*30,4000+n*40]),Some([10+n as u32,20+n as u32*2,30+n as u32*3,40+n as u32*4]));}
 o.rx=Some(rx);o.tx=Some(tx);o.ipa=Some(LinuxIpaReport{protocol:Some(State{modem_ready:true,qmi_uc_ready:true,indication_requested:true,indication_sent:true,initial_boot:false,failed:false}),protocol_complete:true,registration_requests:1,driver_requests:1,publications_committed:4,responses_accepted:1,..Default::default()});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_tx4_io(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(2),[0,20,20,40,0,16],"view omission must be explicit");assert_eq!(values(3),[20,40,350,380,40,350]);assert_eq!(values(4),[110,13,3,210,310]);assert_eq!(values(5),[20,90,110,120,70,20]);assert_eq!(values(6),[112,115,118,0x70,119,120]);assert_eq!(values(7),[24,0,1,20,12,0]);
 for i in 0..24{let k=if i<8{i}else{i+16};let h=work.headers[k].unwrap();assert_eq!(wire(9+i/4,i%4),[50+k as u32,u32::from(h.tx),(2<<16)|u32::from(h.command),k as u32,8,1,0x5000,9,0x00040021]);assert_eq!(wire(15+i/4,i%4),[1+i as u32,200+i as u32,0x20000|if i==23{14}else{9},i as u32,8,6,0,0x22+i as u32]);}
 for i in 0..8{let k=if i<2{i}else{i+12};assert_eq!(wire(21+i/2,i%2*2),[1+k as u32,300+k as u32,0x10008,k as u32,8,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(21+i/2,i%2*2+1),[k as u32*10,k as u32*20,k as u32*30,k as u32*40,k as u32,k as u32*2,k as u32*3,k as u32*4]);}
 assert_eq!(values(25),[230,460,690,920,192,160]);assert_eq!(values(26),[11,22,33,44,0,0]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[0x1f,1,1,4,1,u32::MAX]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_TX4_IO_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 let saved=o.work.unwrap();o.work.as_mut().unwrap().headers[0]=Some(WorkHeader{tx:false,channel:0x8001,command:2,..h});o.work.as_mut().unwrap().headers[1]=Some(WorkHeader{tx:true,channel:1,command:2,..h});draw(&r,&o);assert_eq!(&wire(9,0)[1..3],&[0,0x80010002],"incoming high channel must not become TX");assert_eq!(&wire(9,1)[1..3],&[1,0x00010002]);o.work=Some(saved);
 o.tx.as_mut().unwrap().records[7].as_mut().unwrap().io=Some([1,2380,u64::MAX,4760]);o.tx.as_mut().unwrap().records[7].as_mut().unwrap().calls=Some([1,58,u32::MAX,116]);draw(&r,&o);assert_eq!(wire(24,3),[u32::MAX,380,u32::MAX,760,u32::MAX,38,u32::MAX,76]);
 o.tx.as_mut().unwrap().last_rx_calls=None;draw(&r,&o);assert_eq!(&values(26)[..4],&[u32::MAX;4]);r.hz=0;draw(&r,&o);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(wire(21,1)[..4],[u32::MAX;4]);assert_eq!(wire(15,0)[1],u32::MAX);r.hz=1000000;
 o.work=None;o.rx=None;o.tx=None;o.ef=None;o.ipa=None;draw(&r,&o);assert_eq!(values(2),[0,u32::MAX,u32::MAX,0,u32::MAX,0]);assert_eq!(values(7),[0;6]);assert_eq!(wire(15,0),[u32::MAX;8]);assert_eq!(wire(21,1),[u32::MAX;8]);assert_eq!(values(28),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual TX4/IO panel: retained histories and view omissions, DEL_CLIENT identity, committed TX/calls, regressed/saturated/unknown counters and both buffers passed");
}
'''
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.CombinedPanel('test_actual_combined_panel').test_actual_combined_panel()
if __name__=='__main__':unittest.main()
