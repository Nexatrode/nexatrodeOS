"""Compile actual view against the same physical two-buffer display harness."""
from pathlib import Path
import json,os,shutil,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_scheduling_rx_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_between_writers_physical_view(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text().split(' let draw=',1)[0]
    code=code.replace('struct ModemOwner{','struct ModemOwner{between:Option<Between>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{between:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_between_trace(&self)->Option<&Between>{self.between.as_ref()}')
    defs=r'''
#[derive(Clone,Copy)]struct Bw{pass:u32,start:u64,end:u64,command:u16,kind:u8,flags:u8,transaction:u16,parameter:u32,result:u8}
#[derive(Clone,Copy)]struct Br{ordinal:u32,pass:u32,position:u32,head:[u32;6]}
struct Between{writers:[Bw;16],rx:[Br;16],writer_count:u32,writer_omitted:u32,rx_count:u32,rx_omitted:u32,last_pass:u32,lost_passes:u32,finished:bool,invalidated:bool,failed:bool,overflow:bool,io_arm:Option<[u32;4]>,io_end:Option<[u32;4]>}
'''
    source=Path(os.getenv('SUNFISH_ELF_BETWEEN_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_between.rs')))
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod between_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_between(&self,d:&Display,o:&ModemOwner){self.show_elf_scheduling_rx(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 o.between=Some(Between{writers:std::array::from_fn(|i|Bw{pass:i as u32+1,start:200+i as u64,end:201+i as u64,command:0xffff,kind:4,flags:3,transaction:5,parameter:0xfedcba98,result:1}),rx:std::array::from_fn(|i|Br{ordinal:i as u32+1,pass:i as u32,position:0x3ff8,head:[0x80011234,0xfedcba98,0x10203040,0xffffffff,0x11223344,0x55667788]}),writer_count:20,writer_omitted:4,rx_count:30,rx_omitted:14,last_pass:20,lost_passes:2,finished:true,invalidated:false,failed:true,overflow:false,io_arm:Some([1,2,3,4]),io_end:Some([11,22,33,44])});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_between(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(2),[0,1,0,1,0,2]);assert_eq!(values(4),[20,4,30,14,20]);assert_eq!(values(15),[10,20,30,40]);assert_eq!(values(16),[112,115,118,0x70,119,120]);
 for i in 0..16{let w=[i as u32+1,100+i as u32,101+i as u32,0xffff,4,3,5,0xfedcba98,1];let v=[i as u32+1,i as u32,0x3ff8,0x80011234,0xfedcba98,0x10203040,0xffffffff,0x11223344,0x55667788];assert_eq!(wire(6+i/4,i%4),w);assert_eq!(wire(11+i/4,i%4),v);
 for (row,fields)in[(6+i/4,w),(11+i/4,v)]{let y=180+row*72+i%4*18;let n=1080*2340;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(row,i%4,&fields.map(|v|(v,8)));for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"full-width writer and consumed header pixels");}draw(&r,&o);}}
 for (lane,meta)in[(1,[0x12345678,0xfedcba98]),(2,[0x11223344,0xaabbccdd]),(3,[u32::MAX;2])]{let mut v=wire(19,lane);assert_eq!(&v[6..8],&meta);v[6]=meta[0];v[7]=meta[1];let y=180+19*72+lane*18;let n=1080*2340;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(19,lane,&v.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"physical DEL peer and malformed DEL unknowns");}draw(&r,&o);}
 for row in [5,10,18,25,26]{let y=180+row*72;assert!(pixels[y*1080..(y+24)*1080].iter().any(|v|*v!=0));}
 if let Ok(p)=std::env::var("SUNFISH_ELF_BETWEEN_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;draw(&r,&o);assert_eq!(wire(6,0)[1..3],[u32::MAX;2]);assert_eq!(wire(11,0)[3],0x80011234);r.hz=1000000;
 o.between.as_mut().unwrap().io_end=Some([0;4]);draw(&r,&o);assert_eq!(values(15),[u32::MAX;4]);
 o.between=None;draw(&r,&o);assert_eq!(values(2),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(4),[u32::MAX;5]);assert_eq!(wire(6,0),[u32::MAX;9]);assert_eq!(wire(14,3),[u32::MAX;9]);assert_eq!(values(15),[u32::MAX;4]);
 let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("16writer and16consumed RX physical full-width values, labels, unknown clocks/counters, sparse clearing, both buffers passed");
}
'''
    path.write_text(code)
    if capture:=os.getenv('SUNFISH_ELF_BETWEEN_CAPTURE'):
     saved=Path(capture);saved.mkdir(parents=True,exist_ok=True);shutil.copy2(path,saved/'panel.rs');args=list(args)+['--emit',f'link,dep-info={saved/"panel.d"}']
   result=original(args,*a,**kw)
   if args[0]=='rustc' and os.getenv('SUNFISH_ELF_BETWEEN_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_ELF_BETWEEN_CAPTURE'])/'panel')
   return result
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_current_writer_and_all_retained_rx_scopes').test_current_writer_and_all_retained_rx_scopes()
if __name__=='__main__':unittest.main()
