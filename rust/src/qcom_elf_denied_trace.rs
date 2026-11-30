//! Scalar observations only; Session owns exact target and lifecycle.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct ElfDeniedReturn {
    pub pass: u32,
    pub start: Option<u64>,
    pub intent: u32,
    pub requested: Option<u32>,
    pub before: u32,
    pub returned: Option<u32>,
    pub after: u32,
    pub promotion: u32,
    pub revokes: u32,
    pub free: u32,
    pub eligible: u32,
    pub next: u32,
    pub backing_before: Option<u32>,
    pub backing_after: Option<u32>,
    pub reused_after: Option<u32>,
    pub state_before: u32,
    pub state_returned: Option<u32>,
    pub state_after: u32,
}
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct ElfDeniedRevoke {
    pub intent: u32,
    pub command: u16,
    pub chunk: u32,
    pub remaining: u32,
    pub after_pass: u32,
}
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct ElfDeniedTrace {
    pub records: [Option<ElfDeniedReturn>; 12],
    pub count: u32,
    pub omitted: u32,
    pub revokes: u32,
    pub overflow: bool,
    pub last_revoke: Option<ElfDeniedRevoke>,
    pub promotions: [u32; 3],
}
impl ElfDeniedTrace {
    pub(crate) fn record(&mut self, r: ElfDeniedReturn) {
        self.count = match self.count.checked_add(1) {
            Some(n) => n,
            None => {
                self.overflow = true;
                u32::MAX
            }
        };
        if let Some(n) = self.promotions.get_mut(r.promotion as usize) {
            *n = n.saturating_add(1);
        }
        if let Some(slot) = self.records.iter_mut().find(|s| s.is_none()) {
            *slot = Some(r);
        } else {
            self.records.copy_within(5..12, 4);
            self.records[11] = Some(r);
            self.omitted = self.omitted.saturating_add(1);
        }
    }
    pub(crate) fn revoke(&mut self, r: ElfDeniedRevoke) {
        self.revokes = match self.revokes.checked_add(1) {
            Some(n) => n,
            None => {
                self.overflow = true;
                u32::MAX
            }
        };
        self.last_revoke = Some(r);
    }
}
const _: () = {
    assert!(core::mem::size_of::<ElfDeniedTrace>() <= 2048);
};
