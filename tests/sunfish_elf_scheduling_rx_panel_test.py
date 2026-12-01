"""Compile the actual read-only view and exercise both physical framebuffers."""
from pathlib import Path
import json, os, shutil, subprocess, unittest
from unittest.mock import patch
import sunfish_elf_queue_io_panel_test as base
ROOT = Path(__file__).resolve().parents[1]

class Panel(unittest.TestCase):
 def test_current_writer_and_all_retained_rx_scopes(self):
  original = subprocess.run
  def compile_view(args, *a, **kw):
   if args[0] == 'rustc':
    path = next(Path(x) for x in args if str(x).endswith('/panel.rs'))
    code = path.read_text().split(' let draw=', 1)[0]
    source = Path(os.getenv('SUNFISH_ELF_SCHED_RX_SOURCE', str(ROOT/'rust/src/pixel_mpss_elf_scheduling_rx.rs')))
    defs = ('#[path='+json.dumps(str(source.resolve()))+']mod sched_view;\n') if source.exists() else 'impl RuntimeDomain{fn show_elf_scheduling_rx(&self,d:&Display,o:&ModemOwner){self.show_elf_queue_io_costs(d,o);}}\n'
    code = code.replace('fn main(){', defs+'fn main(){')
    code += r'''
 {let h=o.rx.as_mut().unwrap().records[0].as_mut().unwrap().header.as_mut().unwrap();h.channel=0x8001;h.command=0x1234;h.qrtr=None;h.del_client=None;}
 {let h=o.rx.as_mut().unwrap().records[1].as_mut().unwrap().header.as_mut().unwrap();h.del_client=Some([0x12345678,0xfedcba98]);}
 {let h=o.rx.as_mut().unwrap().records[2].as_mut().unwrap().header.as_mut().unwrap();h.qrtr=Some([1,0x11223344,0xaabbccdd]);h.del_client=None;}
 {let h=o.rx.as_mut().unwrap().records[3].as_mut().unwrap().header.as_mut().unwrap();h.qrtr=Some([6,0x11111111,0x22222222]);h.del_client=None;}
 o.rx.as_mut().unwrap().records[12].as_mut().unwrap().bytes_end=Some(1u64<<32);
 o.rx.as_mut().unwrap().records[13].as_mut().unwrap().bytes_end=None;
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_scheduling_rx(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 for (n,label) in [(9,"PRIORITY GATES 0 1 2 3 4 5 6 7"),(10,"GRANT GATES 0 TO B")]{let y=180+n*72;let actual=pixels[y*1080..(y+24)*1080].to_vec();d.real.header_label(n,label);assert_eq!(actual,pixels[y*1080..(y+24)*1080],"wire values must not erase section labels");draw(&r,&o);}
 assert_eq!(values(2),[0,1,1,31,3,0]);assert_eq!(values(4),[20,90,110,120,70,20]);assert_eq!(values(6),[70,108,25,8,u32::MAX,2]);assert_eq!(values(7),[10,9,2,3,55,0xdeadbeef]);
 assert_eq!(wire(9,2),(100..108).collect::<Vec<u32>>());assert_eq!(wire(10,2),(200..206).collect::<Vec<u32>>());assert_eq!(wire(10,3),(206..212).collect::<Vec<u32>>());assert_eq!(values(25),[301,302,303,304,19,5]);
 for i in 0..8{let v=o.window.as_ref().unwrap().writer.records[i].unwrap();assert_eq!(wire(12+i/4,i%4),[71+i as u32*4,74+i as u32*4,u32::from(v.command),u32::from(v.kind),u32::from(v.flags),u32::from(v.transaction),v.parameter,u32::from(v.result)]);}
 assert_eq!(values(14),[112,115,118,0x70,119,120]);assert_eq!(values(26),[24,0,1,0,0,0]);assert_eq!(values(22),[230,460,690,678,2058]);assert_eq!(values(23),[11,22,33,105,20,12]);assert_eq!(values(24),[111,104,0x99,1,0,88]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[0x1f,1,1,4,1,u32::MAX]);
 for i in 0..24{let normal=i!=0;let meta=if i==1{[0x12345678,0xfedcba98]}else if i==2{[0x11223344,0xaabbccdd]}else if i==3{[u32::MAX;2]}else if normal{[0,0x22+i as u32]}else{[u32::MAX;2]};assert_eq!(wire(16+i/4,i%4),[i as u32+1,200+i as u32,if i==0{0x80011234}else{0x20000|if i==23{14}else{9}},i as u32,8,if i==2{1}else if normal{6}else{u32::MAX},meta[0],meta[1],if i==12||i==13{u32::MAX}else{(i as u32+1)*8}]);}
 for (lane,v) in [(0,[1,200,0x80011234,0,8,u32::MAX,u32::MAX,u32::MAX,8]),(1,[2,201,0x20009,1,8,6,0x12345678,0xfedcba98,16]),(2,[3,202,0x20009,2,8,1,0x11223344,0xaabbccdd,24]),(3,[4,203,0x20009,3,8,6,u32::MAX,u32::MAX,32])]{let y=180+16*72+lane*18;let n=1080*2340;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(16,lane,&v.map(|v|(v,8)));for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"physical full-width RX digits in both buffers");}draw(&r,&o);}
 assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_SCHED_RX_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;draw(&r,&o);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(wire(12,0)[..2],[u32::MAX;2]);assert_eq!(wire(12,0)[2],u32::from(u16::MAX));assert_eq!(wire(16,0)[1],u32::MAX);assert_eq!(wire(16,0)[2],0x80011234);r.hz=1000000;
 let mut long=rx_model::ElfReceiveWork::default();for n in 0..40{long.record(Some(RegistryWireHeader{at:Some(400+n),tx:false,command:14,channel:2,parameter:n as u32,bytes:8,qrtr:None,qmi:None,del_client:None,tftp:None}),8,None,n==39);}o.rx=Some(long);draw(&r,&o);assert_eq!(values(26),[40,16,1,0,0,0]);assert_eq!(wire(16,0)[0],1);assert_eq!(wire(17,0)[0],21);assert_eq!(wire(21,3)[0],40);
 let mut short=rx_model::ElfReceiveWork::default();short.record(None,8,None,false);o.rx=Some(short);o.window.as_mut().unwrap().writer.records=[None;8];draw(&r,&o);assert_eq!(values(26),[1,0,0,1,1,0]);assert_eq!(wire(16,0),[1,u32::MAX,u32::MAX,u32::MAX,8,u32::MAX,u32::MAX,u32::MAX,8]);assert_eq!(wire(16,1),[u32::MAX;9]);assert_eq!(wire(21,3),[u32::MAX;9]);assert_eq!(wire(12,0),[u32::MAX;8]);assert_eq!(values(22),[u32::MAX;5]);
 if std::env::var_os("SUNFISH_ELF_SCHED_RX_DIRTY_SECOND").is_some(){pixels[1080*2340+300*1080+50]^=1;}let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);
 o.rx=Some(Default::default());o.tx=Some(Default::default());o.window.as_mut().unwrap().writer=Writer::default();draw(&r,&o);assert_eq!(values(26),[0;6]);assert_eq!(&values(7)[..4],&[0;4]);assert_eq!(&values(23)[4..],&[0;2]);
 o.window=None;o.rx=None;o.tx=None;o.costs=None;o.ef=None;o.trace.elf=None;o.trace.txn4=None;o.ipa=None;draw(&r,&o);assert_eq!(values(2),[0,1,0,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(7),[u32::MAX;6]);assert_eq!(values(23),[u32::MAX;6]);assert_eq!(wire(9,2),[u32::MAX;8]);assert_eq!(wire(10,2),[u32::MAX;6]);assert_eq!(wire(12,0),[u32::MAX;8]);assert_eq!(wire(16,0),[u32::MAX;9]);assert_eq!(values(26),[u32::MAX;6]);assert_eq!(values(24),[u32::MAX;6]);assert_eq!(values(28),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Current ELF scheduling/RX view: eight full-width writer records, all24RX, all gate arrays, DEL identities, omissions, unknown clocks, sparse clearing and both physical buffers passed");
}
'''
    path.write_text(code)
    if capture := os.getenv('SUNFISH_ELF_SCHED_RX_CAPTURE'):
     saved=Path(capture);saved.mkdir(parents=True,exist_ok=True)
     shutil.copy2(path,saved/'panel.rs')
     args=list(args)+['--emit',f'link,dep-info={saved/"panel.d"}']
   result=original(args, *a, **kw)
   if args[0]=='rustc' and os.getenv('SUNFISH_ELF_SCHED_RX_CAPTURE'):
    shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_ELF_SCHED_RX_CAPTURE'])/'panel')
   return result
  with patch.object(base.subprocess, 'run', side_effect=compile_view):
   base.Panel('test_actual_queue_io_panel').test_actual_queue_io_panel()

if __name__ == '__main__': unittest.main()
