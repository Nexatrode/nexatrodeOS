#[path="../rust/src/sunfish_rmtfs_startup_costs.rs"] mod costs;
use costs::{Counter,Snapshot,StepCosts};
use std::cell::Cell;
thread_local!{static TIME:Cell<u64>=const{Cell::new(100)};}
fn set_clock(v:u64){TIME.set(v)}
fn tick()->u64{TIME.get()}
#[test]fn measured_calls_failures_bytes_and_native_costs_have_separate_meanings(){
 let mut c=Counter::default();assert_eq!(c.snapshot(),None);
 c.configure(Some(tick));let base=c.snapshot().unwrap();
 set_clock(100);let t=c.begin(2,512);set_clock(130);c.end(t,true);
 let t=c.begin(1,8);set_clock(150);c.end(t,false);
 let t=c.begin(0,0);set_clock(155);c.end(t,true);
 let d=c.snapshot().unwrap().since(base).unwrap();assert_eq!(d.calls,[1,1,1]);assert_eq!(d.failed,[0,1,0]);assert_eq!(d.requested,[0,8,512]);assert_eq!(d.completed,[0,0,512]);assert_eq!(d.ticks,[5,20,30]);assert_eq!(d.unknown,0);
}
#[test]fn missing_clock_and_regression_keep_counts_but_not_fake_durations(){
 let mut c=Counter::default();c.configure(None);let t=c.begin(2,512);c.end(t,true);let s=c.snapshot().unwrap();assert_eq!(s.calls[2],1);assert_eq!(s.completed[2],512);assert_eq!(s.unknown,4);
 let mut c=Counter::default();c.configure(Some(tick));set_clock(20);let t=c.begin(1,512);set_clock(19);c.end(t,false);let s=c.snapshot().unwrap();assert_eq!(s.unknown,2);assert_eq!(s.failed[1],1);assert_eq!(s.completed[1],0);
}
#[test]fn unwound_or_pending_calls_cannot_claim_completion_or_a_delta(){
 let mut c=Counter::default();c.configure(Some(tick));let b=c.snapshot().unwrap();let _token=c.begin(2,512);
 let s=c.snapshot().unwrap();assert_eq!(s.calls[2],1);assert_eq!(s.pending,Some(2));assert_eq!(s.completed[2],0);assert!(s.since(b).is_none());
}
#[test]fn mismatched_or_reentrant_ends_cannot_create_valid_statistics(){
 let mut c=Counter::default();c.configure(Some(tick));let a=c.begin(0,0);let b=c.begin(1,512);assert!(c.snapshot().unwrap().invalid);c.end(b,true);c.end(a,true);assert!(c.snapshot().unwrap().invalid);
}
#[test]fn counter_reset_overflow_and_clock_saturation_are_unknown(){
 let mut a=Snapshot::default();a.calls[0]=2;let mut b=Snapshot::default();b.calls[0]=1;assert!(b.since(a).is_none());
 b.invalid=true;assert!(b.since(Snapshot::default()).is_none());
 let mut c=Counter::default();c.configure(Some(tick));set_clock(0);let t=c.begin(0,0);set_clock(u64::MAX);c.end(t,true);assert_eq!(c.snapshot().unwrap().unknown,1);
}
#[test]fn unarmed_work_and_clock_reconfiguration_do_not_rewrite_history(){
 let mut c=Counter::default();let t=c.begin(2,512);c.end(t,true);assert_eq!(c.snapshot(),None);c.configure(Some(tick));let initial=c.snapshot();c.configure(None);assert_eq!(initial,c.snapshot());set_clock(10);let t=c.begin(0,0);set_clock(30);c.end(t,true);assert_eq!(c.snapshot().unwrap().unknown,0);assert_eq!(c.snapshot().unwrap().ticks[0],20);
}
#[test]fn serial_steps_measure_work_gaps_and_freeze_native_endpoints(){
 let base=Snapshot{calls:[100,0,0],..Snapshot::default()};let end=Snapshot{calls:[103,0,0],..Snapshot::default()};assert_eq!(end.since(base).unwrap().calls[0],3);
 let mut s=StepCosts::default();let mut a=Snapshot::default();let mut b=a;b.calls[2]=1;b.completed[2]=512;b.requested[2]=512;b.ticks[2]=4;
 s.observe(Some(100),Some(120),Some(a),Some(b));a=b;b.calls[2]=2;b.completed[2]=1024;b.requested[2]=1024;b.ticks[2]=9;
 s.observe(Some(150),Some(180),Some(a),Some(b));assert_eq!(s.steps,2);assert_eq!(s.ticks,Some(50));assert_eq!(s.window(),Some(80));assert_eq!(s.gap(),Some(30));let d=s.native().unwrap();assert_eq!(d.calls[2],2);assert_eq!(d.completed[2],1024);assert_eq!(d.ticks[2],9);
}
#[test]fn unsupported_overlapping_regressed_or_clockless_steps_are_explicit(){
 let mut s=StepCosts::default();s.observe(None,None,None,None);assert_eq!(s.ticks,None);assert_eq!(s.window(),None);assert_eq!(s.gap(),None);assert_eq!(s.native(),None);
 let mut s=StepCosts::default();s.observe(Some(10),Some(20),None,None);s.observe(Some(19),Some(30),None,None);assert_eq!(s.ticks,None);assert_eq!(s.gap(),None);
 let mut s=StepCosts::default();s.observe(Some(10),Some(9),None,None);assert_eq!(s.window(),None);assert_eq!(s.ticks,None);
}

#[test]fn real_counter_saturation_and_foreign_tokens_stay_invalid(){
 for seed in [Snapshot{calls:[u32::MAX,0,0],..Snapshot::default()},Snapshot{requested:[u64::MAX-1,0,0],..Snapshot::default()}]{
  let mut c=Counter::default();c.configure(Some(tick));c.test_seed(seed);let t=c.begin(0,2);c.end(t,true);assert!(c.snapshot().unwrap().invalid);
 }
 let mut c=Counter::default();c.configure(Some(tick));c.test_seed(Snapshot{ticks:[u64::MAX-10,0,0],..Snapshot::default()});set_clock(0);let t=c.begin(0,0);set_clock(10);c.end(t,true);assert_eq!(c.snapshot().unwrap().unknown,1);
 let mut a=Counter::default();let mut b=Counter::default();a.configure(Some(tick));b.configure(Some(tick));let _local=a.begin(0,0);let foreign=b.begin(0,0);a.end(foreign,true);assert!(a.snapshot().unwrap().invalid);assert_eq!(a.snapshot().unwrap().pending,Some(0));
}
#[test]fn clock_panic_keeps_the_entered_attempt_and_pending_marker(){
 fn bad()->u64{panic!("clock fault")}
 let mut c=Counter::default();c.configure(Some(bad));assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||c.begin(2,512))).is_err());let s=c.snapshot().unwrap();assert_eq!(s.calls[2],1);assert_eq!(s.pending,Some(2));assert_eq!(s.completed[2],0);
}

#[test]fn saturated_step_stamps_and_counter_endpoints_are_not_measured_zero(){
 for (a,b) in [(u64::MAX,10),(10,u64::MAX),(u64::MAX,u64::MAX)]{let mut s=StepCosts::default();s.observe(Some(a),Some(b),None,None);assert_eq!(s.ticks,None);assert_eq!(s.window(),None);assert_eq!(s.gap(),None);assert!(s.first!=Some(u64::MAX)&&s.last!=Some(u64::MAX));}
 let mut c=Counter::default();c.configure(Some(tick));c.test_seed(Snapshot{calls:[99,0,0],failed:[u32::MAX-1,0,0],..Snapshot::default()});let t=c.begin(0,0);c.end(t,false);assert!(c.snapshot().unwrap().invalid);
 let mut s=StepCosts::default();s.observe(Some(10),Some(10),None,None);assert_eq!((s.ticks,s.window(),s.gap()),(Some(0),Some(0),Some(0)));
 for fail in [false,true]{let mut c=Counter::default();c.configure(Some(tick));let b=Snapshot{calls:[u32::MAX-1,0,0],failed:[if fail{u32::MAX-1}else{0},0,0],..Snapshot::default()};c.test_seed(b);let t=c.begin(0,0);c.end(t,!fail);assert!(c.snapshot().unwrap().invalid);assert!(c.snapshot().unwrap().since(b).is_none());}
}
#[test]fn transient_unknown_intervals_do_not_erase_later_request_timings(){
 let mut c=Counter::default();c.configure(Some(tick));set_clock(100);let t=c.begin(0,0);set_clock(99);c.end(t,true);let b=c.snapshot().unwrap();assert_eq!(b.duration(0),None);
 set_clock(200);let t=c.begin(0,0);set_clock(207);c.end(t,true);let d=c.snapshot().unwrap().since(b).unwrap();assert_eq!(d.calls,[1,0,0]);assert_eq!(d.duration(0),Some(7));assert_eq!(d.duration(2),Some(0));assert_eq!(c.snapshot().unwrap().duration(0),None,"lifetime history remains unknown");
 let mut c=Counter::default();c.configure(None);let t=c.begin(2,512);c.end(t,true);let b=c.snapshot().unwrap();let d=b.since(b).unwrap();assert_eq!(d.calls,[0;3]);assert_eq!(d.duration(2),Some(0));
}
