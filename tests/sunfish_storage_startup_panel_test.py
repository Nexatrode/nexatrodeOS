"""Actual physical renderer: all records/vectors, widths, missing clocks and clearing."""
from pathlib import Path
from unittest.mock import patch
import os, subprocess, unittest
import sunfish_ready_startup_outcome_test as base
from sunfish_panel_compile_capture import capture_final
ROOT=Path(__file__).resolve().parents[1]

TYPES=r'''
#[derive(Clone,Copy)]enum Partition{ModemFs1,ModemFs2,ModemFsg,ModemFsc}
#[derive(Clone,Copy,Default)]struct StorageVector{request:u32,index:u32,sector:u32,sectors:u32,physical:u32}
#[derive(Clone,Copy,Default)]struct StorageRecord{ordinal:u32,node:u32,port:u32,transaction:u16,message:u16,partition:Option<Partition>,file:Option<u32>,argument:Option<u32>,direction:Option<bool>,force_sync:Option<bool>,vector_start:u32,vectors:u32,stored_vectors:u32,omitted_vectors:u32,result:Option<u16>,error:Option<u16>,value:Option<u64>,flags:u32,chunks:u64,received:Option<u64>,dispatched:Option<u64>,ready:Option<u64>,queued:Option<u64>,published:Option<u64>,done:Option<u64>,closed:Option<u64>}
#[derive(Default)]struct StorageStartupTrace{records:[Option<StorageRecord>;12],vectors:[Option<StorageVector>;16],total:u32,omitted:u32,vector_total:u32,vector_omitted:u32}
#[derive(Clone,Copy)]struct StorageReport{requests:u64,replies_queued:u64,open_handles:usize,active_request:bool,active_message:Option<u16>,failed:bool}
'''
MAIN=r'''
fn main(){
 let mut pixels=vec![0u32;1080*2340*2];let d=Display{real:unsafe{physical::Display::new(pixels.as_mut_ptr())},rows:RefCell::new(vec![]),title:RefCell::new(String::new())};
 let mut r=RuntimeDomain{runtime_started:100,hz:1000000,error:0,detail:0,ipa_complete_seen:true,server_check:Server,wlan_query:Query,rmtfs_report:Some(StorageReport{requests:15,replies_queued:14,open_handles:4,active_request:true,active_message:Some(3),failed:false})};
 let mut o=ModemOwner::default();
 o.report=Some(Report{protocol:Some(State{modem_ready:true,qmi_uc_ready:true,indication_requested:true,indication_sent:true,initial_boot:false}),protocol_complete:true,publications_committed:4,responses_accepted:1,..Report::default()});
 o.trace.elf=Some(Timed{received:Some(201),queued:Some(230),published:Some(270),done:Some(330),..Timed::default()});
 o.trace.elf_exchange=Some(Exchange{qmi_matches_reference:true,completed:true,host_credit:Some(Credit{requested:true,remote_intent:Some(7),completed:true}),first_tftp_request:Some(Post{path_kind:"MCFG TMP",opcode:1,source_port:0xfedcba98,body_bytes:73})});
 o.original=Some(Write{peer:Address{port:31},data:Some(Data{received_at:Some(110)}),ack:Ack{published_at:Some(120),done_at:Some(130),phase:4},timing:Timing{first_close_at:Some(140)},..Write::default()});
 o.storage.total=15;o.storage.omitted=3;o.storage.vector_total=18;o.storage.vector_omitted=2;
 for i in 0..12{o.storage.records[i]=Some(StorageRecord{ordinal:i as u32+1,node:0xfedcba98,port:0x87654321,transaction:0xabcd,message:3,partition:Some(Partition::ModemFs2),file:Some(0xdeadbeef),argument:Some(0x200000),direction:Some(false),force_sync:Some(true),vector_start:i as u32,vectors:2,stored_vectors:1,omitted_vectors:1,result:Some(1),error:Some(7),value:Some(0x1122334455667788),flags:0xbf,chunks:0x123456789abcdef0,received:Some(200+i as u64),dispatched:Some(220+i as u64),ready:Some(250+i as u64),queued:Some(290+i as u64),published:Some(340+i as u64),done:Some(400+i as u64),closed:Some(470+i as u64)});}
 for i in 0..16{o.storage.vectors[i]=Some(StorageVector{request:1+i as u32/2,index:i as u32,sector:0xabcdef01,sectors:0x12345678,physical:0xfde01400});}
 let values=|row:usize,lane:usize|d.rows.borrow().iter().find(|(key,_)|*key==row*5+lane).unwrap().1.clone();
 r.SHOW(&d,&o);assert_eq!(*d.title.borrow(),"STORAGE STARTUP LEDGER");
 assert_eq!(values(2,4),[0,0,15,3,18,2]);assert_eq!(values(3,4),[31,u32::MAX,0,0,4,1]);
 assert_eq!(values(4,4),[101,130,170,230]);assert_eq!(values(5,4),[1;5]);assert_eq!(values(6,4),[31,10,20,30,40]);
 assert_eq!(values(7,0),[1,0xfedcba98,0x87654321,0xabcd,3,1,0xdeadbeef,0xbf]);
 assert_eq!(values(7,1),[100,120,150,190,240,300]);
 assert_eq!(values(7,2),[0x200000,1,7,0x55667788,0x11223344,2,1]);
 assert_eq!(values(7,3),[370,0,1,0x9abcdef0,0x12345678,0,1]);
 assert_eq!(values(18,0)[0],12);assert_eq!(values(18,1),[111,131,161,201,251,311]);
 assert_eq!(values(20,0),[1,0,0xabcdef01,0x12345678,0xfde01400]);assert_eq!(values(23,3),[8,15,0xabcdef01,0x12345678,0xfde01400]);
 assert_eq!(values(24,4),[15,14,4,1,3,0]);assert_eq!(values(26,4),[2,1,0xfedcba98,73]);assert_eq!(values(27,4),[0,0x7fffffff,0,1]);
 assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 o.trace.elf_exchange.as_mut().unwrap().host_credit.as_mut().unwrap().completed=false;
 {let p=o.report.as_mut().unwrap();p.protocol_complete=false;p.pending_record=true;p.record_queued=true;p.pending_message_id=Some(0x35);p.timeout_causes=7;}
 d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert_eq!(values(5,4),[1,1,1,1,0]);assert_eq!(values(3,4),[0xcf,0x35,0,7,4,1]);assert_eq!(values(27,4)[3],1,"historical IPA cannot replace current readiness");
 o.trace.elf_exchange.as_mut().unwrap().host_credit.as_mut().unwrap().completed=true;
 {let p=o.report.as_mut().unwrap();p.protocol_complete=true;p.pending_record=false;p.record_queued=false;p.pending_message_id=None;p.timeout_causes=0;}
 d.rows.borrow_mut().clear();r.SHOW(&d,&o);

 // Changing only upper bits must change actual pixels, not just recorded arguments.
 for field in 0..6 {
  let before=pixels.clone();
  match field {0=>o.storage.records[0].as_mut().unwrap().node^=0xffff0000,1=>o.storage.records[0].as_mut().unwrap().port^=0xffff0000,2=>*o.storage.records[0].as_mut().unwrap().file.as_mut().unwrap()^=0xffff0000,3=>o.storage.vectors[0].as_mut().unwrap().sector^=0xffff0000,4=>o.storage.vectors[0].as_mut().unwrap().sectors^=0xffff0000,_=>o.storage.vectors[0].as_mut().unwrap().physical^=0xffff0000}
  d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert!(before!=pixels,"upper word bits must be visible in framebuffer");
  match field {0=>o.storage.records[0].as_mut().unwrap().node^=0xffff0000,1=>o.storage.records[0].as_mut().unwrap().port^=0xffff0000,2=>*o.storage.records[0].as_mut().unwrap().file.as_mut().unwrap()^=0xffff0000,3=>o.storage.vectors[0].as_mut().unwrap().sector^=0xffff0000,4=>o.storage.vectors[0].as_mut().unwrap().sectors^=0xffff0000,_=>o.storage.vectors[0].as_mut().unwrap().physical^=0xffff0000}
  d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert!(before==pixels,"restoring the field restores exact pixels");
 }
 if let Ok(p)=std::env::var("SUNFISH_STORAGE_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert_eq!(values(7,1),[u32::MAX;6]);assert_eq!(values(7,0)[7],0xbf);assert_eq!(values(7,2)[3..5],[0x55667788,0x11223344]);
 r.hz=1000000;o.storage.records[0].as_mut().unwrap().received=Some(90);d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert_eq!(values(7,1)[0],u32::MAX);
 for(p,want)in[(Partition::ModemFs1,0),(Partition::ModemFs2,1),(Partition::ModemFsg,2),(Partition::ModemFsc,3)]{o.storage.records[0].as_mut().unwrap().partition=Some(p);d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert_eq!(values(7,0)[5],want);}
 o=ModemOwner::default();r.rmtfs_report=None;d.rows.borrow_mut().clear();r.SHOW(&d,&o);
 assert_eq!(values(2,4),[0;6]);assert_eq!(values(3,4),[u32::MAX;6]);assert_eq!(values(4,4),[u32::MAX;4]);assert_eq!(values(5,4),[u32::MAX;5]);
 assert_eq!(values(7,0),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0]);assert_eq!(values(7,1),[u32::MAX;6]);assert_eq!(values(23,3),[u32::MAX;5]);assert_eq!(values(24,4),[u32::MAX;6]);
 let before=pixels.clone();pixels.fill(0);d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert!(before==pixels,"all stale record/vector pixels clear");
 println!("Storage physical view: twelve complete records, sixteen vectors, full-width identities/64-bit values, distinct clocks, missing/regressed clocks, all partitions, overflow, IPA/ELF/WLAN and both framebuffers pass.");
}
'''

class Panel(unittest.TestCase):
 def test_actual_storage_ledger_renderer(self):
  original=subprocess.run
  def compile_final(args,*a,**kw):
   if args[0]=='rustc':
    args=list(args);source=next(Path(q)for q in args if str(q).endswith('/panel.rs'));code=source.read_text();code=code[:code.index('fn main(){')]
    view=Path(os.getenv('SUNFISH_STORAGE_VIEW',str(ROOT/'rust/src/pixel_mpss_storage_startup_ledger.rs'))).resolve()
    code=code.replace(str(ROOT/'rust/src/pixel_mpss_ready_startup_outcome.rs'),str(view))
    if display:=os.getenv('SUNFISH_STORAGE_DISPLAY'):code=code.replace(str(ROOT/'rust/src/pixel_probe_display.rs'),str(Path(display).resolve()))
    code=code.replace('struct Trace{elf:', 'struct Trace{queued_names:u32,completed_names:u32,elf:')
    code=code.replace('#[derive(Default)]struct ModemOwner{','#[derive(Default)]struct ModemOwner{storage:StorageStartupTrace,')
    code=code.replace('impl ModemOwner{','impl ModemOwner{fn storage_startup_trace(&self)->&StorageStartupTrace{&self.storage}')
    code=code.replace('struct RuntimeDomain{','struct RuntimeDomain{rmtfs_report:Option<StorageReport>,')
    code=code.replace('assert!(!self.rows.borrow().iter().any(|(i,_)|*i==n));','assert!(!self.rows.borrow().iter().any(|(i,_)|*i==n*5+4));')
    code=code.replace('push((n,v.iter()', 'push((n*5+4,v.iter()')
    code=code.replace('impl Display{',r'''impl Display{
 fn wire_row(&self,n:usize,lane:usize,v:&[(u32,usize)]){assert!((7..19).contains(&n)||(20..24).contains(&n));assert!(lane<4);assert!(v.iter().map(|(_,w)|w+1).sum::<usize>()<=57);assert!(!self.rows.borrow().iter().any(|(i,_)|*i==n*5+lane));self.rows.borrow_mut().push((n*5+lane,v.iter().map(|(v,_)|*v).collect()));self.real.wire_row(n,lane,v);}
''')
    code+=TYPES+MAIN.replace('SHOW',os.getenv('SUNFISH_STORAGE_SHOW','show_storage_startup_ledger'))
    p=Path(os.getenv('SUNFISH_BURST_CAPTURE',str(source.parent))).resolve();p.mkdir(parents=True,exist_ok=True);final=p/'panel.rs';final.write_text(code)
    args=[str(final)if str(q)==str(source)else q for q in args];args[args.index('-o')+1]=str(p/'panel');args+=['--cfg','feature="sunfish-registry-tx3-wire-headers"','--emit',f'link,dep-info={p/"panel.d"}'];capture_final(args)
    return original(args,*a,**kw)
   if len(args)==1 and Path(str(args[0])).name=='panel':
    p=Path(os.getenv('SUNFISH_BURST_CAPTURE',str(Path(str(args[0])).parent))).resolve();args=[str(p/'panel')]
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_final):base.Outcome('test_physical_outcome_renderer').test_physical_outcome_renderer()
if __name__=='__main__':unittest.main()
