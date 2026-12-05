/* ELF_RUNTIME_PHASES_BEGIN */
//! Outer runtime phase coverage; nested router work belongs to service time.
use super::*;
#[path="pixel_mpss_elf_phase_ledger.rs"]
mod ledger;
pub(crate) use ledger::PhaseLedger;
pub(super) fn elf_phase_window(owner: &ModemOwner) -> Option<(u64, Option<u64>)> {
    if !owner.elf_bounded_trace_matches() { return None; }
    owner.service_registry_trace().elf.and_then(|e| e.published.map(|p| (p, e.done)))
}
impl RuntimeDomain {
    pub(super) fn record_elf_phase(&mut self, kind: usize, start: u64, end: u64) {
        let window = match self.stage.as_ref() {
            Some(Stage::Services(owner)) => elf_phase_window(owner),
            _ => None,
        };
        self.elf_runtime_phases.record(kind, start, end, window);
    }
    pub(super) fn service_pass_with_elf_phases(&mut self, state: &mut Startup) -> Result<(), u32> {
        let start = counter();
        let result = self.service_pass_with_elf_io(state);
        let end = counter();
        self.record_elf_phase(1, start, end);
        result
    }
    pub(super) fn show_elf_runtime_phases(&self, d: &Display, owner: &ModemOwner) {
        d.replace_line(1, "ELF RUNTIME PHASES");
        d.header_label(4, "SERVICE ELIG OPEN ALREADY ERR");
        d.header_row(4, true, &self.elf_service_io.map(|v| (v, 8)));
        d.header_label(5, "OUTER ROUTER SERVICE GAP TOTAL / N BAD");
        d.wire_row(5, 2, &core::array::from_fn::<_,4,_>(|i|
            (self.time_from_us(Some(0), self.elf_runtime_phases.summary().map(|v| v[i])), 8)));
        d.wire_row(5, 3, &[
            (self.elf_runtime_phases.calls[0], 8), (self.elf_runtime_phases.calls[1], 8),
            (u32::from(self.elf_runtime_phases.invalid), 8),
        ]);
    }
}
/* ELF_RUNTIME_PHASES_END */
