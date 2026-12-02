//! Existing retained scalar captures only; raw TFTP IDs are not acceptance.
use super::*;
impl RuntimeDomain {
 pub(super) fn show_skip_elf_startup(&self,d:&Display,owner:&ModemOwner) {
  self.show_elf_peer_snapshot(d,owner);
  d.replace_line(1,"SKIP ELF STARTUP");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let wire=|row,lane,values:&[u32]| {let mut fields=[(0,8);9];for(i,value)in values.iter().enumerate(){fields[i]=(*value,8);}d.wire_row(row,lane,&fields[..values.len()]);};
  let service=owner.service_registry_trace();let elf=service.elf;
  let registry=owner.registry_window_trace();let first=registry.predecessor;
  let fifo=first.and(owner.registry_reply_fifo());let receipt=fifo.and_then(|f|f.completion);
  let first_pub=first.and_then(|p|p.publication);
  d.header_label(5,"FIRST REG Q P TAIL VIS DONE AHEAD");
  wire(5,2,&[age(first.and_then(|p|p.queued_at)),age(first.and_then(|p|p.published_at)),age(fifo.and_then(|f|f.peer_tail_at)),age(receipt.and_then(|r|r.first_visible)),age(first.and_then(|p|p.done_at)),receipt.and_then(|r|r.bytes_ahead).unwrap_or(u32::MAX)]);
  wire(5,3,&[first_pub.map_or(u32::MAX,|p|u32::from(p.transaction)),u32::from(first_pub.is_some_and(|p|p.transaction==3)),first.map_or(u32::MAX,|p|u32::from(p.publication_frozen)),first_pub.map_or(u32::MAX,|p|p.calls),first_pub.map_or(u32::MAX,|p|p.mask)]);
  let pair=registry.target;
  let pair4=pair.filter(|p|p.older_transaction==3&&p.newer_transaction==4&&p.peer.node==0&&p.peer.port==9&&p.publication.is_none_or(|v|v.transaction==4));
  let pub4=pair4.and_then(|p|p.publication);
  d.header_label(6,"FIRST SVC4 RX Q P DONE / PAIR SCOPE");
  wire(6,2,&[age(service.txn4.and_then(|t|t.received)),age(service.txn4.and_then(|t|t.queued)),age(service.txn4.and_then(|t|t.published)),age(service.txn4.and_then(|t|t.done)),service.txn4.map_or(u32::MAX,|t|t.elf_waits)]);
  wire(6,3,&[pair.map_or(u32::MAX,|p|u32::from(p.older_transaction)),pair.map_or(u32::MAX,|p|u32::from(p.newer_transaction)),pair.map_or(u32::MAX,|p|p.peer.node),pair.map_or(u32::MAX,|p|p.peer.port),pair.map_or(u32::MAX,|p|u32::from(p.publication_frozen)),u32::from(pair4.is_some()),pair.and_then(|p|p.publication).map_or(u32::MAX,|p|u32::from(p.transaction))]);
  d.header_label(7,"PAIR4 Q P OLD DONE / ELF DISPATCH");
  wire(7,2,&[age(pair4.and_then(|p|p.queued_at)),age(pair4.and_then(|p|p.newer_published_at)),age(pair4.and_then(|p|p.older_done_at)),pub4.map_or(u32::MAX,|p|p.calls),pub4.map_or(u32::MAX,|p|p.mask)]);
  wire(7,3,&[age(elf.and_then(|e|e.dispatch.receive_pass_end)),age(elf.and_then(|e|e.dispatch.registry_entered)),age(elf.and_then(|e|e.dispatch.selected))]);
  let publication=owner.elf_window_trace().and_then(|w|w.writer.publication);
  d.header_label(8,"ELF WAIT0-5 / PUB CALL MASK TX BYTES");
  wire(8,2,&elf.map_or([u32::MAX;6],|e|e.waits_by_reason));
  wire(8,3,&[publication.map_or(u32::MAX,|p|p.calls),publication.map_or(u32::MAX,|p|p.mask),publication.map_or(u32::MAX,|p|u32::from(p.transaction)),publication.map_or(u32::MAX,|p|u32::from(p.bytes))]);
  d.header_label(9,"SERVICE N Q QUEUED DONE / NAME COUNTS");
  wire(9,2,&[service.requests,service.replies_queued,service.queued_names,service.completed_names]);wire(9,3,&service.name_counts);
  let rx=owner.elf_receive_work();let tx=owner.elf_transmit_work();
  let rx_count=rx.map(|w|w.records.iter().flatten().filter(|r|r.header.is_some_and(|h|h.tftp.is_some())).count()as u32);
  let tx_count=tx.map(|w|w.records.iter().flatten().filter(|r|r.header.is_some_and(|h|h.tftp.is_some())).count()as u32);
  d.header_label(10,"POST PUB TFTP RX TX RXOM TXOM VIEWOM");
  wire(10,2,&[rx_count.unwrap_or(u32::MAX),tx_count.unwrap_or(u32::MAX),rx.map_or(u32::MAX,|w|w.omitted),tx.map_or(u32::MAX,|w|w.omitted),rx_count.zip(tx_count).map_or(u32::MAX,|(a,b)|(a+b).saturating_sub(8))]);
  d.header_label(11,"D ORD SAMPLESTART_US I SRC DST OP AUX N");
  for row in 12..=13 {d.replace_line(row,"");}
  let mut shown=0usize;
  let mut emit=|direction,ordinal,time,intent,ports:Option<[u32;3]>,tftp:[u32;2],bytes| {
   if shown<8 {wire(12+shown/4,shown%4,&[direction,ordinal,time,intent,ports.map_or(u32::MAX,|p|p[1]),ports.map_or(u32::MAX,|p|p[2]),tftp[0],tftp[1],bytes]);shown+=1;}
  };
  for record in rx.into_iter().flat_map(|w|w.records.iter().flatten()) {
   if let Some(h)=record.header && let Some(tftp)=h.tftp {emit(0,record.ordinal,age(h.at),h.parameter,h.qrtr,tftp,record.size);}
  }
  for record in tx.into_iter().flat_map(|w|w.records.iter().flatten()) {
   if let Some(h)=record.header && let Some(tftp)=h.tftp {emit(1,record.ordinal,age(h.at),h.parameter,h.qrtr,tftp,record.size);}
  }
 }
}
