// Child of boot module so its private Channels constructor stays private.
#[test]
fn ordinary_rx_queued_boot_record_is_not_a_new_physical_cycle(){
 use crate::qcom_glink_fifo::{Adapter,Receive};
 let p=crate::Fake::new(0,0);let mut a=Adapter::attach(p.clone(),crate::session(),1).unwrap();let b=crate::control(7,2,52);let mut bytes=[0;core::MAX_TX_RECORD_BYTES];bytes[..b.len()].copy_from_slice(&b);let mut early=[None;8];early[0]=Some(Early{bytes,len:b.len()});a.ring.control=Some(Runtime{channels:Channels::new(),early});p.clear();let rx=a.poll_receive(1);assert!(matches!(rx,Ok(Receive::Session(_))));assert!(!p.log().iter().any(|o|matches!(o,crate::Op::ReadRx(..)|crate::Op::Tail(_))));
 #[cfg(feature="sunfish-ordinary-rx-return")]{assert_eq!(a.ordinary_rx_trace().polls,1);assert_eq!(a.ordinary_rx_trace().early,1);assert_eq!(a.ordinary_rx_trace().total,0);assert_eq!(a.reuse_cycle_costs().total,0);}
 println!("ORDINARY_EARLY_TRANSCRIPT rx={rx:?} io={:?} words={:?}",p.log(),p.0.borrow().words);
}
