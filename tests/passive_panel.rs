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
        row(13, "PRE RETURN DONE GRANT ADD CLOSE DATA OTHER", drv.counts);
        let iw = transport.as_ref().filter(|t| t.tx.flags & (1u32<<30) != 0).map(|t| &t.tx);
        row(14, "IND QUEUE PASS FIT READY SELECT US", iw.map_or([missing;6],|t|
            [age(t.router_at),age(t.first_pass_at),age(t.first_fit_at),age(t.first_writer_at),age(t.selected_at),u32::from(t.flags & (1u32<<31)!=0)]));
        row(15, "IND FIRST SLOT LEN FLAGS FIT AD DONE", iw.map_or([missing;6],|t|{
            let f=t.data_kinds[6]; let r=t.data_kinds[7]; [(f>>8)&255,f>>16,f&255,r&255,(r>>8)&255,(r>>16)&255]
        }));
        row(16, "IND PASS NOFIT NOTREADY FLOW WAIT FOLLOW", iw.map_or([missing;6],|t|
            [t.gates[0],t.gates[1],t.gates[2],t.gates[3],t.gates[4],t.gates[5]]));
        row(17, "IND AHEAD AD ACK DONE CREDIT DATA REQ", if self.error != 0 {
            let sf = owner.session_failure_diagnostic();
            [self.error, owner.transport_diagnostic(), sf.map_or(missing, |f| f.stage),
             sf.map_or(missing, |f| f.command), sf.map_or(missing, |f| f.parameter), owner.queue_full_kind()]
        } else {
            iw.map_or([missing; 6], |t| t.commands)
        });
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
        let burst = owner.post_ipa_burst_trace().filter(|b| b.state != 0);
        row(19, "BURST STATE BASE AVAIL PEND RX REUSE", burst.map_or([missing;6],|b|
            [(u32::from(b.blocks)<<8)|u32::from(b.state),b.base,b.available,
             (u32::from(b.attached_count)<<16)|u32::from(b.pending_count),
             b.rx_packets,b.reuse_returns]));
        let w=owner.original_tftp_write_trace();
        row(20, "WRQ OACK DATA ACK PUB DONE CLOSE US",[
            age(w.and_then(|r|r.received_at)),age(w.and_then(|r|r.oack.published_at)),
            age(w.and_then(|r|r.data).and_then(|t|t.received_at)),age(w.and_then(|r|r.ack.published_at)),
            age(w.and_then(|r|r.ack.done_at)),age(w.and_then(|r|r.timing.first_close_at))]);
        row(21, "ELF Q PUB READ DONE US FREE AT TAIL BAD", [
            age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published)),
            age(receipt.and_then(|r|r.fifo.peer_tail_at)),age(e.and_then(|e|e.done)),
            b.remaining()[2],b.invalid]);
        row(22, "ELF TXN MATCH DONE HOST PRE PEER", [
            x.map_or(missing, |x| x.transaction.into()), x.map_or(missing, |x| x.qmi_matches_reference.into()),
            x.map_or(missing, |x| x.completed.into()), c.map_or(missing, |c| u32::from(c.requested)
            | (u32::from(c.remote_intent.is_some()) << 1) | (u32::from(c.completed) << 2)),
            c.and_then(|c| c.before_reply).map_or(missing, |[p,d]| u32::from(p) | (u32::from(d) << 1)),
            x.map_or(missing, |x| x.credit.applied)]);
        let tftp_rrq = owner.tftp_wire_counts()[2];
        let row23 = if tftp_rrq != 0 {
            owner.wlan_tftp_diag()
        } else {
            b.packet_row(0)
        };
        row(23, "FIRST108 ORD ID SRC DST BYTES FLAGS OP PATH", row23);
        d.hex(24, "WLAN NAME RX", raw[1]);
        d.hex(25, "WLAN RRQ RX", tftp_rrq);
        d.hex(26, "WLFW FIRST US", age(wlfw));
        d.hex(27, "WLFW LIVE", q[7]);
        d.hex(28, "WLFW PORT", q[9]);
    }
}
