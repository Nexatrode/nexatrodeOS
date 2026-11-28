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
