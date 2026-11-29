//! Exact queue-to-publication transport work, with the original checks intact.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_tx4_control_work(&self,d:&Display,owner:&ModemOwner){
  for n in 2..=28{d.replace_line(n,"");}d.replace_line(1,"TX4 RECEIVE CONTROL WORK");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let s=owner.service_registry_trace();let t=s.txn4;let e=s.elf;let w=owner.registry_control_work();let history=owner.registry_window_trace();let pair=history.target.filter(|p|p.older_transaction==3&&p.newer_transaction==4);let p=pair.and_then(|p|p.publication).filter(|p|p.transaction==4);let io=pair.and(owner.registry_prearm_io());let counts=pair.and(owner.registry_prearm_operations());let ops=counts.and(io.and_then(|i|i.operation_delta()));
  row(2,"ERROR NODE PORT START END FIN",&[self.error,w.map_or(u32::MAX,|w|w.peer.node),w.map_or(u32::MAX,|w|w.peer.port),age(w.and_then(|w|w.start)),age(w.and_then(|w|w.end)),w.map_or(0,|w|u32::from(w.finished))]);
  row(3,"TX4 RX Q PUB DONE ELF RX Q",&[age(t.and_then(|t|t.received)),age(t.and_then(|t|t.queued)),age(t.and_then(|t|t.published)),age(t.and_then(|t|t.done)),age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued))]);
  row(4,"PREARM IO N PASSES ARM TX4_CALLS MASK",&[span(io.and_then(|i|i.total(true))),counts.and_then(|c|c[..4].iter().try_fold(0u32,|a,b|a.checked_add(*b))).unwrap_or(u32::MAX),pair.map_or(u32::MAX,|p|p.prearm.passes),age(io.and_then(|i|i.arm_at)),p.map_or(u32::MAX,|p|p.calls),p.map_or(u32::MAX,|p|p.mask)]);
  row(5,"WORK RX TX KEPT OMIT UNPARSED NO_CLOCK",&[w.map_or(0,|w|w.rx),w.map_or(0,|w|w.tx),w.map_or(0,|w|w.headers.iter().flatten().count()as u32),w.map_or(0,|w|w.omitted),w.map_or(0,|w|w.unparsed),w.map_or(0,|w|w.unknown_times)]);
  let a=p.map_or([u32::MAX;8],|p|p.turn_gates);let g=p.map_or([u32::MAX;12],|p|p.grant_gates);
  row(6,"PRIORITY 0 1 2 3 4 5",&a[..6]);row(7,"PRIORITY 6 7 GRANT 0 1 2 3",&[a[6],a[7],g[0],g[1],g[2],g[3]]);row(8,"GRANT 4 5 6 7 8 9",&g[4..10]);row(9,"GRANT A B ACK_SENT BLOCK DONE_AHEAD ADS",&[g[10],g[11],p.map_or(u32::MAX,|p|p.ack.sent),p.map_or(u32::MAX,|p|p.ack.blocked),p.map_or(u32::MAX,|p|p.ack.done_ahead),p.map_or(u32::MAX,|p|p.ack.ads_ahead)]);
  let packed=|i:usize|w.map_or(u32::MAX,|w|(w.rx_commands[i].min(0xffff)<<16)|w.tx_commands[i].min(0xffff));
  row(10,"RXHI TXLO COMMAND 0 1 2 3 4 5",&[packed(0),packed(1),packed(2),packed(3),packed(4),packed(5)]);
  row(11,"RXHI TXLO COMMAND 6 7 8 9 A B",&[packed(6),packed(7),packed(8),packed(9),packed(10),packed(11)]);
  row(12,"RXHI TXLO CMD C D E F OTHER UNKNOWN_US",&[packed(12),packed(13),packed(14),packed(15),w.map_or(u32::MAX,|w|w.other_commands),span(ops.map(|v|v[6]))]);
  row(13,"PREARM SAMPLE_N READ_N WRITE_N RXTAIL_N",&[counts.map_or(u32::MAX,|c|c[0]),counts.map_or(u32::MAX,|c|c[2]),counts.map_or(u32::MAX,|c|c[5]),counts.map_or(u32::MAX,|c|c[7])]);
  row(14,"ELF PUB DONE ACK EFS1_DONE EFS2_DONE",&[age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done)),age(owner.original_tftp_write_trace().and_then(|w|w.ack.done_at)),age(owner.startup_prerequisites().reads[2].and_then(|r|r.done)),age(owner.startup_prerequisites().reads[3].and_then(|r|r.done))]);
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(15,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  d.header_label(16,"US D CMD CH PARAM LEN QT SRC DST TAG A B");
  if let Some(w)=w{for(index,h)in w.headers.iter().flatten().enumerate(){let[kind,source,destination]=h.qrtr.unwrap_or([u32::MAX;3]);let(tag,a,b)=if let Some([a,b])=h.tftp{(0xA,a,b)}else if let Some([a,b])=h.del_client{(0xD,a,b)}else if let Some((flag,txn,msg))=h.qmi{(u32::from(flag),u32::from(txn),u32::from(msg))}else{(0xF,u32::MAX,u32::MAX)};
   d.wire_row(17+index/4,index%4,&[(age(h.at),8),(u32::from(h.tx),1),(u32::from(h.command),4),(u32::from(h.channel),4),(h.parameter,8),(u32::from(h.bytes),4),(kind,2),(source,8),(destination,8),(tag,1),(a,8),(b,8)]);
  }}
  row(27,"PREARM BARRIER_US N WRITE_US N TAIL_US N",&[span(ops.map(|v|v[4])),counts.map_or(u32::MAX,|c|c[8]),span(ops.map(|v|v[1])),counts.map_or(u32::MAX,|c|c[5]),span(ops.map(|v|v[3])),counts.map_or(u32::MAX,|c|c[7])]);
  row(28,"WORK SPAN PREARM_SPAN IO UNKNOWN_CALLS",&[w.map_or(u32::MAX,|w|self.time_from_us(w.start,w.end)),io.map_or(u32::MAX,|i|self.time_from_us(i.queued_at,i.arm_at)),span(io.and_then(|i|i.total(true))),counts.map_or(u32::MAX,|c|c[10])]);
 }
}
