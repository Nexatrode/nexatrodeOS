/* ELF_RECEIPT_WORK_BEGIN */
//! Existing receipt-phase and caller observations, never transport authority.
use super::*;
impl RuntimeDomain {
    pub(super) fn show_elf_receipt_work(&self, display: &Display, owner: &ModemOwner, valid: bool) {
        let span = |ticks| self.time_from_us(Some(0), ticks);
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
        let domain = owner.elf_domain_costs();
        let sample = owner.elf_sample_costs();
        let rx = owner.elf_receive_work();
        let tx = owner.elf_transmit_work();
        wire(2, 3, &[
            rx.map_or(u32::MAX, |v| v.count), rx.map_or(u32::MAX, |v| v.omitted),
            rx.map_or(u32::MAX, |v| u32::from(v.finished)), rx.map_or(u32::MAX, |v| v.unparsed),
            rx.map_or(u32::MAX, |v| v.unknown_samples), rx.map_or(u32::MAX, |v| u32::from(v.overflow)),
            tx.map_or(u32::MAX, |v| v.count), tx.map_or(u32::MAX, |v| v.omitted),
            sample.map_or(u32::MAX, |v| v.entries.iter().flatten().count() as u32)]);
        let phases = core::array::from_fn::<_, 6, _>(|index| {
            if valid { span(domain.map(|v| v.phases[index])) } else { u32::MAX }
        });
        row(4, "FAULT ASID ROUTE REGS SETUP TABLE US", &phases);
        let other = sample.map(|v| v.other);
        let open = sample.is_some_and(|v| v.pending == Some(32));
        let other_valid = sample.is_some_and(|v| !v.invalid && !v.overflow)
            && other.is_some_and(|v| v.flags == 0 && v.failures == 0) && !open;
        wire(4, 3, &[
            other.map_or(u32::MAX, |v| v.attempts), other.map_or(u32::MAX, |v| v.failures),
            other.map_or(u32::MAX, |v| v.calls[0]), other.map_or(u32::MAX, |v| v.calls[1]),
            other.map_or(u32::MAX, |v| v.calls[2]),
            span(other.filter(|_| other_valid).and_then(|v| v.total_ticks())),
            other.map_or(u32::MAX, |v| u32::from(v.flags) | (u32::from(open) << 8))]);
        let parts = domain.and_then(|v| {
            let sum = v.phases.into_iter().try_fold(0u64, u64::checked_add)?;
            let envelope = v.spans[0].checked_add(v.spans[2])?;
            Some([v.spans[0], v.spans[1], v.spans[2], sum, envelope, envelope.checked_sub(sum)?])
        });
        row(5, "PRE BODY POST SUM ENVELOPE GAP US", &parts.filter(|_| valid)
            .map_or([u32::MAX; 6], |v| v.map(|ticks| span(Some(ticks)))));
        wire(5, 3, &[
            domain.map_or(u32::MAX, |v| v.operations),
            domain.map_or(u32::MAX, |v| u32::from(v.valid())), u32::from(valid),
            sample.map_or(u32::MAX, |v| v.count), sample.map_or(u32::MAX, |v| v.failures),
            sample.and_then(|v| v.pending).map_or(u32::MAX, |v| v as u32),
            sample.map_or(u32::MAX, |v| u32::from(v.invalid)),
            sample.map_or(u32::MAX, |v| u32::from(v.overflow))]);
        for index in 0..32 {
            let bin = sample.and_then(|v| v.entries[index]);
            let open = sample.is_some_and(|v| v.pending == Some(index));
            let numeric = sample.is_some_and(|v| !v.invalid && !v.overflow) && !open
                && bin.is_some_and(|v| v.flags == 0 && v.failures == 0);
            wire(6 + index / 4, index % 4, &bin.map_or([u32::MAX; 9], |v| [
                v.site[0], v.site[1], v.attempts, v.failures, v.calls[0], v.calls[1], v.calls[2],
                span(numeric.then(|| v.total_ticks()).flatten()),
                u32::from(v.flags) | (u32::from(open) << 8)]));
        }
    }
}
/* ELF_RECEIPT_WORK_END */
