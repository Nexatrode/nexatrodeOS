//! Existing prearm IO and writer gates; raw work has an independent window.
use super::*;
impl RuntimeDomain {
 pub(super) fn show_registry_validation_phases(&self,d:&Display,owner:&ModemOwner) {
  for row in 2..=28{d.replace_line(row,"");}/* METADATA_WORDS_BEGIN */
#[cfg(feature="sunfish-registry-metadata-words")]
d.replace_line(1,"REGISTRY METADATA WORDS");
#[cfg(not(feature="sunfish-registry-metadata-words"))]
/* METADATA_WORDS_END */
d.replace_line(1,"REGISTRY DOMAIN PHASES");

  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);
  let wire=|row,lane,v:&[u32]|{let mut fields=[(0,8);8];for(i,n)in v.iter().enumerate(){fields[i]=(*n,8);}d.wire_row(row,lane,&fields[..v.len()]);};
  let s=owner.service_registry_trace();let registry=owner.registry_window_trace();let prior=registry.predecessor;let fifo=prior.and(owner.registry_reply_fifo());let receipt=fifo.and_then(|f|f.completion);
  let pair=registry.target;let pair4=pair.filter(|p|p.older_transaction==3&&p.newer_transaction==4&&p.peer.node==0&&p.peer.port==9&&p.publication.is_none_or(|p|p.transaction==4));
  let p=pair4.and_then(|p|p.publication);let raw_io=owner.registry_prearm_io();let io=pair4.and(raw_io);let work=owner.registry_control_work();let calls=pair4.and(owner.registry_prearm_operations());let first=io.and_then(|i|i.delta(false));let arm=io.and_then(|i|i.delta(true));
  d.header_label(2,"ERROR IO WORK_FIN RX TX OMIT BAD");wire(2,2,&[self.error,u32::from(io.is_some()),work.map_or(u32::MAX,|w|u32::from(w.finished)),work.map_or(u32::MAX,|w|w.rx),work.map_or(u32::MAX,|w|w.tx),work.map_or(u32::MAX,|w|w.omitted),work.map_or(u32::MAX,|w|w.unparsed)]);
  d.header_label(3,"REG Q PUB TAIL VIS DONE AHEAD LOST");wire(3,2,&[age(prior.and_then(|p|p.queued_at)),age(prior.and_then(|p|p.published_at)),age(fifo.and_then(|f|f.peer_tail_at)),age(receipt.and_then(|b|b.first_visible)),age(prior.and_then(|p|p.done_at)),receipt.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),fifo.map_or(u32::MAX,|f|f.history_evictions)]);wire(3,3,&[age(receipt.and_then(|b|b.last_absent)),fifo.map_or(u32::MAX,|f|u32::from(f.finished))]);
  d.header_label(4,"TX4 RX Q P DONE / ELF RX Q P DONE");wire(4,2,&[age(s.txn4.and_then(|t|t.received)),age(s.txn4.and_then(|t|t.queued)),age(s.txn4.and_then(|t|t.published)),age(s.txn4.and_then(|t|t.done))]);wire(4,3,&[age(s.elf.and_then(|e|e.received)),age(s.elf.and_then(|e|e.queued)),age(s.elf.and_then(|e|e.published)),age(s.elf.and_then(|e|e.done))]);
  d.header_label(5,"PAIR OLD NEW NODE PORT F MATCH PUB");wire(5,2,&[pair.map_or(u32::MAX,|p|u32::from(p.older_transaction)),pair.map_or(u32::MAX,|p|u32::from(p.newer_transaction)),pair.map_or(u32::MAX,|p|p.peer.node),pair.map_or(u32::MAX,|p|p.peer.port),pair.map_or(u32::MAX,|p|u32::from(p.publication_frozen)),u32::from(pair4.is_some()),pair.and_then(|p|p.publication).map_or(u32::MAX,|p|u32::from(p.transaction))]);wire(5,3,&[work.map_or(u32::MAX,|w|w.peer.node),work.map_or(u32::MAX,|w|w.peer.port),age(work.and_then(|w|w.start)),age(work.and_then(|w|w.end)),work.map_or(u32::MAX,|w|u32::from(w.finished)),work.map_or(u32::MAX,|w|w.unknown_times),work.map_or(u32::MAX,|w|w.other_commands)]);
  d.header_label(6,"PREARM Q FIRST END ARM / CALLS0-3");wire(6,2,&[age(io.and_then(|i|i.queued_at)),age(io.and_then(|i|i.first_enter_at)),age(io.and_then(|i|i.first_end_at)),age(io.and_then(|i|i.arm_at))]);wire(6,3,&core::array::from_fn::<_,4,_>(|i|calls.map_or(u32::MAX,|c|c[i])));
  d.header_label(7,"Q_FIRST Q_ARM ST CUR RX CTRL US");wire(7,2,&core::array::from_fn::<_,4,_>(|i|span(first.map(|v|v[i]))));wire(7,3,&core::array::from_fn::<_,4,_>(|i|span(arm.map(|v|v[i]))));
  let phase=pair4.and(owner.registry_domain_costs()).filter(|_|io.and_then(|i|i.arm_at).is_some());
  let counted=calls.and_then(|c|c[..4].iter().try_fold(0u32,|a,b|a.checked_add(*b))).filter(|n|*n!=u32::MAX);
  let covered=phase.is_some_and(|p|counted==Some(p.operations));let valid=phase.filter(|p|p.valid()&&covered);
  d.header_label(8,"OPS BAD FLT FIN OK MATCH PRE BODY POST");wire(8,2,&[phase.map_or(u32::MAX,|p|p.operations),phase.map_or(u32::MAX,|p|u32::from(p.bad)),phase.map_or(u32::MAX,|p|u32::from(p.faults)),phase.map_or(u32::MAX,|p|u32::from(p.finished)),phase.map_or(u32::MAX,|_|u32::from(valid.is_some())),phase.map_or(u32::MAX,|_|u32::from(covered))]);wire(8,3,&core::array::from_fn::<_,3,_>(|i|span(valid.map(|p|p.spans[i]))));
  d.header_label(9,"FAULT ASID ROUTE REGS SETUP TABLE US");wire(9,2,&core::array::from_fn::<_,6,_>(|i|span(valid.map(|p|p.phases[i]))));
  let sums=valid.and_then(|p|{let phases=p.phases.into_iter().try_fold(0u64,u64::checked_add)?;let domain=p.spans[0].checked_add(p.spans[2])?;Some([phases,domain,domain.checked_sub(phases)?])});wire(9,3,&core::array::from_fn::<_,3,_>(|i|span(sums.map(|v|v[i]))));
  d.header_label(10,"RX QRTR KINDS0_7 OTHER UNKNOWN DATA");wire(10,2,&work.map_or([u32::MAX;8],|w|w.qrtr_rx.map(|n|if n==u16::MAX{u32::MAX}else{u32::from(n)})));wire(10,3,&[work.map_or(u32::MAX,|w|w.qrtr_rx_other),work.map_or(u32::MAX,|w|w.qrtr_rx_unknown),work.map_or(u32::MAX,|w|w.rx_commands[9])]);
  d.header_label(11,"IO CALLS0_3 DETAILED CALLS4_10");wire(11,2,&core::array::from_fn::<_,4,_>(|i|calls.map_or(u32::MAX,|c|c[i])));wire(11,3,&core::array::from_fn::<_,7,_>(|i|calls.map_or(u32::MAX,|c|c[4+i])));
  d.header_label(12,"US D CHCMD I LEN QT SRC DST K A B");
  for i in 0..40 {if let Some(h)=work.and_then(|w|w.headers[i]) {
   let q=h.qrtr.unwrap_or([u32::MAX;3]);let(src,dst,kind,a,b)=if let Some([node,port])=h.del_client{(node,port,3,u32::MAX,u32::MAX)}else if let Some(t)=h.tftp{(q[1],q[2],2,t[0],t[1])}else if let Some((flag,txn,msg))=h.qmi{(q[1],q[2],1,u32::from(flag),(u32::from(txn)<<16)|u32::from(msg))}else{(q[1],q[2],0,u32::MAX,u32::MAX)};
   d.wire_row(13+i/4,i%4,&[(age(h.at),8),(u32::from(h.tx),1),((u32::from(h.channel)<<16)|u32::from(h.command),8),(h.parameter,8),(u32::from(h.bytes),4),(q[0],8),(src,8),(dst,8),(kind,1),(a,8),(b,8)]);
  }}
  d.header_label(23,"RAW WORK RX COMMAND COUNTS0-15");let rx=work.map_or([u32::MAX;16],|w|w.rx_commands);wire(23,2,&rx[..8]);wire(23,3,&rx[8..]);
  d.header_label(24,"RAW WORK TX COMMAND COUNTS0-15");let tx=work.map_or([u32::MAX;16],|w|w.tx_commands);wire(24,2,&tx[..8]);wire(24,3,&tx[8..]);
  let pre=pair4.map(|p|p.prearm);let c=pre.and_then(|p|p.first_choice);d.header_label(25,"PRE FLAGS FIRST GATE N / CHOICE");wire(25,2,&[pre.map_or(u32::MAX,|p|p.queued_flags),pre.and_then(|p|p.first_flags).unwrap_or(u32::MAX),pre.and_then(|p|p.first_gate).map_or(u32::MAX,u32::from),pre.map_or(u32::MAX,|p|p.passes),age(pre.and_then(|p|p.first_pass_at)),age(pre.and_then(|p|p.own_done_at))]);wire(25,3,&[c.map_or(u32::MAX,|c|u32::from(c.command)),c.and_then(|c|c.transaction).map_or(u32::MAX,u32::from),c.map_or(u32::MAX,|c|c.parameter),c.map_or(u32::MAX,|c|u32::from(c.result))]);
  d.header_label(26,"RAW_IO SCOPED FIRST_OK ARM_OK WORK");wire(26,2,&[u32::from(raw_io.is_some()),u32::from(io.is_some()),u32::from(first.is_some()),u32::from(arm.is_some()),u32::from(work.is_some())]);wire(26,3,&s.elf.map_or([u32::MAX;6],|e|e.waits_by_reason));
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;d.header_label(27,"IPA PD WLAN WLFW LIVE ELF DONE");wire(27,2,&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let ipa=owner.linux_ipa_report();d.header_label(28,"IPA REG DRIVER COMMITS RESP PENDING");wire(28,2,&[ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
 }
}
