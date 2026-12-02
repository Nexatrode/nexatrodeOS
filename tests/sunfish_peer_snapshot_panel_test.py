"""Actual inherited two-framebuffer view with scoped peer-snapshot outcomes."""
from pathlib import Path
import json,os,shutil,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_sample_callers_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_peer_snapshot_outcomes(self):
  original=subprocess.run
  def compile_child(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();source=Path(os.getenv('SUNFISH_PEER_SNAPSHOT_VIEW',str(ROOT/'rust/src/pixel_mpss_elf_peer_snapshot.rs')))
    defs=('#[path='+json.dumps(str(source.resolve()))+']mod peer_snapshot_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_peer_snapshot(&self,d:&Display,o:&ModemOwner){self.show_elf_sample_callers(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){').replace('r.show_elf_sample_callers','r.show_elf_peer_snapshot')
    extra=r'''
 {o.samples=Some(Default::default());o.samples.as_mut().unwrap().peer_snapshot=[0xabcdef31,0x21,8,2];o.samples.as_mut().unwrap().overflow=true;draw(&r,&o);assert_eq!(wire(14,3),[0xabcdef31,0x21,8,2,1],"TRY SKIP REFRESH BAD and overflow must appear");let child=pixels.to_vec();r.show_elf_sample_callers(&d,&o);for row in(2..=28).filter(|v|*v!=14){let y=180+row*72;for b in 0..2{assert!(&child[b*n+y*1080..b*n+(y+72)*1080]==&pixels[b*n+y*1080..b*n+(y+72)*1080],"all existing caller/RX/receipt/outcome rows preserved");}}draw(&r,&o);let row=14;let lane=3;let v=wire(row,lane);let y=180+row*72+lane*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(row,lane,&v.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert!(before[b]==pixels[b*n+y*1080..b*n+(y+18)*1080],"physical skip counters retain full32bits");}o.samples=Some(Default::default());draw(&r,&o);assert_eq!(wire(14,3),[0;5]);o.samples=None;draw(&r,&o);assert_eq!(wire(14,3),[u32::MAX;5]);let fresh=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert!(fresh==pixels,"clear stale counter pixels");assert!(&pixels[..n]==&pixels[n..]);}
'''
    code=code.replace('println!("All32 scoped',extra+'println!("All32 scoped');path.write_text(code);args=list(args)+['--cfg','feature="sunfish-tftp-peer-snapshot-skip"']
    if capture:=os.getenv('SUNFISH_PEER_SNAPSHOT_CAPTURE'):
     d=Path(capture);d.mkdir(parents=True,exist_ok=True);shutil.copy2(path,d/'panel.rs');args+=['--emit',f'link,dep-info={d/"panel.d"}']
   z=original(args,*a,**kw)
   if args[0]=='rustc'and os.getenv('SUNFISH_PEER_SNAPSHOT_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_PEER_SNAPSHOT_CAPTURE'])/'panel')
   return z
  with patch.object(base.subprocess,'run',side_effect=compile_child):base.Panel('test_scoped_sample_costs').test_scoped_sample_costs()
if __name__=='__main__':unittest.main()
