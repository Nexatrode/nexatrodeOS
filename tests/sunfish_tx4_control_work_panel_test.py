"""Actual bounded control-work renderer with real wire font and framebuffers."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_tx4_prearm_ops_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class WorkPanel(unittest.TestCase):
 def test_actual_control_work_panel(self):
  tree=ast.parse((ROOT/'tests/sunfish_tx4_prearm_ops_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_operation_panel');prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'ops-fixture','exec'),base.__dict__,ns);code=ns['code'];code=code[:code.index(' o.ops_calls=Some([1,2,3,7')]
  declarations=r'''
#[derive(Clone,Copy)]struct WorkHeader{at:Option<u64>,tx:bool,command:u16,channel:u16,parameter:u32,bytes:u16,qrtr:Option<[u32;3]>,qmi:Option<(u8,u16,u16)>,del_client:Option<[u32;2]>,tftp:Option<[u32;2]>}
#[derive(Clone,Copy)]struct Work{peer:Address,start:Option<u64>,end:Option<u64>,finished:bool,headers:[Option<WorkHeader>;40],rx:u32,tx:u32,omitted:u32,unparsed:u32,unknown_times:u32,other_commands:u32,rx_commands:[u32;16],tx_commands:[u32;16]}
'''
  code=code.replace('struct ModemOwner{','struct ModemOwner{work:Option<Work>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{work:None,').replace('impl ModemOwner{','impl ModemOwner{fn registry_control_work(&self)->Option<&Work>{self.work.as_ref()}')
  code=code.replace('struct Display{','struct Display{wires:RefCell<Vec<(usize,usize,Vec<u32>)>>,').replace('let d=Display{','let d=Display{wires:RefCell::new(vec![]),').replace('impl Display{','impl Display{fn wire_row(&self,n:usize,lane:usize,v:&[(u32,usize)]){assert!((17..=26).contains(&n)&&lane<4);self.wires.borrow_mut().push((n,lane,v.iter().map(|(v,_)|*v).collect()));self.real.wire_row(n,lane,v);}')
  source=os.getenv('SUNFISH_TX4_WORK_SOURCE',str(ROOT/'rust/src/pixel_mpss_tx4_control_work.rs'));code=code.replace('fn main(){',declarations+'\n#[path='+json.dumps(source)+']mod work_panel;\nfn main(){')
  code+=r'''
 let h=WorkHeader{at:Some(150),tx:false,command:6,channel:2,parameter:0x1234,bytes:8,qrtr:Some([1,0x5000,9]),qmi:Some((2,4,0x21)),del_client:None,tftp:None};let mut work=Work{peer:Address{node:0,port:9},start:Some(140),end:Some(450),finished:true,headers:[None;40],rx:20,tx:20,omitted:0,unparsed:0,unknown_times:0,other_commands:0,rx_commands:[0;16],tx_commands:[0;16]};
 for i in 0..40{let tx=i%2!=0;let cmd=if i==39{9}else if tx{5}else{6};work.headers[i]=Some(WorkHeader{at:Some(150+i as u64),tx,command:cmd,parameter:i as u32,..h});if tx{work.tx_commands[cmd as usize]+=1;}else{work.rx_commands[cmd as usize]+=1;}}
 work.headers[0].as_mut().unwrap().tftp=Some([0x50001,19]);work.headers[1].as_mut().unwrap().del_client=Some([0,0x22]);o.work=Some(work);o.ops_calls=Some([1,2,3,7,1,1,1,1,1,1,1]);d.rows.borrow_mut().clear();r.show_tx4_control_work(&d,&o);
 assert_eq!(values(2),[0,0,9,40,350,1]);assert_eq!(values(3),[20,40,350,380,20,90]);assert_eq!(values(4),[110,13,3,210,17,0xaabbccdd]);assert_eq!(values(5),[20,20,40,0,0,0]);assert_eq!(values(6),[10,11,12,13,14,15]);assert_eq!(values(7),[16,17,20,21,22,23]);assert_eq!(values(8),[24,25,26,27,28,29]);assert_eq!(values(9),[30,31,31,32,33,34]);assert_eq!(values(10),[0,0,0,0,0,19]);assert_eq!(values(11),[20<<16,0,0,1,0,0]);assert_eq!(values(12),[0,0,0,0,0,23]);assert_eq!(values(13),[1,3,1,1]);assert_eq!(values(15),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(27),[5,1,2,1,4,1]);assert_eq!(values(28),[310,170,110,1]);
 {let wires=d.wires.borrow();assert_eq!(wires.len(),40);assert_eq!(wires[0],(17,0,vec![50,0,6,2,0,8,1,0x5000,9,0xA,0x50001,19]));assert_eq!(wires[1].2[9..],[0xD,0,0x22]);assert_eq!(wires[39],(26,3,vec![89,1,9,2,39,8,1,0x5000,9,2,4,0x21]));}
 assert_eq!(d.rows.borrow().len(),16);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_TX4_WORK_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.work.as_mut().unwrap().omitted=3;o.work.as_mut().unwrap().unknown_times=2;r.show_tx4_control_work(&d,&o);assert_eq!(values(5),[20,20,40,3,0,2]);
 r.hz=0;d.wires.borrow_mut().clear();r.show_tx4_control_work(&d,&o);assert_eq!(values(2),[0,0,9,u32::MAX,u32::MAX,1]);assert_eq!(d.wires.borrow()[0].2[0],u32::MAX);r.hz=1000000;
 o.work=None;o.old.target=None;d.wires.borrow_mut().clear();r.show_tx4_control_work(&d,&o);assert_eq!(values(2),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0]);assert_eq!(values(10),[u32::MAX;6]);assert_eq!(values(4),[u32::MAX;6]);assert!(d.wires.borrow().is_empty());assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual control-work panel: forty ordered headers, RX/TX histograms, gate attribution, omissions, metadata priority, absent/clockless scope and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
