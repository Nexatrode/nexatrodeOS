"""Catch wrong selected entry, lost owner widths and receive/pass misattribution."""
from pathlib import Path
import ast,json,os,re,subprocess,tempfile,unittest
import sunfish_elf_prerequisite_chain_panel_test as base
from sunfish_panel_compile_capture import capture_final
ROOT=Path(__file__).resolve().parents[1]
def fixture():
 m=next(n for n in ast.walk(ast.parse((ROOT/'tests/sunfish_elf_prerequisite_chain_panel_test.py').read_text()))if isinstance(n,ast.FunctionDef)and n.name=='test_prerequisite_chain')
 prefix=[]
 for n in m.body:
  if isinstance(n,ast.With):break
  prefix.append(n)
 ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'parent-fixture','exec'),base.__dict__,ns)
 code=ns['code'];code=code[:code.index(' let draw=')]
 code=code.replace('([7,8,11,12,13,14,16,17,21,25].contains(&n))','(n<29)')
 code=code.replace('struct ModemOwner{','struct ModemOwner{between:Option<Between>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{between:None,')
 code=code.replace('impl ModemOwner{','impl ModemOwner{fn elf_between_trace(&self)->Option<&Between>{self.between.as_ref()}')
 code=code.replace('struct RuntimeDomain{','struct RuntimeDomain{elf_runtime_phases:phase_ledger::PhaseLedger,').replace('let mut r=RuntimeDomain{','let mut r=RuntimeDomain{elf_runtime_phases:{let mut x=phase_ledger::PhaseLedger::default();x.record(0,80,130,Some((100,None)));x.record(1,140,180,Some((100,None)));x.record(0,190,240,Some((100,Some(220))));x},')
 defs='''
#[derive(Clone,Copy,Default)]struct Bw{pass:u32,start:u64,end:u64,parameter:u32,command:u16,transaction:u16,kind:u8,flags:u8,result:u8}
#[derive(Clone,Copy,Default)]struct Br{ordinal:u32,pass:u32,position:u32,head:[u32;6]}
#[derive(Clone,Copy)]struct Between{writers:[Bw;16],rx:[Br;16],writer_count:u32,writer_omitted:u32,rx_count:u32,rx_omitted:u32,last_pass:u32,lost_passes:u32,finished:bool,invalidated:bool,failed:bool,overflow:bool,io_arm:Option<[u32;4]>,io_end:Option<[u32;4]>}
'''
 defs+='#[path='+json.dumps(str(ROOT/'rust/src/pixel_mpss_elf_phase_ledger.rs'))+']mod phase_ledger;\n'
 selector=Path(os.getenv('SUNFISH_ADMISSION_ENTRY',str(ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs'))).read_text()
 selected=re.search(r'(/\* ELF_ADMISSION_BETWEEN_BEGIN \*/.*?/\* ELF_ADMISSION_BETWEEN_END \*/)',selector[selector.index('fn show_elf_writer_receipt'):],re.S)
 if selected:
  source=Path(os.getenv('SUNFISH_ADMISSION_VIEW',str(ROOT/'rust/src/pixel_mpss_elf_admission_between.rs'))).resolve()
  defs+='#[path='+json.dumps(str(source))+']mod admission_between;\n'
 branch=selected.group(1)if selected else ''
 defs+='impl RuntimeDomain{fn selected(&self,d:&Display,owner:&ModemOwner){'+branch+'self.show_elf_prerequisite_chain(d,owner);}}\n'
 return code.replace('fn main(){',defs+'fn main(){')
class Panel(unittest.TestCase):
 def test_selected_admission_and_physical_rx(self):
  code=fixture()+r'''
 o.between=Some(Between{writers:std::array::from_fn(|i|Bw{pass:0x80000000+i as u32,start:300+i as u64*10,end:305+i as u64*10,parameter:0xdead0000+i as u32,command:9,transaction:0x1234,kind:4,flags:3,result:1}),rx:std::array::from_fn(|i|Br{ordinal:0x90000000+i as u32,pass:0x80000000+i as u32,position:0xf0000000+i as u32,head:std::array::from_fn(|j|0xe0000000+i as u32*16+j as u32)}),writer_count:20,writer_omitted:4,rx_count:21,rx_omitted:5,last_pass:20,lost_passes:2,finished:true,invalidated:false,failed:false,overflow:false,io_arm:Some([1,2,3,4]),io_end:Some([11,22,33,44])});
 o.trace.elf.as_mut().unwrap().blocker=Some(Blocker{transaction:4,flags_at_wait:0x28,wait:Some(145),published:Some(165),done:Some(200),yielded_at:None,first_turn:Some(150)});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected(&d,o);assert!(d.titles.borrow().iter().any(|(n,t)|*n==1&&t=="ELF ADMISSION AND RX"),"selected entry must expose admission and between-writer work");};
 let wire=|n:usize,lane:usize|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(2),[0,13,5,7,3,31]);assert_eq!(values(3),[20,90,110,120,70,20]);assert_eq!(values(4),[30,35,40,60,70,90]);assert_eq!(values(5),[30,50,65,100,40,80]);assert_eq!(values(6),[0,2,0,0,0,0]);
 for i in 0..8{assert_eq!(wire(8+i/4,i%4),[60+i as u32*3,2+i as u32*2,[1,2,3,4,1,2,3,0][i],2,0x1900+i as u32,((0x10+i as u32)<<16)|((0x30+i as u32)<<8)|4,0xf0000000+i as u32,((0x40+i as u32)<<16)|((0x70+i as u32)<<8)|7,0xe0000000+i as u32]);}
 assert_eq!(values(10),[4,0x28,45,50,65,100]);assert_eq!(values(11),[1,2,19,0x12345678,4,52]);assert_eq!(wire(12,2),(0x80000000..0x80000008).collect::<Vec<_>>());assert_eq!(wire(13,2),(0x90000000..0x90000006).collect::<Vec<_>>());assert_eq!(wire(13,3),(0x90000006..0x9000000c).collect::<Vec<_>>());
 assert_eq!(values(14),[1,1,0,0,0,2]);assert_eq!(wire(15,2),[20,4,21,5,20]);assert_eq!(wire(15,3),[10,20,30,40]);
 for i in 0..16{assert_eq!(wire(17+i/4,i%4),[0x80000000+i as u32,200+i as u32*10,205+i as u32*10,9,4,3,0x1234,0xdead0000+i as u32,1]);assert_eq!(wire(22+i/4,i%4),[0x90000000+i as u32,0x80000000+i as u32,0xf0000000+i as u32,0xe0000000+i as u32*16,0xe0000001+i as u32*16,0xe0000002+i as u32*16,0xe0000003+i as u32*16,0xe0000004+i as u32*16,0xe0000005+i as u32*16]);}
 assert_eq!(values(26),[112,115,118,0x70,119,120]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(wire(28,2),[60,40,20,120]);assert_eq!(wire(28,3),[2,1,0]);
 assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ADMISSION_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 // A retained pass may yield without a callback; zero placeholders are unavailable.
 let saved=o.between;let b=o.between.as_mut().unwrap();b.writers[0].command=0;b.writers[0].parameter=0;b.writers[0].result=0;draw(&r,&o);assert_eq!(wire(17,0),[0x80000000,200,205,u32::MAX,4,3,0x1234,u32::MAX,0]);
 o.between.as_mut().unwrap().writers[0].result=1;draw(&r,&o);assert_eq!(wire(17,0),[0x80000000,200,205,0,4,3,0x1234,0,1],"observed zero command/parameter remains known");o.between=saved;draw(&r,&o);
 // Physical lane3 remains fully rendered, not just copied into a DTO.
 for (n,l) in [(9,3),(20,3),(25,3)]{let y=180+n*72+l*18;let before=pixels[y*1080..(y+18)*1080].to_vec();d.real.wire_row(n,l,&wire(n,l).iter().map(|v|(*v,8)).collect::<Vec<_>>());assert_eq!(before,pixels[y*1080..(y+18)*1080]);}draw(&r,&o);
 for which in 0..5{let saved=o.old.target;let p=o.old.target.as_mut().unwrap();match which{0=>p.older_transaction=2,1=>p.newer_transaction=5,2=>p.peer.node=1,3=>p.peer.port=10,_=>p.publication.as_mut().unwrap().transaction=5};draw(&r,&o);assert_eq!(values(11),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(12,2),[u32::MAX;8]);o.old.target=saved;}
 o.old.target.as_mut().unwrap().publication=None;draw(&r,&o);assert_eq!(values(11),[1,2,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);
 o.window.as_mut().unwrap().ledger[3]=None;o.between.as_mut().unwrap().writers[7].pass=0;o.between.as_mut().unwrap().rx[15].ordinal=0;draw(&r,&o);assert_eq!(wire(8,3),[u32::MAX;9]);assert_eq!(wire(18,3),[u32::MAX;9]);assert_eq!(wire(25,3),[u32::MAX;9]);
 let t=o.between.as_mut().unwrap();t.invalidated=true;t.failed=true;t.overflow=true;t.io_end=Some([0,22,33,44]);draw(&r,&o);assert_eq!(values(14),[1,1,1,1,1,2]);assert_eq!(wire(15,3),[u32::MAX,20,30,40]);
 r.hz=0;draw(&r,&o);assert_eq!(values(3),[u32::MAX;6]);assert_eq!(wire(17,0)[1..3],[u32::MAX;2]);assert_eq!(wire(22,0)[2],0xf0000000);r.hz=1000000;
 o.between=None;o.window=None;o.trace.elf=None;o.old.target=None;o.old.predecessor=None;draw(&r,&o);assert_eq!(values(2),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(14),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(15,2),[u32::MAX;5]);assert_eq!(wire(20,3),[u32::MAX;9]);assert_eq!(wire(25,3),[u32::MAX;9]);assert_eq!(values(10),[u32::MAX;6]);
 o.between=Some(Between{writers:[Bw::default();16],rx:[Br::default();16],writer_count:0,writer_omitted:0,rx_count:0,rx_omitted:0,last_pass:0,lost_passes:0,finished:false,invalidated:false,failed:false,overflow:false,io_arm:None,io_end:None});draw(&r,&o);assert_eq!(values(14),[1,0,0,0,0,0]);assert_eq!(wire(15,2),[0;5]);assert_eq!(wire(15,3),[u32::MAX;4]);
 r.elf_runtime_phases.invalid=true;draw(&r,&o);assert_eq!(wire(28,2),[u32::MAX;4]);assert_eq!(wire(28,3),[2,1,1]);let before=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(before,pixels,"sparse evidence clears stale pixels");assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Admission/between selected projection: 8 owners,16 writers,16 RX headers, foreign scopes, holes, missing/empty, invalid/count regression and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_BURST_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);(p/'panel.rs').write_text(code)
   args=['rustc','+nightly-2026-09-25','--edition=2024','-Aprivate_interfaces','-Adead_code','-Aunreachable_code','--emit',f'link,dep-info={p/"panel.d"}',str(p/'panel.rs'),'-o',str(p/'panel')]
   for f in ['sunfish-elf-first-slot-turn','sunfish-registry-tx3-wire-headers','sunfish-ipa-registration-reply-headers','sunfish-wrq-post-return-callers','sunfish-elf-admission-between']:args+=['--cfg',f'feature="{f}"']
   capture_final(args);subprocess.run(args,check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
