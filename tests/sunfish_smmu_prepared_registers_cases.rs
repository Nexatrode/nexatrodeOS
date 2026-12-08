/* PREPARED_REGISTERS_BEGIN */
use super::{PreparedRegisters,WriteKey};
fn k(block:u8,index:usize,offset:u32,width:u8)->Option<WriteKey>{Some(WriteKey{block,index,offset,width})}
fn final_positions(keys:&[Option<WriteKey>])->std::collections::BTreeSet<usize>{let mut latest=std::collections::BTreeMap::new();for(at,key)in keys.iter().enumerate(){if let Some(k)=key{latest.insert((k.block,k.index,k.offset,k.width),at);}}latest.into_values().collect()}
#[test]fn last_write_and_non_writes(){let a=k(0,0,4,4);let b=k(2,4,8,8);let keys=[a,None,b,a];let p=PreparedRegisters::new(&keys).unwrap();assert_eq!((0..4).filter(|i|p.includes(*i)).collect::<Vec<_>>(),[2,3]);}
#[test]fn every_key_component_matters(){let keys=[k(0,0,4,4),k(1,0,4,4),k(0,1,4,4),k(0,0,8,4),k(0,0,4,8)];let p=PreparedRegisters::new(&keys).unwrap();for i in 0..keys.len(){assert!(p.includes(i));}}
#[test]fn all_twenty_positions(){for i in 0..20{let mut keys=[None;20];keys[i]=k(2,4,0x10,8);let p=PreparedRegisters::new(&keys).unwrap();for j in 0..20{assert_eq!(p.includes(j),i==j);}}}
#[test]fn repeated_key_only_final(){for len in 1..=20{let keys=vec![k(2,4,0,4);len];let p=PreparedRegisters::new(&keys).unwrap();for i in 0..20{assert_eq!(p.includes(i),i+1==len);}}}
#[test]fn empty_and_barriers(){for keys in [&[][..],&[None;20][..]]{let p=PreparedRegisters::new(keys).unwrap();for i in 0..40{assert!(!p.includes(i));}}}
#[test]fn overflow_refused(){assert!(PreparedRegisters::new(&[None;21]).is_none());assert!(PreparedRegisters::new(&[None;32]).is_none());}
#[test]fn out_of_bounds_never_authorizes(){let p=PreparedRegisters::new(&[k(0,0,0,4)]).unwrap();for i in [1,19,20,31,32,usize::MAX]{assert!(!p.includes(i));}}
#[test]fn oracle_all_short_sequences(){let values=[None,k(0,0,0,4),k(0,0,0,8),k(1,0,0,4),k(0,1,0,4)];for len in 0..=7{for mut code in 0..5usize.pow(len){let mut keys=[None;20];for i in 0..len as usize{keys[i]=values[code%5];code/=5;}let p=PreparedRegisters::new(&keys[..len as usize]).unwrap();let expected=final_positions(&keys[..len as usize]);for i in 0..20{assert_eq!(p.includes(i),expected.contains(&i));}}}}
#[test]fn oracle_full_length_patterns(){let mut seed=0x52ab_u64;for _ in 0..10000{let mut keys=[None;20];for key in &mut keys{seed=seed.wrapping_mul(6364136223846793005).wrapping_add(1);*key=if seed&7==0{None}else{k((seed>>3)as u8%3,(seed>>9)as usize%8,((seed>>15)as u32%5)*8,if seed&256==0{4}else{8})};}let expected=final_positions(&keys);let p=PreparedRegisters::new(&keys).unwrap();for i in 0..20{assert_eq!(p.includes(i),expected.contains(&i));}}}
#[test]fn immutable_owned_selection(){let mut keys=[k(0,0,0,4),None];let p=PreparedRegisters::new(&keys).unwrap();keys[0]=None;keys[1]=k(2,4,0x58,4);assert!(p.includes(0));assert!(!p.includes(1));assert!(core::mem::size_of::<PreparedRegisters>()<=8);}
/* PREPARED_REGISTERS_END */
