//! Read-only ruleset context, with immutable request/receipt joins.
use super::*;
/* ELF_BOUNDED_RESERVE_BEGIN */
#[cfg(feature="sunfish-elf-bounded-reserve")]
#[path="pixel_mpss_elf_bounded_reserve.rs"]
mod elf_bounded_reserve;
/* ELF_BOUNDED_RESERVE_END */
/* EFS_CLOSE_FIFO_BEGIN */
#[cfg(feature="sunfish-efs-close-fifo")]
#[path="pixel_mpss_efs_close_fifo.rs"]
mod efs_close_fifo;
/* EFS_CLOSE_FIFO_END */
/* ELF_ADMISSION_RECEIPTS_BEGIN */
#[cfg(feature="sunfish-elf-admission-receipts")]
#[path="pixel_mpss_elf_admission_receipts.rs"]
mod admission_receipts;
/* ELF_ADMISSION_RECEIPTS_END */
/* TX4_ELF_WRITER_BEGIN */
#[cfg(feature="sunfish-tx4-elf-writer")]
#[path="pixel_mpss_tx4_elf_writer.rs"]
mod tx4_elf_writer;
/* TX4_ELF_WRITER_END */
/* TX4_CONTROL_WORK_BEGIN */
#[cfg(feature="sunfish-tx4-control-work")]
#[path="pixel_mpss_tx4_control_work.rs"]
mod tx4_control_work;
/* TX4_CONTROL_WORK_END */
/* EFS_RECEIPT_COST_BEGIN */
#[cfg(feature="sunfish-efs-receipt-cost-window")]
#[path="pixel_mpss_efs_receipt_cost.rs"]
mod efs_receipt_cost;
/* EFS_RECEIPT_COST_END */
/* TX4_PREARM_OPS_BEGIN */
#[cfg(feature="sunfish-tx4-prearm-ops")]
#[path="pixel_mpss_tx4_prearm_ops.rs"]
mod tx4_prearm_ops;
/* TX4_PREARM_OPS_END */
/* TX4_PUBLICATION_WINDOW_BEGIN */
#[cfg(feature="sunfish-tx4-publication-window")]
#[path="pixel_mpss_tx4_publication_window.rs"]
mod tx4_publication_window;
/* TX4_PUBLICATION_WINDOW_END */
/* ELF_ADMISSION_LEDGER_BEGIN */
#[cfg(feature="sunfish-elf-admission-ledger")]
#[path="pixel_mpss_elf_admission_ledger.rs"]
mod admission_ledger;
/* ELF_ADMISSION_LEDGER_END */
/* EFS_PAIR_FIFO_BEGIN */
#[cfg(feature="sunfish-elf-release-fifo")]
#[path="pixel_mpss_elf_release_fifo.rs"]
mod elf_release_fifo;
/* EFS_PAIR_FIFO_END */
/* ELF_ADMISSION_POOL_BEGIN */
#[cfg(feature="sunfish-elf-admission-pool-panel")]
#[path="pixel_mpss_elf_admission_pool.rs"]
mod elf_admission_pool;
/* ELF_ADMISSION_POOL_END */
/* ELF_QUEUED_WRITER_BEGIN */
#[cfg(feature="sunfish-elf-queued-writer-panel")]
#[path="pixel_mpss_elf_queued_writer.rs"]
mod elf_queued_writer;
/* ELF_QUEUED_WRITER_END */
/* ELF_EARLY_SERVICE_BEGIN */
#[cfg(feature="sunfish-elf-early-service")]
#[path="pixel_mpss_elf_early_service.rs"]
mod elf_early_service;
/* ELF_EARLY_SERVICE_END */
/* ELF_FULL_RX_BEGIN */
#[cfg(feature="sunfish-elf-full-rx-turn")]
#[path="pixel_mpss_elf_full_rx.rs"]
mod elf_full_rx;
/* ELF_FULL_RX_END */
/* ELF_BOUNDARY_BEGIN */
#[cfg(feature="sunfish-elf-wlan-boundary")]
#[path="pixel_mpss_elf_wlan_boundary.rs"]
mod elf_wlan_boundary;
/* ELF_BOUNDARY_END */
/* SERVICE_INVENTORY_BEGIN */
#[cfg(feature="sunfish-startup-service-inventory")]
#[path="pixel_mpss_service_inventory.rs"]
mod service_inventory;
/* SERVICE_INVENTORY_END */
/* RULESET_RX_BEGIN */
#[cfg(feature="sunfish-ruleset-queued-rx")]
#[path="pixel_mpss_ruleset_queued_rx.rs"]
mod queued_rx;
/* RULESET_RX_END */
/* RULESET_QUEUED_BEGIN */
#[cfg(feature="sunfish-ruleset-queued-turn")]
#[path="pixel_mpss_ruleset_queued.rs"]
mod queued;
/* RULESET_QUEUED_END */
/* RULESET_SCHEDULE_BEGIN */
#[cfg(feature="sunfish-ruleset-reply-schedule")]
#[path="pixel_mpss_ruleset_schedule.rs"]
mod schedule;
/* RULESET_SCHEDULE_END */
/* RULESET_INGRESS_BEGIN */
#[cfg(feature="sunfish-ruleset-ingress-window")]
#[path="pixel_mpss_ruleset_ingress.rs"]
mod ingress;
/* RULESET_INGRESS_END */
impl RuntimeDomain {
 pub(super) fn show_ruleset_control_window(&self,d:&Display,owner:&ModemOwner){
/* ELF_BOUNDED_RESERVE_BEGIN */
  #[cfg(feature="sunfish-elf-bounded-reserve")]
  {self.show_elf_bounded_reserve(d,owner);return;}
/* ELF_BOUNDED_RESERVE_END */
/* EFS_CLOSE_FIFO_BEGIN */
  #[cfg(feature="sunfish-efs-close-fifo")]
  {self.show_efs_close_fifo(d,owner);return;}
/* EFS_CLOSE_FIFO_END */
/* ELF_ADMISSION_RECEIPTS_BEGIN */
  #[cfg(feature="sunfish-elf-admission-receipts")]
  {self.show_elf_admission_receipts(d,owner);return;}
/* ELF_ADMISSION_RECEIPTS_END */
/* TX4_ELF_WRITER_BEGIN */
  #[cfg(feature="sunfish-tx4-elf-writer")]
  {self.show_tx4_elf_writer(d,owner);return;}
/* TX4_ELF_WRITER_END */
/* TX4_CONTROL_WORK_BEGIN */
  #[cfg(feature="sunfish-tx4-control-work")]
  {self.show_tx4_control_work(d,owner);return;}
/* TX4_CONTROL_WORK_END */
/* EFS_RECEIPT_COST_BEGIN */
  #[cfg(feature="sunfish-efs-receipt-cost-window")]
  {self.show_efs_receipt_cost(d,owner);return;}
/* EFS_RECEIPT_COST_END */
/* TX4_PREARM_OPS_BEGIN */
  #[cfg(feature="sunfish-tx4-prearm-ops")]
  {self.show_tx4_prearm_ops(d,owner);return;}
/* TX4_PREARM_OPS_END */
/* TX4_PUBLICATION_WINDOW_BEGIN */
  #[cfg(feature="sunfish-tx4-publication-window")]
  {self.show_tx4_publication_window(d,owner);return;}
/* TX4_PUBLICATION_WINDOW_END */
/* ELF_ADMISSION_LEDGER_BEGIN */
  #[cfg(feature="sunfish-elf-admission-ledger")]
  {self.show_elf_admission_ledger(d,owner);return;}
/* ELF_ADMISSION_LEDGER_END */
/* EFS_PAIR_FIFO_BEGIN */
  #[cfg(feature="sunfish-elf-release-fifo")]
  {self.show_elf_release_fifo(d,owner);return;}
/* EFS_PAIR_FIFO_END */
/* ELF_ADMISSION_POOL_BEGIN */
  #[cfg(feature="sunfish-elf-admission-pool-panel")]
  {self.show_elf_admission_pool(d,owner);return;}
/* ELF_ADMISSION_POOL_END */
/* ELF_QUEUED_WRITER_BEGIN */
  #[cfg(feature="sunfish-elf-queued-writer-panel")]
  {self.show_elf_queued_writer(d,owner);return;}
/* ELF_QUEUED_WRITER_END */
/* ELF_EARLY_SERVICE_BEGIN */
  #[cfg(feature="sunfish-elf-early-service")]
  {self.show_elf_early_service(d,owner);return;}
/* ELF_EARLY_SERVICE_END */
/* ELF_FULL_RX_BEGIN */
  #[cfg(feature="sunfish-elf-full-rx-turn")]
  {self.show_elf_full_rx(d,owner);return;}
/* ELF_FULL_RX_END */
/* ELF_BOUNDARY_BEGIN */
  #[cfg(feature="sunfish-elf-wlan-boundary")]
  {self.show_elf_wlan_boundary(d,owner);return;}
/* ELF_BOUNDARY_END */
/* SERVICE_INVENTORY_BEGIN */
#[cfg(feature="sunfish-startup-service-inventory")]
  {self.show_startup_service_inventory(d,owner);return;}
/* SERVICE_INVENTORY_END */
/* RULESET_RX_BEGIN */
#[cfg(feature="sunfish-ruleset-queued-rx")]
  {self.show_ruleset_queued_rx(d,owner);return;}
/* RULESET_RX_END */
/* RULESET_QUEUED_BEGIN */
  #[cfg(feature="sunfish-ruleset-queued-turn")]
  {self.show_ruleset_queued(d,owner);return;}
/* RULESET_QUEUED_END */
/* RULESET_SCHEDULE_BEGIN */
  #[cfg(feature="sunfish-ruleset-reply-schedule")]
  {self.show_ruleset_schedule(d,owner);return;}
/* RULESET_SCHEDULE_END */
/* RULESET_INGRESS_BEGIN */
  #[cfg(feature="sunfish-ruleset-ingress-window")]
  {self.show_ruleset_ingress(d,owner);return;}
/* RULESET_INGRESS_END */
  for n in 2..=28{d.replace_line(n,"");}d.replace_line(1,"RULESET CONTROL WINDOW");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let t=owner.ruleset_control_trace();let early=owner.startup_prerequisites();
  row(2,"ERROR TOTAL OMIT RX TX FIN",&[self.error,t.total,t.omitted,t.rx,t.tx,u32::from(t.done_mask)]);
  for(n,index)in [1,6].iter().enumerate(){let r=early.reads[*index];let seq=r.and_then(|r|r.record_sequence());let q=t.requests[n].filter(|q|q.record.is_some()&&q.record==seq);let b=q.and_then(|q|q.bounds);let w=owner.ruleset_reply_fifo(n).filter(|w|Some(w.record)==seq);let f=w.map(|w|w.fifo);let c=f.and_then(|f|f.completion);
   row(3+n*2,if n==0{"R2 PEER SEQ LO HI INTENT REQ ABS VIS"}else{"R3 PEER SEQ LO HI INTENT REQ ABS VIS"},&[r.map_or(u32::MAX,|r|r.peer.port),seq.map_or(u32::MAX,|v|v as u32),seq.map_or(u32::MAX,|v|(v>>32)as u32),w.map_or(u32::MAX,|w|w.intent),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible))]);
   row(4+n*2,if n==0{"R2 ACCEPT PUB TAIL RXVIS DONE CLOSE"}else{"R3 ACCEPT PUB TAIL RXVIS DONE CLOSE"},&[age(r.and_then(|r|r.received)),age(r.and_then(|r|r.published)),age(f.and_then(|f|f.peer_tail_at)),age(c.and_then(|c|c.first_visible)),age(r.and_then(|r|r.done)),age(r.and_then(|r|r.close))]);
  }
  d.header_label(7,"US F CMD CH PARAM BYTES K A B TAG C D");
  for(index,h)in t.entries.iter().enumerate(){if let Some(h)=h{d.wire_row(index/4+8,index%4,&[(age(h.at),8),(u32::from(h.flags),1),(u32::from(h.command),4),(u32::from(h.channel),4),(h.parameter,8),(u32::from(h.bytes),4),(h.kind,2),(h.a,8),(h.b,8),(u32::from(h.tag),1),(h.c,8),(h.d,8)]);}}
  let clock=|index:usize,done:bool|age(early.reads[index].and_then(|r|if done{r.done}else{r.close}));
  row(24,"R1 DONE CLOSE EFS1 DONE CLOSE EFS2",&[clock(0,true),clock(0,false),clock(2,true),clock(2,false),clock(3,true),clock(3,false)]);
  let ipa=owner.linux_ipa_report();row(25,"IPA COMPLETE REG DRIVER PUB RESP PEND",&[u32::from(self.ipa_complete_seen),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
  let s=owner.service_registry_trace();let e=s.elf;let f=owner.elf_reply_fifo().map(|f|f.fifo);let c=f.and_then(|f|f.completion);let credit=s.elf_exchange.and_then(|e|e.host_credit);
  row(26,"ELF PUB TAIL VIS DONE MATCH CREDIT",&[age(e.and_then(|e|e.published)),age(f.and_then(|f|f.peer_tail_at)),age(c.and_then(|c|c.first_visible)),age(e.and_then(|e|e.done)),s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.qmi_matches_reference)),credit.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2))]);
  let o=owner.original_tftp_write_trace();let(writes,file,_)=self.server_check.mcfg_progress();row(27,"ORIG ACK DONE CLOSE RULE N MCFG W FILE",&[age(o.and_then(|w|w.ack.done_at)),age(o.and_then(|w|w.timing.first_close_at)),early.total[0],writes,file.map_or(u32::MAX,|v|v as u32),t.unparsed]);
  let q=self.wlan_query.snapshot(owner);row(28,"PD WLAN WLFW RULE OMIT FIN UNPARSED",&[q[1],owner.tftp_wire_counts()[2],q[7],early.omitted[0],u32::from(t.done_mask),t.unparsed]);
 }
}
