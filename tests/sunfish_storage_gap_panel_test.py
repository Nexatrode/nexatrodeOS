"""Actual combined gap/TX4 renderer, real font and both framebuffer halves."""
from pathlib import Path
from unittest.mock import patch
import os,subprocess,unittest,json
import sunfish_storage_costs_panel_test as base
from sunfish_panel_compile_capture import capture_final
ROOT=Path(__file__).resolve().parents[1]
EXTRA=r'''
#[derive(Clone,Copy,Default)]struct Choice{transaction:Option<u16>,command:u16,parameter:u32,result:u8}
#[derive(Clone,Copy,Default)]struct Prearm{passes:u32,queued_flags:u32,first_pass_at:Option<u64>,first_flags:Option<u32>,first_gate:Option<u8>,first_choice:Option<Choice>}
#[derive(Clone,Copy,Default)]struct ControlAck{blocked:u32}
#[derive(Clone,Copy,Default)]struct PrearmIo{queued_at:Option<u64>,first_enter_at:Option<u64>,first_end_at:Option<u64>,arm_at:Option<u64>}
#[derive(Clone,Copy)]struct WorkHeader{at:Option<u64>,tx:bool,command:u16,channel:u16,parameter:u32,bytes:u16,qrtr:Option<[u32;3]>,qmi:Option<(u8,u16,u16)>,del_client:Option<[u32;2]>,tftp:Option<[u32;2]>}
#[derive(Clone,Copy)]struct Work{peer:Address,start:Option<u64>,end:Option<u64>,finished:bool,headers:[Option<WorkHeader>;40],rx:u32,tx:u32,omitted:u32,unparsed:u32,unknown_times:u32}
'''
MAIN=base.MAIN[:base.MAIN.index(' let values=')]+r'''
 let mut phases=gap::Counters::default();let before=phases.snapshot();phases.record(0,Some(10),Some(30));phases.record(1,Some(30),Some(35));phases.record(2,Some(35),Some(42));phases.record(3,Some(42),Some(45));phases.record(4,Some(45),Some(50));let mut g=gap::GapWork::default();g.step(Some(before));g.step(Some(phases.snapshot()));
 o.storage.records[11].as_mut().unwrap().gap=Some(g);{let v=o.storage.records[11].as_mut().unwrap();v.partition=Some(Partition::ModemFs1);v.file=Some(0);v.direction=Some(false);v.vectors=1;v.stored_vectors=1;v.omitted_vectors=0;v.chunks=0x123456789abcdef0;}
 o.storage.vectors[0]=Some(StorageVector{request:12,index:0,sector:2,sectors:4094,physical:0xfde01400});
 let h=WorkHeader{at:Some(150),tx:false,command:6,channel:0xabcd,parameter:0x12345678,bytes:72,qrtr:Some([1,0xfedcba98,0x87654321]),qmi:Some((2,4,0x21)),del_client:None,tftp:None};let mut work=Work{peer:Address{node:0,port:9},start:Some(140),end:Some(450),finished:true,headers:[None;40],rx:20,tx:20,omitted:3,unparsed:2,unknown_times:1};
 for i in 0..40{work.headers[i]=Some(WorkHeader{at:Some(150+i as u64),tx:i%2!=0,command:if i==39{0x1234}else{6},parameter:i as u32,..h});}
 work.headers[0].as_mut().unwrap().tftp=Some([0x50001,19]);work.headers[1].as_mut().unwrap().qrtr=Some([6,0x12345678,0x87654321]);work.headers[1].as_mut().unwrap().del_client=Some([0xabcdef01,0xfedcba98]);work.headers[2].as_mut().unwrap().qrtr=Some([6,1,2]);o.work=Some(work);
 o.window.target=Some(Prior{older_transaction:3,newer_transaction:4,peer:Address{node:0,port:9},publication:Some(Publication{transaction:4,calls:99,mask:0x1234abcd,turn_gates:[0x12345678;8],grant_gates:[0xabcdef01;12],ack:ControlAck{blocked:17}}),prearm:Prearm{passes:3,queued_flags:0x11223344,first_pass_at:Some(170),first_flags:Some(0x87654321),first_gate:Some(10),first_choice:Some(Choice{transaction:Some(4),command:5,parameter:0xfedcba98,result:1})},..Default::default()});o.io=Some(PrearmIo{queued_at:Some(140),first_enter_at:Some(160),first_end_at:Some(180),arm_at:Some(210)});
 let values=|row:usize,lane:usize|d.rows.borrow().iter().find(|(key,_)|*key==row*5+lane).unwrap().1.clone();
 r.show_storage_gap_tx4(&d,&o);assert_eq!(*d.title.borrow(),if cfg!(feature="sunfish-storage-begin-paint"){"STORAGE BEGIN DEFER"}else if cfg!(feature="sunfish-storage-defer-paint"){"STORAGE PAINT DEFER"}else{"STORAGE GAP AND TX4"});assert_eq!(values(2,4),[0,0,15,3,18,2]);assert_eq!(values(3,4),[1,12,0xabcdef01,0xfedcba98,0xabcd,0x7f]);assert_eq!(values(4,4),[111,811,700,600,100]);assert_eq!(values(5,4),[20,5,7,3,5]);assert_eq!(values(6,4),[1;5]);assert_eq!(values(7,4),[40,60,2,0,0,1]);assert_eq!(values(8,4),[41,47,0x44332211,0x88776655,0x9abcdef0,0x12345678]);assert_eq!(values(11,4),[0,9,40,350,1,40]);assert_eq!(values(12,4),[40,60,70,80,110,3]);assert_eq!(values(13,4),[3,2,1,20,20,1]);assert_eq!(values(15,0),[0x12345678;8]);assert_eq!(values(15,1),[0xabcdef01;6]);assert_eq!(values(15,2),[0xabcdef01;6]);assert_eq!(values(15,3),[99,0x1234abcd,0x11223344,0x87654321,10,0x40005,0xfedcba98,1,17]);assert_eq!(values(17,0)[9..],[0xA,0x50001,19]);assert_eq!(values(17,1)[9..],[0xD,0xabcdef01,0xfedcba98]);assert_eq!(values(17,2)[9..],[0xD,u32::MAX,u32::MAX]);assert_eq!(values(26,3),[89,1,0x1234,0xabcd,39,72,1,0xfedcba98,0x87654321,2,4,0x21]);assert_eq!(values(27,4),[31,u32::MAX,0,0,0,0]);assert_eq!(values(28,4),[30,2,2,0xfedcba98,65,0x7fffffff]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_GAP_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 let before=pixels.clone();o.work.as_mut().unwrap().headers[39].as_mut().unwrap().qrtr=Some([0x101,0xfedcba98,0x87654321]);d.rows.borrow_mut().clear();r.show_storage_gap_tx4(&d,&o);assert!(before!=pixels,"all32raw QRTR type bits must affect both framebuffer halves");o.work.as_mut().unwrap().headers[39].as_mut().unwrap().qrtr=Some([1,0xfedcba98,0x87654321]);d.rows.borrow_mut().clear();r.show_storage_gap_tx4(&d,&o);
 for field in 0..6{let before=pixels.clone();match field{0=>o.storage.records[11].as_mut().unwrap().node^=0xffff0000,1=>o.storage.records[11].as_mut().unwrap().port^=0xffff0000,2=>o.storage.records[11].as_mut().unwrap().chunks^=0xffff000000000000,3=>o.work.as_mut().unwrap().headers[39].as_mut().unwrap().parameter^=0xffff0000,4=>o.window.target.as_mut().unwrap().publication.as_mut().unwrap().turn_gates[7]^=0xffff0000,_=>o.window.target.as_mut().unwrap().publication.as_mut().unwrap().grant_gates[11]^=0xffff0000};d.rows.borrow_mut().clear();r.show_storage_gap_tx4(&d,&o);assert!(before!=pixels,"upper bits and last slots affect pixels");}
 o.window.target.as_mut().unwrap().publication.as_mut().unwrap().transaction=3;d.rows.borrow_mut().clear();r.show_storage_gap_tx4(&d,&o);assert_eq!(values(13,4)[5],0);assert_eq!(values(15,0),[u32::MAX;8]);o.window.target.as_mut().unwrap().publication.as_mut().unwrap().transaction=4;o.window.target.as_mut().unwrap().peer.node=1;d.rows.borrow_mut().clear();r.show_storage_gap_tx4(&d,&o);assert_eq!(values(13,4)[5],0);
 let saved=o.storage.records[11].unwrap();o.storage.records[10]=Some(StorageRecord{ordinal:11,..saved});o.storage.vectors[1]=Some(StorageVector{request:11,index:0,sector:2,sectors:4094,physical:0xfde01400});d.rows.borrow_mut().clear();r.show_storage_gap_tx4(&d,&o);assert_eq!(values(3,4),[2,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(4,4),[u32::MAX;5]);o.storage.records[10]=None;
 o.storage.records[11].as_mut().unwrap().gap=None;d.rows.borrow_mut().clear();r.show_storage_gap_tx4(&d,&o);assert_eq!(values(5,4),[u32::MAX;5]);assert_eq!(values(7,4)[5],0);o.storage.records[11].as_mut().unwrap().gap=Some(g);
 let mut r=RuntimeDomain{hz:0,..r};d.rows.borrow_mut().clear();r.show_storage_gap_tx4(&d,&o);assert_eq!(values(5,4),[u32::MAX;5]);assert_eq!(values(6,4),[1;5]);assert_eq!(values(26,3)[0],u32::MAX);r.hz=1000000;
 o=ModemOwner::default();d.rows.borrow_mut().clear();r.show_storage_gap_tx4(&d,&o);assert_eq!(values(3,4),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(11,4),[u32::MAX;6]);assert_eq!(values(13,4),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0]);let before=pixels.clone();pixels.fill(0);d.rows.borrow_mut().clear();r.show_storage_gap_tx4(&d,&o);assert!(before==pixels,"dense to absent clears both buffers");println!("Gap/TX4 physical40headers/allgates/identity/ambiguity/unknown/dualbuffer PASS");
}
'''
class Panel(unittest.TestCase):
 def test_actual_gap_and_tx4_renderer(self):
  original=subprocess.run
  def compile_final(args,*a,**kw):
   if args[0]=='rustc':
    if os.getenv('SUNFISH_STORAGE_BEGIN_PANEL')=='1':args+=['--cfg','feature="sunfish-storage-begin-paint"']
    if os.getenv('SUNFISH_STORAGE_PAINT_PANEL')=='1':args+=['--cfg','feature="sunfish-storage-defer-paint"']
    source=next(Path(q)for q in args if str(q).endswith('/panel.rs'));s=source.read_text();s=s.replace('assert!((7..19).contains(&n)||(20..24).contains(&n));','assert!((15..27).contains(&n));')
    s=s.replace('struct StorageRecord{costs:','struct StorageRecord{gap:Option<gap::GapWork>,costs:').replace('struct Publication{transaction:','struct Publication{turn_gates:[u32;8],grant_gates:[u32;12],ack:ControlAck,transaction:').replace('struct Prior{older_transaction:','struct Prior{prearm:Prearm,older_transaction:')
    s=s.replace('struct ModemOwner{admission:','struct ModemOwner{work:Option<Work>,io:Option<PrearmIo>,admission:').replace('impl ModemOwner{','impl ModemOwner{fn registry_control_work(&self)->Option<&Work>{self.work.as_ref()}fn registry_prearm_io(&self)->Option<PrearmIo>{self.io}')
    s+='\n'+EXTRA+'\n#[path='+json.dumps(str(ROOT/'rust/src/sunfish_storage_gap_work.rs'))+']mod gap;\n';source.write_text(s);capture_final(args)
   return original(args,*a,**kw)
  with patch.object(base,'MAIN',MAIN),patch.dict(os.environ,{'SUNFISH_COSTS_VIEW':os.getenv('SUNFISH_GAP_VIEW',str(ROOT/'rust/src/pixel_mpss_storage_gap_tx4.rs'))}),patch.object(base.subprocess,'run',side_effect=compile_final):base.Panel('test_physical_costs_and_admission').test_physical_costs_and_admission()
if __name__=='__main__':unittest.main()
