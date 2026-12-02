// Actual optional Adapter API; the archived RED called the old always-checked path.
fn optional_refresh(a:&mut Adapter<Fake>,g:u64,h:&[Option<qcom_glink_qmi::TftpHandle>],r:&[(Option<Address>,u8,bool);N],previous:&[(Option<Address>,u8);N])->Result<Option<[(Option<Address>,u8);N]>,Error>{a.refresh_tftp_peer_snapshot_if_changed(g,h,r,previous)}
#[test]fn peer_snapshot_equal_is_noop_but_next_receive_still_checks(){
 let(p,mut a,h)=pending(true);let previous=a.refresh_tftp_peer_snapshot(1,&[Some(h)],&retained()).unwrap();p.clear();
 assert!(optional_refresh(&mut a,1,&[Some(h)],&retained(),&previous).unwrap().is_none(),"unchanged bookkeeping must not perform another physical sample");assert!(p.log().is_empty());
 p.0.borrow_mut().fail=Some("snapshot");assert!(a.poll_receive(1).is_err());assert!(p.log().iter().any(|op|matches!(op,Op::Snapshot)));p.clear();p.0.borrow_mut().fail=None;assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert!(p.log().is_empty());
}
#[test]fn peer_snapshot_first_empty_and_each_field_change_refreshes(){
 let(p,mut a)=adapter(0,0);p.clear();let empty=[(None,0);N];let r=[(None,0,false);N];
 assert_eq!(optional_refresh(&mut a,1,&[],&r,&empty).unwrap(),Some(empty));assert_eq!(samples(&p),1);p.clear();assert_eq!(optional_refresh(&mut a,1,&[],&r,&empty).unwrap(),None);assert!(p.log().is_empty());
 for mode in 0..5{let(p,mut a,h)=pending(true);let prev=a.refresh_tftp_peer_snapshot(1,&[Some(h)],&retained()).unwrap();let mut prev_arg=prev;let mut next=retained();match mode{0=>next[0].2=true,1=>next[0].1=4,2=>next.swap(0,1),3=>prev_arg[0].1=8,_=>next[0].0=Some(Address{node:9,port:0x71})};p.clear();let before=a.test_peer_metadata();let updated=optional_refresh(&mut a,1,&[Some(h)],&next,&prev_arg).unwrap().expect("one changed field must not elide");assert_eq!(samples(&p),1);assert!(writes(&p.log()).is_empty());p.clear();assert!(optional_refresh(&mut a,1,&[Some(h)],&next,&updated).unwrap().is_none());assert!(p.log().is_empty());if mode!=3{assert!(a.test_peer_metadata()!=before||updated!=prev);} }
}
#[test]fn peer_snapshot_invalid_handle_capacity_and_fault_use_old_fallback(){
 for mode in 0..3{let(p,mut a,h)=pending(true);let previous=a.refresh_tftp_peer_snapshot(1,&[Some(h)],&retained()).unwrap();let before=a.test_peer_metadata();let(_,_,foreign)=pending(true);let handle=if mode==0{foreign}else{h};if mode==1{a.finish_tftp_request(1,&h).unwrap();}let r=if mode==2{[(Some(Address{node:0,port:0x79}),4,true);N]}else{retained()};p.clear();assert!(optional_refresh(&mut a,1,&[Some(handle)],&r,&previous).is_err());assert_eq!(samples(&p),1);assert_eq!(a.test_peer_metadata(),before);assert!(writes(&p.log()).is_empty());}
 let(p,mut a,h)=pending(true);let previous=a.refresh_tftp_peer_snapshot(1,&[Some(h)],&retained()).unwrap();let(_,_,foreign)=pending(true);p.clear();p.0.borrow_mut().fail=Some("snapshot");assert_eq!(optional_refresh(&mut a,1,&[Some(foreign)],&retained(),&previous),Err(Error::Access),"live gate fault retains precedence over invalid preflight");p.clear();p.0.borrow_mut().fail=None;assert_eq!(optional_refresh(&mut a,1,&[Some(h)],&retained(),&previous),Err(Error::Quarantined));assert!(p.log().is_empty());
}
#[test]fn peer_snapshot_stale_identity_and_changed_fallback_cannot_authorize_io(){
 let(p,mut a,h)=pending(true);let previous=a.refresh_tftp_peer_snapshot(1,&[Some(h)],&retained()).unwrap();p.clear();assert_eq!(optional_refresh(&mut a,2,&[Some(h)],&retained(),&previous),Err(Error::StaleGeneration));assert!(p.log().is_empty());
 assert!(optional_refresh(&mut a,1,&[Some(h)],&retained(),&previous).unwrap().is_none());p.0.borrow_mut().observation.identity+=1;assert!(a.publish_next(1).is_err());assert!(writes(&p.log()).is_empty());
 let(p,mut a,h)=pending(true);let previous=a.refresh_tftp_peer_snapshot(1,&[Some(h)],&retained()).unwrap();let mut r=retained();r[0].2=true;p.clear();let borrow=p.0.borrow();assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||optional_refresh(&mut a,1,&[Some(h)],&r,&previous))).is_err());drop(borrow);p.clear();assert_eq!(a.publish_next(1),Err(Error::Quarantined));assert!(p.log().is_empty());
}
#[test]fn peer_snapshot_owner_unchanged_idle_keeps_transport_gates(){
 let(p,mut o)=owner();o.prepare_tftp_server(0x5000).unwrap();o.start_control().unwrap();let mut irqs=Irqs::default();o.notified(0,&mut irqs).unwrap();p.take_tx();o.notified(0,&mut irqs).unwrap();p.take_tx();p.clear();o.notified(0,&mut irqs).unwrap();
 assert_eq!(samples(&p),3,"owner entry, receive peek and idle writer each retain their fresh sample; unchanged metadata adds none");assert!(p.take_tx().is_empty());
}
#[test]fn peer_snapshot_trailing_entries_require_exact_replacement(){
 for mode in 0..4 {
  let(p,mut a,h)=pending(true);let mut old_r=retained();
  if mode==3 {old_r=[(None,0,false);N];old_r[0]=(Some(Address{node:0,port:0x70}),4,true);}
  let old=a.refresh_tftp_peer_snapshot(1,&[Some(h)],&old_r).unwrap();
  let mut next=old_r;let mut previous=old;let mut expected=old;
  let peer70=Some(Address{node:0,port:0x70});let peer72=Some(Address{node:0,port:0x72});
  let mut firmware=[None;N];firmware[0]=peer70;
  match mode {
   0=>{next[2]=(None,0,false);expected[3]=(None,0);previous=expected;firmware[1]=peer72;a.set_tftp_firmware_peers(1,firmware).unwrap();},
   1=>{next[2]=(None,0,false);expected[3]=(None,0);a.refresh_tftp_peer_snapshot(1,&[Some(h)],&next).unwrap();firmware[1]=peer72;},
   2=>{next[2].2=false;firmware[1]=peer72;},
   _=>{next=[(None,0,false);N];expected[1]=(None,0);},
  }
  p.clear();let actual=optional_refresh(&mut a,1,&[Some(h)],&next,&previous).unwrap();assert_eq!(actual,Some(expected),"shortened metadata must repair the installed or Owner tail, even for duplicate peers");assert_eq!(samples(&p),1);assert_eq!(a.test_peer_metadata(),(expected.map(|v|v.0),firmware));assert!(writes(&p.log()).is_empty());p.clear();assert_eq!(optional_refresh(&mut a,1,&[Some(h)],&next,&expected).unwrap(),None);assert!(p.log().is_empty());
 }
}

fn peer_snapshot_count_delta(a:&Adapter<Fake>,before:[u32;4])->[u32;4]{core::array::from_fn(|i|a.elf_sample_costs().unwrap().peer_snapshot[i]-before[i])}
#[test]fn peer_snapshot_bad_fallback_is_scoped_separately_from_refresh(){
 let(mut a,p,_)=crate::elf_receipt_fifo_cases::peer_snapshot_active_elf_fixture(false,4096);let empty=[(None,0);crate::qcom_glink_qmi::TFTP_OWNER_PEER_SLOTS];let r=[(None,0,false);crate::qcom_glink_qmi::TFTP_OWNER_PEER_SLOTS];a.refresh_tftp_peer_snapshot_if_changed(1,&[],&r,&empty).unwrap();let(_,_,foreign)=pending(true);p.clear();let before=a.elf_sample_costs().unwrap().peer_snapshot;
 assert_eq!(a.refresh_tftp_peer_snapshot_if_changed(1,&[Some(foreign)],&r,&empty),Err(Error::Session(crate::qcom_glink_qmi::Error::InvalidHandle)));assert_eq!(peer_snapshot_count_delta(&a,before),[1,0,0,1]);assert_eq!(p.log().iter().filter(|op|matches!(op,Op::Snapshot)).count(),1);
 p.clear();p.0.borrow_mut().fail=Some("snapshot");let before=a.elf_sample_costs().unwrap().peer_snapshot;assert_eq!(a.refresh_tftp_peer_snapshot_if_changed(1,&[Some(foreign)],&r,&empty),Err(Error::Access));assert_eq!(peer_snapshot_count_delta(&a,before),[1,0,0,1]);assert_eq!(p.log().iter().filter(|op|matches!(op,Op::Snapshot)).count(),1);p.clear();p.0.borrow_mut().fail=None;let frozen=a.elf_sample_costs().unwrap().clone();assert_eq!(a.refresh_tftp_peer_snapshot_if_changed(1,&[],&r,&empty),Err(Error::Quarantined));assert_eq!(a.elf_sample_costs(),Some(&frozen));assert!(p.log().is_empty());
 let(mut a,p,_)=crate::elf_receipt_fifo_cases::peer_snapshot_active_elf_fixture(false,4096);a.refresh_tftp_peer_snapshot_if_changed(1,&[],&r,&empty).unwrap();let mut changed=r;changed[0]=(Some(crate::qcom_qmi_router::Address{node:0,port:0x88}),4,false);p.clear();p.0.borrow_mut().fail=Some("snapshot");let before=a.elf_sample_costs().unwrap().peer_snapshot;assert_eq!(a.refresh_tftp_peer_snapshot_if_changed(1,&[],&changed,&empty),Err(Error::Access));assert_eq!(peer_snapshot_count_delta(&a,before),[1,0,1,0]);assert_eq!(p.log().iter().filter(|op|matches!(op,Op::Snapshot)).count(),1);
}
