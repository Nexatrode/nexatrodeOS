"""The selected view must distinguish storage, prior replies and ELF admission.

The wrong selector hides the before-ELF evidence; swapped/missing identities,
guessed zeros and drawing over a neighboring lane must fail the raster oracle.
The renderer is production code and the storage structs come from production.
"""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_auth_startup_gap_test as base
import sunfish_smem_halfwords_test as halfwords
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
def without_prequeue(s):
 from sunfish_elf_publication_receipt_source_test import without_storage_work
 s=without_storage_work(s)
 s=re.sub(r'/\* STARTUP_PREQUEUE_BEGIN \*/\n.*?/\* STARTUP_PREQUEUE_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STARTUP_PREQUEUE_BEGIN\n.*?# STARTUP_PREQUEUE_END\n','',s,flags=re.S)
class StartupPrequeue(unittest.TestCase):
 compile_run=halfwords.Halfwords.compile_run
 def test_parent_scope_and_feature(self):
  p=ROOT/'.wifi/releases/native-auth-startup-gap-v1'
  self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'e257db7f64d75653beca98e8a91cb60f3b32864acee4d7abad1b0f3056e14e2e')
  for name,h in json.loads((p/'manifest.json').read_text())['source_inputs'].items():
   if '/rust/'not in name:continue
   b=Path(name).read_bytes()
   if b'STORAGE_STEP_BOUNDARIES_BEGIN'in b or b'STORAGE_REPLY_TURN_BEGIN'in b or b'STORAGE_REPLY_FOLLOWUP_BEGIN'in b or b'ELF_WAIT_STARTUP_BEGIN'in b or b'REGISTRY_GRANT_HEADERS_BEGIN'in b:
    from sunfish_elf_publication_receipt_source_test import without_step_boundaries
    b=without_step_boundaries(b.decode()).encode()
   if b'STARTUP_PREQUEUE_BEGIN'in b:b=without_prequeue(b.decode()).encode()
   self.assertEqual(hashlib.sha256(b).hexdigest(),h,name)
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']
  self.assertEqual(graph.get('sunfish-startup-prequeue'),['sunfish-auth-startup-gap'])
  self.assertNotIn('sunfish-startup-prequeue',graph.get('default',[]))
 def test_selected_storage_prior_replies_attempts_and_pixels(self):
  captured={}
  def capture(_self,code,name,flags,*args):
   captured.update(code=code,flags=flags);raise Captured()
  with patch.object(base.AuthStartup,'compile_run',capture),self.assertRaises(Captured):
   base.AuthStartup('test_selected_startup_rows_and_auth_clock_unknowns').test_selected_startup_rows_and_auth_clock_unknowns()
  source=captured['code'];code=source.split(' let draw=|r:&RuntimeDomain,o:&ModemOwner|',1)[0]
  glyph=source[source.index(' const GLYPHS:'):source.index(' let n=1080*2340;')]
  storage=(ROOT/'rust/src/qcom_owner_storage_trace.rs').read_text()
  storage=storage[storage.index('pub const RECORDS:'):storage.index('\nstruct State {')]
  part=(ROOT/'rust/src/qcom_modem_services.rs').read_text();part=part[part.index('pub enum Partition {'):];part=part[:part.index('\n}')+2]
  code='#[derive(Clone,Copy,Debug,Eq,PartialEq)]'+part+'\n'+storage+'\n'+code
  code=code.replace('struct ModemOwner{','struct ModemOwner{storage:StorageStartupTrace,',1)
  code=code.replace('impl ModemOwner{','impl ModemOwner{fn storage_startup_trace(&self)->&StorageStartupTrace{&self.storage}',1)
  code=code.replace('let mut o=ModemOwner{','let mut o=ModemOwner{storage:StorageStartupTrace::default(),',1)
  self.assertIn('storage:StorageStartupTrace::default()',code)
  code+=r'''
 o.storage.total=13;o.storage.omitted=1;o.storage.vector_total=17;o.storage.vector_omitted=1;
 for i in 0..12{o.storage.records[i]=Some(StorageRecord{ordinal:i as u32+1,node:0x12345678,port:0xabcdef00+i as u32,transaction:0xf100+i as u16,message:3,partition:Some(Partition::ModemFs1),file:Some(i as u32),flags:0x7f,
 received:Some(10+i as u64),dispatched:Some(30+i as u64),ready:Some(50+i as u64),queued:Some(70+i as u64),published:Some(90+i as u64),done:Some(110+i as u64),closed:Some(130+i as u64),
 argument:Some(0x200000),result:Some(0),error:Some(0),value:Some(0xfedcba9812345678),vectors:1,stored_vectors:1,vector_start:i as u32,direction:Some(false),force_sync:Some(true),chunks:0x9876543212345678,..Default::default()});}
 o.old.predecessor=Some(Prior{queued_at:Some(141),published_at:Some(142),done_at:Some(145)});
 o.fifo=Some(Fifo{peer_tail_at:Some(143),completion:Some(RxDone{last_absent:Some(143),first_visible:Some(144),bytes_ahead:Some(80),visible_at_close:None}),finished:true,history_evictions:0});
 o.old.target=Some(Pair{older_transaction:3,newer_transaction:4,peer:Address{node:0,port:9},publication_frozen:true,publication:Some(Pub{transaction:4,..Default::default()}),prearm:Pre::default(),conversion:Conversion{arms:1,first:Some(Conv{intent:0x4a,armed_at:Some(150),advertised_at:Some(151),ack_at:Some(152),..Default::default()})}});
 o.trace.txn4=Some(Txn4{elf_waits:0,received:Some(146),queued:Some(147),published:Some(153),done:Some(154)});
 let mut tries=retry_model::RetryWork::default();
 for i in 0..8{tries.record(retry_model::Attempt{sequence:i+1,at:Some(160+u64::from(i)),reason:if i==7{0}else{1},gates:0x19,calls:Some([i+1,i+2,i+3,i+4]),checked:Some(100+u64::from(i))});}o.retry=Some(tries);
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.show_elf_admission_domain(&d,o);assert_eq!(d.titles.borrow().last().map(|s|s.as_str()),Some("STARTUP BEFORE ELF"));};
 let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();
 draw(&r,&o);
 assert_eq!(values(4),[0,0,0,0,1000000,0]);assert_eq!(values(5),[0,90,100,115,200,300]);assert_eq!(values(6),[31,90,105,111,115,117]);
 for i in 0..12{
  assert_eq!(wire(7+i,0),[i as u32+1,0x12345678,0xabcdef00+i as u32,0xf100+i as u32,3,0,i as u32,0x7f]);
  assert_eq!(wire(7+i,1),[10+i as u32,30+i as u32,50+i as u32,70+i as u32,90+i as u32,110+i as u32]);
  assert_eq!(wire(7+i,2),[0x200000,0,0,0x12345678,0xfedcba98,1,0]);
  assert_eq!(wire(7+i,3),[130+i as u32,0,1,0x12345678,0x98765432,i as u32,1]);
 }
 assert_eq!(values(19),[13,1,17,1,8,0]);
 assert_eq!(values(20),[141,142,143,145,144,80]);assert_eq!(values(21),[146,147,153,154,151,152]);
 for i in 0..8{assert_eq!(wire(22+i/2,i%2*2),[i as u32+1,160+i as u32,u32::from(i!=7),0x19]);assert_eq!(wire(22+i/2,i%2*2+1),[i as u32+1,i as u32+2,i as u32+3,i as u32+4]);}
 assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[1,7,u32::MAX,u32::MAX,u32::MAX,2]);
 GLYPH
 let n=1080*2340;
 let primary=|row:usize,fields:&[u32]|{let y=180+row*72+27;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,3,27,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+27)*1080],expected,"primary pixels");}};
 let physical=|row:usize,lane:usize,fields:&[(u32,usize)]|{let y=180+row*72+lane*18;let text=fields.iter().map(|(v,w)|format!("{:0width$X} ",v&if *w==8{u32::MAX}else{(1u32<<(*w*4))-1},width=*w)).collect::<String>();let expected=expected_pixels(&text,2,18,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+18)*1080],expected,"bothframe storage/attempt pixels");}};
 for row in [4,5,6,19,20,21,26,27,28]{primary(row,&values(row));}
 let widths=[vec![2,8,8,4,4,1,8,4],vec![8;6],vec![8,4,4,8,8,4,4],vec![8,1,1,8,8,4,4]];
 for row in 7..19{for lane in 0..4{let fields:Vec<_>=wire(row,lane).into_iter().zip(widths[lane].iter().copied()).collect();physical(row,lane,&fields);}}
 for row in 22..26{for lane in 0..4{let fields:Vec<_>=wire(row,lane).into_iter().map(|v|(v,8)).collect();physical(row,lane,&fields);}}
 let expected=expected_pixels("STARTUP BEFORE ELF",7,72,1);for b in 0..2{assert_eq!(&pixels[b*n+252*1080..b*n+324*1080],expected);}
 // Wrong peer/transaction cannot lend a grant or predecessor FIFO to this pair.
 let saved=o.old;
 for mode in 0..4{o.old=saved;match mode{0=>o.old.target=None,1=>o.old.target.as_mut().unwrap().peer.port=10,2=>o.old.target.as_mut().unwrap().older_transaction=2,_=>o.old.target.as_mut().unwrap().publication.as_mut().unwrap().transaction=5};draw(&r,&o);assert_eq!(values(20),[u32::MAX;6]);assert_eq!(&values(21)[4..],&[u32::MAX;2]);assert_eq!(&values(21)[..4],&[146,147,153,154]);}o.old=saved;
 o.storage.records[2]=None;o.retry=None;draw(&r,&o);assert_eq!(wire(9,1),[u32::MAX;6]);assert_eq!(wire(10,1),[13,33,53,73,93,113]);assert_eq!(wire(22,0),[u32::MAX;4]);assert_eq!(wire(22,1),[u32::MAX;4]);
 pixel_mpss_auth::VALUE.with(|v|v.set(None));draw(&r,&o);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(wire(7,1),[10,30,50,70,90,110]);
 r.hz=0;draw(&r,&o);assert_eq!(wire(7,1),[u32::MAX;6]);assert_eq!(wire(7,0)[2],0xabcdef00);assert_eq!(values(20),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,80]);
 let clean=pixels.to_vec();for b in 0..2{pixels[b*n+252*1080..b*n+2268*1080].fill(0x00ff0000);}draw(&r,&o);assert_eq!(clean,pixels);assert_eq!(&pixels[..n],&pixels[n..]);
 println!("before-ELF twelve storage identities, guarded prior pair, eight attempts, auth join, bothframes and dirty redraw passed");
 }
 '''.replace(' GLYPH',glyph)
  flags=captured['flags']+['--cfg','feature="sunfish-startup-prequeue"']
  with tempfile.TemporaryDirectory()as temp:
   root=Path(os.getenv('SUNFISH_STARTUP_PREQUEUE_CAPTURE',temp)).resolve();root.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(root)}):self.compile_run(code,'panel',flags)
if __name__=='__main__':unittest.main()
