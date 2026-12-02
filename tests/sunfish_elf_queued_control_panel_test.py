"""Real display overlay retains full journals and exact ELF gate context."""
from pathlib import Path
import json,os,shutil,subprocess,unittest,re
from unittest.mock import patch
import sunfish_elf_own_state_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_complete_queued_control(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text().split(' let draw=',1)[0]
    source=Path(os.getenv('SUNFISH_ELF_CONTROL_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_queued_control.rs')))
    if source.exists():
     for label in re.findall(r'(?:header_label|row)\(\d+,"([^\"]+)"',source.read_text()):self.assertLessEqual(len(label),40,label)
    defs=('#[path='+json.dumps(str(source.resolve()))+']mod queued_control;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_queued_control(&self,d:&Display,o:&ModemOwner){self.show_elf_between(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_queued_control(&d,o);};let wire=|n,lane|d.wires.borrow().iter().rev().find(|r|r.0==n&&r.1==lane).map(|r|r.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(wire(15,2),(100..108).collect::<Vec<u32>>(),"exact queued ELF priority gates");assert_eq!(wire(15,3),(200..206).collect::<Vec<u32>>());assert_eq!(wire(25,2),(206..212).collect::<Vec<u32>>());assert_eq!(wire(25,3),[1,1,0xabcdef26,1,1,1]);assert_eq!(values(4),[20,4,30,14,20,0xdeadbeef]);assert_eq!(wire(26,2),[0xabcdef4e,8,5,0x3ff7,8,1,0x12345678,0x10203040]);assert_eq!(wire(26,3),[99,90,0,0,0,u32::MAX,u32::MAX,23,30]);
 for i in 0..16{assert_eq!(wire(6+i/4,i%4),[i as u32+1,100+i as u32,101+i as u32,0xffff,4,3,5,0xfedcba98,1]);assert_eq!(wire(11+i/4,i%4),[i as u32+1,i as u32,0x3ff8,0x80011234,0xfedcba98,0x10203040,0xffffffff,0x11223344,0x55667788]);}
 for i in 0..24{assert_eq!(wire(19+i/4,i%4)[0],i as u32+1);}
 let n=1080*2340;
 for(row,lane)in (6..=9).chain(11..=14).chain(19..=24).flat_map(|n|(0..4).map(move|l|(n,l))).chain([(15,2),(15,3),(25,2),(25,3),(26,2),(26,3)]){let v=wire(row,lane);let y=180+row*72+lane*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(row,lane,&v.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"full journal/context32bit pixels both buffers row={row} lane={lane}");}draw(&r,&o);}
 for(row,label)in[(15,"ELF PRIO0-7 / GRANT0-5"),(25,"ELF GRANT6-B / OWN STATUS"),(26,"OWN STATE / LAST ADMISSION")]{let y=180+row*72;let before=[pixels[y*1080..(y+24)*1080].to_vec(),pixels[n+y*1080..n+(y+24)*1080].to_vec()];d.real.header_label(row,label);for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+24)*1080],"exact glyphs");}draw(&r,&o);}
 let p=o.window.as_mut().unwrap().writer.publication.as_mut().unwrap();p.turn_gates=[0;8];p.grant_gates=[0;12];p.mask=0;draw(&r,&o);assert_eq!(wire(15,2),[0;8]);assert_eq!(wire(25,2),[0;6]);assert_eq!(values(4)[5],0);
 {let a=o.window.as_mut().unwrap().ledger[7].as_mut().unwrap();a.entries=[Some(Entry{transaction:u16::MAX,flags:0,remote_intent:0,kind:6}),Some(Entry{transaction:u16::MAX,flags:0,remote_intent:0,kind:4})];}draw(&r,&o);assert_eq!(&wire(26,3)[5..7],&[u32::MAX,65535]);
 r.hz=0;draw(&r,&o);assert_eq!(&wire(6,0)[1..3],&[u32::MAX;2]);assert_eq!(wire(26,3)[1],u32::MAX);r.hz=1000000;
 {let w=o.window.as_mut().unwrap();w.ledger=[None;8];w.ledger_omitted=0;w.writer.publication=None;}draw(&r,&o);assert_eq!(wire(26,3),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0,0]);assert_eq!(wire(15,2),[u32::MAX;8]);
 {let w=o.window.as_mut().unwrap();w.ledger[0]=Some(Admission{at:Some(150),sequence:1,reason:0,count:0,gates:0,entries:[None;2]});}draw(&r,&o);assert_eq!(wire(26,3),[1,50,0,0,0,u32::MAX,u32::MAX,0,0]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_CONTROL_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..n]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.state=None;o.own=None;o.window=None;o.between=None;o.rx=None;draw(&r,&o);assert_eq!(wire(26,2),[u32::MAX;8]);assert_eq!(wire(26,3),[u32::MAX;9]);assert_eq!(wire(25,3),[1,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(4),[u32::MAX;6]);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels,"present-to-absent clears both frames");assert_eq!(&pixels[..n],&pixels[n..]);println!("All16writer16preRX24postRX and exact ELF gates/own/admission in both frames passed");
}
'''
    path.write_text(code)
    if capture:=os.getenv('SUNFISH_ELF_CONTROL_CAPTURE'):
     d=Path(capture);d.mkdir(parents=True,exist_ok=True);shutil.copy2(path,d/'panel.rs');args=list(args)+['--emit',f'link,dep-info={d/"panel.d"}']
   z=original(args,*a,**kw)
   if args[0]=='rustc'and os.getenv('SUNFISH_ELF_CONTROL_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_ELF_CONTROL_CAPTURE'])/'panel')
   return z
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_exact_state_and_admission_context').test_exact_state_and_admission_context()
if __name__=='__main__':unittest.main()
