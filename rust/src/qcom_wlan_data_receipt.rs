//! Observe one WLAN DATA cycle without reading or changing either FIFO.
use core::sync::atomic::{AtomicU32, Ordering::Relaxed};

const MISSING: u32 = u32::MAX;
#[path="qcom_wlan_stage_costs.rs"]
pub mod costs;
const SLOTS: usize = 4;
static HANDOFF: [AtomicU32; 6] = [const { AtomicU32::new(0) }; 6];
pub fn handoff_count(i: usize) { HANDOFF[i].fetch_add(1, Relaxed); }
pub fn handoffs() -> [u32;6] { core::array::from_fn(|i| HANDOFF[i].load(Relaxed)) }
static RATE: [AtomicU32; 6] = [const { AtomicU32::new(0) }; 6];
pub fn rates() -> [u32;6] { core::array::from_fn(|i| RATE[i].load(Relaxed)) }
const TAIL: usize = 0;
pub(crate) const DONE: usize = 1;
pub(crate) const ACK_RX: usize = 2;
pub(crate) const ACK_APPLIED: usize = 3;
pub(crate) const HELD: usize = 4;
pub(crate) const ROUTER: usize = 5;
pub(crate) const SERVICE: usize = 6;
pub(crate) const HANDLER: usize = 7;
pub(crate) const ACCEPT: usize = 8;
pub(crate) const WRITER_ENTER: usize = 9;
pub(crate) const WRITER_RETURN: usize = 10;
pub(crate) const LOOP_END: usize = 11;
pub(crate) const WORK_END: usize = 12;
pub(crate) const OWNER_END: usize = 13;
pub(crate) const DISPATCH_END: usize = 14;
#[derive(Clone, Copy)]
pub enum DispatchGap {
    DataReturn = 15,
    TftpEnd,
    RegistryEnd,
    StorageEnd,
    ServiceEnd,
    NextDispatch,
}

const PHASES: usize = DispatchGap::NextDispatch as usize + 1;
static SEQUENCE: AtomicU32 = AtomicU32::new(0);

struct Cycle {
    local_block: AtomicU32,
    peer: AtomicU32,
    sequence: AtomicU32,
    head: AtomicU32,
    left: AtomicU32,
    rx_bytes_at_tail: AtomicU32,
    marks: [AtomicU32; PHASES],
}

impl Cycle {
    const fn new() -> Self {
        Self {
            local_block: AtomicU32::new(MISSING),
            peer: AtomicU32::new(MISSING),
            sequence: AtomicU32::new(0),
            head: AtomicU32::new(0),
            left: AtomicU32::new(0),
            rx_bytes_at_tail: AtomicU32::new(MISSING),
            marks: [const { AtomicU32::new(MISSING) }; PHASES],
        }
    }

    fn matches(&self, key: u32, peer: u32) -> bool {
        self.local_block.load(Relaxed) == key && self.peer.load(Relaxed) == peer
    }

    fn begin(&self, key: u32, peer: u32, head: u32, left: u32, sequence: u32) {
        self.peer.store(peer, Relaxed);
        self.head.store(head, Relaxed);
        self.left.store(left, Relaxed);
        self.rx_bytes_at_tail.store(MISSING, Relaxed);
        for mark in &self.marks {
            mark.store(MISSING, Relaxed);
        }
        self.sequence.store(sequence, Relaxed);
        self.local_block.store(key, Relaxed);
    }

    fn mark(&self, kind: usize, tick: u32) {
        let delta = tick.wrapping_sub(self.head.load(Relaxed));
        let _ = self.marks[kind].compare_exchange(MISSING, delta, Relaxed, Relaxed);
    }

    fn advance_tail(&self, consumed: u32, unread: u32, clock: fn() -> u64) {
        let left = self.left.load(Relaxed);
        if left == 0 {
            return;
        }
        self.left.store(left.saturating_sub(consumed), Relaxed);
        if consumed >= left {
            self.rx_bytes_at_tail.store(unread, Relaxed);
            self.mark(TAIL, clock() as u32);
        }
    }
}

static CYCLES: [Cycle; SLOTS] = [const { Cycle::new() }; SLOTS];

fn packet_key(local: u32, packet: &[u8], opcode: u8) -> Option<(u32, usize)> {
    if !(0x5100..=0x51ff).contains(&local) {
        return None;
    }
    let [0, actual, hi, lo] = <[u8; 4]>::try_from(packet.get(..4)?).ok()? else {
        return None;
    };
    if actual != opcode || (opcode == 4 && packet.len() != 4) {
        return None;
    }
    let block = u16::from_be_bytes([hi, lo]);
    Some(((local << 16) | u32::from(block), usize::from(block) % SLOTS))
}

pub(crate) fn started(local: u32, peer: u32, packet: &[u8], head: u64, left: usize) {
    let Some((key, slot)) = packet_key(local, packet, 3) else { return; };
    let cycle = &CYCLES[slot];
    // Keep the first send's endpoints and timestamps across retransmits.
    if !cycle.matches(key, peer) {
        // Consecutive first DATA heads only. Ignore repeat and skipped blocks.
        let previous = &CYCLES[(slot + SLOTS - 1) % SLOTS];
        if key & 0xffff > 1 && previous.matches(key - 1, peer) {
            let delta = (head as u32).wrapping_sub(previous.head.load(Relaxed));
            let ack = previous.marks[ACK_RX].load(Relaxed);
            let apply = previous.marks[ACK_APPLIED].load(Relaxed);
            if ack <= apply && apply <= delta && delta < 0x80000000 {
                for (i, value) in [1, delta, ack, apply - ack, delta - apply].into_iter().enumerate() {
                    RATE[i].store(RATE[i].load(Relaxed).saturating_add(value), Relaxed);
                }
                RATE[5].fetch_max(delta, Relaxed);
            }
        }
        costs::head(key,peer,head as u32);
        cycle.begin(key, peer, head as u32, left as u32, SEQUENCE.fetch_add(1, Relaxed).wrapping_add(1));
    }
}

pub(crate) fn tail(consumed: usize, unread: u32, clock: Option<fn() -> u64>) {
    if consumed != 0 && let Some(clock) = clock {
        for cycle in &CYCLES {
            cycle.advance_tail(consumed as u32, unread, clock);
        }
    }
}

pub(crate) fn observed(local: u32, peer: u32, packet: &[u8], kind: usize, clock: Option<fn() -> u64>) {
    let opcode = if kind == DONE { 3 } else { 4 };
    if let Some((key, slot)) = packet_key(local, packet, opcode)
        && CYCLES[slot].matches(key, peer)
        && let Some(clock) = clock
    {
        let now=clock() as u32;
        CYCLES[slot].mark(kind, now);
        costs::ack(key,peer,kind,now);
    }
}

pub(crate) fn pending_phase(kind: usize, clock: fn() -> u64) {
    for cycle in &CYCLES {
        if cycle.marks[HELD].load(Relaxed) != MISSING
            && cycle.marks[ACK_APPLIED].load(Relaxed) == MISSING
            && cycle.marks[kind].load(Relaxed) == MISSING
            // Seal each measurement at its own completion boundary.
            && (!(WRITER_ENTER..=DISPATCH_END).contains(&kind)
                || cycle.marks[DISPATCH_END].load(Relaxed) == MISSING)
            && (kind <= DISPATCH_END || (cycle.marks[DISPATCH_END].load(Relaxed) != MISSING
                && cycle.marks[ROUTER].load(Relaxed) == MISSING))
        {
            cycle.mark(kind, clock() as u32);
        }
    }
}

// The latest matched full sample is shared by both panel rows.
fn selected() -> Option<&'static Cycle> {
    let active = CYCLES.iter().filter(|c| c.local_block.load(Relaxed) != MISSING);
    let best = active.clone().filter(|c| {
        c.marks[DONE].load(Relaxed) != MISSING && c.marks[ACK_APPLIED].load(Relaxed) != MISSING
    }).max_by_key(|c| c.sequence.load(Relaxed))
      .or_else(|| active.max_by_key(|c| c.sequence.load(Relaxed)));
    best
}

pub fn phases() -> [u32; 6] {
    selected().map_or([MISSING; 6], |cycle| {
        let [held, router, service, handler, accept] =
            [HELD, ROUTER, SERVICE, HANDLER, ACCEPT].map(|kind| cycle.marks[kind].load(Relaxed));
        [cycle.local_block.load(Relaxed) & 0xffff, held, router, service, handler, accept]
    })
}

const ROUTER_WORK: [usize; 6] = [
    WRITER_ENTER, WRITER_RETURN, LOOP_END, WORK_END, OWNER_END, DISPATCH_END,
];

fn router_marks(cycle: &Cycle) -> [u32; 6] {
    ROUTER_WORK.map(|kind| cycle.marks[kind].load(Relaxed))
}

pub fn router_work() -> [u32; 6] {
    selected().map_or([MISSING; 6], router_marks)
}

#[cfg(test)]
pub(crate) fn router_work_for_ack(local: u32, peer: u32, packet: &[u8]) -> Option<[u32; 6]> {
    let (key, slot) = packet_key(local, packet, 4)?;
    let cycle = &CYCLES[slot];
    cycle.matches(key, peer).then(|| router_marks(cycle))
}

#[inline(always)]
pub fn dispatch_gap_phase(phase: DispatchGap, clock: fn() -> u64) {
    pending_phase(phase as usize, clock);
}

pub fn dispatch_gap() -> [u32; 6] {
    selected().map_or([MISSING; 6], gap_marks)
}

fn gap_marks(cycle: &Cycle) -> [u32; 6] {
    let first = DispatchGap::DataReturn as usize;
    core::array::from_fn(|i| cycle.marks[first + i].load(Relaxed))
}

#[cfg(test)]
pub(crate) fn dispatch_gap_for_ack(local: u32, peer: u32, packet: &[u8]) -> Option<[u32; 6]> {
    let (key, slot) = packet_key(local, packet, 4)?;
    let cycle = &CYCLES[slot];
    cycle.matches(key, peer).then(|| gap_marks(cycle))
}

pub fn recent_work() -> [u32; 6] {
    let mut result = [MISSING; 6];
    let mut before = u32::MAX;
    for pair in result.chunks_exact_mut(2) {
        let sample = CYCLES.iter().filter(|cycle| {
            cycle.sequence.load(Relaxed) < before
                && cycle.marks[ACK_RX].load(Relaxed) != MISSING
                && cycle.marks[ACK_APPLIED].load(Relaxed) != MISSING
        }).max_by_key(|cycle| cycle.sequence.load(Relaxed));
        let Some(cycle) = sample else { break; };
        before = cycle.sequence.load(Relaxed);
        pair[0] = cycle.local_block.load(Relaxed) & 0xffff;
        pair[1] = cycle.marks[ACK_APPLIED].load(Relaxed)
            .checked_sub(cycle.marks[ACK_RX].load(Relaxed)).unwrap_or(MISSING);
    }
    result
}

pub fn latest() -> [u32; 6] {
    selected().map_or([MISSING; 6], |c| [
        c.local_block.load(Relaxed) & 0xffff,
        c.marks[TAIL].load(Relaxed),
        c.marks[DONE].load(Relaxed),
        c.marks[ACK_RX].load(Relaxed),
        c.marks[ACK_APPLIED].load(Relaxed),
        c.rx_bytes_at_tail.load(Relaxed),
    ])
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cycle_matches_data_and_ack_and_preserves_separate_receipts() {
        assert_eq!(packet_key(0x5101, &[0, 3, 0, 8, 42], 3), packet_key(0x5101, &[0, 4, 0, 8], 4));
        assert_eq!(packet_key(0x5101, &[0, 4, 0, 8, 0], 4), None);
        assert_eq!(packet_key(0x5001, &[0, 4, 0, 8], 4), None);
        let cycle = Cycle::new();
        cycle.begin(0x5101_0008, 0x22, u32::MAX - 2, 24, 1);
        assert!(cycle.matches(0x5101_0008, 0x22));
        assert!(!cycle.matches(0x5101_0008, 0x23));
        cycle.advance_tail(16, 0, || 3);
        assert_eq!(cycle.marks[TAIL].load(Relaxed), MISSING);
        cycle.advance_tail(8, 48, || 5);
        cycle.mark(ACK_RX, 10);
        cycle.mark(DONE, 20);
        cycle.mark(ACK_APPLIED, 30);
        cycle.mark(ACK_RX, 40);
        cycle.mark(HELD, 12);
        cycle.mark(ROUTER, 14);
        cycle.mark(SERVICE, 16);
        cycle.mark(HANDLER, 18);
        cycle.mark(ACCEPT, 19);
        assert_eq!(cycle.marks.each_ref().map(|mark| mark.load(Relaxed)),
            [8, 23, 13, 33, 15, 17, 19, 21, 22,
                MISSING, MISSING, MISSING, MISSING, MISSING, MISSING,
                MISSING, MISSING, MISSING, MISSING, MISSING, MISSING]);
        assert_eq!(cycle.rx_bytes_at_tail.load(Relaxed), 48);
    }
}

pub fn router_returned(clock: fn() -> u64) { pending_phase(ROUTER, clock); }
