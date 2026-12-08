"""Selected direct phase view, independently rasterized in both buffers."""
from pathlib import Path
import os,re,json,hashlib,shlex,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_elf_checked_sample_costs_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_selected_elf_validation_phases(self):
  cap={}
  def intercept(args,*a,**kw):
   if args[0]=='rustc':cap.update(args=args,code=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text());raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(base.subprocess,'run',intercept):base.Panel('test_selected_checked_sample_costs').test_selected_checked_sample_costs()
  except Stop:pass
  code=cap['code'].split(' let mut scope=sample_model::ElfSampleCosts')[0]
  code=code.replace('struct ModemOwner{','struct ModemOwner{domain:Option<phase_model::RegistryDomainCosts>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{domain:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_domain_costs(&self)->Option<phase_model::RegistryDomainCosts>{self.domain}')
  defs='#[path='+json.dumps(str(ROOT/'rust/src/qcom_registry_domain_costs.rs'))+']mod phase_model;\n';view=Path(os.getenv('SUNFISH_ELF_DOMAIN_VIEW',str(ROOT/'rust/src/pixel_mpss_elf_validation_phases.rs'))).resolve()
  if view.exists():defs+='#[path='+json.dumps(str(view))+']mod domain_view;\n'
  parent=(ROOT/'rust/src/pixel_mpss_elf_checked_sample_costs.rs').read_text();parent=re.sub(r'/\* ELF_DOMAIN_PHASES_BEGIN \*/\n.*?/\* ELF_DOMAIN_PHASES_END \*/\n','',parent,flags=re.S).replace('//!','//').replace('fn show_elf_checked_sample_costs(','fn show_elf_checked_sample_costs_parent(');defs+='mod checked_parent{use super::*;'+parent+'}\n'
  code=code.replace('fn main(){',defs+'fn main(){')
  glyph=cap['code'][cap['code'].index(' const GLYPHS:'):cap['code'].index(' let n=1080*2340;let verify_lane=')]
  code+=r'''
 let mut scope=sample_model::ElfSampleCosts::default();for i in 0..32u32{let k=scope.begin(Some([0xabcdef00+i,0xf1230000+i])).unwrap();scope.end(k,sample_model::ElfSampleCounters{ticks:Some([0;3]),calls:Some([0;3])},sample_model::ElfSampleCounters{ticks:Some([1,2,3]),calls:Some([1;3])},false);}for _ in 0..2{let k=scope.begin(None).unwrap();scope.end(k,Default::default(),Default::default(),false);}o.samples=Some(scope);
 let mut rx=rx_model::ElfReceiveWork{arm_io:Some([0;4]),..Default::default()};for i in 1..=24u64{rx.record(Some(RegistryWireHeader{at:Some(500+i),tx:false,command:14,channel:0x8001,parameter:0xfedcba98,bytes:8,qrtr:None,qmi:None,del_client:None,tftp:None}),8,Some([i,i*2,i*3,i*4]),i==24);}o.rx=Some(rx);let mut tx=tx_model::ElfTransmitWork{bytes:Some(0),arm_calls:Some([0;4]),last_rx_calls:Some([32,32,0,32]),..Default::default()};for _ in 0..20{tx.record(None,8,None,None);}o.tx=Some(tx);
 let valid=phase_model::RegistryDomainCosts{phases:[11,22,33,44,55,66],spans:[100,23,150],operations:96,bad:false,faults:false,seen:true,finished:true};o.domain=Some(valid);
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected_receipt(&d,o);assert_eq!(d.titles.borrow().last().map(|t|t.as_str()),Some("ELF VALIDATION PHASES"));};let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(values(4),[24,48,72,96,20,12]);assert_eq!(wire(14,2),[11,22,33,44,55,66]);assert_eq!(wire(14,3),[96,0,0,1,1,1,1]);assert_eq!(wire(15,2),[100,23,150,231,250,19]);assert_eq!(wire(15,3),[2,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0x3f]);
 GLYPH
 let n=1080*2340;let physical=|pixels:&[u32],row:usize,lane:usize,fields:&[u32]|{let y=180+row*72+lane*18;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,2,18,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+18)*1080],expected,"independent full18scanline phase fields, bothframes");}};
 let primary=|pixels:&[u32],fields:&[u32]|{let y=180+4*72+27;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,3,27,4);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+27)*1080],expected,"independent primary scale3 offset27 fullwidth bothframes");}};primary(&pixels,&[24,48,72,96,20,12]);
 let old_io=o.rx.as_ref().unwrap().records[23].unwrap().io;let old_count=o.tx.as_ref().unwrap().count;let old_omit=o.tx.as_ref().unwrap().omitted;o.rx.as_mut().unwrap().records[23].as_mut().unwrap().io=Some([0xf1234567,0xe2345678,0xd3456789,0xc456789a]);o.tx.as_mut().unwrap().count=0xb56789ab;o.tx.as_mut().unwrap().omitted=0xa6789abc;draw(&r,&o);primary(&pixels,&[0xf1234567,0xe2345678,0xd3456789,0xc456789a,0xb56789ab,0xa6789abc]);o.rx.as_mut().unwrap().records[23].as_mut().unwrap().io=old_io;o.tx.as_mut().unwrap().count=old_count;o.tx.as_mut().unwrap().omitted=old_omit;let saved_rx=o.rx.take();let saved_tx=o.tx.take();draw(&r,&o);primary(&pixels,&[u32::MAX;6]);o.rx=saved_rx;o.tx=saved_tx;draw(&r,&o);
 for(row,lane)in(6..=13).flat_map(|r|(0..4).map(move|l|(r,l))).chain([(4,3),(5,2),(5,3),(14,2),(14,3),(15,2),(15,3)]){physical(&pixels,row,lane,&wire(row,lane));}
 let expected=expected_pixels("ELF VALIDATION PHASES",7,72,1);for b in 0..2{assert_eq!(&pixels[b*n+252*1080..b*n+324*1080],expected,"independent final title, bothframes");}
 let initial=pixels.to_vec();let initial_bins=(0..32).map(|i|wire(6+i/4,i%4)).collect::<Vec<_>>();r.show_elf_checked_sample_costs_parent(&d,&o);for row in[2,3,5,6,7,8,9,10,11,12,13,16,17,18,19,20,21,22,23,24,25,26,27,28]{let y=180+row*72;for b in 0..2{assert_eq!(&initial[b*n+y*1080..b*n+(y+72)*1080],&pixels[b*n+y*1080..b*n+(y+72)*1080],"preserved checked sample/RX/receipt/startup context");}}for i in 0..32{assert_eq!(wire(6+i/4,i%4),initial_bins[i]);}draw(&r,&o);
 if let Ok(path)=std::env::var("SUNFISH_ELF_DOMAIN_PPM"){let mut out=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..n]{out.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(path,out).unwrap();}
 for mode in 0..7{o.domain=Some(valid);match mode{0=>o.domain=None,1=>o.domain.as_mut().unwrap().finished=false,2=>o.domain.as_mut().unwrap().bad=true,3=>o.domain.as_mut().unwrap().faults=true,4=>o.domain.as_mut().unwrap().operations=95,5=>o.domain.as_mut().unwrap().phases=[u64::MAX;6],_=>r.hz=0}draw(&r,&o);assert_eq!(wire(14,2),[u32::MAX;6]);assert_eq!(wire(15,2),[u32::MAX;6]);assert_eq!(wire(14,3)[6],if mode==0{u32::MAX}else{0});for(row,lane)in[(14,2),(14,3),(15,2),(15,3)]{physical(&pixels,row,lane,&wire(row,lane));}r.hz=1000000;}
 o.domain=Some(phase_model::RegistryDomainCosts{phases:[0;6],spans:[0;3],..valid});draw(&r,&o);assert_eq!(wire(14,2),[0;6]);assert_eq!(wire(15,2),[0;6]);assert_eq!(wire(14,3)[6],1);
 o.domain=Some(phase_model::RegistryDomainCosts{phases:[0xf1234567,0,0,0,0,0],spans:[0xf1234567,0,0],..valid});draw(&r,&o);assert_eq!(wire(14,2)[0],0xf1234567);physical(&pixels,14,2,&wire(14,2));physical(&pixels,15,2,&wire(15,2));
 o.samples=None;draw(&r,&o);for i in 0..32{assert_eq!(wire(6+i/4,i%4),[u32::MAX;9]);physical(&pixels,6+i/4,i%4,&[u32::MAX;9]);}assert_eq!(wire(15,3),[u32::MAX;7]);physical(&pixels,15,3,&wire(15,3));let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..n],&pixels[n..]);println!("ELF phase6/envelope3/coverage/unknowns/32callers/OTHER/24RX/title bothframes passed");
}
'''.replace(' GLYPH',glyph)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_ELF_DOMAIN_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True);f=p/'panel.rs';f.write_text(code);args=cap['args'].copy();old=Path(next(x for x in args if str(x).endswith('/panel.rs'))).parent;args=[a.replace(str(old),str(p))for a in args];args[args.index('-o')+1]=str(p/'panel');
   while '--emit'in args:
    i=args.index('--emit');del args[i:i+2]
   args+=['--cfg','feature="sunfish-elf-validation-phases"','--emit',f'link,dep-info={p/"panel.d"}']
   def inputs(dep):return{str(f):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted({Path(x).resolve()for x in shlex.split(dep.read_text().splitlines()[0].split(': ',1)[1])})}
   pre=args.copy();pre[pre.index('--emit')+1]=f'dep-info={p/"panel-pre.d"}';z=subprocess.run(pre,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);before=inputs(p/'panel-pre.d');z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);after=inputs(p/'panel.d');self.assertEqual(before,after);(p/'compiled-source.json').write_text(json.dumps({'path':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'compiler_args':args,'binary_sha256':hashlib.sha256((p/'panel').read_bytes()).hexdigest(),'dependency_inputs':after},indent=2)+'\n');z=subprocess.run([str(p/'panel')],capture_output=True,text=True);print(z.stdout,flush=True);self.assertEqual(z.returncode,0,z.stdout+z.stderr)
if __name__=='__main__':unittest.main()
