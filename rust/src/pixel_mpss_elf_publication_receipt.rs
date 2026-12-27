/* ELF_PUBLICATION_RECEIPT_BEGIN */
//! Existing checked journals only. Interval costs include intervening writes.
use super::*;
/* ELF_RECEIPT_WORK_BEGIN */
#[cfg(feature="sunfish-elf-receipt-work")]
#[path="pixel_mpss_elf_receipt_work.rs"]mod receipt_work_view;
/* ELF_RECEIPT_WORK_END */
impl RuntimeDomain{
 pub(super)fn show_elf_publication_receipt(&self,d:&Display,owner:&ModemOwner){
/* ELF_STARTUP_RECEIPT_BEGIN */
  #[cfg(feature="sunfish-elf-startup-receipt")]
/* ELF_RECEIPT_WORK_BEGIN */
  #[cfg(not(feature="sunfish-elf-receipt-work"))]
/* ELF_RECEIPT_WORK_END */
  d.replace_line(1,"ELF STARTUP AND RECEIPT");
  #[cfg(not(feature="sunfish-elf-startup-receipt"))]
/* ELF_STARTUP_RECEIPT_END */
  d.replace_line(1,"ELF PUBLISH AND RECEIPT");
/* ELF_RECEIPT_WORK_BEGIN */
  #[cfg(feature="sunfish-elf-receipt-work")]
  d.replace_line(1,"ELF RECEIPT WORK SPLIT");
/* ELF_RECEIPT_WORK_END */
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let wire=|n,lane,v:&[u32]|{let mut f=[(0,8);9];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.wire_row(n,lane,&f[..v.len()]);};
  let journal=owner.elf_between_trace();let rx=owner.elf_receive_work();let tx=owner.elf_transmit_work();let s=owner.service_registry_trace();let e=s.elf;let q=owner.elf_queued_work();
  row(2,"ERROR FIN INVALID FAIL OVER LOST",&[self.error,journal.map_or(u32::MAX,|j|u32::from(j.finished)),journal.map_or(u32::MAX,|j|u32::from(j.invalidated)),journal.map_or(u32::MAX,|j|u32::from(j.failed)),journal.map_or(u32::MAX,|j|u32::from(j.overflow)),journal.map_or(u32::MAX,|j|j.lost_passes)]);
  row(3,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
  let summary=q.and_then(|q|q.summary()).filter(|p|p.iter().all(|v|span(Some(*v))!=u32::MAX));row(4,"QUEUE TOTAL IO OTHER FIN COVER VALID",&[span(summary.map(|p|p[0])),span(summary.map(|p|p[1])),span(summary.map(|p|p[2])),q.map_or(u32::MAX,|q|u32::from(q.finished)),q.map_or(u32::MAX,|q|u32::from(q.covered())),if q.is_some(){u32::from(summary.is_some())}else{u32::MAX}]);
  row(5,"WR N OMIT RX N OMIT POST N OMIT",&[journal.map_or(u32::MAX,|j|j.writer_count),journal.map_or(u32::MAX,|j|j.writer_omitted),journal.map_or(u32::MAX,|j|j.rx_count),journal.map_or(u32::MAX,|j|j.rx_omitted),rx.map_or(u32::MAX,|r|r.count),rx.map_or(u32::MAX,|r|r.omitted)]);
/* ELF_STARTUP_RECEIPT_BEGIN */
  #[cfg(feature="sunfish-elf-startup-receipt")]
/* ELF_RECEIPT_WORK_BEGIN */
  #[cfg(not(feature="sunfish-elf-receipt-work"))]
/* ELF_RECEIPT_WORK_END */
  self.show_elf_startup_rows(d,owner);
  #[cfg(not(feature="sunfish-elf-startup-receipt"))]
  {
/* ELF_STARTUP_RECEIPT_END */
  for i in 0..16{let r=journal.and_then(|j|j.writers.get(i)).filter(|r|r.pass!=0);wire(6+i/4,i%4,&r.map_or([u32::MAX;9],|r|[r.pass,age((r.start!=u64::MAX).then_some(r.start)),age((r.end!=u64::MAX).then_some(r.end)),u32::from(r.command),u32::from(r.kind),u32::from(r.flags),u32::from(r.transaction),r.parameter,u32::from(r.result)]));}
  for i in 0..16{let r=journal.and_then(|j|j.rx.get(i)).filter(|r|r.ordinal!=0);wire(10+i/4,i%4,&r.map_or([u32::MAX;9],|r|[r.ordinal,r.pass,r.position,r.head[0],r.head[1],r.head[2],r.head[3],r.head[4],r.head[5]]));}
/* ELF_STARTUP_RECEIPT_BEGIN */
  }
/* ELF_STARTUP_RECEIPT_END */
  let domain=owner.elf_domain_costs();let calls=tx.and_then(|t|t.window_call_delta());let total=calls.and_then(|c|c.into_iter().try_fold(0u32,u32::checked_add));
  let sums=domain.and_then(|d|{let sum=d.phases.into_iter().try_fold(0u64,u64::checked_add)?;let env=d.spans[0].checked_add(d.spans[2])?;Some([sum,env,env.checked_sub(sum)?])});
  let profile_gap=tx.and_then(|t|t.unprofiled_call_delta());
  let valid=profile_gap==Some([0;4])&&rx.is_some_and(|r|r.finished&&!r.overflow&&r.count!=u32::MAX&&r.omitted!=u32::MAX)&&domain.is_some_and(|d|d.valid()&&d.operations!=u32::MAX&&total==Some(d.operations)&&d.phases.into_iter().chain(d.spans).all(|n|span(Some(n))!=u32::MAX))&&sums.is_some_and(|v|v.into_iter().all(|n|span(Some(n))!=u32::MAX));
/* ELF_RECEIPT_WORK_BEGIN */
  #[cfg(feature="sunfish-elf-receipt-work")]
/* AUTH_STARTUP_GAP_BEGIN */
  #[cfg(not(feature="sunfish-auth-startup-gap"))]
/* AUTH_STARTUP_GAP_END */
  self.show_elf_receipt_work(d,owner,valid);
/* ELF_RECEIPT_WORK_END */
  let delta=|a:Option<[u64;4]>,b:Option<[u64;4]>,i:usize|if valid{span(a.zip(b).and_then(|(a,b)|(a[i]!=u64::MAX&&b[i]!=u64::MAX).then(||b[i].checked_sub(a[i])).flatten()))}else{u32::MAX};
  let arm=rx.and_then(|w|w.arm_io);let mut observed=arm.map(|a|a.map(Some)).unwrap_or([None;4]);let mut cumulative_valid=[true;4];
  for i in 0..24{let r=rx.and_then(|w|w.records.iter().flatten().nth(i));let h=r.and_then(|r|r.header);let qr=h.and_then(|h|h.qrtr);let meta=qr.and_then(|q|if q[0]==6{h.and_then(|h|h.del_client)}else{Some([q[1],q[2]])});let ord=r.map_or(u32::MAX,|r|r.ordinal);
   wire(14+i/2,i%2*2,&[ord,age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),r.map_or(u32::MAX,|r|r.size),qr.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),r.and_then(|r|r.bytes_end).and_then(|n|u32::try_from(n).ok()).unwrap_or(u32::MAX)]);
   if let Some(now)=r.and_then(|r|r.io){for j in 0..4{if now[j]==u64::MAX||observed[j].is_some_and(|old|old==u64::MAX||now[j]<old){cumulative_valid[j]=false;}observed[j]=Some(now[j]);}}
   let before=if ord==1{arm}else{i.checked_sub(1).and_then(|j|rx.and_then(|w|w.records.iter().flatten().nth(j))).filter(|p|p.ordinal!=u32::MAX&&ord!=u32::MAX&&p.ordinal.checked_add(1)==Some(ord)).and_then(|p|p.io)};let mut fields=[u32::MAX;9];fields[0]=ord;for j in 0..4{fields[1+j]=delta(before,r.and_then(|r|r.io),j);fields[5+j]=if cumulative_valid[j]{delta(arm,r.and_then(|r|r.io),j)}else{u32::MAX};}wire(14+i/2,i%2*2+1,&fields);
  }
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);row(26,"READ ABS VIS AHEAD CORE OWNER / VALID8",&[age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),age(f.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
  let gap=profile_gap.unwrap_or([u32::MAX;4]);wire(26,3,&[u32::from(valid),rx.map_or(u32::MAX,|r|u32::from(r.finished)),rx.map_or(u32::MAX,|r|u32::from(r.overflow)),domain.map_or(u32::MAX,|d|d.operations),gap[0],gap[1],gap[2],gap[3]]);
  let query=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),query[1],owner.tftp_wire_counts()[2],query[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  let x=s.elf_exchange;let credit=x.and_then(|x|x.host_credit);let post=x.and_then(|x|x.first_tftp_request);let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
  row(28,"BODY HOST IPA PENDING RESP POST",&[x.map_or(u32::MAX,|x|u32::from(x.qmi_matches_reference)),credit.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2)),flags.unwrap_or(u32::MAX),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from),ipa.map_or(u32::MAX,|r|r.responses_accepted),post.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7})]);d.wire_row(28,3,&[(post.map_or(u32::MAX,|p|u32::from(p.opcode)),8),(post.map_or(u32::MAX,|p|p.source_port),8),(post.map_or(u32::MAX,|p|p.body_bytes),8)]);

/* ELF_CONTROL_SITES_BEGIN */
  #[cfg(feature="sunfish-elf-control-sites")]
/* AUTH_STARTUP_GAP_BEGIN */
  #[cfg(not(feature="sunfish-auth-startup-gap"))]
/* AUTH_STARTUP_GAP_END */
  self.show_elf_control_sites(d,owner,valid);
/* ELF_CONTROL_SITES_END */
 }
}
/* ELF_PUBLICATION_RECEIPT_END */
/* ELF_STARTUP_RECEIPT_BEGIN */
#[cfg(feature="sunfish-elf-startup-receipt")]
impl RuntimeDomain {
    fn show_elf_startup_rows(&self, display: &Display, owner: &ModemOwner) {
        let age = |at| self.time_from_us(Some(self.runtime_started), at);
        let row = |number, label, fields: &[u32]| {
            display.header_label(number, label);
            let mut values = [(0, 8); 6];
            for (index, value) in fields.iter().enumerate() { values[index] = (*value, 8); }
            display.header_row(number, true, &values[..fields.len()]);
        };
        let wire = |number, lane, fields: &[u32]| {
            let mut values = [(0, 8); 9];
            for (index, value) in fields.iter().enumerate() { values[index] = (*value, 8); }
            display.wire_row(number, lane, &values[..fields.len()]);
        };
        let original = owner.original_tftp_write_trace();
        let early = owner.startup_prerequisites();
        row(6, "ORIG PEER WRQ DATA ACKPUB DONE CLOSE", &[
            original.map_or(u32::MAX, |value| value.peer.port),
            age(original.and_then(|value| value.received_at)),
            age(original.and_then(|value| value.data).and_then(|value| value.received_at)),
            age(original.and_then(|value| value.ack.published_at)),
            age(original.and_then(|value| value.ack.done_at)),
            age(original.and_then(|value| value.timing.first_close_at))]);
        wire(6, 3, &[
            original.map_or(u32::MAX, |value| u32::from(value.ack.phase)),
            original.and_then(|value| value.final_block).map_or(u32::MAX, u32::from),
            age(original.and_then(|value| value.oack.published_at)),
            early.total[0], early.total[1], early.omitted[0], early.omitted[1],
            early.digest_total, early.digest_omitted]);
        for index in 0..8 {
            let read = early.reads[index].as_ref();
            wire(7 + index / 4, index % 4, &[
                read.map_or(u32::MAX, |value| value.kind),
                read.map_or(u32::MAX, |value| value.peer.port),
                read.map_or(u32::MAX, |value| value.flags),
                age(read.and_then(|value| value.received)), age(read.and_then(|value| value.queued)),
                age(read.and_then(|value| value.published)), age(read.and_then(|value| value.done)),
                age(read.and_then(|value| value.close))]);
            let sequence = read.and_then(|value| value.record_sequence());
            wire(12 + index / 4, index % 4, &[
                read.map_or(u32::MAX, |value| value.kind),
                read.map_or(u32::MAX, |value| value.peer.port),
                read.map_or(u32::MAX, |value| value.opcode),
                read.map_or(u32::MAX, |value| value.number),
                read.map_or(u32::MAX, |value| value.client),
                read.map_or(u32::MAX, |value| value.result),
                sequence.map_or(u32::MAX, |value| value as u32),
                sequence.map_or(u32::MAX, |value| (value >> 32) as u32)]);
        }
        let exchange = owner.service_registry_trace().elf_exchange;
        let post = exchange.and_then(|value| value.first_tftp_request);
        let mcfg = owner.post_elf_mcfg().and_then(|value| value.mcfg.as_ref());
        let (_, bytes, reads) = self.server_check.mcfg_progress();
        row(9, "POST PATH OP PEER BYTES FILE READS", &[
            post.map_or(u32::MAX, |value| match value.path_kind {
                "SERVER CHECK" => 1, "MCFG TMP" => 2, "OTA FIREWALL RULESET" => 3,
                "MODEM EFS" => 4, "WLANMDSP MBN" => 5, "OTHER PATH" => 6, _ => 7,
            }),
            post.map_or(u32::MAX, |value| u32::from(value.opcode)),
            post.map_or(u32::MAX, |value| value.source_port),
            post.map_or(u32::MAX, |value| value.body_bytes),
            bytes.map_or(u32::MAX, |value| value as u32), reads]);
        let credit = exchange.and_then(|value| value.host_credit);
        wire(9, 3, &[
            exchange.map_or(u32::MAX, |value| u32::from(value.qmi_matches_reference)),
            exchange.map_or(u32::MAX, |value| u32::from(value.completed)),
            credit.map_or(u32::MAX, |value| u32::from(value.requested)),
            credit.map_or(u32::MAX, |value| u32::from(value.completed)),
            mcfg.map_or(u32::MAX, |value| value.flags),
            mcfg.map_or(u32::MAX, |value| value.peer.port)]);
        row(10, "MCFG RX QUEUE PUB DONE CLOSE CANCEL", &[
            age(mcfg.and_then(|value| value.received)), age(mcfg.and_then(|value| value.queued)),
            age(mcfg.and_then(|value| value.published)), age(mcfg.and_then(|value| value.done)),
            age(mcfg.and_then(|value| value.close_at)), age(mcfg.and_then(|value| value.canceled_at))]);
        let sequence = mcfg.and_then(|value| value.record_sequence());
        wire(10, 3, &[
            sequence.map_or(u32::MAX, |value| value as u32),
            sequence.map_or(u32::MAX, |value| (value >> 32) as u32),
            mcfg.and_then(|value| value.server_result).unwrap_or(u32::MAX),
            mcfg.map_or(u32::MAX, |value| value.reply_opcode),
            mcfg.map_or(u32::MAX, |value| value.reply_number),
            mcfg.map_or(u32::MAX, |value| value.reply_bytes),
            mcfg.map_or(u32::MAX, |value| value.transfer_port),
            mcfg.map_or(u32::MAX, |value| value.remote_intent)]);
        let capture = owner.post_elf_mcfg();
        row(11, "MCFG CLIENT FIRST LAST TIMES PORT COUNT", &[
            mcfg.and_then(|value| value.first_client).unwrap_or(u32::MAX),
            mcfg.and_then(|value| value.last_client).unwrap_or(u32::MAX),
            age(mcfg.and_then(|value| value.first_client_at)),
            age(mcfg.and_then(|value| value.last_client_at)),
            mcfg.map_or(u32::MAX, |value| value.close_port),
            capture.map_or(u32::MAX, |value| value.total)]);
        let counts = mcfg.map_or([u32::MAX; 3], |value| value.client_counts);
        let waits = mcfg.map_or([u32::MAX; 2], |value| value.queue_waits);
        wire(11, 3, &[counts[0], counts[1], counts[2], waits[0], waits[1],
            capture.map_or(u32::MAX, |value| value.omitted), capture.map_or(u32::MAX, |value| value.bad)]);
    }
}
/* ELF_STARTUP_RECEIPT_END */
/* AUTH_STARTUP_GAP_BEGIN */
#[cfg(feature="sunfish-auth-startup-gap")]
impl RuntimeDomain{
 pub(super)fn show_auth_startup_gap(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_publication_receipt(d,owner);
  self.show_elf_startup_rows(d,owner);
  d.replace_line(1,"AUTH STARTUP GAP");
  let epoch=pixel_mpss_auth::auth_wait_started();
  let ordered=epoch.is_some_and(|tick|tick<=self.runtime_started);
  let clock=(1_000_000..=1_000_000_000).contains(&self.hz);
  let valid=ordered&&clock;
  let origin=epoch.filter(|_|valid);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let wire=|n,v:&[u32]|{let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.wire_row(n,3,&f[..v.len()]);};
  row(4,"AUTH RAW LO HI RUN LO HI HZ LO HI",&[epoch.map_or(u32::MAX,|t|t as u32),epoch.map_or(u32::MAX,|t|(t>>32)as u32),self.runtime_started as u32,(self.runtime_started>>32)as u32,self.hz as u32,(self.hz>>32)as u32]);
  wire(4,&[u32::from(epoch.is_some()),u32::from(ordered),u32::from(clock),u32::from(valid)]);
  let original=owner.original_tftp_write_trace();let elf=owner.service_registry_trace().elf;
  row(5,"AUTH US RUN WRQ OACK ACK ELF RX DONE",&[self.time_from_us(origin,Some(self.runtime_started)),self.time_from_us(origin,original.and_then(|v|v.received_at)),self.time_from_us(origin,original.and_then(|v|v.oack.published_at)),self.time_from_us(origin,original.and_then(|v|v.ack.done_at)),self.time_from_us(origin,elf.and_then(|v|v.received)),self.time_from_us(origin,elf.and_then(|v|v.done))]);
  let journal=owner.elf_between_trace();let rx=owner.elf_receive_work();
  wire(5,&[journal.map_or(u32::MAX,|v|v.writer_count),journal.map_or(u32::MAX,|v|v.writer_omitted),journal.map_or(u32::MAX,|v|v.rx_count),journal.map_or(u32::MAX,|v|v.rx_omitted),rx.map_or(u32::MAX,|v|v.count),rx.map_or(u32::MAX,|v|v.omitted)]);
 }
}
/* AUTH_STARTUP_GAP_END */
/* STARTUP_PREQUEUE_BEGIN */
#[cfg(feature="sunfish-startup-prequeue")]
impl RuntimeDomain {
    #[inline(never)]
    pub(super) fn show_startup_prequeue(&self,d:&Display,owner:&ModemOwner) {
        self.show_auth_startup_gap(d,owner);
        d.replace_line(1,"STARTUP BEFORE ELF");
        let age=|t|self.time_from_us(Some(self.runtime_started),t);
        let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
        let wire=|n,lane,v:&[u32]|{let mut f=[(0,8);9];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.wire_row(n,lane,&f[..v.len()]);};
        let t=owner.storage_startup_trace();
        for(i,e)in t.records.iter().enumerate() {
            let n=7+i;let e=e.as_ref();
            d.wire_row(n,0,&[(e.map_or(u32::MAX,|r|r.ordinal),2),(e.map_or(u32::MAX,|r|r.node),8),
                (e.map_or(u32::MAX,|r|r.port),8),(e.map_or(u32::MAX,|r|u32::from(r.transaction)),4),
                (e.map_or(u32::MAX,|r|u32::from(r.message)),4),(e.and_then(|r|r.partition).map_or(u32::MAX,|p|p as u32),1),
                (e.and_then(|r|r.file).unwrap_or(u32::MAX),8),(e.map_or(0,|r|r.flags),4)]);
            d.wire_row(n,1,&[(age(e.and_then(|r|r.received)),8),(age(e.and_then(|r|r.dispatched)),8),(age(e.and_then(|r|r.ready)),8),
                (age(e.and_then(|r|r.queued)),8),(age(e.and_then(|r|r.published)),8),(age(e.and_then(|r|r.done)),8)]);
            d.wire_row(n,2,&[(e.and_then(|r|r.argument).unwrap_or(u32::MAX),8),(e.and_then(|r|r.result).map_or(u32::MAX,u32::from),4),
                (e.and_then(|r|r.error).map_or(u32::MAX,u32::from),4),(e.and_then(|r|r.value).map_or(u32::MAX,|v|v as u32),8),
                (e.and_then(|r|r.value).map_or(u32::MAX,|v|(v>>32)as u32),8),(e.map_or(u32::MAX,|r|r.vectors),4),
                (e.map_or(u32::MAX,|r|r.omitted_vectors),4)]);
            d.wire_row(n,3,&[(age(e.and_then(|r|r.closed)),8),(e.and_then(|r|r.direction).map_or(u32::MAX,u32::from),1),
                (e.and_then(|r|r.force_sync).map_or(u32::MAX,u32::from),1),(e.map_or(u32::MAX,|r|r.chunks as u32),8),
                (e.map_or(u32::MAX,|r|(r.chunks>>32)as u32),8),(e.map_or(u32::MAX,|r|r.vector_start),4),
                (e.map_or(u32::MAX,|r|r.stored_vectors),4)]);
        }

        let retries=owner.elf_retry_work();
        row(19,"STORE N OMIT VEC OMIT TRY N OMIT",&[t.total,t.omitted,t.vector_total,t.vector_omitted,retries.map_or(u32::MAX,|r|r.count),retries.map_or(u32::MAX,|r|r.omitted)]);
        let history=owner.registry_window_trace();
        let pair=history.target.filter(|p|p.older_transaction==3&&p.newer_transaction==4&&p.peer.node==0&&p.peer.port==9&&p.publication.is_none_or(|v|v.transaction==4));
        let prior=pair.and(history.predecessor);
        let fifo=prior.and(owner.registry_reply_fifo());
        let completion=fifo.and_then(|f|f.completion);
        row(20,"TX3 QUEUE PUB READ DONE VIS AHEAD",&[age(prior.and_then(|p|p.queued_at)),age(prior.and_then(|p|p.published_at)),age(fifo.and_then(|f|f.peer_tail_at)),age(prior.and_then(|p|p.done_at)),age(completion.and_then(|c|c.first_visible)),completion.and_then(|c|c.bytes_ahead).unwrap_or(u32::MAX)]);
        let trace=owner.service_registry_trace();let fourth=trace.txn4;let grant=pair.and_then(|p|p.conversion.first);
        row(21,"TX4 RX QUEUE PUB DONE GRANT AD ACK",&[age(fourth.and_then(|v|v.received)),age(fourth.and_then(|v|v.queued)),age(fourth.and_then(|v|v.published)),age(fourth.and_then(|v|v.done)),age(grant.and_then(|g|g.advertised_at)),age(grant.and_then(|g|g.ack_at))]);
        for i in 0..8 {
            let a=retries.and_then(|r|r.rows[i]);
            wire(22+i/2,i%2*2,&[a.map_or(u32::MAX,|a|a.sequence),age(a.and_then(|a|a.at)),a.map_or(u32::MAX,|a|u32::from(a.reason)),a.map_or(u32::MAX,|a|u32::from(a.gates))]);
            wire(22+i/2,i%2*2+1,&a.and_then(|a|a.calls).unwrap_or([u32::MAX;4]));
        }
    }
}
/* STARTUP_PREQUEUE_END */
/* ELF_WAIT_STARTUP_BEGIN */
#[cfg(feature="sunfish-elf-wait-startup")]
impl RuntimeDomain {
 #[inline(never)]
 pub(super)fn show_elf_wait_startup(&self,d:&Display,owner:&ModemOwner){
  for n in 2..=28{d.replace_line(n,"");}
  self.show_elf_startup_rows(d,owner);
  d.replace_line(1,"ELF WAIT AND STARTUP");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let span=|a:Option<u64>,b:Option<u64>|self.time_from_us(a.filter(|t|*t!=u64::MAX),b.filter(|t|*t!=u64::MAX));
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let wire=|n,lane,v:&[u32]|{let mut f=[(0,8);9];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.wire_row(n,lane,&f[..v.len()]);};
  let s=owner.service_registry_trace();let e=s.elf;let h=owner.registry_window_trace();
  let pair=h.target.filter(|p|p.older_transaction==3&&p.newer_transaction==4&&p.peer.node==0&&p.peer.port==9&&p.publication.is_none_or(|v|v.transaction==4));
  let prior=pair.and(h.predecessor).filter(|p|p.publication.is_none_or(|v|v.transaction==3));
  let fifo=prior.and(owner.registry_reply_fifo());let completion=fifo.and_then(|v|v.completion);
  let w=owner.elf_window_trace();let first=w.and_then(|w|w.first_failure);let admitted=w.and_then(|w|w.admitted);
  let tx4=s.txn4;
  row(2,"ERR PAIR TRY RET FOLLOW NREQ",&[self.error,u32::from(pair.is_some()),self.storage_reply_turn[0],self.storage_reply_turn[1],self.storage_reply_followup[0],self.storage_reply_followup[1]]);
  row(3,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
  row(4,"RXEND ENTER SELECT TRIES OMIT PEERWAIT",&[age(e.and_then(|e|e.dispatch.receive_pass_end)),age(e.and_then(|e|e.dispatch.registry_entered)),age(e.and_then(|e|e.dispatch.selected)),w.map_or(u32::MAX,|w|w.attempts),w.map_or(u32::MAX,|w|w.ledger_omitted),e.map_or(u32::MAX,|e|e.waits_by_reason[1])]);
  // Same-boot guarded joins. Unknown/reversed clocks do not become zero.
  wire(4,3,&[span(e.and_then(|e|e.received),first.and_then(|f|f.at)),span(first.and_then(|f|f.at),prior.and_then(|p|p.done_at)),span(prior.and_then(|p|p.done_at),pair.and(tx4).and_then(|p|p.published)),span(pair.and(tx4).and_then(|p|p.published),admitted.and_then(|a|a.at)),span(admitted.and_then(|a|a.at),e.and_then(|e|e.published)),span(e.and_then(|e|e.published),e.and_then(|e|e.done))]);
  row(5,"TX3 Q PUB READ CORE VIS AHEAD",&[age(prior.and_then(|p|p.queued_at)),age(prior.and_then(|p|p.published_at)),age(fifo.and_then(|f|f.peer_tail_at)),age(prior.and_then(|p|p.done_at)),age(completion.and_then(|c|c.first_visible)),completion.and_then(|c|c.bytes_ahead).unwrap_or(u32::MAX)]);
  row(14,"RAW TX4 RX Q PUB OWNER QPUB PAIR",&[age(tx4.and_then(|t|t.received)),age(tx4.and_then(|t|t.queued)),age(tx4.and_then(|t|t.published)),age(tx4.and_then(|t|t.done)),span(tx4.and_then(|t|t.queued),tx4.and_then(|t|t.published)),u32::from(pair.is_some())]);
  let p=pair.and_then(|p|p.publication);
  row(15,"TX4 STATE CALLS MASK TXN BYTES",&[pair.map_or(u32::MAX,|p|if p.publication_frozen{2}else{1}),p.map_or(u32::MAX,|p|p.calls),p.map_or(u32::MAX,|p|p.mask),p.map_or(u32::MAX,|p|u32::from(p.transaction)),p.map_or(u32::MAX,|p|u32::from(p.bytes))]);
  wire(15,3,&p.map_or([u32::MAX;8],|p|p.turn_gates));
  let pre=pair.map(|p|p.prearm);let grant=pair.and_then(|p|p.conversion.first);let choice=pre.and_then(|p|p.first_choice);
  row(16,"GRANT ID ARM AD ACK FIRST PASSES",&[grant.map_or(u32::MAX,|g|g.intent),age(grant.and_then(|g|g.armed_at)),age(grant.and_then(|g|g.advertised_at)),age(grant.and_then(|g|g.ack_at)),age(pre.and_then(|p|p.first_pass_at)),pre.map_or(u32::MAX,|p|p.passes)]);
  wire(16,3,&[pre.and_then(|p|p.first_flags).unwrap_or(u32::MAX),pre.and_then(|p|p.first_gate).map_or(u32::MAX,u32::from),choice.map_or(u32::MAX,|c|u32::from(c.command)),choice.map_or(u32::MAX,|c|c.parameter),choice.map_or(u32::MAX,|c|u32::from(c.result))]);
  let p=prior.and_then(|p|p.publication);
  row(17,"TX3 STATE CALLS MASK TXN BYTES",&[prior.map_or(u32::MAX,|p|if p.publication_frozen{2}else{1}),p.map_or(u32::MAX,|p|p.calls),p.map_or(u32::MAX,|p|p.mask),p.map_or(u32::MAX,|p|u32::from(p.transaction)),p.map_or(u32::MAX,|p|u32::from(p.bytes))]);
  wire(17,3,&p.map_or([u32::MAX;8],|p|p.turn_gates));
  for(i,a)in[first,w.and_then(|w|w.last_failure),admitted].into_iter().enumerate(){
   d.header_label(18+i,["ELF FIRST FAIL AT SEQ WHY N GATES","ELF LAST FAIL AT SEQ WHY N GATES","ELF ADMIT THEN RECEIPTS AND POST LOG"][i]);
   wire(18+i,2,&[age(a.and_then(|a|a.at)),a.map_or(u32::MAX,|a|a.sequence),a.map_or(u32::MAX,|a|u32::from(a.reason)),a.map_or(u32::MAX,|a|u32::from(a.count)),a.map_or(u32::MAX,|a|u32::from(a.gates))]);
   let left=a.and_then(|a|a.entries[0]);let right=a.and_then(|a|a.entries[1]);
   wire(18+i,3,&[left.map_or(u32::MAX,|v|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind)),left.map_or(u32::MAX,|v|v.remote_intent),right.map_or(u32::MAX,|v|(u32::from(v.transaction)<<16)|(u32::from(v.flags)<<8)|u32::from(v.kind)),right.map_or(u32::MAX,|v|v.remote_intent)]);
  }
  for i in 0..4{let r=w.and_then(|w|w.receipts[i]);wire(21,i,&r.map_or([u32::MAX;8],|r|[r.sequence,age(r.at),u32::from(r.transaction),r.remote_intent,u32::from(r.remaining),u32::from(r.matched_last_failure),u32::from(r.target),w.map_or(u32::MAX,|w|w.receipt_omitted)]));}
  let cap=owner.post_elf_mcfg();
  for i in 0..16{let r=cap.and_then(|c|c.journal[i]);wire(22+i/4,i%4,&r.map_or([u32::MAX;8],|r|[age(r.at),u32::from(r.tx),u32::from(r.kind),r.source,r.destination,u32::from(r.tag),r.a,r.b]));}
  let m=cap.and_then(|c|c.mcfg.as_ref());
  d.header_label(26,"MCFG REQUEST OPTIONS THEN REPLY");
  for(i,o)in[m.map(|m|m.options),m.map(|m|m.reply_options)].into_iter().enumerate(){let mut fields=[u32::MAX;9];if let Some(o)=o{fields[0]=o.present;fields[1]=o.flags;fields[2..].copy_from_slice(&o.values);}wire(26,2+i,&fields);}
  let q=self.wlan_query.snapshot(owner);let x=s.elf_exchange;let c=x.and_then(|x|x.host_credit);
  row(27,"IPA PD WLAN WLFW ELF HOST",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],x.map_or(u32::MAX,|x|u32::from(x.completed)),c.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2))]);
  wire(27,3,&[m.map_or(u32::MAX,|m|m.options.unknown_count),m.map_or(u32::MAX,|m|m.options.unknown_key),m.map_or(u32::MAX,|m|m.reply_options.unknown_count),m.map_or(u32::MAX,|m|m.reply_options.unknown_key),m.map_or(u32::MAX,|m|m.reply_opcode),m.map_or(u32::MAX,|m|m.reply_number),m.map_or(u32::MAX,|m|m.reply_bytes),m.and_then(|m|m.file_before).unwrap_or(u32::MAX)]);
  let(writes,bytes,reads)=self.server_check.mcfg_progress();
  row(28,"MCFG JOURNAL N OMIT BAD WRITE FILE READ",&[cap.map_or(u32::MAX,|c|c.total),cap.map_or(u32::MAX,|c|c.omitted),cap.map_or(u32::MAX,|c|c.bad),writes,bytes.map_or(u32::MAX,|b|b as u32),reads]);
  wire(28,3,&cap.and_then(|c|c.other).unwrap_or([u32::MAX;4]));
 }
}
/* ELF_WAIT_STARTUP_END */
#[cfg(feature="sunfish-registry-grant-headers")]
impl RuntimeDomain {
    // Upper half is ms since the TX4 queue observation. Bit 15 indicates TX.
    // Bits 14..8 encode GLINK, or 0x40 plus QRTR type inside a DATA frame.
    // Keep the parameter bounded so large values cannot alias a small grant.
    #[cfg(test)]
    fn tx4_wire_word(us: u32, tx: bool, cmd: u16, param: u32, kind: Option<u32>) -> u32 {
        let ms = if us == u32::MAX { 0xffff } else { (us / 1000).min(0xfffe) };
        let code = match (cmd, kind) {
            (9, Some(k)) if k < 0x3e => 0x40 + k,
            (9, Some(_)) => 0x7e,
            _ => u32::from(cmd).min(0x3f),
        };
        ms << 16 | u32::from(tx) << 15 | code << 8 | param.min(0xff)
    }

    #[inline(never)]
    pub(super) fn show_registry_grant_headers(&self, d: &Display, owner: &ModemOwner) {
        let missing = u32::MAX;
        let age = |t: Option<u64>| self.time_from_us(Some(self.runtime_started),
            t.filter(|t| *t != u64::MAX));
        let row = |n, label, values: [u32; 6]| {
            d.header_label(n, label);
            d.header_row(n, true, &values.map(|v| (v, 8)));
        };
        let s = owner.service_registry_trace();

        let e = s.elf;
        let x = s.elf_exchange;
        let c = x.and_then(|x| x.host_credit);
        let q = self.wlan_query.snapshot(owner);
        let (_, wlfw) = owner.wlan_discovery_times();
        let window = owner.registry_window_trace();
        let a=&owner.wrq_receive_work().startup;
        let tick=|t:u64|age((t!=0).then_some(t));
        let b=owner.elf_buffers();
        let receipt=owner.elf_reply_fifo();
        let raw=owner.passive_rx();
        let qmi=&a.ipa;
        let early=&window.early;
        let at=|i:usize|tick(a.phases[i]);
        let turn=owner.indication_trace();
        let (init,transport)=owner.ipa_init_trace();
        d.replace_line(1, "WLAN STAGE COSTS");
        d.hex(2, "RUNTIME ERROR", self.error);
        d.hex(3, "IPA COMPLETE", self.ipa_complete_seen.into());
        if owner.tftp_wire_counts()[2]!=0 && owner.capacity_diagnostic().is_none() {
            use personal_os_rust_server::qcom_glink_qmi::wlan_receipt::costs;
            row(4, "HEAD TICKS N PRE POST BODY CUR N", costs::row(0));
            row(5, "HEAD OBS CUR READ WRITE CTRL POLL NIO", costs::row(1));
            row(6, "HEAD POLL IDLE PART TICKS VAL BODY", costs::row(2));
            row(7, "ACK TICKS N PRE POST BODY CUR N", costs::row(3));
            row(8, "ACK OBS CUR READ WRITE CTRL POLL NIO", costs::row(4));
            row(9, "ACK POLL IDLE PART TICKS VAL BODY", costs::row(5));
            row(10, "NEXT TICKS N PRE POST BODY CUR N", costs::row(6));
            row(11, "NEXT OBS CUR READ WRITE CTRL POLL NIO", costs::row(7));
            row(12, "NEXT POLL IDLE PART TICKS VAL BODY", costs::row(8));
            row(13, "PAIRS DROP BADIO CLOCK SAT BADPOLL", costs::row(9));
        } else {
        row(4, "TRACE BAD BIG N TFTP N OMIT CONFIRM CREDITS", [
            a.bad,a.large,a.count,a.count.saturating_sub(8),a.confirms,a.credits]);
        row(5, "IPA INIT TX REG RX TX INIT RX DRIVER RX TX US", [
            at(0),at(1),at(2),at(3),at(4),at(5)]);
        row(6, "INIT PUB DONE TX4 RX PUB ELF RX CREDIT DONE US", [
            age(transport.and_then(|t|t.published_at)),age(init.and_then(|t|t.committed_at)),tick(a.loc[1]),age(s.txn4.and_then(|t|t.published)),tick(a.loc[2]),age(c.and_then(|t|t.done_at))]);
        row(7, "BIG PEER ID BYTES CONF MSG CREDIT ID PAIRS OK",[
            qmi.peer,qmi.id,qmi.bytes,qmi.key,qmi.credit_id,
            (u32::from(early.returns.pair_io[1])<<16)|u32::from(early.returns.pair_io[3])]);
        row(8, "BIG RX RETURN CREDIT DONE TX3 RX TX US", [
            tick(qmi.times[0]),tick(qmi.times[1]),tick(qmi.times[2]),tick(qmi.times[3]),
            tick(a.loc[0]),age(window.predecessor.as_ref().and_then(|t|t.published_at))]);
        row(9, "DRIVER ID RETURN COMMIT PREP Q TRY US TURN", [
            a.ipa_sent_ids[0],tick(a.ipa_released[0]),tick(turn[1]),tick(turn[2]),tick(turn[3]),turn[0] as u32]);
        row(10, "IND ID TX RETURN RX US TX3 RX ELF PUB US", [
            a.ipa_sent_ids[1],at(6),tick(a.ipa_released[1]),at(7),tick(a.loc[0]),age(e.and_then(|e|e.published))]);
        let drv=&owner.wrq_receive_work().driver;
        let edge=owner.ipa_driver_turn();
        row(11, "DRV WATCH TX RX LEFT TAIL US EDGE", [
            drv.flags,drv.tx_at_tx,drv.rx_at_tx,drv.left,tick(drv.peer_tail),edge[0] as u32]);
        row(12, "DRV ABS VIS AHEAD RETURN ENTRY COMMIT US", [
            tick(drv.last_absent),tick(drv.first_visible),drv.ahead.unwrap_or(missing),
            tick(a.ipa_released[0]),tick(edge[1]),tick(turn[1])]);
        if owner.tftp_wire_counts()[2] != 0 && owner.capacity_diagnostic().is_none() {
            row(13, "WR IN OUT LOOP WORK OWN DISP TICKS",
                personal_os_rust_server::qcom_glink_qmi::wlan_receipt::router_work());
        } else {
            row(13, "PRE RETURN DONE GRANT ADD CLOSE DATA OTHER", drv.counts);
        }
        }
        let iw = transport.as_ref().filter(|t| t.tx.flags & (1u32<<30) != 0).map(|t| &t.tx);
        if owner.tftp_wire_counts()[2] != 0 && owner.capacity_diagnostic().is_none() {
            row(14, "ACK TRY BUSY MISS RX RUN QUEUE",
                personal_os_rust_server::qcom_glink_qmi::wlan_receipt::handoffs());
            row(15, "N SUM HEADACK APPLY NEXT MAX TICKS",
                personal_os_rust_server::qcom_glink_qmi::wlan_receipt::rates());
        } else {
        row(14, "IND QUEUE PASS FIT READY SELECT US", iw.map_or([missing;6],|t|
            [age(t.router_at),age(t.first_pass_at),age(t.first_fit_at),age(t.first_writer_at),age(t.selected_at),u32::from(t.flags & (1u32<<31)!=0)]));
        row(15, "IND FIRST SLOT LEN FLAGS FIT AD DONE", iw.map_or([missing;6],|t|{
            let f=t.data_kinds[6]; let r=t.data_kinds[7]; [(f>>8)&255,f>>16,f&255,r&255,(r>>8)&255,(r>>16)&255]
        }));
        }
        if owner.tftp_wire_counts()[2] != 0 && owner.capacity_diagnostic().is_none() {
            row(16, "DATA TFTP REG STORE SVC NEXT TICKS",
                personal_os_rust_server::qcom_glink_qmi::wlan_receipt::dispatch_gap());
        } else {
            row(16, "IND PASS NOFIT NOTREADY FLOW WAIT FOLLOW", iw.map_or([missing;6],|t|
                [t.gates[0],t.gates[1],t.gates[2],t.gates[3],t.gates[4],t.gates[5]]));
        }
        row(17, "IND AHEAD AD ACK DONE CREDIT DATA REQ", if self.error != 0 {
            let sf = owner.session_failure_diagnostic();
            [self.error, owner.transport_diagnostic(), sf.map_or(missing, |f| f.stage),
             sf.map_or(missing, |f| f.command), sf.map_or(missing, |f| f.parameter), owner.queue_full_kind()]
        } else {
            iw.map_or([missing; 6], |t| t.commands)
        });
        if owner.tftp_wire_counts()[2] != 0 && owner.capacity_diagnostic().is_none() {
            row(18, "RECENT BLK ACK TO APPLY TICKS", personal_os_rust_server::qcom_glink_qmi::wlan_receipt::recent_work());
        } else {
        row(18, "IND OUT OK BLOCK OTHER ERROR FLAGS", if self.error != 0 {
            owner.capacity_diagnostic().map_or_else(
                || {
                    let tx = owner.tftp_tx_progress();
                    let id = owner.outbound_intent_diagnostic();
                    [tx[0], tx[1], tx[2], id.0, id.1, owner.outbound_intent_attempt_diagnostic().0]
                },
                |k| [k.phase, k.command, k.parameter, k.rx_free, k.tx_free, k.remote_free],
            )
        } else {
            iw.map_or([missing; 6], |t| [t.gates[6],t.control_ahead,t.data_ahead,t.target_blocked,t.gates[7],t.flags])
        });
        }
        let burst = owner.post_ipa_burst_trace().filter(|b| b.state != 0);
        if owner.tftp_wire_counts()[2] != 0 {
            row(19, "BLK HELD ROUTER SVC HAND ACCEPT", personal_os_rust_server::qcom_glink_qmi::wlan_receipt::phases());
        } else {
        row(19, "BURST STATE BASE AVAIL PEND RX REUSE", burst.map_or([missing;6],|b|
            [(u32::from(b.blocks)<<8)|u32::from(b.state),b.base,b.available,
             (u32::from(b.attached_count)<<16)|u32::from(b.pending_count),
             b.rx_packets,b.reuse_returns]));
        }
        let w=owner.original_tftp_write_trace();
        if owner.tftp_wire_counts()[2] != 0 {
            let snapshot = owner.wlan_tftp_stall();
            let label = if snapshot[4] == missing { "NO STALL SNAPSHOT" } else { "SNAP PROG REQ WHY FIFO TX RI" };
            row(20, label, snapshot);
        } else {
        row(20, "WRQ OACK DATA ACK PUB DONE CLOSE US",[
            age(w.and_then(|r|r.received_at)),age(w.and_then(|r|r.oack.published_at)),
            age(w.and_then(|r|r.data).and_then(|t|t.received_at)),age(w.and_then(|r|r.ack.published_at)),
            age(w.and_then(|r|r.ack.done_at)),age(w.and_then(|r|r.timing.first_close_at))]);
        }
        if owner.tftp_wire_counts()[2] != 0 {
            row(21, "BLK TAIL DONE ACK RX APPLY QBYTES", personal_os_rust_server::qcom_glink_qmi::wlan_receipt::latest());
        } else {
        row(21, "ELF Q PUB READ DONE US FREE AT TAIL BAD", [
            age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),
            age(receipt.and_then(|r|r.fifo.peer_tail_at)),age(e.and_then(|e|e.done)),
            b.remaining()[2],b.invalid]);
        }
        let tftp_rrq = owner.tftp_wire_counts()[2];
        if tftp_rrq != 0 {
            row(22, "TFTP RPT/HOLD ACK/BLK TX0 RI0 TX RI", owner.wlan_tftp_repeat());
        } else {
        row(22, "ELF TXN MATCH DONE HOST PRE PEER", [
            x.map_or(missing, |x| x.transaction.into()), x.map_or(missing, |x| x.qmi_matches_reference.into()),
            x.map_or(missing, |x| x.completed.into()), c.map_or(missing, |c| u32::from(c.requested)
            | (u32::from(c.remote_intent.is_some()) << 1) | (u32::from(c.completed) << 2)),
            c.and_then(|c| c.before_reply).map_or(missing, |[p,d]| u32::from(p) | (u32::from(d) << 1)),
            x.map_or(missing, |x| x.credit.applied)]);
        }
        let row23_error = if tftp_rrq != 0 { owner.wlan_tftp_error() } else { None };
        let row23 = if let Some(error) = row23_error {
            error
        } else if tftp_rrq != 0 {
            owner.wlan_tftp_diag()
        } else {
            b.packet_row(0)
        };
        if row23_error.is_some() {
            row(23, "OWNER ERR OWN FIFO SESS IO PROG", row23);
        } else {
        row(23, "FIRST108 ORD ID SRC DST BYTES FLAGS OP PATH", row23);
        }
        d.hex(24, "WLAN NAME RX", raw[1]);
        d.hex(25, "WLAN RRQ RX", tftp_rrq);
        d.hex(26, "WLFW FIRST US", age(wlfw));
        d.hex(27, "WLFW LIVE", q[7]);
        d.hex(28, "WLFW PORT", q[9]);
        // NoCapacity faults record eleven fields; the stock panel shows six.
        // Replace the idle WLAN/WLFW rows with the rest (observational only).
        if let Some(info) = owner.capacity_diagnostic() {
            d.hex(24, "REMOTE BUSY", info.remote_busy);
            d.hex(25, "QMI REQUESTS", info.requests);
            d.hex(26, "FLOWS USED", info.flow_used);
            d.hex(27, "ACTIVE RETIRED ACK", (info.flow_active << 16) | (info.retired_peers << 8) | u32::from(info.intent_ack_pending));
            d.hex(28, "NOCAP LINE", personal_os_rust_server::qcom_glink_qmi::no_capacity_fault());
        }
        // A peer-fatal fault (smp2p slave-kernel bit 0) captured the modem's SMEM
        // crash-reason item; show it over the four lines above WLFW PORT.
        #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
        if let Some(Ok(snapshot)) = owner.crash_evidence().and_then(|evidence| evidence.after) {
            use personal_os_rust_server::qcom_modem_crash as crash;
            for index in 0..4 {
                let text = crash::text_row(&snapshot, index);
                d.replace_line(24 + index, core::str::from_utf8(&text).unwrap_or("REASON ENCODING ERROR"));
            }
        }
    }
}
