/* PREPARED_REGISTERS_BEGIN */
use super::*;
#[test]
fn prepared_registers_mapping_keeps_width_block_index_and_volatile_exclusions(){
 let step=|block,index,offset,width|InstallStep::Write{block,index,offset,width,value:1};
 for offset in [regs::CB_S1_TLBIASID,regs::CB_TLBSYNC]{assert_eq!(prepared_register_key(step(RegisterBlock::ContextBank,4,offset,AccessWidth::U32)),None);assert!(prepared_register_key(step(RegisterBlock::Global0,0,offset,AccessWidth::U32)).is_some());}
 let a=prepared_register_key(step(RegisterBlock::Global0,0,4,AccessWidth::U32)).unwrap();
 for different in [step(RegisterBlock::Global1,0,4,AccessWidth::U32),step(RegisterBlock::Global0,1,4,AccessWidth::U32),step(RegisterBlock::Global0,0,8,AccessWidth::U32),step(RegisterBlock::Global0,0,4,AccessWidth::U64)]{assert_ne!(Some(a),prepared_register_key(different));}
}
#[test]
fn prepared_registers_native_order_and_each_register_corruption(){
 let mut f=Fixture::new();let mut shared=shared_fixture::Fixture::new();let mut ram=receive_ram();let data:[u64;32]=core::array::from_fn(|i|0xa3000000+i as u64*4096);let mut n=attach_receive(&mut f,&mut shared,&data,&mut ram);let mut extra:[Page;4]=core::array::from_fn(|_|Page([0xa5;512]));let plan=stage_receive(&mut n,&mut extra);
 assert!(n.prepared_registers.is_none());n.select(&plan).unwrap();n.install_experiment(&plan,8).unwrap();
 let expected:Vec<_>=plan.steps().iter().enumerate().filter_map(|(at,step)|{
  let InstallStep::Write{block,index,offset,width,value}=*step else{return None};
  if plan.steps()[at+1..].iter().any(|s|matches!(*s,InstallStep::Write{block:b,index:i,offset:o,width:w,..}if(b,i,o,w)==(block,index,offset,width)))||block==RegisterBlock::ContextBank&&[regs::CB_S1_TLBIASID,regs::CB_TLBSYNC].contains(&offset){return None;}Some((at,block,index,offset,width,value))
 }).collect();
 let mut events=Vec::new();n.retained_receive_domain_with(|s,i|{if s==RetainedDomainStage::Register{events.push(i);}}).unwrap();assert_eq!(events,expected.iter().map(|v|v.0).collect::<Vec<_>>());
 for(at,block,index,offset,width,_)in expected.iter().copied(){
  let page=n.resolve(block,index,offset,width==AccessWidth::U64,false).unwrap();let mask=if width==AccessWidth::U32{readback_mask(block,offset)as u64}else{u64::MAX};let bit=1u64<<mask.trailing_zeros();let pointer=unsafe{n.registers[page].add(offset as usize)};
  let old=if width==AccessWidth::U32{unsafe{pointer.cast::<u32>().read_volatile()as u64}}else{unsafe{pointer.cast::<u64>().read_volatile()}};
  unsafe{if width==AccessWidth::U32{pointer.cast::<u32>().write_volatile((old^bit)as u32)}else{pointer.cast::<u64>().write_volatile(old^bit)}}
  let mut events=Vec::new();let result=n.retained_receive_domain_with(|s,i|{if s==RetainedDomainStage::Register{events.push(i);}});assert!(matches!(result,Err(Error::Readback{offset:o,..})if o==offset),"step{at}: {result:?}");assert_eq!(events,expected.iter().take_while(|v|v.0<=at).map(|v|v.0).collect::<Vec<_>>());
  unsafe{if width==AccessWidth::U32{pointer.cast::<u32>().write_volatile(old as u32)}else{pointer.cast::<u64>().write_volatile(old)}}
 }
 n.retained_receive_domain().unwrap();
 n.prepared_registers=None;assert_eq!(n.retained_receive_domain(),Err(Error::State));
}
#[test]
fn prepared_registers_global_fault_precedes_missing_mask(){
 let mut f=Fixture::new();let mut shared=shared_fixture::Fixture::new();let mut ram=receive_ram();let data:[u64;32]=core::array::from_fn(|i|0xa3000000+i as u64*4096);let mut n=attach_receive(&mut f,&mut shared,&data,&mut ram);let mut extra:[Page;4]=core::array::from_fn(|_|Page([0xa5;512]));let plan=stage_receive(&mut n,&mut extra);n.select(&plan).unwrap();n.install_experiment(&plan,8).unwrap();n.prepared_registers=None;
 unsafe{n.registers[0].add(0x48).cast::<u32>().write_volatile(1)};let mut reached=false;assert_eq!(n.retained_receive_domain_with(|s,_|{if s==RetainedDomainStage::Register{reached=true;}}),Err(Error::Fault(1)));assert!(!reached);
}
/* PREPARED_REGISTERS_END */
