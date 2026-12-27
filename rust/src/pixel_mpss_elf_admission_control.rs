/* ELF_ADMISSION_CONTROL_BEGIN */
use super::*;

impl RuntimeDomain {
    pub(super) fn show_elf_admission_control(&self, display: &Display, owner: &ModemOwner) {
/* ELF_ACK_HANDOFF_BEGIN */
        #[cfg(feature="sunfish-elf-ack-handoff")]
        display.replace_line(1, "ELF ACK HANDOFF");
        #[cfg(not(feature="sunfish-elf-ack-handoff"))]
/* ELF_ACK_HANDOFF_END */
        display.replace_line(1, "ELF ADMISSION CONTROL");
        let age = |at| self.time_from_us(Some(self.runtime_started), at);
        let duration = |ticks| self.time_from_us(Some(0), ticks);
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
        let trace = owner.service_registry_trace();
        let elf = trace.elf;
        let history = owner.registry_window_trace();
        let prior = history.predecessor;
        let fifo = prior.and(owner.registry_reply_fifo());
        let completion = fifo.and_then(|value| value.completion);
        let pair = history.target.filter(|value| value.older_transaction == 3
            && value.newer_transaction == 4 && value.peer.node == 0 && value.peer.port == 9);
        let publication = pair.and_then(|value| value.publication).filter(|value| value.transaction == 4);
        let work = pair.and(owner.registry_control_work());
        row(2, "ERROR PAIR RX TX OMIT FIN", &[self.error, u32::from(pair.is_some()),
            work.map_or(u32::MAX, |value| value.rx), work.map_or(u32::MAX, |value| value.tx),
            work.map_or(u32::MAX, |value| value.omitted),
            work.map_or(u32::MAX, |value| u32::from(value.finished))]);
        row(3, "ELF RX QUEUE PUB DONE", &[age(elf.and_then(|value| value.received)),
            age(elf.and_then(|value| value.queued)), age(elf.and_then(|value| value.published)),
            age(elf.and_then(|value| value.done))]);
        row(4, "TX3 Q PUB READ DONE VIS AHEAD", &[age(prior.and_then(|value| value.queued_at)),
            age(prior.and_then(|value| value.published_at)), age(fifo.and_then(|value| value.peer_tail_at)),
            age(prior.and_then(|value| value.done_at)), age(completion.and_then(|value| value.first_visible)),
            completion.and_then(|value| value.bytes_ahead).unwrap_or(u32::MAX)]);
        row(5, "TX4 RX Q PUB DONE TX3 ABS EVICT", &[age(trace.txn4.and_then(|value| value.received)),
            age(trace.txn4.and_then(|value| value.queued)), age(trace.txn4.and_then(|value| value.published)),
            age(trace.txn4.and_then(|value| value.done)), age(completion.and_then(|value| value.last_absent)),
            fifo.map_or(u32::MAX, |value| value.history_evictions)]);
        row(6, "PAIR4 CALL MASK FIN TX BYTES / PRIORITY", &[
            publication.map_or(u32::MAX, |value| value.calls),
            publication.map_or(u32::MAX, |value| value.mask),
            pair.map_or(u32::MAX, |value| u32::from(value.publication_frozen)),
            publication.map_or(u32::MAX, |value| u32::from(value.transaction)),
            publication.map_or(u32::MAX, |value| u32::from(value.bytes))]);
        wire(6, 3, &publication.map_or([u32::MAX; 8], |value| value.turn_gates));
        display.header_label(7, "PAIR4 GRANT GATES 0 TO B");
        let gates = publication.map_or([u32::MAX; 12], |value| value.grant_gates);
        wire(7, 2, &gates[..6]);
        wire(7, 3, &gates[6..]);
        let prearm = pair.map(|value| value.prearm);
        let choice = prearm.and_then(|value| value.first_choice);
        row(8, "FIRST US PASSES FLAGS GATE CMD RESULT", &[
            age(prearm.and_then(|value| value.first_pass_at)),
            prearm.map_or(u32::MAX, |value| value.passes),
            prearm.and_then(|value| value.first_flags).unwrap_or(u32::MAX),
            prearm.and_then(|value| value.first_gate).map_or(u32::MAX, u32::from),
            choice.map_or(u32::MAX, |value| u32::from(value.command)),
            choice.map_or(u32::MAX, |value| u32::from(value.result))]);
        wire(8, 3, &[work.map_or(u32::MAX, |value| value.unparsed),
            work.map_or(u32::MAX, |value| value.unknown_times),
            age(work.and_then(|value| value.start)), age(work.and_then(|value| value.end))]);
        let grant = pair.and_then(|value| value.conversion.first);
        row(9, "GRANT ID ARM AD ACK / CONTROL BELOW", &[
            grant.map_or(u32::MAX, |value| value.intent), age(grant.and_then(|value| value.armed_at)),
            age(grant.and_then(|value| value.advertised_at)), age(grant.and_then(|value| value.ack_at))]);
/* ELF_ACK_HANDOFF_BEGIN */
        #[cfg(feature="sunfish-elf-ack-handoff")]
        self.show_elf_ack_steps(display, owner);
        #[cfg(not(feature="sunfish-elf-ack-handoff"))]
/* ELF_ACK_HANDOFF_END */
        for index in 0..40 {
            let header = work.and_then(|value| value.headers[index]);
            let qrtr = header.and_then(|value| value.qrtr).unwrap_or([u32::MAX; 3]);
            let metadata = header.and_then(|value| value.del_client.or(value.tftp)
                .or(value.qmi.map(|(flag, transaction, message)| [
                    (u32::from(flag) << 16) | u32::from(transaction), u32::from(message)])));
            wire(10 + index / 4, index % 4, &[
                age(header.and_then(|value| value.at)),
                header.map_or(u32::MAX, |value| (u32::from(value.tx) << 31)
                    | (u32::from(value.channel) << 16) | u32::from(value.command)),
                header.map_or(u32::MAX, |value| value.parameter),
                header.map_or(u32::MAX, |value| u32::from(value.bytes)),
                qrtr[0], qrtr[1], qrtr[2],
                metadata.map_or(u32::MAX, |value| value[0]),
                metadata.map_or(u32::MAX, |value| value[1])]);
        }
        let summary = owner.elf_admission_domain_summary();
        let parts = summary.and_then(|value| value.window())
            .filter(|values| values.iter().all(|value| duration(Some(*value)) != u32::MAX));
        let retries = owner.elf_retry_work();
        row(20, "ADMIT TOTAL IO OTHER OPS TRIES OMIT", &[
            duration(parts.map(|value| value[0])), duration(parts.map(|value| value[1])),
            duration(parts.map(|value| value[2])),
            summary.and_then(|value| value.domain).map_or(u32::MAX, |value| value.operations),
            retries.map_or(u32::MAX, |value| value.count), retries.map_or(u32::MAX, |value| value.omitted)]);
        let window = owner.elf_window_trace();
        for index in 0..8 {
            let attempt = retries.and_then(|value| value.rows[index]);
            let admission = attempt.and_then(|value| window.and_then(|window|
                window.ledger.iter().flatten().find(|entry| entry.sequence == value.sequence)));
            wire(21 + index / 2, index % 2 * 2, &[
                attempt.map_or(u32::MAX, |value| value.sequence), age(attempt.and_then(|value| value.at)),
                attempt.map_or(u32::MAX, |value| u32::from(value.reason)),
                attempt.map_or(u32::MAX, |value| u32::from(value.gates))]);
            let left = admission.and_then(|value| value.entries[0]);
            let right = admission.and_then(|value| value.entries[1]);
            wire(21 + index / 2, index % 2 * 2 + 1, &[
                left.map_or(u32::MAX, |value| (u32::from(value.transaction) << 16)
                    | (u32::from(value.flags) << 8) | u32::from(value.kind)),
                left.map_or(u32::MAX, |value| value.remote_intent),
                right.map_or(u32::MAX, |value| (u32::from(value.transaction) << 16)
                    | (u32::from(value.flags) << 8) | u32::from(value.kind)),
                right.map_or(u32::MAX, |value| value.remote_intent)]);
        }
        for index in 0..4 {
            let receipt = window.and_then(|value| value.receipts[index]);
            wire(25, index, &receipt.map_or([u32::MAX; 8], |value| [
                value.sequence, age(value.at), u32::from(value.transaction), value.remote_intent,
                u32::from(value.remaining), u32::from(value.matched_last_failure),
                u32::from(value.target), window.map_or(u32::MAX, |value| value.receipt_omitted)]));
        }
        let queued = retries.map(|value| value.revalidation[1]);
        row(26, "QUEUE CHECKS ERR FIRST SITE LAST SITE", &[
            queued.map_or(u32::MAX, |value| value.groups), queued.map_or(u32::MAX, |value| value.failed),
            queued.and_then(|value| value.first_site).map_or(u32::MAX, |value| value[0]),
            queued.and_then(|value| value.first_site).map_or(u32::MAX, |value| value[1]),
            queued.and_then(|value| value.last_site).map_or(u32::MAX, |value| value[0]),
            queued.and_then(|value| value.last_site).map_or(u32::MAX, |value| value[1])]);
        wire(26, 3, &queued.and_then(|value| value.gap()).unwrap_or([u32::MAX; 4]));
        let query = self.wlan_query.snapshot(owner);
        row(27, "IPA PD WLAN WLFW LIVE ELF_DONE", &[u32::from(self.ipa_complete_seen), query[1],
            owner.tftp_wire_counts()[2], query[7], (0..64).filter(|index| owner.remote_server(*index).is_some()).count() as u32,
            trace.elf_exchange.map_or(u32::MAX, |value| u32::from(value.completed))]);
        let reply = owner.elf_reply_fifo();
        let receipt = reply.and_then(|value| value.fifo.completion);
        row(28, "ELF READ ABS VIS AHEAD CORE OWNER", &[
            age(reply.and_then(|value| value.fifo.peer_tail_at)), age(receipt.and_then(|value| value.last_absent)),
            age(receipt.and_then(|value| value.first_visible)), receipt.and_then(|value| value.bytes_ahead).unwrap_or(u32::MAX),
            age(reply.and_then(|value| value.core_done_at)), age(elf.and_then(|value| value.done))]);
    }
}
/* ELF_ADMISSION_CONTROL_END */
/* ELF_ACK_HANDOFF_BEGIN */
#[cfg(feature="sunfish-elf-ack-handoff")]
impl RuntimeDomain {
    fn show_elf_ack_steps(&self, display: &Display, owner: &ModemOwner) {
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
        let pair = owner.registry_window_trace().target.filter(|pair|
            pair.older_transaction == 3 && pair.newer_transaction == 4
            && pair.peer.node == 0 && pair.peer.port == 9
            && pair.publication.is_none_or(|value| value.transaction == 4));
        let ack = pair.map(|pair| pair.ack_followup);
        let publication = pair.and_then(|pair| pair.publication);
        row(10, "ACK START FIN RESULT VETO BEFORE AFTER", &[
            ack.map_or(u32::MAX, |value| u32::from(value.started)),
            ack.map_or(u32::MAX, |value| u32::from(value.finished)),
            ack.map_or(u32::MAX, |value| u32::from(value.result)),
            ack.filter(|value| value.started && value.finished && value.result != 6)
                .map_or(u32::MAX, |value| u32::from(value.rx_veto)),
            ack.and_then(|value| value.work_before).unwrap_or(u32::MAX),
            ack.and_then(|value| value.work_after).unwrap_or(u32::MAX)]);
        wire(10, 3, &[
            ack.filter(|value| value.started && value.finished).and_then(|value| value.command).map_or(u32::MAX, u32::from),
            ack.filter(|value| value.started && value.finished && value.command.is_some()).map_or(u32::MAX, |value| value.parameter),
            ack.and_then(|value| value.fresh_rx).map_or(u32::MAX, |value| value.0),
            ack.and_then(|value| value.fresh_rx).map_or(u32::MAX, |value| value.1),
            publication.map_or(u32::MAX, |value| value.ack.sent),
            publication.map_or(u32::MAX, |value| value.ack.blocked),
            publication.map_or(u32::MAX, |value| value.ack.done_ahead),
            publication.map_or(u32::MAX, |value| value.ack.ads_ahead)]);
        let burst = pair.map(|pair| pair.return_burst);
        row(11, "BURST START FIN TRIES COMMITS STOP PUB", &[
            burst.map_or(u32::MAX, |value| u32::from(value.started)),
            burst.map_or(u32::MAX, |value| u32::from(value.finished)),
            burst.map_or(u32::MAX, |value| u32::from(value.attempts)),
            burst.map_or(u32::MAX, |value| u32::from(value.commits)),
            burst.map_or(u32::MAX, |value| u32::from(value.end_reason)),
            burst.and_then(|value| value.published).map_or(u32::MAX, u32::from)]);
        wire(11, 3, &[
            burst.map_or(u32::MAX, |value| value.returned),
            burst.map_or(u32::MAX, |value| value.results),
            burst.and_then(|value| value.rx).map_or(u32::MAX, |value| value.0),
            burst.and_then(|value| value.rx).map_or(u32::MAX, |value| value.1),
            burst.and_then(|value| value.before).unwrap_or(u32::MAX),
            burst.and_then(|value| value.after).unwrap_or(u32::MAX)]);
        let work = pair.and(owner.registry_control_work()).filter(|value|
            value.peer.node == 0 && value.peer.port == 9);
        let steps = work.map(|value| &value.post_burst);
        for index in 0..8 {
            let record = steps.and_then(|value| value.records[index]);
            let state = record.and_then(|value| value.state);
            let header = record.and_then(|value| value.header);
            wire(12 + index, 0, &[
                record.and_then(|value| value.before).unwrap_or(u32::MAX),
                record.and_then(|value| value.after).unwrap_or(u32::MAX),
                record.map_or(u32::MAX, |value| u32::from(value.result)),
                record.and_then(|value| value.priority).map_or(u32::MAX, u32::from),
                record.and_then(|value| value.grant).map_or(u32::MAX, u32::from),
                state.map_or(u32::MAX, |value| value.flags),
                record.and_then(|value| value.rx).map_or(u32::MAX, |value| value.0),
                record.and_then(|value| value.rx).map_or(u32::MAX, |value| value.1)]);
            wire(12 + index, 1, &[
                age(header.and_then(|value| value.at)),
                header.map_or(u32::MAX, |value| u32::from(value.command)),
                header.map_or(u32::MAX, |value| value.parameter),
                state.and_then(|value| value.backing).unwrap_or(u32::MAX),
                state.map_or(u32::MAX, |value| value.requested),
                state.and_then(|value| value.fitting).unwrap_or(u32::MAX),
                record.and_then(|value| value.published_after).map_or(u32::MAX, u32::from),
                record.map_or(u32::MAX, |value| u32::from(value.guarded)),
                record.and_then(|value| value.followup).map_or(u32::MAX, u32::from)]);
            wire(12 + index, 2, &[
                steps.map_or(u32::MAX, |value| value.calls),
                steps.map_or(u32::MAX, |value| value.omitted),
                steps.map_or(u32::MAX, |value| u32::from(value.finished)),
                steps.map_or(u32::MAX, |value| u32::from(value.active)),
                record.and_then(|value| value.wire_qrtr).map_or(u32::MAX, |value| value[0]),
                record.and_then(|value| value.wire_qrtr).map_or(u32::MAX, |value| value[1]),
                record.and_then(|value| value.wire_qrtr).map_or(u32::MAX, |value| value[2])]);
        }
    }
}
/* ELF_ACK_HANDOFF_END */
