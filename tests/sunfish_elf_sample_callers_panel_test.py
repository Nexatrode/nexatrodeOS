"""Real framebuffer projection for scoped sample cost callers."""
from pathlib import Path
import json,os,shutil,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_completion_work_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_scoped_sample_costs(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text().split(' let draw=',1)[0]
    code=code.replace('struct ModemOwner{','struct ModemOwner{samples:Option<sample_model::ElfSampleCosts>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{samples:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_sample_costs(&self)->Option<&sample_model::ElfSampleCosts>{self.samples.as_ref()}')
    defs='#[path='+json.dumps(str(ROOT/'rust/src/qcom_elf_sample_costs.rs'))+']mod sample_model;\n'
    source=Path(os.getenv('SUNFISH_ELF_SAMPLES_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_sample_callers.rs')))
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod sample_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_sample_callers(&self,d:&Display,o:&ModemOwner){self.show_elf_completion_work(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 let mut scope=sample_model::ElfSampleCosts::default();let zero=sample_model::ElfSampleCounters{ticks:Some([0;3]),calls:Some([0;3])};
 for i in 0..32{let slot=scope.begin(Some([0xabcdef00+i,0x100+i])).unwrap();scope.end(slot,zero,sample_model::ElfSampleCounters{ticks:Some([1+i as u64,2+i as u64*2,3+i as u64*3]),calls:Some([1+i,2+i*2,3+i*3])},i%3==0);}
 for site in[Some([33,44]),None]{let slot=scope.begin(site).unwrap();scope.end(slot,zero,sample_model::ElfSampleCounters::default(),false);}o.samples=Some(scope);
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_sample_callers(&d,o);};let wire=|n,lane|d.wires.borrow().iter().rev().find(|r|r.0==n&&r.1==lane).map(|r|r.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(wire(5,2),[34,11,32,2,u32::MAX,0,0],"fresh scope summary and explicit OTHER");
 for i in 0..32{assert_eq!(wire(6+i/4,i%4),[0xabcdef00+i as u32,0x100+i as u32,1,u32::from(i%3==0),1+i as u32,2+i as u32*2,3+i as u32*3,6*(i as u32+1),0]);}
 assert_eq!(wire(14,2),[2,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0x3f]);
 let n=1080*2340;let current=pixels.to_vec();r.show_elf_completion_work(&d,&o);for row in(2..=28).filter(|x|!(5..=14).contains(x)){let y=180+row*72;for b in 0..2{assert_eq!(&current[b*n+y*1080..b*n+(y+72)*1080],&pixels[b*n+y*1080..b*n+(y+72)*1080],"parent receipt/RX/outcome rows preserved");}}draw(&r,&o);
 for(row,lane)in(6..=13).flat_map(|r|(0..4).map(move|l|(r,l))).chain([(5,2),(14,2)]){let v=wire(row,lane);let y=180+row*72+lane*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(row,lane,&v.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert!(before[b]==pixels[b*n+y*1080..b*n+(y+18)*1080],"full32bit caller/measurement pixels");}draw(&r,&o);}
 o.samples.as_mut().unwrap().begin(Some([0xabcdef00,0x100]));draw(&r,&o);assert_eq!(wire(5,2)[4],0);assert_eq!(wire(6,0)[7],u32::MAX);assert_eq!(wire(6,0)[8],0x100,"unfinished is not successful zero cost");
 r.hz=0;draw(&r,&o);assert_eq!(wire(6,1)[7],u32::MAX);assert_eq!(wire(6,1)[4],2);r.hz=1000000;
 o.samples=Some(Default::default());draw(&r,&o);assert_eq!(wire(5,2),[0,0,0,0,u32::MAX,0,0]);assert_eq!(wire(6,0),[u32::MAX;9]);assert_eq!(wire(14,2),[0;7]);
 o.samples=None;draw(&r,&o);assert_eq!(wire(5,2),[u32::MAX;7]);assert_eq!(wire(6,0),[u32::MAX;9]);assert_eq!(wire(13,3),[u32::MAX;9]);assert_eq!(wire(14,2),[u32::MAX;7]);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..n],&pixels[n..]);println!("All32 scoped callers, OTHER, pending/unknown/clockless costs, preserved RX and both frames passed");
}
'''
    path.write_text(code)
    if capture:=os.getenv('SUNFISH_ELF_SAMPLES_CAPTURE'):
     d=Path(capture);d.mkdir(parents=True,exist_ok=True);shutil.copy2(path,d/'panel.rs');args=list(args)+['--emit',f'link,dep-info={d/"panel.d"}']
   z=original(args,*a,**kw)
   if args[0]=='rustc'and os.getenv('SUNFISH_ELF_SAMPLES_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_ELF_SAMPLES_CAPTURE'])/'panel')
   return z
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_completion_work').test_completion_work()
if __name__=='__main__':unittest.main()
