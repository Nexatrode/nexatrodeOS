"""Actual two-framebuffer projection of retained completion work."""
from pathlib import Path
import json,os,shutil,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_normal_announcement_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_completion_work(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text().split(' let draw=',1)[0]
    source=Path(os.getenv('SUNFISH_ELF_COMPLETION_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_completion_work.rs')))
    defs=('#[path='+json.dumps(str(source.resolve()))+']mod completion_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_completion_work(&self,d:&Display,o:&ModemOwner){self.show_elf_normal_announcement(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 o.normal=Some(NormalReturn{control:0x12345678,elf:0xabcdef47,attempts:1,committed:1,result:1,own_done:true});
 let mut tx=tx_model::ElfTransmitWork{bytes:Some(1u64<<40),arm_calls:Some([10,20,30,40]),last_rx_calls:Some([21,42,63,84]),..Default::default()};
 for k in 0..20u64{tx.record(Some(RegistryWireHeader{at:Some(500+k),tx:true,command:if k==19{9}else{8},channel:0x8001,parameter:0xfedcba98,bytes:8,qrtr:Some([1,0x11223344,0xaabbccdd]),qmi:if k==19{Some((2,0xffff,0x21))}else{None},del_client:None,tftp:if k==18{Some([0x00050001,0])}else{None}}),8,Some([1000+k*10,2000+k*20,3000+k*30,4000+k*40]),Some([10+k as u32,20+k as u32*2,30+k as u32*3,40+k as u32*4]));}for i in 0..2{let h=tx.records[i].as_mut().unwrap().header.as_mut().unwrap();h.qrtr=Some([6,0x11223344,0xaabbccdd]);h.del_client=if i==0{Some([0x12345678,0xfedcba98])}else{None};}o.tx=Some(tx);
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_completion_work(&d,o);};let wire=|n,lane|d.wires.borrow().iter().rev().find(|r|r.0==n&&r.1==lane).map(|r|r.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(wire(5,2),[20,12,0,0,0,160,256],"postpublication omissions and full byte total");
 for i in 0..8{let k=if i<2{i}else{i+12};assert_eq!(wire(6+i/2,i%2*2),[1+k as u32,400+k as u32,0x80010000|if k==19{9}else{8},0xfedcba98,8,if k<2{6}else{1},if k==0{0x12345678}else if k==1{u32::MAX}else{0x11223344},if k==0{0xfedcba98}else if k==1{u32::MAX}else{0xaabbccdd},if k==19{0xffff0021}else if k==18{0x50001}else{u32::MAX}]);assert_eq!(wire(6+i/2,i%2*2+1),[k as u32*10,k as u32*20,k as u32*30,k as u32*40,k as u32,k as u32*2,k as u32*3,k as u32*4,if k==19{1}else if k==18{2}else{0}]);}
 assert_eq!(wire(15,2),[230,460,690,678]);assert_eq!(wire(15,3),[11,22,33,44]);assert_eq!(wire(26,2),[108,110,112,114,116,118,120,122]);assert_eq!(wire(26,3),[10,13,16,19,22,25,28,31]);
 let y=180+15*72;let label=pixels[y*1080..(y+24)*1080].to_vec();d.real.header_label(15,"RX WORK US ST CUR READ CTRL / CALLS");assert!(label==pixels[y*1080..(y+24)*1080],"coarse READ includes RX reads and TX readback");draw(&r,&o);
 let n=1080*2340;let current=pixels.to_vec();r.show_elf_normal_announcement(&d,&o);for row in(2..=28).filter(|x|![5,6,7,8,9,15,26].contains(x)){let y=180+row*72;for b in 0..2{assert_eq!(&current[b*n+y*1080..b*n+(y+72)*1080],&pixels[b*n+y*1080..b*n+(y+72)*1080],"unrelated parent rows unchanged");}}draw(&r,&o);
 for(row,lane)in(6..=9).flat_map(|r|(0..4).map(move|l|(r,l))).chain([(5,2),(15,2),(15,3),(26,2),(26,3)]){let fields=wire(row,lane);let y=180+row*72+lane*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(row,lane,&fields.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"full width physical values");}draw(&r,&o);}
 for i in 0..16{assert_eq!(wire(11+i/4,i%4)[0],i as u32+1);}for i in 0..24{assert_eq!(wire(19+i/4,i%4)[0],i as u32+1);}assert_eq!(wire(25,3),[1,0x12345678,0xabcdef47,1,1,1,1]);
 {let h=o.tx.as_mut().unwrap().records[7].as_mut().unwrap().header.as_mut().unwrap();h.tftp=Some([0x50001,0]);}draw(&r,&o);assert_eq!(wire(9,3)[8],3);assert_eq!(wire(9,2)[8],u32::MAX);
 o.tx.as_mut().unwrap().records[7].as_mut().unwrap().io=Some([1,2380,u64::MAX,4760]);o.tx.as_mut().unwrap().records[7].as_mut().unwrap().calls=Some([1,58,u32::MAX,116]);draw(&r,&o);assert_eq!(&wire(9,3)[..8],&[u32::MAX,380,u32::MAX,760,u32::MAX,38,u32::MAX,76]);
 o.costs.as_mut().unwrap().last=Some([1;8]);o.costs.as_mut().unwrap().last_calls=Some([u32::MAX;8]);draw(&r,&o);assert_eq!(wire(26,2),[u32::MAX;8]);assert_eq!(wire(26,3),[u32::MAX;8]);r.hz=0;draw(&r,&o);assert_eq!(wire(6,0)[1],u32::MAX);assert_eq!(&wire(6,1)[..4],&[u32::MAX;4]);assert_eq!(&wire(6,1)[4..8],&[0;4]);r.hz=1000000;
 o.tx=Some(Default::default());draw(&r,&o);assert_eq!(wire(5,2),[0,0,0,0,0,u32::MAX,u32::MAX]);o.tx.as_mut().unwrap().bytes=Some(0);draw(&r,&o);assert_eq!(wire(5,2),[0;7]);assert_eq!(wire(6,0),[u32::MAX;9]);o.tx=None;o.costs=None;o.rx=None;draw(&r,&o);assert_eq!(wire(5,2),[u32::MAX;7]);assert_eq!(wire(15,2),[u32::MAX;4]);assert_eq!(wire(15,3),[u32::MAX;4]);assert_eq!(wire(26,2),[u32::MAX;8]);assert_eq!(wire(9,3),[u32::MAX;9]);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..n],&pixels[n..]);println!("Committed TX history, full I/O widths, unknown/regressed metadata, preserved RX/normal status and both buffers passed");
}
'''
    path.write_text(code)
    if capture:=os.getenv('SUNFISH_ELF_COMPLETION_CAPTURE'):
     d=Path(capture);d.mkdir(parents=True,exist_ok=True);shutil.copy2(path,d/'panel.rs');args=list(args)+['--emit',f'link,dep-info={d/"panel.d"}']
   z=original(args,*a,**kw)
   if args[0]=='rustc'and os.getenv('SUNFISH_ELF_COMPLETION_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_ELF_COMPLETION_CAPTURE'])/'panel')
   return z
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_normal_return_status_retains_all_journals').test_normal_return_status_retains_all_journals()
if __name__=='__main__':unittest.main()
