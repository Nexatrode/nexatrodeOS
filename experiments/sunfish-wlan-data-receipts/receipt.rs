//! Observe one WLAN DATA cycle without reading or changing either FIFO.
use core::sync::atomic::{AtomicU32, Ordering::Relaxed};

const MISSING: u32 = u32::MAX;
const SLOTS: usize = 4;
const TAIL: usize = 0;
pub(crate) const DONE: usize = 1;
pub(crate) const ACK_RX: usize = 2;
pub(crate) const ACK_APPLIED: usize = 3;
static SEQUENCE: AtomicU32 = AtomicU32::new(0);

struct Cycle {
    local_block: AtomicU32,
    peer: AtomicU32,
    sequence: AtomicU32,
    head: AtomicU32,
    left: AtomicU32,
    rx_bytes_at_tail: AtomicU32,
    marks: [AtomicU32; 4],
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
            marks: [const { AtomicU32::new(MISSING) }; 4],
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
        CYCLES[slot].mark(kind, clock() as u32);
    }
}

pub(crate) fn latest() -> [u32; 6] {
    let active = CYCLES.iter().filter(|c| c.local_block.load(Relaxed) != MISSING);
    let best = active.clone().filter(|c| {
        c.marks[DONE].load(Relaxed) != MISSING && c.marks[ACK_APPLIED].load(Relaxed) != MISSING
    }).max_by_key(|c| c.sequence.load(Relaxed))
      .or_else(|| active.max_by_key(|c| c.sequence.load(Relaxed)));
    best.map_or([MISSING; 6], |c| [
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
        assert_eq!(cycle.marks.each_ref().map(|mark| mark.load(Relaxed)), [8, 23, 13, 33]);
        assert_eq!(cycle.rx_bytes_at_tail.load(Relaxed), 48);
    }
}
