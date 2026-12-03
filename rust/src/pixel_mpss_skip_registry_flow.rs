//! Retained accepted-RX/committed-TX scalars; no new observations or policy.
use super::*;
impl RuntimeDomain {
 pub(super) fn show_skip_registry_flow(&self,d:&Display,owner:&ModemOwner) {
  for row in 2..=28 {d.replace_line(row,"");}d.replace_line(1,"REGISTRY STARTUP FLOW");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let wire=|row,lane,v:&[u32]|{let mut fields=[(0,8);8];for(i,n)in v.iter().enumerate(){fields[i]=(*n,8);}d.wire_row(row,lane,&fields[..v.len()]);};
  let trace=owner.registry_wire_headers();let registry=owner.registry_window_trace();let prior=registry.predecessor;
  let fifo=prior.and(owner.registry_reply_fifo());let receipt=fifo.and_then(|f|f.completion);let pub3=prior.and_then(|p|p.publication);
  d.header_label(2,"ERROR FIN OMIT UNPARSED N TFTP RX TX");
  wire(2,2,&[self.error,trace.map_or(u32::MAX,|t|u32::from(t.finished)),trace.map_or(u32::MAX,|t|t.omitted),trace.map_or(u32::MAX,|t|t.unparsed),trace.map_or(u32::MAX,|t|t.headers.iter().flatten().count()as u32),trace.map_or(u32::MAX,|t|t.headers.iter().flatten().filter(|h|!h.tx&&h.tftp.is_some()).count()as u32),trace.map_or(u32::MAX,|t|t.headers.iter().flatten().filter(|h|h.tx&&h.tftp.is_some()).count()as u32)]);
  wire(2,3,&[pub3.map_or(u32::MAX,|p|u32::from(p.transaction)),u32::from(pub3.is_some_and(|p|p.transaction==3)),prior.map_or(u32::MAX,|p|u32::from(p.publication_frozen))]);
  d.header_label(3,"REG Q PUB TAIL VIS DONE AHEAD EVICT");
  wire(3,2,&[age(prior.and_then(|p|p.queued_at)),age(prior.and_then(|p|p.published_at)),age(fifo.and_then(|f|f.peer_tail_at)),age(receipt.and_then(|b|b.first_visible)),age(prior.and_then(|p|p.done_at)),receipt.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),fifo.map_or(u32::MAX,|f|f.history_evictions)]);
  wire(3,3,&[age(receipt.and_then(|b|b.last_absent)),fifo.map_or(u32::MAX,|f|u32::from(f.finished))]);
  let s=owner.service_registry_trace();let pair=registry.target;
  let pair4=pair.filter(|p|p.older_transaction==3&&p.newer_transaction==4&&p.peer.node==0&&p.peer.port==9&&p.publication.is_none_or(|p|p.transaction==4));let pub4=pair4.and_then(|p|p.publication);
  d.header_label(4,"TX4 RX Q P DONE / RAW PAIR SCOPE");
  wire(4,2,&[age(s.txn4.and_then(|t|t.received)),age(s.txn4.and_then(|t|t.queued)),age(s.txn4.and_then(|t|t.published)),age(s.txn4.and_then(|t|t.done)),s.txn4.map_or(u32::MAX,|t|t.elf_waits)]);
  wire(4,3,&[pair.map_or(u32::MAX,|p|u32::from(p.older_transaction)),pair.map_or(u32::MAX,|p|u32::from(p.newer_transaction)),pair.map_or(u32::MAX,|p|p.peer.node),pair.map_or(u32::MAX,|p|p.peer.port),pair.map_or(u32::MAX,|p|u32::from(p.publication_frozen)),u32::from(pair4.is_some()),pair.and_then(|p|p.publication).map_or(u32::MAX,|p|u32::from(p.transaction))]);
  d.header_label(5,"PAIR Q P OLD DONE CALL MASK / ELF");
  wire(5,2,&[age(pair4.and_then(|p|p.queued_at)),age(pair4.and_then(|p|p.newer_published_at)),age(pair4.and_then(|p|p.older_done_at)),pub4.map_or(u32::MAX,|p|p.calls),pub4.map_or(u32::MAX,|p|p.mask)]);
  wire(5,3,&[age(s.elf.and_then(|e|e.received)),age(s.elf.and_then(|e|e.queued)),age(s.elf.and_then(|e|e.published)),age(s.elf.and_then(|e|e.done))]);
  d.header_label(6,"ELF WAIT0-5 / TRACE PRESENT COMPLETE");wire(6,2,&s.elf.map_or([u32::MAX;6],|e|e.waits_by_reason));wire(6,3,&[u32::from(trace.is_some()),trace.map_or(u32::MAX,|t|u32::from(t.completion.is_some()))]);
  d.header_label(7,"US D CHCMD I LEN QT SRC DST K A B");
  if let Some(t)=trace {
   for (i,h) in t.headers.into_iter().chain([t.completion]).enumerate() {if let Some(h)=h {
    let q=h.qrtr.unwrap_or([u32::MAX;3]);
    let(src,dst,kind,a,b)=if let Some([node,port])=h.del_client {(node,port,3,u32::MAX,u32::MAX)}else if let Some(t)=h.tftp {(q[1],q[2],2,t[0],t[1])}else if let Some((flag,txn,msg))=h.qmi {(q[1],q[2],1,u32::from(flag),(u32::from(txn)<<16)|u32::from(msg))}else{(q[1],q[2],0,u32::MAX,u32::MAX)};
    d.wire_row(8+i/4,i%4,&[(age(h.at),8),(u32::from(h.tx),1),((u32::from(h.channel)<<16)|u32::from(h.command),8),(h.parameter,8),(u32::from(h.bytes),4),(q[0],8),(src,8),(dst,8),(kind,1),(a,8),(b,8)]);
   }}
  }
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;
  d.header_label(28,"IPA PD WLAN WLFW LIVE ELF DONE");wire(28,2,&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
 }
}
