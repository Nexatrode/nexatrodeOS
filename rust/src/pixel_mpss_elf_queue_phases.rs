/* ELF_QUEUE_PHASES_BEGIN */
//! Existing queued-writer evidence with independent receipt and outer-phase data.
use super::*;
impl RuntimeDomain {
    pub(super) fn show_elf_queue_phases(&self, d: &Display, owner: &ModemOwner) {
        self.show_elf_queued_writer(d, owner);
        d.replace_line(1, "ELF QUEUE AND PHASES");
        let age = |t| self.time_from_us(Some(self.runtime_started), t);
        let delta = |a,b| self.time_from_us(a,b);
        let row = |n,label,v:&[u32]| {
            d.header_label(n,label);
            let mut fields = [(0,8);6];
            for (i,v) in v.iter().enumerate() { fields[i] = (*v,8); }
            d.header_row(n,true,&fields[..v.len()]);
        };
        let status = owner.elf_bounded_reserve_status();
        row(4,"RES EN SPENT USED SLOT MATCH WIN_FIN",&[status[0],status[1],status[2],status[3],u32::from(owner.elf_bounded_trace_matches()),owner.elf_window_trace().map_or(u32::MAX,|w|u32::from(w.finished))]);
        let f = owner.elf_reply_fifo();
        let b = f.and_then(|f|f.fifo.completion);
        row(5,"FIFO ARM UNREAD INTENT FIN EVICT CORE",&[age(f.and_then(|f|f.armed_at)),f.map_or(u32::MAX,|f|f.unread_at_arm),f.map_or(u32::MAX,|f|f.remote_intent),f.map_or(u32::MAX,|f|u32::from(f.fifo.finished)),f.map_or(u32::MAX,|f|f.fifo.history_evictions),age(f.and_then(|f|f.core_done_at))]);
        let e = owner.service_registry_trace().elf;
        row(26,"US P_READ R_ABS R_VIS VIS_C C_OWN P_OWN",&[delta(e.and_then(|e|e.published),f.and_then(|f|f.fifo.peer_tail_at)),delta(f.and_then(|f|f.fifo.peer_tail_at),b.and_then(|b|b.last_absent)),delta(f.and_then(|f|f.fifo.peer_tail_at),b.and_then(|b|b.first_visible)),delta(b.and_then(|b|b.first_visible),f.and_then(|f|f.core_done_at)),delta(f.and_then(|f|f.core_done_at),e.and_then(|e|e.done)),delta(e.and_then(|e|e.published),e.and_then(|e|e.done))]);
        let totals = core::array::from_fn::<_,4,_>(|i|self.time_from_us(Some(0),self.elf_runtime_phases.summary().map(|t|t[i])));
        row(23,"OUTER ROUTER SERVICE GAP TOTAL",&totals);
        row(24,"OUTER N ROUTER SERVICE BAD ELIG ERR",&[self.elf_runtime_phases.calls[0],self.elf_runtime_phases.calls[1],u32::from(self.elf_runtime_phases.invalid),self.elf_service_io[0],self.elf_service_io[3]]);
        let ipa = owner.linux_ipa_report();
        let flags = ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
        row(28,"IPA FLAGS REG DRIVER COMMIT RESP PENDING",&[flags.unwrap_or(u32::MAX),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
    }
}
/* ELF_QUEUE_PHASES_END */
