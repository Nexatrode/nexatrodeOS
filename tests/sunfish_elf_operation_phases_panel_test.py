"""Selected operation partition, exact aggregate reconciliation and physical raster."""
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_elf_receipt_work_panel_test as base

class Captured(Exception):pass

class OperationPhases(unittest.TestCase):
 def test_observer_boundaries_recover_exact_parent(self):
  root=Path(__file__).resolve().parents[1];p=root/'.wifi/releases/native-elf-receipt-work-split-v1'
  self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'65037c0901ce39e4a42e904495d198f5156877b0ea525104e728d9ffbfcf92a9')
  manifest=json.loads((p/'manifest.json').read_text())
  for name in ['rust/Cargo.toml','rust/src/sunfish_mpss_linux_transport_native.rs','rust/src/qcom_glink_fifo.rs','rust/src/qcom_modem_owner.rs','rust/src/pixel_mpss_elf_receipt_work.rs','tests/sunfish_mpss_linux_transport_native_cases.rs']:
   from sunfish_elf_publication_receipt_source_test import without_control_sites
   s=without_control_sites((root/name).read_text());s=re.sub(r'/\* ELF_OPERATION_PHASES_BEGIN \*/\n.*?/\* ELF_OPERATION_PHASES_END \*/\n','',s,flags=re.S);s=re.sub(r'# ELF_OPERATION_PHASES_BEGIN\n.*?# ELF_OPERATION_PHASES_END\n','',s,flags=re.S)
   self.assertEqual(hashlib.sha256(s.encode()).hexdigest(),manifest['source_inputs'][str(root/name)],name)
  source=(root/'rust/src/sunfish_mpss_linux_transport_native.rs').read_text()
  added='\n'.join(re.findall(r'/\* ELF_OPERATION_PHASES_BEGIN \*/\n(.*?)/\* ELF_OPERATION_PHASES_END \*/',source,flags=re.S))
  for forbidden in ['clock()', 'read_volatile', 'write_volatile', 'self.run(', 'self.gate.', 'unsafe']:
   self.assertNotIn(forbidden,added)
  graph=tomllib.loads((root/'rust/Cargo.toml').read_text())['features'];self.assertEqual(graph['sunfish-elf-operation-phases'],['sunfish-elf-receipt-work']);self.assertNotIn('sunfish-elf-operation-phases',graph.get('default',[]))
 def test_selected_operation_partition(self):
  cap={}
  def capture(args,**kwargs):
   f=next(Path(a)for a in args if str(a).endswith('/panel.rs'));cap.update(args=args,code=f.read_text(),root=f.parent);raise Captured()
  with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):base.ReceiptWork('test_selected_receipt_work_split').test_selected_receipt_work_split()
  source=cap['code'];code=source.split(' let draw=|r:&RuntimeDomain,o:&ModemOwner|',1)[0];glyph=source[source.index(' const GLYPHS:'):source.index(' let n=1080*2340;')]
  code=code.replace('struct ModemOwner{','struct ModemOwner{categories:Option<[phase_model::RegistryDomainCosts;4]>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{categories:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_category_costs(&self)->Option<[phase_model::RegistryDomainCosts;4]>{self.categories}')
  code+=r'''
 let categories=core::array::from_fn::<_,4,_>(|i|phase_model::RegistryDomainCosts{phases:core::array::from_fn(|j|10*(j as u64+1)+i as u64),spans:[500+i as u64*100,100+i as u64*10,600+i as u64*100],operations:2,bad:false,faults:false,seen:true,finished:true});
 o.categories=Some(categories);o.domain=Some(phase_model::RegistryDomainCosts{phases:[46,86,126,166,206,246],spans:[2600,460,3000],operations:8,bad:false,faults:false,seen:true,finished:true});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.show_elf_admission_domain(&d,o);assert_eq!(d.titles.borrow().last().map(|v|v.as_str()),Some("ELF OPERATION PHASES"));};
 let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(values(4),[46,86,126,166,206,246]);assert_eq!(values(5),[2600,460,3000,876,5600,4724]);
 for i in 0..4{let k=i as u32;assert_eq!(values(6+i),core::array::from_fn::<_,6,_>(|j|10*(j as u32+1)+k));assert_eq!(wire(6+i,3),[k,2,500+100*k,100+10*k,600+100*k,210+6*k,1100+200*k,890+194*k,2]);}
 assert_eq!(values(10),[1,8,8,1,1,1]);assert_eq!(values(11),[2;4]);assert_eq!(wire(11,3),[0;4]);
 for i in 0..24{let n=i as u32+1;assert_eq!(wire(14+i/2,i%2*2)[0],n);assert_eq!(wire(14+i/2,i%2*2+1),[n,1,2,3,4,n,n*2,n*3,n*4]);}
 GLYPH
 let n=1080*2340;let physical=|pixels:&[u32],row:usize,lane:usize,fields:&[u32]|{let y=180+row*72+lane*18;let expected=expected_pixels(&fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>(),2,18,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+18)*1080],expected);}};
 let primary=|row:usize,fields:&[u32]|{let y=180+row*72+27;let expected=expected_pixels(&fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>(),3,27,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+27)*1080],expected);}};
 for row in 6..13{primary(row,&values(row));physical(&pixels,row,3,&wire(row,3));}for row in 14..26{for lane in 0..4{physical(&pixels,row,lane,&wire(row,lane));}}
 let expected=expected_pixels("ELF OPERATION PHASES",7,72,1);for b in 0..2{assert_eq!(&pixels[b*n+252*1080..b*n+324*1080],expected);}
 // Equal operation totals do not excuse phase redistribution, span drift or wrong categories.
 for mode in 0..8{o.categories=Some(categories);o.tx.as_mut().unwrap().arm_calls=Some([0;4]);let rows=o.categories.as_mut().unwrap();match mode{0=>rows[1].phases[0]+=1,1=>rows[2].spans[1]+=1,2=>{rows[0].operations=1;rows[1].operations=3},3=>rows[1].bad=true,4=>rows[1].faults=true,5=>rows[1].finished=false,6=>rows[1].phases[1]=u64::MAX,_=>o.tx.as_mut().unwrap().arm_calls=None};draw(&r,&o);assert_eq!(values(10)[0],0,"mode{mode}");assert_eq!(values(6),[u32::MAX;6]);assert_eq!(&wire(6,3)[2..8],&[u32::MAX;6]);primary(6,&values(6));}
 o.categories=None;o.tx.as_mut().unwrap().arm_calls=Some([0;4]);draw(&r,&o);assert_eq!(values(10),[0,u32::MAX,8,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(6),[u32::MAX;6]);
 o.categories=Some(categories);r.hz=0;draw(&r,&o);assert_eq!(values(6),[u32::MAX;6]);assert_eq!(values(10)[0],0);
 let clean=pixels.to_vec();for b in 0..2{pixels[b*n+252*1080..b*n+2268*1080].fill(0xff0000);}draw(&r,&o);assert_eq!(clean,pixels);assert_eq!(&pixels[..n],&pixels[n..]);
 println!("operation phase/count/span partition, invalid guards, 24 RX pairs and bothframes passed");
 }
 '''.replace(' GLYPH',glyph)
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(os.getenv('SUNFISH_OPERATION_PHASE_CAPTURE',temporary)).resolve();root.mkdir(parents=True,exist_ok=True);(root/'panel.rs').write_text(code)
   args=[a.replace(str(cap['root']),str(root))for a in cap['args']]+['--cfg','feature="sunfish-elf-operation-phases"']
   z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr)
   deps={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted({Path(x).resolve()for x in shlex.split((root/'panel.d').read_text().splitlines()[0].split(': ',1)[1])})}
   (root/'compiled-source.json').write_text(json.dumps({'compiler_args':args,'source_sha256':hashlib.sha256(code.encode()).hexdigest(),'binary_sha256':hashlib.sha256((root/'panel').read_bytes()).hexdigest(),'dependency_inputs':deps},indent=2)+'\n')
   z=subprocess.run([str(root/'panel')],capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stdout+z.stderr);print(z.stdout,flush=True)

if __name__=='__main__':unittest.main()
