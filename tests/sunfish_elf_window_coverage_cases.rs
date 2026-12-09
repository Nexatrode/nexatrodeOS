/* ELF_WINDOW_COVERAGE_BEGIN */
use super::*;
#[test]fn aligned_window_keeps_raw_profile_scope(){let w=ElfTransmitWork{window_calls:[Some([10,20,30,40]),Some([143,153,98,342])],arm_calls:Some([10,20,30,40]),last_rx_calls:Some([142,152,98,341]),..Default::default()};assert_eq!(w.window_call_delta(),Some([133,133,68,302]));assert_eq!(w.unprofiled_call_delta(),Some([1,1,0,1]));}
#[test]fn invalid_window_endpoints_fail_closed(){for mode in 0..4{let mut w=ElfTransmitWork{window_calls:[Some([10;4]),Some([11;4])],..Default::default()};match mode{0=>w.window_calls[0]=None,1=>w.window_calls[1]=None,2=>w.window_calls[1]=Some([9;4]),_=>w.window_calls[1]=Some([u32::MAX;4])}assert_eq!(w.window_call_delta(),None);}}
#[test]fn profile_gap_does_not_forge_independent_coverage(){let mut w=ElfTransmitWork{window_calls:[Some([10;4]),Some([11;4])],arm_calls:Some([10;4]),last_rx_calls:Some([12;4]),..Default::default()};assert_eq!(w.unprofiled_call_delta(),None);assert_eq!(w.window_call_delta(),Some([1;4]));w.arm_calls=None;assert_eq!(w.unprofiled_call_delta(),None);assert_eq!(w.window_call_delta(),Some([1;4]));}
#[test]fn reset_returns_unknown(){let w=ElfTransmitWork::default();assert_eq!(w.window_call_delta(),None);assert_eq!(w.unprofiled_call_delta(),None);}
/* ELF_WINDOW_COVERAGE_END */
