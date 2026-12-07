/* SERVICE_IO_BEGIN */
//! Scoped diagnostic timing around the existing, unchanged service pass.
use super::*;
impl RuntimeDomain {
    pub(super) fn service_pass_with_elf_io(&mut self, state: &mut Startup) -> Result<(), u32> {
/* ELF_FULL_SERVICE_BEGIN */
        // Publication and receive work may occur inside this same service call.
        // These counters observe work; they never authorize a transport action.
        #[cfg(feature = "sunfish-elf-full-service-costs")]
        let eligible = matches!(self.stage.as_ref(), Some(Stage::Services(owner))
            if owner.service_registry_trace().elf.is_none_or(|elf| elf.done.is_none()));
        #[cfg(not(feature = "sunfish-elf-full-service-costs"))]
/* ELF_FULL_SERVICE_END */
        let eligible = match self.stage.as_ref() {
            Some(Stage::Services(owner)) => owner.elf_bounded_trace_matches()
                && owner.service_registry_trace().elf.is_some_and(|e| e.published.is_some() && e.done.is_none()),
            _ => false,
        };
        let opened = if eligible {
            self.elf_service_io[0] = self.elf_service_io[0].saturating_add(1);
            let Some(Stage::Services(owner)) = self.stage.as_mut() else { unreachable!() };
            let opened = owner.with_io(|io| {
                if io.owner_timing().enabled() { false } else { io.owner_timing_enable(true); true }
            });
            let index = if opened { 1 } else { 2 };
            self.elf_service_io[index] = self.elf_service_io[index].saturating_add(1);
            opened
        } else { false };
        let result = self.service_pass(state);
        if opened {
            if let Some(Stage::Services(owner)) = self.stage.as_mut() {
                owner.with_io(|io| io.owner_timing_enable(false));
            }
        }
        if eligible && result.is_err() {
            self.elf_service_io[3] = self.elf_service_io[3].saturating_add(1);
        }
        result
    }
}
/* SERVICE_IO_END */
