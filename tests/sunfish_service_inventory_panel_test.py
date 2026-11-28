from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
from sunfish_tx3_elf_retry_panel_test import function
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_service_inventory_renderer(self):
  tree=ast.parse((ROOT/'tests/sunfish_ruleset_queued_rx_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_rx_renderer');prefix=[]
  for n in method.body:
   if isinstance(n,ast.AugAssign):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'rx-fixture','exec'),globals(),ns);code=ns['code']
  code=code.replace('(8..=23).contains(&n)','(10..=28).contains(&n)')
  code=code.replace('struct Trace{','struct Trace{requests:u32,replies_queued:u32,queued_names:u32,completed_names:u32,avs_audio_queries:u32,name_counts:[u32;7],last_name_code:u32,last_domain_offset:u32,last_total_domains:u32,')
  code=code.replace('struct Exchange{','struct Exchange{following:[Option<Qrtr>;4],').replace('Some(Exchange{','Some(Exchange{following:[None;4],').replace('struct EF{','struct EF{core_done_at:Option<u64>,')
  code=code.replace('struct ModemOwner{','struct ModemOwner{servers:[Option<RemoteServer>;64],').replace('impl ModemOwner{','impl ModemOwner{fn remote_server(&self,n:usize)->Option<RemoteServer>{self.servers.get(n).copied().flatten()}')
  # Large arrays retain the explicit default constructor needed on this toolchain.
  code=code.replace('#[derive(Default)]struct ModemOwner{','#[derive(Default)]struct ModemOwner{')
  code=code.replace('#[path=PANEL]mod panel;',r'''
mod personal_os_rust_server{pub mod qcom_qrtr_control{pub const MAX_SERVERS:usize=64;}}
#[derive(Clone,Copy,Default)]struct RemoteAddress{node:u32,port:u32}
#[derive(Clone,Copy,Default)]struct RemoteServer{service:u32,instance:u32,address:RemoteAddress}
#[derive(Clone,Copy,Default)]struct Qrtr{meta:u32,source_port:u32,destination_port:u32}
#[path=PANEL]mod panel;
''')
  # The standard library still implements Default for fixed arrays up to32.
  code=code.replace('servers:[Option<RemoteServer>;64]','servers:Servers')
  code=code.replace('mod personal_os_rust_server{',r'''struct Servers([Option<RemoteServer>;64]);impl Default for Servers{fn default()->Self{Self([None;64])}}impl std::ops::Deref for Servers{type Target=[Option<RemoteServer>;64];fn deref(&self)->&Self::Target{&self.0}}impl std::ops::DerefMut for Servers{fn deref_mut(&mut self)->&mut Self::Target{&mut self.0}}mod personal_os_rust_server{''')
  code+=r'''
 for i in 0..8{let t=400+i as u64*10;o.early.reads[i]=Some(Read{peer:Address{port:0x20+i as u32},seq:Some(0x10000000a+i as u64),published:Some(t+3),done:Some(t+9),close:Some(t+8),..Read::default()});}o.early.total=[4,2];o.early.omitted=[0,0];o.control.done_mask=3;
 o.trace.requests=5;o.trace.replies_queued=5;o.trace.queued_names=0x75;o.trace.completed_names=0x75;o.trace.avs_audio_queries=1;o.trace.name_counts=[1,0,1,0,1,1,1];o.trace.last_name_code=3;o.trace.last_domain_offset=u32::MAX;o.trace.last_total_domains=1;
 o.ef=Some(EF{core_done_at:Some(329),fifo:FF{peer_tail_at:Some(325),..Default::default()}});o.trace.elf=Some(Timed{received:Some(310),queued:Some(320),published:Some(324),done:Some(330),..Default::default()});o.trace.elf_exchange=Some(Exchange{qmi_matches_reference:true,completed:true,host_credit:Some(Credit{requested:true,remote_intent:Some(7),completed:true}),..Default::default()});for i in 0..4{o.trace.elf_exchange.as_mut().unwrap().following[i]=Some(Qrtr{meta:0x01010040+i as u32,source_port:0x40+i as u32,destination_port:0x5000});}o.trace.elf_exchange.as_mut().unwrap().first_tftp_request=Some(Post{path_kind:"MCFG TMP",opcode:1,source_port:0x4a,body_bytes:73});o.reads=Reads{total:15,kinds:0x2e};
 for i in [0,1,31,32,63]{o.servers[i]=Some(RemoteServer{service:0x100+i as u32,instance:0x201+i as u32,address:RemoteAddress{node:0,port:0x40+i as u32}});}
 r.show_startup_service_inventory(&d,&o);let values=|n|d.rows.borrow().iter().find(|(i,_)|*i==n).unwrap().1.clone();assert_eq!(*d.title.borrow(),"MODEM SERVICE INVENTORY");assert_eq!(values(3),[210,220,224,225,229,230]);assert_eq!(values(4),[21,329,328,339,338,309]);assert_eq!(values(6),[5,5,0x75,0x75,1,1]);assert_eq!(values(7),[1,0,1,0,1,1]);assert_eq!(values(8),[3,u32::MAX,1,5,2,0x35]);assert_eq!(values(26),[2,1,0x4a,73,0xf002e,1]);
 {let w=d.wires.borrow();assert_eq!(w.len(),68);for i in 0..64{let(row,line,v)=&w[i];assert_eq!((*row,*line),(10+i/4,i%4));assert_eq!(v[0],i as u32);if [0,1,31,32,63].contains(&i){assert_eq!(&v[1..],&[0x100+i as u32,0x201+i as u32,0,0x40+i as u32]);}else{assert_eq!(&v[1..],&[u32::MAX;4]);}}for i in 0..4{assert_eq!(w[64+i],(28,i,vec![0x01010040+i as u32,0x40+i as u32,0x5000,1,7]));}}assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_SERVICE_INVENTORY_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 for(path,n)in [("SERVER CHECK",1),("MCFG TMP",2),("OTA FIREWALL RULESET",3),("MODEM EFS",4),("WLANMDSP MBN",5),("OTHER PATH",6),("PATH DECODE ERROR",7)]{o.trace.elf_exchange.as_mut().unwrap().first_tftp_request.as_mut().unwrap().path_kind=path;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_startup_service_inventory(&d,&o);assert_eq!(values(26)[0],n);}
 r.hz=0;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_startup_service_inventory(&d,&o);assert_eq!(values(3),[u32::MAX;6]);assert_eq!(values(8)[3],5);o=ModemOwner::default();r.hz=1000000;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_startup_service_inventory(&d,&o);assert_eq!(values(8)[3],0);assert_eq!(values(26)[..4],[u32::MAX;4]);assert_eq!(d.wires.borrow().len(),64);assert!(d.wires.borrow().iter().all(|(_,_,v)|v[1..]==[u32::MAX;4]));assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual service inventory renderer: all64 exact slots, high slots/holes, locator and post-ELF outcomes, clockless/absent and both physical buffers passed");
}
'''
  source=os.environ.get('SUNFISH_SERVICE_INVENTORY_SOURCE',str(ROOT/'rust/src/pixel_mpss_service_inventory.rs'))
  code=code.replace('DISPLAY',json.dumps(str(ROOT/'rust/src/pixel_probe_display.rs'))).replace('CLOCK',function((ROOT/'rust/src/pixel_mpss_runtime.rs').read_text(),'time_from_us')).replace('PARENT',json.dumps(str(ROOT/'rust/src/pixel_mpss_ruleset_schedule.rs'))).replace('PANEL',json.dumps(source))
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
