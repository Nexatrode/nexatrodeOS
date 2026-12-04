"""Actual two-framebuffer costs projection; compiler-bound source captured last."""
from pathlib import Path
from unittest.mock import patch
import os,subprocess,unittest
import sunfish_storage_startup_panel_test as old
from sunfish_panel_compile_capture import capture_final
ROOT=Path(__file__).resolve().parents[1]
EXTRA=r'''
#[derive(Clone,Copy,Default)]struct Dispatch{receive_pass_end:Option<u64>,registry_entered:Option<u64>,selected:Option<u64>}
#[derive(Clone,Copy,Default)]struct Entry{transaction:u16,flags:u8,kind:u8,remote_intent:u32}
#[derive(Clone,Copy,Default)]struct Admit{at:Option<u64>,sequence:u32,reason:u8,count:u8,gates:u16,entries:[Option<Entry>;2]}
#[derive(Clone,Copy,Default)]struct Admission{attempts:u32,ledger_omitted:u32,flags:u32,ledger:[Option<Admit>;8],admitted:Option<Admit>}
'''
MAIN=r'''
fn main(){
 let mut pixels=vec![0u32;1080*2340*2];let d=Display{real:unsafe{physical::Display::new(pixels.as_mut_ptr())},rows:RefCell::new(vec![]),title:RefCell::new(String::new())};
 let r=RuntimeDomain{runtime_started:100,hz:1000000,error:0,detail:0,ipa_complete_seen:true,server_check:Server,wlan_query:Query,rmtfs_report:Some(StorageReport{requests:12,replies_queued:12,open_handles:4,active_request:false,active_message:None,failed:false})};
 let mut o=ModemOwner::default();o.storage.total=15;o.storage.omitted=3;o.storage.vector_total=18;o.storage.vector_omitted=2;
 o.report=Some(Report{protocol:Some(State{modem_ready:true,qmi_uc_ready:true,indication_requested:true,indication_sent:true,..Default::default()}),protocol_complete:true,..Default::default()});
 o.trace.elf=Some(Timed{received:Some(201),queued:Some(300),published:Some(400),done:Some(500),waits_by_reason:[1,2,3,4,5,6],dispatch:Dispatch{receive_pass_end:Some(210),registry_entered:Some(220),selected:Some(230)}});
 o.trace.txn4=Some(Timed{received:Some(120),queued:Some(150),published:Some(270),done:Some(430),..Default::default()});
 o.trace.elf_exchange=Some(Exchange{qmi_matches_reference:true,completed:true,host_credit:Some(Credit{requested:true,remote_intent:Some(7),completed:false}),first_tftp_request:Some(Post{path_kind:"MCFG TMP",opcode:2,source_port:0xfedcba98,body_bytes:65})});
 o.original=Some(Write{peer:Address{node:0,port:31},data:Some(Data{received_at:Some(110)}),ack:Ack{published_at:Some(120),done_at:Some(130),phase:4},timing:Timing{first_close_at:Some(140)},..Default::default()});
 for i in 0..12{
  let mut c=costs::StepCosts::default();let a=costs::Snapshot::default();let b=costs::Snapshot{calls:[3,4,5],failed:[1,2,3],requested:[0,0x1122334455667788,0x8877665544332211],completed:[0,0x1122334455667788,0x8877665544332211],ticks:[41,43,47],..Default::default()};
  c.observe(Some(200+i),Some(500+i),Some(a),Some(b));c.observe(Some(600+i),Some(900+i),Some(b),Some(b));
  o.storage.records[i as usize]=Some(StorageRecord{ordinal:i as u32+1,node:0xabcdef01,port:0xfedcba98,transaction:0xabcd,message:3,partition:Some(Partition::ModemFs1),file:Some(0x87654321),flags:0x7f,chunks:0x123456789abcdef0,costs:Some(c),..Default::default()});
 }
 let mut w=Admission{attempts:11,ledger_omitted:3,flags:31,..Default::default()};
 for i in 0..8{w.ledger[i]=Some(Admit{at:Some(250+i as u64),sequence:0xfedcba00+i as u32,reason:4,count:2,gates:0xabcd,entries:[Some(Entry{transaction:3,flags:0x3b,kind:1,remote_intent:0x87654321}),Some(Entry{transaction:4,flags:0x28,kind:1,remote_intent:0xdeadbeef})]});}w.admitted=w.ledger[7];o.admission=Some(w);
 let values=|row:usize,lane:usize|d.rows.borrow().iter().find(|(key,_)|*key==row*5+lane).unwrap().1.clone();
 r.SHOW(&d,&o);assert_eq!(*d.title.borrow(),"STORAGE COSTS AND ELF");
 assert_eq!(values(2,4),[0,0,15,3,18,2]);assert_eq!(values(3,4),[31,u32::MAX,0,0,0,0]);assert_eq!(values(4,4),[101,200,300,400]);assert_eq!(values(5,4),[1,1,1,1,0]);assert_eq!(values(6,4),[31,10,20,30,40]);
 assert_eq!(values(7,0),[1,0xabcdef01,0xfedcba98,0xabcd,3,0,0x87654321,0x7f,2,0x9abcdef0,0x12345678]);
 assert_eq!(values(7,1),[100,800,700,600,100]);assert_eq!(values(7,2),[3,4,5,1,2,3,0]);assert_eq!(values(7,3),[41,43,47,0x55667788,0x11223344,0x44332211,0x88776655]);
 assert_eq!(values(18,0)[0],12);assert_eq!(values(18,1),[111,811,700,600,100]);
 assert_eq!(values(19,4),[1,2,3,4,5,6]);assert_eq!(values(20,4),[110,120,130,11,3,31]);assert_eq!(values(22,0),[150,0xfedcba00,4,2,0xabcd,0x00033b01,0x87654321,0x00042801,0xdeadbeef]);assert_eq!(values(23,3)[..2],[157,0xfedcba07]);
 assert_eq!(values(24,4),[20,50,170,330,157,0]);assert_eq!(values(26,4),[2,2,0xfedcba98,65]);assert_eq!(values(27,4),[0,0x7fffffff,0,1]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 for field in 0..5{let before=pixels.clone();match field{0=>o.storage.records[11].as_mut().unwrap().port^=0xffff0000,1=>o.storage.records[11].as_mut().unwrap().costs.as_mut().unwrap().native_after.as_mut().unwrap().completed[2]^=0x0001000000000000,2=>o.admission.as_mut().unwrap().ledger[7].as_mut().unwrap().entries[1].as_mut().unwrap().remote_intent^=0xffff0000,3=>o.storage.records[11].as_mut().unwrap().chunks^=0xffff000000000000,_=>o.storage.records[11].as_mut().unwrap().node^=0xffff0000};d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert!(before!=pixels,"upper/full-width last-slot values must change real pixels");}

 o.window.target=Some(Prior{older_transaction:3,newer_transaction:4,peer:Address{node:0,port:9},publication:Some(Publication{transaction:4,..Default::default()}),..Default::default()});d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert_eq!(values(24,4)[5],1);
 o.window.target.as_mut().unwrap().publication.as_mut().unwrap().transaction=3;d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert_eq!(values(24,4)[5],0);
 o.window.target.as_mut().unwrap().publication.as_mut().unwrap().transaction=4;o.window.target.as_mut().unwrap().peer.node=1;d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert_eq!(values(24,4)[5],0);
 o.storage.records[0].as_mut().unwrap().costs.as_mut().unwrap().native_after.as_mut().unwrap().unknown=2;o.storage.records[0].as_mut().unwrap().costs.as_mut().unwrap().native_after.as_mut().unwrap().unknown_events[1]=1;d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert_eq!(values(7,3)[..3],[41,u32::MAX,47]);assert_eq!(values(7,2)[6],2);
 o.storage.records[0].as_mut().unwrap().costs=None;d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert_eq!(values(7,1),[u32::MAX;5]);assert_eq!(values(7,2),[u32::MAX;7]);assert_eq!(values(7,0)[7],0x7f);

 let mut no_clock=r;no_clock.hz=0;d.rows.borrow_mut().clear();no_clock.SHOW(&d,&o);assert_eq!(values(18,1),[u32::MAX;5]);assert_eq!(values(18,3)[..3],[u32::MAX;3]);assert_eq!(values(18,3)[3..],[0x55667788,0x11223344,0x44332211,0x88766655]);
 let r=RuntimeDomain{hz:1000000,..no_clock};
 o=ModemOwner::default();d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert_eq!(values(3,4),[u32::MAX;6]);assert_eq!(values(20,4),[u32::MAX;6]);assert_eq!(values(23,3),[u32::MAX;9]);assert_eq!(values(7,3),[u32::MAX;7]);let before=pixels.clone();pixels.fill(0);d.rows.borrow_mut().clear();r.SHOW(&d,&o);assert!(before==pixels,"dense-to-empty must erase both framebuffer halves");
 println!("Physical storage costs12rows/8admissions/full widths/64bit bytes/unknown/freeze/dual-buffer clearing PASS");
}
'''
class Panel(unittest.TestCase):
 def test_physical_costs_and_admission(self):
  original=subprocess.run
  def compile_actual(args,*a,**kw):
   if args[0]=='rustc':
    source=next(Path(q)for q in args if str(q).endswith('/panel.rs'));s=source.read_text()
    start=s.index(' fn wire_row');end=s.index(' fn replace_line',start);s=s[:start]+s[start:end].replace('<=57','<=86')+s[end:]
    s=s.replace('struct Address{port:u32}','struct Address{node:u32,port:u32}')
    s=s.replace('waits_by_reason:[u32;6]}','waits_by_reason:[u32;6],dispatch:Dispatch}')
    s=s.replace('struct Publication{calls:', 'struct Publication{transaction:u16,calls:')
    s=s.replace('struct Prior{queued_at:','struct Prior{older_transaction:u16,newer_transaction:u16,peer:Address,queued_at:')
    s=s.replace('struct ModemOwner{storage:','struct ModemOwner{admission:Option<Admission>,storage:')
    s=s.replace('impl ModemOwner{','impl ModemOwner{fn elf_window_trace(&self)->Option<&Admission>{self.admission.as_ref()}')
    s=s.replace('struct StorageRecord{ordinal:', 'struct StorageRecord{costs:Option<costs::StepCosts>,ordinal:')
    s+='\n'+EXTRA+'\n#[path='+repr(str(ROOT/'rust/src/sunfish_rmtfs_startup_costs.rs')).replace("'",'"')+']mod costs;\n';source.write_text(s);capture_final(args)
   return original(args,*a,**kw)
  with patch.object(old,'MAIN',MAIN),patch.dict(os.environ,{'SUNFISH_STORAGE_VIEW':os.getenv('SUNFISH_COSTS_VIEW',str(ROOT/'rust/src/pixel_mpss_storage_costs.rs')),'SUNFISH_STORAGE_SHOW':'show_storage_costs'}),patch.object(old.subprocess,'run',side_effect=compile_actual):old.Panel('test_actual_storage_ledger_renderer').test_actual_storage_ledger_renderer()
if __name__=='__main__':unittest.main()
