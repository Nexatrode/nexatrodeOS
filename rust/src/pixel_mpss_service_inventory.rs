//! Read-only current service membership and retained startup outcomes.
use super::*;
const _:()=assert!(personal_os_rust_server::qcom_qrtr_control::MAX_SERVERS==64);
impl RuntimeDomain{
 pub(super) fn show_startup_service_inventory(&self,d:&Display,owner:&ModemOwner){
  for n in 2..=28{d.replace_line(n,"");}d.replace_line(1,"MODEM SERVICE INVENTORY");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let s=owner.service_registry_trace();let e=s.elf;let exchange=s.elf_exchange;let q=self.wlan_query.snapshot(owner);let ef=owner.elf_reply_fifo();let early=owner.startup_prerequisites();let o=owner.original_tftp_write_trace();
  row(2,"ERROR IPA PD WLAN WLFW QUERY",&[self.error,u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],q[0]]);
  row(3,"ELF RX Q PUB READ CORE OWNER",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(ef.and_then(|f|f.fifo.peer_tail_at)),age(ef.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
  row(4,"ORIG ACK EFS1 DONE CLOSE EFS2 DONE CLOSE R1",&[age(o.and_then(|w|w.ack.done_at)),age(early.reads[2].and_then(|r|r.done)),age(early.reads[2].and_then(|r|r.close)),age(early.reads[3].and_then(|r|r.done)),age(early.reads[3].and_then(|r|r.close)),age(early.reads[0].and_then(|r|r.done))]);
  row(5,"R2 PUB READ R3 PUB READ RULE N RECEIPTS",&[age(early.reads[1].and_then(|r|r.published)),age(owner.ruleset_reply_fifo(0).and_then(|f|f.fifo.peer_tail_at)),age(early.reads[6].and_then(|r|r.published)),age(owner.ruleset_reply_fifo(1).and_then(|f|f.fifo.peer_tail_at)),early.total[0],u32::from(owner.ruleset_control_trace().done_mask)]);
  row(6,"LOC REQ QUEUED QNAMES DNAMES AVS OTHER",&[s.requests,s.replies_queued,s.queued_names,s.completed_names,s.avs_audio_queries,s.name_counts[6]]);
  row(7,"LOC COUNTS SERV GPS ELF WLAN PDR DUMP",&s.name_counts[..6]);
  let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;let ipa=owner.linux_ipa_report();
  row(8,"LOC LAST OFFSET DOMAINS LIVE DRIVER PENDING",&[s.last_name_code,s.last_domain_offset,s.last_total_domains,live,ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
  d.header_label(9,"SLOT SERVICE INSTANCE NODE PORT - CURRENT");
  for i in 0..64{let r=owner.remote_server(i);d.wire_row(10+i/4,i%4,&[(i as u32,2),(r.map_or(u32::MAX,|r|r.service),8),(r.map_or(u32::MAX,|r|r.instance),8),(r.map_or(u32::MAX,|r|r.address.node),8),(r.map_or(u32::MAX,|r|r.address.port),8)]);}
  let post=exchange.and_then(|e|e.first_tftp_request);let path=post.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7});let reads=owner.read_sequence();let(_,file,_)=self.server_check.mcfg_progress();
  row(26,"POST PATH OP PEER BYTES READMASK FILE",&[path,post.map_or(u32::MAX,|p|u32::from(p.opcode)),post.map_or(u32::MAX,|p|p.source_port),post.map_or(u32::MAX,|p|p.body_bytes),(reads.total.min(65535)<<16)|reads.kinds.min(65535),file.map_or(u32::MAX,|n|n as u32)]);
  d.header_label(27,"POST ELF META SOURCE DEST - MATCH CREDIT");
  if let Some(e)=exchange{for(i,h)in e.following.into_iter().enumerate(){let v=h.map_or([u32::MAX;3],|h|[h.meta,h.source_port,h.destination_port]);d.wire_row(28,i,&[(v[0],8),(v[1],8),(v[2],8),(u32::from(e.qmi_matches_reference),1),(e.host_credit.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2)),8)]);}}
 }
}
