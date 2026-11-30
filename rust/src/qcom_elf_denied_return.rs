//! Exact committed-return and backing-consumption observations; never eligibility.
use super::*;
pub(crate) struct ElfDeniedPending {
    request: RequestHandle,
    pub(crate) row: ElfDeniedReturn,
    index: usize,
}
impl Session {
    fn elf_denied_flags(&self, index: usize) -> u32 {
        let r = &self.receive[index];
        u32::from(self.retry_full_intent)
            | (match self.intent_request_ack {
                None => 0,
                Some(false) => 1,
                Some(true) => 2,
            } << 1)
            | (u32::from(r.announcement_reuse) << 3)
            | (u32::from(r.done_pending) << 6)
            | (u32::from(
                r.context
                    .is_some_and(|c| c.service == Service::ServiceRegistry),
            ) << 7)
            | (u32::from(r.context.is_some()) << 8)
            | (u32::from(r.ticket.is_some()) << 9)
    }
    pub(crate) fn begin_elf_denied_return(
        &self,
        index: usize,
        reuse: bool,
        wrq: bool,
    ) -> Option<ElfDeniedPending> {
        let w = self
            .elf_window
            .as_ref()
            .filter(|w| w.admitted.is_some() && !w.writer.finished && w.writer.active)?;
        let r = self.receive.get(index)?;
        Some(ElfDeniedPending {
            request: w.request,
            index,
            row: ElfDeniedReturn {
                pass: w.writer.passes,
                start: self.elf_writer_start_for_denial(),
                intent: r.id,
                requested: self
                    .intent_request_ack
                    .map(|_| self.grant_backing.requested),
                before: self.elf_denied_flags(index)
                    | (u32::from(wrq) << 4)
                    | (u32::from(reuse) << 5),
                revokes: w.denied.revokes,
                free: self.receive[..RX_SLOTS]
                    .iter()
                    .filter(|r| r.state == RxState::Free)
                    .count() as u32,
                eligible: self.receive[..RX_SLOTS]
                    .iter()
                    .filter(|r| r.state == RxState::Available && r.announcement_reuse)
                    .count() as u32,
                next: self.next_local_intent,
                backing_before: self.intent_ack_backing,
                state_before: r.state.diagnostic_code(),
                ..Default::default()
            },
        })
    }
    pub(crate) fn returned_elf_denied(&self, p: &mut Option<ElfDeniedPending>) {
        if let Some(p) = p {
            p.row.returned = Some(self.elf_denied_flags(p.index));
            p.row.state_returned = Some(self.receive[p.index].state.diagnostic_code());
        }
    }
    pub(crate) fn finish_elf_denied_return(&mut self, p: Option<ElfDeniedPending>) {
        let Some(mut p) = p else {
            return;
        };
        p.row.after = self.elf_denied_flags(p.index);
        p.row.backing_after = self.intent_ack_backing;
        p.row.reused_after = self.intent_ack_reused;
        p.row.state_after = self.receive[p.index].state.diagnostic_code();
        if let Some(w) = self.elf_window.as_mut().filter(|w| {
            w.request == p.request
                && w.admitted.is_some()
                && !w.writer.finished
                && w.writer.passes == p.row.pass
        }) {
            w.denied.record(p.row);
        }
    }
}
