//! Passive projection: physical RX consumption between normal ELF writer passes.
use super::*;
impl RuntimeDomain {
 pub(super) fn show_elf_between(&self,d:&Display,owner:&ModemOwner){

  for n in 2..=28{d.replace_line(n,"");}d.replace_line(1,"ELF BETWEEN WRITERS");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let t=owner.elf_between_trace();
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let s=owner.service_registry_trace();let e=s.elf;
  row(2,"ERROR FIN INVALID FAIL OVER LOST",&[self.error,t.map_or(u32::MAX,|t|u32::from(t.finished)),t.map_or(u32::MAX,|t|u32::from(t.invalidated)),t.map_or(u32::MAX,|t|u32::from(t.failed)),t.map_or(u32::MAX,|t|u32::from(t.overflow)),t.map_or(u32::MAX,|t|t.lost_passes)]);
  row(3,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
  row(4,"WR N OMIT RX N OMIT LAST_PASS",&[t.map_or(u32::MAX,|t|t.writer_count),t.map_or(u32::MAX,|t|t.writer_omitted),t.map_or(u32::MAX,|t|t.rx_count),t.map_or(u32::MAX,|t|t.rx_omitted),t.map_or(u32::MAX,|t|t.last_pass)]);
  row(5,"WR PASS START END CMD KIND FLAGS TXN P R",&[]);
  for i in 0..16{let r=t.and_then(|t|t.writers.get(i)).filter(|r|r.pass!=0);let v=r.map_or([u32::MAX;9],|r|[r.pass,age((r.start!=u64::MAX).then_some(r.start)),age((r.end!=u64::MAX).then_some(r.end)),u32::from(r.command),u32::from(r.kind),u32::from(r.flags),u32::from(r.transaction),r.parameter,u32::from(r.result)]);d.wire_row(6+i/4,i%4,&v.map(|v|(v,8)));}
  row(10,"RX ORD PASS TAIL H0 H1 H2 H3 H4 H5",&[]);
  for i in 0..16{let r=t.and_then(|t|t.rx.get(i)).filter(|r|r.ordinal!=0);let v=r.map_or([u32::MAX;9],|r|[r.ordinal,r.pass,r.position,r.head[0],r.head[1],r.head[2],r.head[3],r.head[4],r.head[5]]);d.wire_row(11+i/4,i%4,&v.map(|v|(v,8)));}
  let delta=|i:usize|t.and_then(|t|t.io_arm.zip(t.io_end)).and_then(|(a,b)|(a[i]!=u32::MAX&&b[i]!=u32::MAX).then(||b[i].checked_sub(a[i])).flatten()).unwrap_or(u32::MAX);
  row(15,"SCOPE TO PUB CALLS ST CUR READ CTRL",&[delta(0),delta(1),delta(2),delta(3)]);
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);
  row(16,"ELF READ ABS VIS AHEAD CORE OWNER",&[age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),age(f.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
  let rx=owner.elf_receive_work();row(17,"POST PUB RX N OMIT FIN BAD NOCLK OVER",&[rx.map_or(u32::MAX,|r|r.count),rx.map_or(u32::MAX,|r|r.omitted),rx.map_or(u32::MAX,|r|u32::from(r.finished)),rx.map_or(u32::MAX,|r|r.unparsed),rx.map_or(u32::MAX,|r|r.unknown_samples),rx.map_or(u32::MAX,|r|u32::from(r.overflow))]);
  row(18,"POST RX ORD US CMD P LEN QT M0 M1 END",&[]);
  for i in 0..24{let r=rx.and_then(|w|w.records.iter().flatten().nth(i));let h=r.and_then(|r|r.header);let q=h.and_then(|h|h.qrtr);let meta=q.and_then(|q|if q[0]==6{h.and_then(|h|h.del_client)}else{Some([q[1],q[2]])});let v=[r.map_or(u32::MAX,|r|r.ordinal),age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),r.map_or(u32::MAX,|r|r.size),q.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),r.and_then(|r|r.bytes_end).and_then(|n|u32::try_from(n).ok()).unwrap_or(u32::MAX)];d.wire_row(19+i/4,i%4,&v.map(|v|(v,8)));}
  row(25,"RX IS CHECKED PHYSICAL TAIL COMMIT",&[]);
  row(26,"WR AND RX KEEP FIRST4 LAST12",&[]);
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));row(28,"IPA FLAGS REG DRIVER COMMIT RESP PENDING",&[flags.unwrap_or(u32::MAX),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);

 }
}
