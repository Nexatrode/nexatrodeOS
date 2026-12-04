//! Read-only view of bounded storage identities and actual startup outcomes.
use super::*;
impl RuntimeDomain {
    pub(super) fn show_storage_startup_ledger(&self,d:&Display,owner:&ModemOwner) {
        d.replace_line(1,"STORAGE STARTUP LEDGER");
        let age=|t|self.time_from_us(Some(self.runtime_started),t);
        let row=|n,label,values:&[u32]| {
            d.header_label(n,label);
            let mut fields=[(0,8);6];
            for(i,v)in values.iter().enumerate(){fields[i]=(*v,8);}
            d.header_row(n,true,&fields[..values.len()]);
        };
        let t=owner.storage_startup_trace();
        row(2,"ERROR DETAIL REQUESTS OMIT VECTORS OMIT",&[self.error,self.detail,t.total,t.omitted,t.vector_total,t.vector_omitted]);
        let ipa=owner.linux_ipa_report();
        let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)
            |(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)
            |(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)
            |(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
        row(3,"LIVE IPA FLAGS PENDING FAIL TMO COMMITS RESP",&[flags.unwrap_or(u32::MAX),
            ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from),ipa.map_or(u32::MAX,|r|u32::from(r.failed)),
            ipa.map_or(u32::MAX,|r|r.timeout_causes),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted)]);
        let s=owner.service_registry_trace();let e=s.elf;
        row(4,"ELF RX QUEUE PUB DONE",&[age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),age(e.and_then(|e|e.done))]);
        let c=s.elf_exchange.and_then(|e|e.host_credit);
        row(5,"ELF BODY DONE CREDIT REQ PUB DONE",&[s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.qmi_matches_reference)),
            s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed)),c.map_or(u32::MAX,|c|u32::from(c.requested)),
            c.map_or(u32::MAX,|c|u32::from(c.remote_intent.is_some())),c.map_or(u32::MAX,|c|u32::from(c.completed))]);
        let o=owner.original_tftp_write_trace();
        row(6,"ORIG PEER DATA ACK PUB DONE CLOSE",&[o.map_or(u32::MAX,|o|o.peer.port),age(o.and_then(|o|o.data).and_then(|d|d.received_at)),
            age(o.and_then(|o|o.ack.published_at)),age(o.and_then(|o|o.ack.done_at)),age(o.and_then(|o|o.timing.first_close_at))]);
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
        row(19,"VECTOR REQ INDEX SECTOR COUNT SHARED PA",&[12,16]);
        for(i,v)in t.vectors.iter().enumerate() {
            let n=20+i/4;let v=v.as_ref();
            d.wire_row(n,i%4,&[(v.map_or(u32::MAX,|v|v.request),2),(v.map_or(u32::MAX,|v|v.index),2),
                (v.map_or(u32::MAX,|v|v.sector),8),(v.map_or(u32::MAX,|v|v.sectors),8),(v.map_or(u32::MAX,|v|v.physical),8)]);
        }
        let r=self.rmtfs_report;
        row(24,"RMTFS REQS REPLIES HANDLES ACTIVE MSG FAIL",&[r.map_or(u32::MAX,|r|r.requests.min(u64::from(u32::MAX))as u32),
            r.map_or(u32::MAX,|r|r.replies_queued.min(u64::from(u32::MAX))as u32),r.map_or(u32::MAX,|r|r.open_handles as u32),
            r.map_or(u32::MAX,|r|u32::from(r.active_request)),r.and_then(|r|r.active_message).map_or(u32::MAX,u32::from),r.map_or(u32::MAX,|r|u32::from(r.failed))]);
        row(25,"LOCATOR QUEUED DONE NAMES",&[s.queued_names,s.completed_names]);
        let p=s.elf_exchange.and_then(|e|e.first_tftp_request);
        row(26,"POST PATH OP PEER BYTES",&[p.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7}),
            p.map_or(u32::MAX,|p|u32::from(p.opcode)),p.map_or(u32::MAX,|p|p.source_port),p.map_or(u32::MAX,|p|p.body_bytes)]);
        let q=self.wlan_query.snapshot(owner);
        row(27,"WLAN PD WLFW HIST IPA",&[owner.tftp_wire_counts()[2],q[1],q[7],u32::from(self.ipa_complete_seen)]);
        row(28,"R LINES META TIMES RESULT CLOSE",&[1,2,3,4]);
    }
}
