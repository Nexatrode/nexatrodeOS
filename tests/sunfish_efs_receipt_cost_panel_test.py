"""Actual direct renderer: per-call costs and both exact EFS receipt windows."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_tx4_prearm_ops_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class ReceiptCostPanel(unittest.TestCase):
 def test_actual_receipt_cost_panel(self):
  tree=ast.parse((ROOT/'tests/sunfish_tx4_prearm_ops_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_operation_panel');prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'operation-fixture','exec'),base.__dict__,ns);code=ns['code'];code=code[:code.index(' o.ops_calls=Some([1,2,3,7')]
  source=os.getenv('SUNFISH_EFS_RECEIPT_COST_SOURCE',str(ROOT/'rust/src/pixel_mpss_efs_receipt_cost.rs'));code=code.replace('fn main(){','#[path='+json.dumps(source)+']mod receipt_cost;\nfn main(){')
  code+=r'''
 let a=Token{owner:7,sequence:0x100000013};let b=Token{owner:7,sequence:0x100000014};
 let slots=std::array::from_fn(|i|qcom_glink_qmi::ElfTxSlot{kind:6,flags:0x77,op:5,len:52,sent:52,transaction:0xffff,message:0xffff,source:Address{node:1,port:0x5002+i as u32},destination:Address{node:0,port:0x22},remote:i as u32,qrtr_type:1});let full=Full{at:Some(160),slots};
 o.slots=Some(Slots{first:full,latest:Full{at:Some(170),..full},failures:3,first_free:Some(Free{reservation:Some(a),at:Some(290),slot:1,cause:1,empty_mask:2,original:slots[1]}),admitted:Some(300),admitted_slot:Some(1),admitted_empty:0,finished:true});o.matched=Some(2);
 for(i,t)in[a,b].into_iter().enumerate(){let base=120+i as u64*20;let r=Read{kind:2,peer:Address{node:0,port:0x22},flags:0xbf,token:Some(t),received:Some(base),dispatched:Some(base+1),queued:Some(base+2),published:Some(base+3),done:Some(290+i as u64),close:Some(240+i as u64),opcode:5,number:1,reply_bytes:19,local_port:0x5003,attempts:1+i as u32};o.reads.reads[2+i]=Some(r);o.efs[i]=Some(Efs{reservation:Some(t),record:t.sequence,intent:7+i as u32,armed:r.published,unread_at_arm:8+i as u32,unread_at_close:Some(16+i as u32),fifo:Fifo{peer_tail_at:Some(base+4),completion:Some(RxDone{last_absent:Some(280+i as u64),first_visible:Some(281+i as u64),bytes_ahead:Some(80+i as u32),visible_at_close:Some(false)}),finished:true,history_evictions:2+i as u32}});}
 o.ops_calls=Some([1,2,3,7,1,1,1,1,1,1,1]);d.rows.borrow_mut().clear();r.show_efs_receipt_cost(&d,&o);
 assert_eq!(values(2),[0,1,0x7fffffff,0,0,4]);assert_eq!(values(3),[20,40,350,380,310,140]);assert_eq!(values(4),[40,210,110,13,1]);assert_eq!(values(5),[11,1,22,2,33,3]);assert_eq!(values(6),[44,7,5,1,2,1]);assert_eq!(values(7),[4,1,3,1,6,1]);assert_eq!(values(8),[3,2,0x34,0xffff0008,1,7]);
 for i in 0..2{let n=9+i*4;let base=20+i as u32*20;assert_eq!(values(n),[0x22,0xbf,0x13+i as u32,1,7+i as u32,u32::from(i==0)]);assert_eq!(values(n+1),[base,base+1,base+2,base+3,190+i as u32,140+i as u32]);assert_eq!(values(n+2),[base+3,base+4,180+i as u32,181+i as u32,80+i as u32,0]);assert_eq!(values(n+3),[8+i as u32,16+i as u32,1,2+i as u32,1,9]);}
 assert_eq!(values(17),[60,70,3,190,1,1]);assert_eq!(values(18),[0x06770005,0x00340034,0x5003,0x22,1]);assert_eq!(values(19),[0x13,1,1,0,2]);assert_eq!(values(20),[5,1,19,0x5003,1,2]);assert_eq!(values(21),[5,1,19,0x5003,2,2]);assert_eq!(values(22),[20,90,110,120,112,15]);assert_eq!(values(23),[70,130,u32::MAX,20,2]);assert_eq!(values(24),[60,85,90,15,3,1]);assert_eq!(values(25),[115,118,0x70,1,0,120]);assert_eq!(values(26),[101,1,0x19,3,0,90]);assert_eq!(values(27),[1,0,0,1]);assert_eq!(values(28),[23,1,170,130]);assert_eq!(d.rows.borrow().len(),27);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_EFS_RECEIPT_COST_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 // Exact EFS2 release; equal displayed sequence with a different owner must not match.
 o.slots.as_mut().unwrap().first_free.as_mut().unwrap().reservation=Some(b);o.matched=Some(3);r.show_efs_receipt_cost(&d,&o);assert_eq!(values(9)[5],0);assert_eq!(values(13)[5],1);
 o.efs[1].as_mut().unwrap().reservation=Some(Token{owner:8,..b});r.show_efs_receipt_cost(&d,&o);assert_eq!(values(13),[0x22,0xbf,u32::MAX,u32::MAX,u32::MAX,0]);assert_eq!(values(15),[u32::MAX;6]);o.efs[1].as_mut().unwrap().reservation=Some(b);
 o.efs[1].as_mut().unwrap().reservation=None;o.reads.reads[3].as_mut().unwrap().token=None;r.show_efs_receipt_cost(&d,&o);assert_eq!(values(15),[u32::MAX;6]);o.efs[1].as_mut().unwrap().reservation=Some(b);o.reads.reads[3].as_mut().unwrap().token=Some(b);
 o.matched=Some(2);r.show_efs_receipt_cost(&d,&o);assert_eq!(values(13)[5],0);o.matched=None;r.show_efs_receipt_cost(&d,&o);assert_eq!(values(27),[0,0,1,1]);
 o.ops_calls=None;r.show_efs_receipt_cost(&d,&o);assert_eq!(values(6),[44,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(4)[4],u32::MAX);o.ops_calls=Some([1;11]);
 o.old.target.as_mut().unwrap().newer_transaction=9;r.show_efs_receipt_cost(&d,&o);assert_eq!(values(4),[u32::MAX;5]);assert_eq!(values(5),[u32::MAX;6]);o.old.target.as_mut().unwrap().newer_transaction=4;
 r.hz=0;r.show_efs_receipt_cost(&d,&o);assert_eq!(values(10),[u32::MAX;6]);assert_eq!(values(11),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,80,0]);r.hz=1000000;
 o.efs=[None;2];o.reads.reads=[None;8];o.slots=None;r.show_efs_receipt_cost(&d,&o);assert_eq!(values(9),[u32::MAX,0,u32::MAX,u32::MAX,u32::MAX,0]);assert_eq!(values(19),[u32::MAX;5]);assert_eq!(values(10),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Direct EFS receipt/cost panel: distinct windows, opaque release identity, arrival/processing bounds, matching cost scope, missing/clockless evidence and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
