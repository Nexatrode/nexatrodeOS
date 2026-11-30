from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_startup_chain_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_tx4_publication_chain(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();code=code[:code.index(' {let t=o.trace.txn4')]
    code=code.replace('struct Pair{','struct Pair{queued_at:Option<u64>,').replace('Pair{older_transaction:','Pair{queued_at:None,older_transaction:')
    defs=''
    source=Path(os.getenv('SUNFISH_TX4_PUBLICATION_CHAIN_SOURCE',str(ROOT/'rust/src/pixel_mpss_tx4_publication_chain.rs')))
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod tx4_view;\n')if source.exists()else'impl RuntimeDomain{fn show_tx4_publication_chain(&self,d:&Display,o:&ModemOwner){self.show_elf_startup_chain(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 {let t=o.trace.txn4.as_mut().unwrap();t.received=Some(130);t.queued=Some(150);t.published=Some(165);t.done=Some(200);}
 let mut pub4=o.window.as_ref().unwrap().writer.publication.unwrap();pub4.transaction=4;pub4.bytes=240;pub4.calls=41;pub4.mask=0x12345678;pub4.turn_gates=std::array::from_fn(|i|400+i as u32);pub4.grant_gates=std::array::from_fn(|i|500+i as u32);
 o.old.target=Some(Pair{publication:Some(pub4),publication_frozen:true,older_transaction:3,newer_transaction:4,peer:Address{node:0x12345678,port:0x87654321},queued_at:Some(150),prearm:Pre{queued_flags:0x1ffe,first_pass_at:Some(155),first_flags:Some(0x1234),first_gate:Some(10),passes:8,own_done_at:Some(170),first_choice:None},conversion:Conversion{arms:0,first:None}});
 let first=o.window.as_ref().unwrap().first_failure.unwrap();o.window.as_mut().unwrap().ledger=std::array::from_fn(|i|{let mut a=first;a.at=Some(160+i as u64*4);a.sequence=i as u32+1;Some(a)});
 {let w=o.work.as_mut().unwrap();w.peer=Address{node:0xabcdef01,port:0x76543210};w.omitted=7;let h=w.headers[0].as_mut().unwrap();h.channel=0x8001;h.command=2;h.tx=false;h.qrtr=None;h.qmi=None;let h=w.headers[1].as_mut().unwrap();h.qrtr=Some([6,0xfffffffe,0xfffffffe]);h.del_client=Some([0xfedcba98,0x12345678]);let h=w.headers[2].as_mut().unwrap();h.qrtr=Some([6,0xfffffffe,0xfffffffe]);h.del_client=None;let h=w.headers[3].as_mut().unwrap();h.qrtr=Some([1,0x11223344,0xaabbccdd]);h.del_client=None;}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_tx4_publication_chain(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(2),[0,1,1,31,3,0]);assert_eq!(values(3),[30,50,65,100,20,15]);assert_eq!(values(4),[20,90,110,120,70,20]);assert_eq!(values(5),[3,4,0x12345678,0x87654321,50,70]);
 for i in 0..8{let a=o.window.as_ref().unwrap().ledger[i].unwrap();assert_eq!(wire(6+i/4,i%4),[60+i as u32*4,i as u32+1,u32::from(a.reason),u32::from(a.count),u32::from(a.gates),0x00033b04,7,0x00042804,u32::MAX]);}
 assert_eq!(values(8),[41,0x12345678,4,240,1,19]);assert_eq!(values(9),[400,401,402,403,404,405]);assert_eq!(values(10),[406,407,500,501,502,503]);assert_eq!(values(11),[504,505,506,507,508,509]);assert_eq!(values(12),[510,511,301,302,303,304]);
 assert_eq!(values(13),[40,350,20,20,7,40]);assert_eq!(values(14),[1,0,0,0,0xabcdef01,0x76543210]);
 for i in 0..40{let h=o.work.as_ref().unwrap().headers[i].unwrap();let q=h.qrtr;let meta=if i==0||i==2{[u32::MAX;2]}else if i==1{[0xfedcba98,0x12345678]}else if i==3{[0x11223344,0xaabbccdd]}else{q.map(|q|[q[1],q[2]]).unwrap_or([u32::MAX;2])};assert_eq!(wire(15+i/4,i%4),[50+i as u32,u32::from(h.tx),(u32::from(h.channel)<<16)|u32::from(h.command),h.parameter,u32::from(h.bytes),q.map_or(u32::MAX,|q|q[0]),meta[0],meta[1],h.qmi.map_or(u32::MAX,|q|(u32::from(q.1)<<16)|u32::from(q.2))]);}
 assert_eq!(values(25),[55,0x1ffe,0x1234,10,8,70]);assert_eq!(values(26),[112,115,118,0x70,119,120]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[0x1f,1,1,4,1,u32::MAX]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_TX4_PUBLICATION_CHAIN_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;draw(&r,&o);assert_eq!(values(8)[5],u32::MAX);assert_eq!(wire(15,0)[0],u32::MAX);assert_eq!(wire(15,0)[2],0x80010002);r.hz=1000000;
 o.old.target.as_mut().unwrap().publication_frozen=false;o.work.as_mut().unwrap().headers[3..].fill(None);o.work.as_mut().unwrap().finished=false;draw(&r,&o);assert_eq!(values(8)[4],0);assert_eq!(values(13)[5],3);assert_eq!(values(14)[0],0);assert_eq!(wire(15,3),[u32::MAX;9]);assert_eq!(wire(24,3),[u32::MAX;9]);if std::env::var_os("SUNFISH_TX4_DIRTY_SECOND").is_some(){pixels[1080*2340+300*1080+50]^=1;}let sparse=pixels.to_vec();for v in pixels.iter_mut(){*v=0;}draw(&r,&o);assert_eq!(&sparse[..],&pixels[..]);
 o.window=None;o.work=None;o.old.target=None;o.ef=None;draw(&r,&o);assert_eq!(values(8),[u32::MAX;6]);assert_eq!(values(9),[u32::MAX;6]);assert_eq!(values(13),[u32::MAX,u32::MAX,0,0,0,0]);assert_eq!(wire(6,0),[u32::MAX;9]);assert_eq!(wire(15,0),[u32::MAX;9]);assert_eq!(values(25),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("TX4 target scope, all40 headers, DEL unknowns, partial/absent/clock cases, fresh sparse redraw and both buffers passed");
}
'''
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_actual_startup_chain_panel').test_actual_startup_chain_panel()
if __name__=='__main__':unittest.main()
