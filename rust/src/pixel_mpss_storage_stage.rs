//! Separate construction temporaries from the first service/transfer stack.
use super::*;
impl RuntimeDomain {
    #[inline(never)]
    pub(super) fn prepare_storage_startup_stage(&mut self) -> Result<(), u32> {
        let Some(Stage::Opening(opening)) = self.stage.take() else {
            return Err(0x30);
        };
        let adapter = match opening.into_adapter() {
            Ok(adapter) => adapter,
            Err(opening) => {
                self.stage = Some(Stage::Opening(opening));
                return Err(0x31);
            }
        };
        self.stage = Some(Stage::Adapter(adapter));
        let Some(Stage::Adapter(adapter)) = self.stage.take() else {
            return Err(0x32);
        };
        let mut owner = match ModemOwner::attach_linux_ipa_retained(
            adapter,
            GENERATION,
            IPA_SHARED_BYTES,
            self.hz,
        ) {
            Ok(owner) => owner,
            Err((_error, adapter)) => {
                self.stage = Some(Stage::Adapter(adapter));
                return Err(0x33);
            }
        };
        owner.set_rmtfs_event_clock(counter);
        self.stage = Some(Stage::Services(owner));
        Ok(())
    }
}
