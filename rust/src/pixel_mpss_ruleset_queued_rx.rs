//! The actual veto cursor window, followed by already-copied ordinary RX headers.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_ruleset_queued_rx(&self,d:&Display,owner:&ModemOwner){
  for n in 2..=28{d.replace_line(n,"");}d.replace_line(1,"RULESET QUEUED RX");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let early=owner.startup_prerequisites();let query=self.wlan_query.snapshot(owner);
  row(2,"ERROR IPA PD WLAN WLFW RULE N",&[self.error,u32::from(self.ipa_complete_seen),query[1],owner.tftp_wire_counts()[2],query[7],early.total[0]]);
  d.header_label(3,"RX: US TAG CMD CH PARAM LEN TAIL LEFT");
  for(n,index)in [1,6].iter().enumerate(){let b=4+n*10;let r=early.reads[*index];let q=owner.ruleset_queued_turn_trace(n);let w=owner.ruleset_queued_rx_window(n);let v=w.and_then(|w|w.veto);
   row(b,if n==0{"R2 QUEUE PUB CLOSE DONE PEER SEQ"}else{"R3 QUEUE PUB CLOSE DONE PEER SEQ"},&[age(r.and_then(|r|r.queued)),age(r.and_then(|r|r.published)),age(r.and_then(|r|r.close)),age(r.and_then(|r|r.done)),r.map_or(u32::MAX,|r|r.peer.port),r.and_then(|r|r.record_sequence()).map_or(u32::MAX,|s|s as u32)]);
   row(b+1,"VETO US RX EARLY TAIL HEAD TOTAL OMIT",&[age(v.and_then(|v|v.at)),v.map_or(u32::MAX,|v|v.unread),v.map_or(u32::MAX,|v|v.early),v.map_or(u32::MAX,|v|v.tail),w.map_or(u32::MAX,|w|w.head),w.map_or(0,|w|w.total.min(65535)|(w.omitted.min(65535)<<16))]);
   row(b+2,"FLAGS CMDS RESULT TAG STOP ACTIVE",&[q.map_or(0,|q|q.flags),q.map_or(0,|q|q.writer.commands.iter().enumerate().fold(0,|s,(i,c)|s|(u32::from((*c).min(255))<<(8*i)))),q.map_or(0,|q|q.writer.writes.min(255)|(q.writer.rx_veto.min(255)<<8)|(q.writer.blocked.min(255)<<16)|(q.writer.stop.min(255)<<24)),v.map_or(0,|v|v.tag),w.map_or(0,|w|w.stop),w.map_or(0,|w|u32::from(w.veto.is_some()&&w.stop==0))]);
   d.header_label(b+3,"META: QRTR SRC DST CLOSE NODE PORT EARLY");
   if let Some(w)=w{for(i,e)in w.events.iter().enumerate(){if let Some(e)=e{let h=e.header;d.wire_row(b+4+i/2,(i%2)*2,&[(age(e.at),8),(e.tag,1),(h.map_or(u16::MAX,|h|h.command)as u32,4),(h.map_or(u16::MAX,|h|h.channel)as u32,4),(h.map_or(u32::MAX,|h|h.parameter),8),(h.map_or(u16::MAX,|h|h.bytes)as u32,4),(e.tail,8),(e.unread,8)]);let qr=h.and_then(|h|h.qrtr).unwrap_or([u32::MAX;3]);let close=h.and_then(|h|h.del_client).unwrap_or([u32::MAX;2]);d.wire_row(b+4+i/2,(i%2)*2+1,&[(qr[0],8),(qr[1],8),(qr[2],8),(close[0],8),(close[1],8),(e.early,4)]);}}}
  }
  let s=owner.service_registry_trace();row(24,"ELF QUEUE PUB DONE MATCH CREDIT",&[age(s.elf.and_then(|e|e.queued)),age(s.elf.and_then(|e|e.published)),age(s.elf.and_then(|e|e.done)),s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.qmi_matches_reference)),s.elf_exchange.and_then(|e|e.host_credit).map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2))]);
  let o=owner.original_tftp_write_trace();let(writes,file,_)=self.server_check.mcfg_progress();row(25,"ORIG DATA ACK DONE CLOSE MCFG FILE",&[age(o.and_then(|w|w.data.and_then(|d|d.received_at))),age(o.and_then(|w|w.ack.done_at)),age(o.and_then(|w|w.timing.first_close_at)),writes,file.map_or(u32::MAX,|v|v as u32)]);
  row(26,"EFS1 DONE CLOSE EFS2 DONE CLOSE",&[age(early.reads[2].and_then(|r|r.done)),age(early.reads[2].and_then(|r|r.close)),age(early.reads[3].and_then(|r|r.done)),age(early.reads[3].and_then(|r|r.close))]);
  row(27,"R2 READ RXVIS R3 READ RXVIS",&[age(owner.ruleset_reply_fifo(0).and_then(|f|f.fifo.peer_tail_at)),age(owner.ruleset_reply_fifo(0).and_then(|f|f.fifo.completion).and_then(|b|b.first_visible)),age(owner.ruleset_reply_fifo(1).and_then(|f|f.fifo.peer_tail_at)),age(owner.ruleset_reply_fifo(1).and_then(|f|f.fifo.completion).and_then(|b|b.first_visible))]);
  let t=owner.ruleset_control_trace();row(28,"RECEIPTS UNPARSED RULE OMIT",&[u32::from(t.done_mask),t.unparsed,early.omitted[0]]);
 }
}
