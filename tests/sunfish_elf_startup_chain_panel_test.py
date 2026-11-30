from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_denied_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_startup_chain_panel(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();code=code[:code.index(' let draw=')]
    source=Path(os.getenv('SUNFISH_ELF_STARTUP_CHAIN_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_startup_chain.rs')))
    defs=('#[path='+json.dumps(str(source.resolve()))+']mod chain_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_startup_chain(&self,d:&Display,o:&ModemOwner){self.show_elf_denied_return(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 {let t=o.trace.txn4.as_mut().unwrap();t.received=Some(130);t.queued=Some(150);t.published=Some(165);t.done=Some(200);}
 let first=o.window.as_ref().unwrap().first_failure.unwrap();o.window.as_mut().unwrap().attempts=10;o.window.as_mut().unwrap().ledger_omitted=2;
 o.window.as_mut().unwrap().ledger=std::array::from_fn(|i|{let mut a=first;a.at=Some(160+i as u64*4);a.sequence=if i<4{i as u32+1}else{i as u32+3};if i==7{a.reason=0;a.gates=1;a.entries[1]=Some(Entry{flags:0x3b,remote_intent:8,..a.entries[1].unwrap()});}Some(a)});
 {let x=o.rx.as_mut().unwrap();let h=x.records[0].as_mut().unwrap().header.as_mut().unwrap();h.channel=0x8001;h.command=2;h.qrtr=None;h.del_client=None;x.records[1].as_mut().unwrap().header.as_mut().unwrap().del_client=Some([0x12345678,0xfedcba98]);let h=x.records[2].as_mut().unwrap().header.as_mut().unwrap();h.del_client=None;let h=x.records[3].as_mut().unwrap().header.as_mut().unwrap();h.qrtr=Some([1,0x11223344,0xaabbccdd]);h.del_client=None;let h=x.records[23].as_mut().unwrap().header.as_mut().unwrap();h.qrtr=None;h.del_client=None;x.records[12].as_mut().unwrap().bytes_end=Some((1u64<<32)+5);x.records[13].as_mut().unwrap().bytes_end=None;}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_startup_chain(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(2),[0,1,1,31,10,2]);assert_eq!(values(3),[20,90,110,120,70,20]);assert_eq!(values(4),[30,50,65,100]);assert_eq!(values(5),[30,35,40,60,70,90]);
 for i in 0..8{let seq=if i<4{i as u32+1}else{i as u32+3};assert_eq!(wire(6+i/4,i%4),[60+i as u32*4,seq,if i==7{0}else{1},2,if i==7{1}else{25},0x00033b04,7,if i==7{0x00043b04}else{0x00042804},if i==7{8}else{u32::MAX}]);let v=o.window.as_ref().unwrap().writer.records[i].unwrap();assert_eq!(wire(9+i/4,i%4),[71+i as u32*4,74+i as u32*4,u32::from(v.command),u32::from(v.kind),u32::from(v.flags),u32::from(v.transaction),v.parameter,u32::from(v.result)]);}
 assert_eq!(values(8),[10,9,2,3,25,8]);assert_eq!(values(11),[201,210,211,303,301,102]);assert_eq!(values(12),[20,8,1,0,24,8]);
 for i in 0..12{let n=if i<4{i}else{i+8};assert_eq!(wire(13+i/2,i%2*2),[n as u32+1,150+n as u32,0xf0000100+n as u32,108,0x6b,11,12,n as u32%3,n as u32]);assert_eq!(wire(13+i/2,i%2*2+1),[2,3,0xf0000200+n as u32,u32::MAX,0xf0000300+n as u32,0xf0000400+n as u32,4,2,2]);}
 assert_eq!(values(19),[0xfedcba98,9,8,44,19,0]);assert_eq!(values(20),[112,115,118,0x70,119,120]);assert_eq!(values(21),[111,104,0x99,1,0,0]);
 for i in 0..16{let n=if i<4{i}else{i+8};let normal=n!=0&&n!=23;let meta=if n==1{[0x12345678,0xfedcba98]}else if n==3{[0x11223344,0xaabbccdd]}else if n==2||!normal{[u32::MAX;2]}else{[0,0x22+n as u32]};assert_eq!(wire(22+i/4,i%4),[n as u32+1,200+n as u32,if n==0{0x80010002}else{0x20000|if n==23{14}else{9}},n as u32,8,if n==3{1}else if normal{6}else{u32::MAX},meta[0],meta[1],if n==12||n==13{u32::MAX}else{(n as u32+1)*8}]);}
 assert_eq!(values(26),[230,460,690,678,2058,22]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[0x1f,1,1,4,1,u32::MAX]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_STARTUP_CHAIN_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;draw(&r,&o);assert_eq!(wire(6,0)[0],u32::MAX);assert_eq!(wire(22,0)[1],u32::MAX);assert_eq!(wire(22,0)[2],0x80010002);r.hz=1000000;
 let mut sparse_denied=denied_model::ElfDeniedTrace::default();sparse_denied.record(denied_model::ElfDeniedReturn{pass:3,intent:0x45,requested:Some(108),before:0x43,returned:Some(3),after:4,promotion:2,..Default::default()});o.window.as_mut().unwrap().denied=sparse_denied;
 {let h=o.work.as_mut().unwrap().headers[0].as_mut().unwrap();h.channel=0x8001;h.command=2;h.tx=false;h.qrtr=None;h.qmi=None;let h=o.work.as_mut().unwrap().headers[1].as_mut().unwrap();h.channel=1;h.command=2;h.tx=true;h.qrtr=None;h.qmi=None;}
 draw(&r,&o);assert_eq!(values(12),[1,0,0,0x100,24,8]);assert_eq!(values(15),[40,350,20,20,0,32]);assert_eq!(wire(17,0),[50,0,0x80010002,0,8,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(&wire(17,1)[1..3],&[1,0x10002]);assert_eq!(wire(18,0)[3],36);assert_eq!(wire(18,3)[3],39);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_STARTUP_CHAIN_SHORT_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 let mut long=rx_model::ElfReceiveWork::default();for n in 0..40{let h=RegistryWireHeader{at:Some(400+n),tx:false,command:14,channel:2,parameter:n as u32,bytes:8,qrtr:None,qmi:None,del_client:None,tftp:None};long.record(Some(h),8,None,n==39);}o.rx=Some(long);draw(&r,&o);assert_eq!(values(12),[1,0,0,0x100,40,8]);assert_eq!(values(19)[5],16);assert_eq!(wire(22,0)[0],1);assert_eq!(wire(23,0)[0],29);assert_eq!(wire(25,3)[0],40);
 let mut short=rx_model::ElfReceiveWork::default();for n in 0..3{short.record(Some(RegistryWireHeader{at:Some(500+n),tx:false,command:14,channel:2,parameter:n as u32,bytes:8,qrtr:None,qmi:None,del_client:None,tftp:None}),8,None,n==2);}o.rx=Some(short);draw(&r,&o);assert_eq!(values(12),[1,0,0,0x100,3,0]);assert_eq!(wire(22,3),[u32::MAX;9]);assert_eq!(wire(25,3),[u32::MAX;9]);
 o.window=None;o.rx=None;o.tx=None;o.costs=None;o.ef=None;draw(&r,&o);assert_eq!(wire(6,0),[u32::MAX;9]);assert_eq!(wire(9,0),[u32::MAX;8]);assert_eq!(wire(13,0),[u32::MAX;9]);assert_eq!(wire(22,0),[u32::MAX;9]);assert_eq!(values(12),[0;6]);assert_eq!(values(26),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual startup-chain view: all scopes, full-width callbacks, DEL payload metadata, bounded RX projection, byte overflow, unknown clocks and both buffers passed");
}
'''
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_actual_denied_return_panel').test_actual_denied_return_panel()
if __name__=='__main__':unittest.main()
