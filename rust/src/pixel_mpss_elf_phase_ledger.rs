/* ELF_RUNTIME_PHASES_BEGIN */
//! Disjoint outer wall intervals, clipped to the first ELF reply's lifetime.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct PhaseLedger {
    publication: Option<u64>,
    completion: Option<u64>,
    last_end: Option<u64>,
    total: [u64; 2],
    pub(crate) calls: [u32; 2],
    pub(crate) invalid: bool,
}
impl PhaseLedger {
    pub(crate) fn record(&mut self, kind: usize, start: u64, end: u64, window: Option<(u64, Option<u64>)>) {
        if self.completion.is_some() || self.invalid { return; }
        let Some((publication, completion)) = window else {
            if self.publication.is_some() { self.invalid = true; }
            return;
        };
        if kind >= 2 || end < start || completion.is_some_and(|t| t < publication || t > end)
            || self.publication.is_some_and(|t| t != publication)
            || self.last_end.is_some_and(|t| start < t || completion.is_some_and(|d| d < t)) {
            self.invalid = true; return;
        }
        self.publication = Some(publication);
        self.completion = completion;
        let a = start.max(publication);
        let b = completion.map_or(end, |t| t.min(end));
        self.last_end = Some(end);
        if b <= a { return; }
        let Some(total) = self.total[kind].checked_add(b - a) else { self.invalid = true; return; };
        let Some(calls) = self.calls[kind].checked_add(1) else { self.invalid = true; return; };
        self.total[kind] = total;
        self.calls[kind] = calls;
    }
    pub(crate) fn summary(&self) -> Option<[u64; 4]> {
        if self.invalid { return None; }
        let span = self.completion?.checked_sub(self.publication?)?;
        let occupied = self.total[0].checked_add(self.total[1])?;
        Some([self.total[0], self.total[1], span.checked_sub(occupied)?, span])
    }
}
/* ELF_RUNTIME_PHASES_END */
