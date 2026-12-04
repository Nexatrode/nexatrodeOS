//! Reused exact TX4 history beside per-request measured storage-gap work.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_storage_gap_tx4(&self,d:&Display,owner:&ModemOwner){
/* STORAGE_BEGIN_BEGIN */
  #[cfg(feature="sunfish-storage-begin-paint")]
  d.replace_line(1,"STORAGE BEGIN DEFER");
  #[cfg(not(feature="sunfish-storage-begin-paint"))]
/* STORAGE_BEGIN_END */
/* STORAGE_PAINT_BEGIN */
  #[cfg(feature="sunfish-storage-defer-paint")]
  d.replace_line(1,"STORAGE PAINT DEFER");
  #[cfg(not(feature="sunfish-storage-defer-paint"))]
/* STORAGE_PAINT_END */
  d.replace_line(1,"STORAGE GAP AND TX4");let age=|t|self.time_from_us(Some(self.runtime_started),t);let us=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut a=[(0,8);6];for(i,v)in v.iter().enumerate(){a[i]=(*v,8);}d.header_row(n,true,&a[..v.len()]);};
  let t=owner.storage_startup_trace();let mut matches=t.records.iter().flatten().filter(|r|r.message==3&&r.partition.map(|p|p as u32)==Some(0)&&r.file==Some(0)&&r.direction==Some(false)&&r.vectors==1&&r.stored_vectors==1&&r.omitted_vectors==0&&t.vectors.iter().flatten().any(|v|v.request==r.ordinal&&v.index==0&&v.sector==2&&v.sectors==4094&&v.physical==0xfde01400));
  let first=matches.next();let count=u32::from(first.is_some())+matches.count()as u32;let target=first.filter(|_|count==1);let c=target.and_then(|r|r.costs);let native=c.and_then(|c|c.native());let g=target.and_then(|r|r.gap);let delta=g.filter(|g|c.is_some_and(|c|c.steps==g.steps)).and_then(|g|g.delta());
  row(2,"ERR DETAIL REQS OMIT VECTORS OMIT",&[self.error,self.detail,t.total,t.omitted,t.vector_total,t.vector_omitted]);
  row(3,"MATCH REQ NODE PORT TXN FLAGS",&[count,target.map_or(u32::MAX,|r|r.ordinal),target.map_or(u32::MAX,|r|r.node),target.map_or(u32::MAX,|r|r.port),target.map_or(u32::MAX,|r|u32::from(r.transaction)),target.map_or(u32::MAX,|r|r.flags)]);
  row(4,"STORAGE FIRST LAST WINDOW STEP GAP",&[age(c.and_then(|c|c.first)),age(c.and_then(|c|c.last)),us(c.and_then(|c|c.window())),us(c.and_then(|c|c.ticks)),us(c.and_then(|c|c.gap()))]);
  row(5,"BETWEEN US ROUTER REG IPA TFTP PAINT",&core::array::from_fn::<_,5,_>(|i|us(delta.and_then(|d|d.ticks[i]))));
  row(6,"BETWEEN N ROUTER REG IPA TFTP PAINT",&core::array::from_fn::<_,5,_>(|i|delta.map_or(u32::MAX,|d|d.calls[i])));
  row(7,"SUM RESID GAP_STEPS NATIVE_UNK GAP_UNK VALID",&[us(delta.and_then(|d|d.sum())),us(delta.and_then(|d|d.residual(c.and_then(|c|c.gap())))),g.map_or(u32::MAX,|g|g.steps),native.map_or(u32::MAX,|n|n.unknown),delta.map_or(u32::MAX,|d|d.unknown_mask()),u32::from(delta.is_some())]);
  row(8,"OBS_US COPY_US BYTES_LO HI CHUNKS_LO HI",&[us(native.and_then(|n|n.duration(0))),us(native.and_then(|n|n.duration(2))),native.map_or(u32::MAX,|n|n.completed[2]as u32),native.map_or(u32::MAX,|n|(n.completed[2]>>32)as u32),target.map_or(u32::MAX,|r|r.chunks as u32),target.map_or(u32::MAX,|r|(r.chunks>>32)as u32)]);
  let s=owner.service_registry_trace();let e=s.elf;let tx=s.txn4;
  row(9,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
  row(10,"RAW TX4 RX QUEUE PUB DONE",&[age(tx.and_then(|t|t.received)),age(tx.and_then(|t|t.queued)),age(tx.and_then(|t|t.published)),age(tx.and_then(|t|t.done))]);
  let pair=owner.registry_window_trace().target.filter(|p|p.older_transaction==3&&p.newer_transaction==4&&p.peer.node==0&&p.peer.port==9&&p.publication.is_none_or(|v|v.transaction==4));let publication=pair.and_then(|p|p.publication);let prearm=pair.map(|p|p.prearm);let io=pair.and(owner.registry_prearm_io());let choice=prearm.and_then(|p|p.first_choice);let w=owner.registry_control_work();
  row(11,"WORK NODE PORT START END FIN KEPT",&[w.map_or(u32::MAX,|w|w.peer.node),w.map_or(u32::MAX,|w|w.peer.port),age(w.and_then(|w|w.start)),age(w.and_then(|w|w.end)),w.map_or(u32::MAX,|w|u32::from(w.finished)),w.map_or(u32::MAX,|w|w.headers.iter().flatten().count()as u32)]);
  row(12,"PREARM QUEUE ADAPT CORE END ARM PASSES",&[age(io.and_then(|i|i.queued_at)),age(io.and_then(|i|i.first_enter_at)),age(prearm.and_then(|p|p.first_pass_at)),age(io.and_then(|i|i.first_end_at)),age(io.and_then(|i|i.arm_at)),prearm.map_or(u32::MAX,|p|p.passes)]);
  row(13,"WORK OMIT UNPARSED NOCLK RX TX PAIR",&[w.map_or(u32::MAX,|w|w.omitted),w.map_or(u32::MAX,|w|w.unparsed),w.map_or(u32::MAX,|w|w.unknown_times),w.map_or(u32::MAX,|w|w.rx),w.map_or(u32::MAX,|w|w.tx),u32::from(pair.is_some())]);
  d.header_label(14,"PRI0-7 GR0-5 GR6-B CALL MASK FLAGS GATE CHOICE PARAM RES");
  d.wire_row(15,0,&publication.map_or([(u32::MAX,8);8],|p|p.turn_gates.map(|v|(v,8))));
  let gates=publication.map_or([u32::MAX;12],|p|p.grant_gates);for i in 0..2{let a=core::array::from_fn::<_,6,_>(|j|(gates[i*6+j],8));d.wire_row(15,1+i,&a);}
  d.wire_row(15,3,&[publication.map_or(u32::MAX,|p|p.calls),publication.map_or(u32::MAX,|p|p.mask),prearm.map_or(u32::MAX,|p|p.queued_flags),prearm.and_then(|p|p.first_flags).unwrap_or(u32::MAX),prearm.and_then(|p|p.first_gate).map_or(u32::MAX,u32::from),choice.map_or(u32::MAX,|c|(u32::from(c.transaction.unwrap_or(u16::MAX))<<16)|u32::from(c.command)),choice.map_or(u32::MAX,|c|c.parameter),choice.map_or(u32::MAX,|c|u32::from(c.result)),publication.map_or(u32::MAX,|p|p.ack.blocked)].map(|v|(v,8)));
  d.header_label(16,"US D CMD CH PARAM LEN QT ENV_SRC DST TAG A B");
  for i in 0..40{let h=w.and_then(|w|w.headers[i]);let[kind,source,destination]=h.and_then(|h|h.qrtr).unwrap_or([u32::MAX;3]);let(tag,a,b)=h.map_or((0xF,u32::MAX,u32::MAX),|h|if kind==6{let[a,b]=h.del_client.unwrap_or([u32::MAX;2]);(0xD,a,b)}else if let Some([a,b])=h.tftp{(0xA,a,b)}else if let Some([a,b])=h.del_client{(0xD,a,b)}else if let Some((flag,txn,msg))=h.qmi{(u32::from(flag),u32::from(txn),u32::from(msg))}else{(0xF,u32::MAX,u32::MAX)});
   d.wire_row(17+i/4,i%4,&[(age(h.and_then(|h|h.at)),8),(h.map_or(u32::MAX,|h|u32::from(h.tx)),1),(h.map_or(u32::MAX,|h|u32::from(h.command)),4),(h.map_or(u32::MAX,|h|u32::from(h.channel)),4),(h.map_or(u32::MAX,|h|h.parameter),8),(h.map_or(u32::MAX,|h|u32::from(h.bytes)),4),(kind,8),(source,8),(destination,8),(tag,1),(a,8),(b,8)]);
  }
  let report=owner.linux_ipa_report();let flags=report.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)));let q=self.wlan_query.snapshot(owner);let credit=s.elf_exchange.and_then(|e|e.host_credit);
  row(27,"IPA_FLAGS PENDING FAIL WLAN WLFW CREDIT_DONE",&[flags.unwrap_or(u32::MAX),report.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from),report.map_or(u32::MAX,|r|u32::from(r.failed)),owner.tftp_wire_counts()[2],q[7],credit.map_or(u32::MAX,|c|u32::from(c.completed))]);
  let p=s.elf_exchange.and_then(|e|e.first_tftp_request);row(28,"ORIG_ACK_DONE POST_PATH OP PEER BYTES PD",&[age(owner.original_tftp_write_trace().and_then(|w|w.ack.done_at)),p.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7}),p.map_or(u32::MAX,|p|u32::from(p.opcode)),p.map_or(u32::MAX,|p|p.source_port),p.map_or(u32::MAX,|p|p.body_bytes),q[1]]);
 }
}
