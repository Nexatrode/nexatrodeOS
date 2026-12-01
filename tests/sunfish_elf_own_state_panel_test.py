"""Actual native renderer, same two-framebuffer fixture and preserved scopes."""
from pathlib import Path
import json,os,shutil,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_own_return_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_exact_state_and_admission_context(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text().split(' let draw=',1)[0]
    code=code.replace('struct ModemOwner{','struct ModemOwner{state:Option<OwnStateStub>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{state:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_own_state(&self)->Option<&OwnStateStub>{self.state.as_ref()}')
    defs='struct OwnStateStub{intent:u32,slot:u32,state:u32,passed:u32,free:u32,len:u32,sent:u32}\n'
    source=Path(os.getenv('SUNFISH_ELF_STATE_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_own_state.rs')))
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod state_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_own_state(&self,d:&Display,o:&ModemOwner){self.show_elf_own_return(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 o.state=Some(OwnStateStub{intent:0xabcdef4e,slot:8,state:5,passed:0x3ff7,free:1,len:0x12345678,sent:0x10203040});
 {let w=o.window.as_mut().unwrap();w.ledger=[Some(Admission{at:Some(170),sequence:50,reason:2,count:0,gates:0,entries:[None;2]});8];w.attempts=31;w.ledger[0]=Some(Admission{at:Some(150),sequence:11,reason:1,count:2,gates:0x1234,entries:[Some(Entry{transaction:3,flags:0,remote_intent:0,kind:4}),Some(Entry{transaction:4,flags:0,remote_intent:0,kind:4})]});w.ledger[7]=Some(Admission{at:Some(190),sequence:99,reason:0,count:0,gates:0,entries:[None;2]});w.ledger_omitted=23;}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_own_state(&d,o);};let wire=|n,lane|d.wires.borrow().iter().rev().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(4),[20,12,30,14,20]);assert_eq!(wire(9,2),[0xabcdef4e,8,5,0x3ff7,8,1,0x12345678,0x10203040]);assert_eq!(wire(8,2),[11,50,1,2,0x1234,3,4,23,29]);assert_eq!(wire(8,3),[99,90,0,0,0,u32::MAX,u32::MAX,23,29]);
 for (i,expected)in[1,2,3,4,13,14,15,16].into_iter().enumerate(){assert_eq!(wire(6+i/4,i%4)[0],expected);}
 let n=1080*2340;
 for (row,lane,v)in[(9,2,wire(9,2)),(8,2,wire(8,2)),(8,3,wire(8,3))]{let y=180+row*72+lane*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(row,lane,&v.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"full width state/admission values");}draw(&r,&o);}
 for (row,label)in[(8,"ADMIT SQ US WHY N GATE TX0 TX1 PROD OMIT"),(9,"OWN ID SLOT ST PASS MISS FREE LEN SENT")]{let y=180+row*72;let before=[pixels[y*1080..(y+24)*1080].to_vec(),pixels[n+y*1080..n+(y+24)*1080].to_vec()];d.real.header_label(row,label);for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+24)*1080],"exact glyphs in both buffers");}draw(&r,&o);}
 for i in 0..16{assert_eq!(wire(11+i/4,i%4)[3],0x80011234);}
 for (lane,meta)in[(1,[0x12345678,0xfedcba98]),(2,[0x11223344,0xaabbccdd]),(3,[u32::MAX;2])]{assert_eq!(&wire(19,lane)[6..8],&meta);}

 {let a=o.window.as_mut().unwrap().ledger[0].as_mut().unwrap();a.entries[0].as_mut().unwrap().transaction=u16::MAX;a.entries[0].as_mut().unwrap().kind=6;a.entries[1].as_mut().unwrap().transaction=u16::MAX;a.entries[1].as_mut().unwrap().kind=4;}
 draw(&r,&o);assert_eq!(&wire(8,2)[5..7],&[u32::MAX,65535]);
 {let v=wire(8,2);let y=180+8*72+2*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(8,2,&v.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"missing versus genuine transaction65535 glyphs");}}draw(&r,&o);
 {let w=o.window.as_mut().unwrap();w.ledger=[None;8];w.ledger_omitted=0;w.attempts=0;}draw(&r,&o);assert_eq!(wire(8,2),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0,0]);
 {let w=o.window.as_mut().unwrap();w.ledger[0]=Some(Admission{at:Some(150),sequence:5,reason:0,count:0,gates:0,entries:[None;2]});w.attempts=1;}draw(&r,&o);assert_eq!(wire(8,2),wire(8,3));assert_eq!(&wire(8,2)[7..9],&[0,0]);
 r.hz=0;draw(&r,&o);assert_eq!(wire(8,2)[1],u32::MAX);r.hz=1000000;
 if let Ok(p)=std::env::var("SUNFISH_ELF_STATE_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..n]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 {let b=o.between.as_mut().unwrap();b.writer_count=2;b.writer_omitted=0;for w in &mut b.writers[2..]{w.pass=0;}}
 o.state=None;o.window=None;draw(&r,&o);assert_eq!(values(4),[2,0,30,14,20]);assert_eq!(wire(9,2),[u32::MAX;8]);assert_eq!(wire(8,2),[u32::MAX;9]);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels,"long-to-short and present-to-absent clearing");assert_eq!(&pixels[..n],&pixels[n..]);o.between=None;draw(&r,&o);assert_eq!(values(4),[u32::MAX;5]);println!("Exact rejection predicates, admission endpoints, explicit projection omissions, unknowns/labels/clearing and both physical buffers passed");
}
'''
    path.write_text(code)
    if capture:=os.getenv('SUNFISH_ELF_STATE_CAPTURE'):
     d=Path(capture);d.mkdir(parents=True,exist_ok=True);shutil.copy2(path,d/'panel.rs');args=list(args)+['--emit',f'link,dep-info={d/"panel.d"}']
   z=original(args,*a,**kw)
   if args[0]=='rustc'and os.getenv('SUNFISH_ELF_STATE_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_ELF_STATE_CAPTURE'])/'panel')
   return z
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_actual_own_return_overlay').test_actual_own_return_overlay()
if __name__=='__main__':unittest.main()
