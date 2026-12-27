"""Actual ranked control callers, raw-tick reconciliation and full physical rendering."""
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_elf_operation_phases_panel_test as base

class Captured(Exception):pass

class ControlSites(unittest.TestCase):
 def test_exact_parent_and_no_new_physical_operation_or_clock(self):
  root=Path(__file__).resolve().parents[1];p=root/'.wifi/releases/native-elf-operation-phases-v1'
  self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'9509807fe079d635ade9ebf02fdd904883fe6086be5a44a83462edd5c08f9616')
  manifest=json.loads((p/'manifest.json').read_text())
  from sunfish_elf_publication_receipt_source_test import without_control_sites
  for name in ['rust/Cargo.toml','rust/src/qcom_elf_sample_costs.rs','rust/src/sunfish_mpss_linux_transport_native.rs','rust/src/qcom_glink_fifo.rs','rust/src/qcom_modem_owner.rs','rust/src/pixel_mpss_elf_publication_receipt.rs','rust/src/pixel_mpss_elf_receipt_work.rs','tests/sunfish_mpss_linux_transport_native_cases.rs']:
   source=(root/name).read_text();self.assertEqual(hashlib.sha256(without_control_sites(source).encode()).hexdigest(),manifest['source_inputs'][str(root/name)],name)
  source=(root/'rust/src/sunfish_mpss_linux_transport_native.rs').read_text();added='\n'.join(re.findall(r'/\* ELF_CONTROL_SITES_BEGIN \*/\n(.*?)/\* ELF_CONTROL_SITES_END \*/',source,flags=re.S))
  for forbidden in ['clock()', 'read_volatile', 'write_volatile', 'self.run(', 'self.gate.', 'unsafe']:
   self.assertNotIn(forbidden,added)
  g=tomllib.loads((root/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g['sunfish-elf-control-sites'],['sunfish-elf-operation-phases']);self.assertNotIn('sunfish-elf-control-sites',g.get('default',[]))
 def test_ranked_control_sites(self):
  cap={}
  def capture(args,**kwargs):
   f=next(Path(a)for a in args if str(a).endswith('/panel.rs'));cap.update(args=args,code=f.read_text(),root=f.parent);raise Captured()
  with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):base.OperationPhases('test_selected_operation_partition').test_selected_operation_partition()
  source=cap['code'];code=source.split(' let draw=|r:&RuntimeDomain,o:&ModemOwner|',1)[0];glyph=source[source.index(' const GLYPHS:'):source.index(' let n=1080*2340;')]
  code=code.replace('struct ModemOwner{','struct ModemOwner{control:Option<sample_model::ElfControlSites>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{control:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_control_sites(&self)->Option<sample_model::ElfControlSites>{self.control}')
  code+=r'''
 let mut control=sample_model::ElfControlSites::default();control.begin();for n in 1..=48u32{control.record_with_spans([0xabcdef00+n,0x100+n],Some(n as usize%6),Some(500*n as u64),false,Some([100*n as u64,200*n as u64,150*n as u64]));}control.finish();o.control=Some(control);
 o.categories.as_mut().unwrap()[3].operations=48;o.domain.as_mut().unwrap().operations=54;
 o.categories.as_mut().unwrap()[3].spans=[117600,235200,176400];o.domain.as_mut().unwrap().spans=[119400,235530,178500];
 o.tx.as_mut().unwrap().last_rx_calls=Some([2,2,2,48]);o.tx.as_mut().unwrap().window_calls[1]=Some([2,2,2,48]);
 for (index,record)in o.rx.as_mut().unwrap().records.iter_mut().enumerate(){if let Some(record)=record{let n=index as u64+1;record.io=Some([100+n*1000,100+n*2000,100+n*3000,100+588000*n/24]);}}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.show_elf_admission_domain(&d,o);assert_eq!(d.titles.borrow().last().map(|v|v.as_str()),Some("ELF CALLER PHASES"));};
 let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(wire(2,3),[48,0,0,1,1,0,1,48,48]);assert_eq!(values(10),[1,54,54,1,1,1]);
 for rank in 0..12{let n=48-rank as u32;assert_eq!(values(14+rank),[rank as u32+1,0xabcdef00+n,0x100+n,n%6,1,500*n]);assert_eq!(wire(14+rank,3),[0,0,1,n-1,1,100*n,200*n,150*n,50*n]);}
 assert_eq!(&wire(12,3)[5..],&[588000,588000,48,48]);
 assert_eq!(values(13),[117600,235200,176400,529200,48,1]);
 // A per-site phase drift cannot be excused by a still-valid wrapper total.
 for mode in 0..7{o.control=Some(control);o.categories.as_mut().unwrap()[3].spans=[117600,235200,176400];let trace=o.control.as_mut().unwrap();match mode{0=>trace.entries[47].as_mut().unwrap().spans=None,1=>trace.entries[47].as_mut().unwrap().spans.as_mut().unwrap()[0]+=1,2=>trace.spans=None,3=>trace.spans.as_mut().unwrap()[1]+=1,4=>o.categories.as_mut().unwrap()[3].spans[2]+=1,5=>trace.entries[47].as_mut().unwrap().spans=Some([u64::MAX;3]),_=>trace.entries[47].as_mut().unwrap().spans=Some([24001;3])};draw(&r,&o);assert_eq!(wire(2,3)[6],1);assert_eq!(values(13)[5],0);assert_eq!(&wire(14,3)[4..],&[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);}
 o.control=Some(control);o.categories.as_mut().unwrap()[3].spans=[117600,235200,176400];draw(&r,&o);
 GLYPH
 let n=1080*2340;let primary=|row:usize,fields:&[u32]|{let y=180+row*72+27;let expected=expected_pixels(&fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>(),3,27,row);for b in 0..2{assert!(&pixels[b*n+y*1080..b*n+(y+27)*1080]==expected,"primary row {row}");}};
 let physical=|pixels:&[u32],row:usize,lane:usize,fields:&[u32]|{let y=180+row*72+lane*18;let expected=expected_pixels(&fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>(),2,18,row);for b in 0..2{assert!(&pixels[b*n+y*1080..b*n+(y+18)*1080]==expected,"wire row {row} lane {lane}");}};
 for row in 14..26{primary(row,&values(row));physical(&pixels,row,3,&wire(row,3));}physical(&pixels,2,3,&wire(2,3));physical(&pixels,12,3,&wire(12,3));
 let expected=expected_pixels("ELF CALLER PHASES",7,72,1);for b in 0..2{assert!(&pixels[b*n+252*1080..b*n+324*1080]==expected);}
 // Missing, omitted, failing or inconsistent attribution never receives a time ranking.
 for mode in 0..9{o.control=Some(control);let trace=o.control.as_mut().unwrap();match mode{0=>trace.omitted=1,1=>trace.finished=false,2=>trace.bad=true,3=>trace.failures=1,4=>trace.entries[0].as_mut().unwrap().ticks+=1,5=>trace.entries[0].as_mut().unwrap().calls+=1,6=>trace.ticks+=1,7=>trace.entries[0].as_mut().unwrap().site[1]=0,_=>trace.entries[0].as_mut().unwrap().bad=true};draw(&r,&o);assert_eq!(wire(2,3)[6],0,"mode {mode}");assert_eq!(values(14)[5],u32::MAX);primary(14,&values(14));}
 o.control=Some(control);o.rx.as_mut().unwrap().arm_io=None;draw(&r,&o);assert_eq!(wire(2,3)[6],0);assert_eq!(values(14)[5],u32::MAX);
 o.rx.as_mut().unwrap().arm_io=Some([100;4]);o.tx.as_mut().unwrap().arm_calls=None;draw(&r,&o);assert_eq!(wire(2,3)[6],0);assert_eq!(values(14)[5],u32::MAX);
 o.tx.as_mut().unwrap().arm_calls=Some([0;4]);r.hz=0;draw(&r,&o);assert_eq!(wire(2,3)[6],0);assert_eq!(values(14)[5],u32::MAX);r.hz=1000000;
 o.control=None;draw(&r,&o);assert_eq!(values(14),[1,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(25)[0],12);
 let clean=pixels.to_vec();for b in 0..2{pixels[b*n+252*1080..b*n+2268*1080].fill(0xff0000);}draw(&r,&o);assert_eq!(clean,pixels);assert_eq!(&pixels[..n],&pixels[n..]);
 println!("ranked control identities, exact call/time reconciliation, missing guards and bothframes passed");
 }
 '''.replace(' GLYPH',glyph)
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(os.getenv('SUNFISH_CONTROL_SITES_CAPTURE',temporary)).resolve();root.mkdir(parents=True,exist_ok=True);(root/'panel.rs').write_text(code)
   args=[a.replace(str(cap['root']),str(root))for a in cap['args']]+['--cfg','feature="sunfish-elf-control-sites"']
   z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr[-6000:])
   deps={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted({Path(x).resolve()for x in shlex.split((root/'panel.d').read_text().splitlines()[0].split(': ',1)[1])})}
   (root/'compiled-source.json').write_text(json.dumps({'compiler_args':args,'source_sha256':hashlib.sha256(code.encode()).hexdigest(),'binary_sha256':hashlib.sha256((root/'panel').read_bytes()).hexdigest(),'dependency_inputs':deps},indent=2)+'\n')
   z=subprocess.run([str(root/'panel')],capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stdout+z.stderr);print(z.stdout,flush=True)

if __name__=='__main__':unittest.main()
