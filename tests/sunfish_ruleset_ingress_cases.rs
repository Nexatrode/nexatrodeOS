#[cfg(feature="sunfish-ruleset-ingress-window")]
#[test]
fn ruleset_ingress_actual_owner_counts_preceding_records_and_freezes_original_report(){
 let(p,mut o,mut i)=rf_owner(true);let mut s=qcom_tftp_server_check::ServerCheck::new();let first=rf_send(&p,&mut o,&mut i,&mut s,0x21);acknowledge_outgoing_glink(&p,&mut o,&mut i,&first);
 let id=mc_offer(&p,&mut o,&mut i);p.push(&control(13,0,0));p.push(&data(id,&owner_qrtr_packet(1,0x21,0x5000,false,RF_RULE)));o.revalidate().unwrap();o.notified(8,&mut i).unwrap();
 let q=o.ruleset_ingress_report(0).unwrap();assert!(q.bounds.unwrap().first_visible.is_some());assert!(q.work.unwrap().checks>0);assert!(q.work.unwrap().rx[4]>=1);assert_eq!(q.work.unwrap().missing,0);assert!(q.context.iter().flatten().any(|e|e.command==13));
 let bounds=q.bounds;let work=q.work;let accepted=q.accepted;
 o.service_tftp_server_check_step(&mut s,&mut i).unwrap();o.notified(8,&mut i).unwrap();let a=p.take_tx();let q=o.ruleset_ingress_report(0).unwrap();assert_eq!(q.record,o.startup_prerequisites().reads[1].unwrap().record_sequence());assert_eq!((q.bounds,q.work,q.accepted),(bounds,work,accepted));
 let b=rf_send(&p,&mut o,&mut i,&mut s,0x23);assert!(o.ruleset_ingress_report(1).unwrap().record.is_some());mc_close(&p,&mut o,&mut i,0x21);acknowledge_outgoing_glink(&p,&mut o,&mut i,&a);acknowledge_outgoing_glink(&p,&mut o,&mut i,&b);let q=o.ruleset_ingress_report(0).unwrap();assert_eq!((q.bounds,q.work,q.accepted),(bounds,work,accepted));assert_eq!(o.ruleset_control_trace().done_mask,3);
}
#[cfg(feature="sunfish-ruleset-ingress-window")]
#[test]
fn ruleset_ingress_clockless_owner_keeps_missing_time_and_valid_numeric_identity(){
 let(_,o,_,_,_)=rf_pending(false);for n in 0..2{let q=o.ruleset_ingress_report(n).unwrap();assert!(q.record.is_some());assert_eq!(q.bounds.unwrap().first_visible,None);assert_eq!(q.accepted,None);}
}

/* RULESET_SCHEDULE_TEST_BEGIN */
#[cfg(feature="sunfish-ruleset-reply-schedule")]
#[test]
fn ruleset_schedule_actual_owner_binds_original_turns_and_freezes_after_publish(){
 let(p,mut o,mut i,a,b)=rf_pending(true);
 for(n,index)in [1,6].iter().enumerate(){let q=o.ruleset_schedule(n).unwrap();assert_eq!(q.record,o.startup_prerequisites().reads[*index].unwrap().record_sequence());assert!(q.passes>0&&q.ready>0);assert_eq!(q.commands[5],1);assert!(q.turns.iter().flatten().any(|t|t.flags&2048!=0&&t.result==1));assert_eq!(q.incomplete,0);}
 let a0=format!("{:?}",o.ruleset_schedule(0));let a1=format!("{:?}",o.ruleset_schedule(1));acknowledge_outgoing_glink(&p,&mut o,&mut i,&a);acknowledge_outgoing_glink(&p,&mut o,&mut i,&b);assert_eq!(format!("{:?}",o.ruleset_schedule(0)),a0);assert_eq!(format!("{:?}",o.ruleset_schedule(1)),a1);
}
#[cfg(feature="sunfish-ruleset-reply-schedule")]
#[test]
fn ruleset_schedule_uncertain_write_is_never_counted_as_exact_commit(){
 let(p,mut o,mut i)=rf_owner(false);let mut s=qcom_tftp_server_check::ServerCheck::new();let first=rf_send(&p,&mut o,&mut i,&mut s,0x21);acknowledge_outgoing_glink(&p,&mut o,&mut i,&first);
 mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);o.service_tftp_server_check_step(&mut s,&mut i).unwrap();let before=o.ruleset_schedule(0).map_or([0;6],|q|q.commands);p.0.borrow_mut().fail_after_store=true;assert!(o.notified(8,&mut i).is_err());let q=o.ruleset_schedule(0).unwrap();assert_eq!(q.commands,before);assert_eq!(q.commands[5],0);assert_eq!(q.results[2],1);assert!(q.first.is_none());assert_eq!(o.startup_prerequisites().reads[1].unwrap().flags&16,0);
}

#[cfg(feature="sunfish-ruleset-reply-schedule")]
#[test]
fn ruleset_schedule_flow_wait_remains_until_real_predecessor_return(){
 let(p,mut o,mut i)=rf_owner(true);let mut server=qcom_tftp_server_check::ServerCheck::new();let first=rf_send(&p,&mut o,&mut i,&mut server,0x21);
 mc_input(&p,&mut o,&mut i,0x21,0x5000,RF_RULE);o.service_tftp_server_check_step(&mut server,&mut i).unwrap();let r=o.startup_prerequisites().reads[1].unwrap();assert!(r.dispatched.is_some());assert!(r.queued.is_none()&&r.waits[0]>0);assert_eq!(r.flags&16,0);
 acknowledge_outgoing_glink(&p,&mut o,&mut i,&first);o.service_tftp_server_check_step(&mut server,&mut i).unwrap();o.notified(8,&mut i).unwrap();let r=o.startup_prerequisites().reads[1].unwrap();assert!(r.record_sequence().is_some()&&r.published.is_some());let q=o.ruleset_schedule(0).unwrap();assert!(q.matches_read(&r));assert_eq!(q.commands[5],1);assert!(o.error().is_none());
}
/* RULESET_SCHEDULE_TEST_END */
