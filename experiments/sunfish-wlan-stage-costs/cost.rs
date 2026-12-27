// One serialized transport owner. These totals never feed scheduling or validation.
// Stage 0 DATA head to ACK decoded, 1 to applied, 2 to next DATA head.
use core::sync::atomic::{AtomicU32 as Word, Ordering::Relaxed};
struct Ledger {
    phase: Word, key: Word, peer: Word, tick: Word, polling: Word, poll_tick: Word,
    sample: [Word;54], totals: [Word;54], stats: [Word;6],
}
static LOG: Ledger = Ledger::new();
pub fn active() -> bool { LOG.phase.load(Relaxed) < 3 }
pub fn row(n: usize) -> [u32;6] {
    core::array::from_fn(|i| if n == 9 { LOG.stats[i].load(Relaxed) }
        else { LOG.totals[n*6+i].load(Relaxed) })
}
fn add(cell: &Word, n:u32) {
    cell.store(cell.load(Relaxed).saturating_add(n), Relaxed);
}
impl Ledger {
    const fn new() -> Self {
        Self { phase:Word::new(3), key:Word::new(0), peer:Word::new(0),
            tick:Word::new(0), polling:Word::new(0), poll_tick:Word::new(0),
            sample:[const {Word::new(0)};54], totals:[const {Word::new(0)};54],
            stats:[const {Word::new(0)};6] }
    }
    fn field(&self, i:usize) -> &Word { &self.sample[self.phase.load(Relaxed) as usize * 18 + i] }
    fn span(&self, now:u32) {
        let dt=now.wrapping_sub(self.tick.load(Relaxed));
        if dt >= 0x80000000 { self.phase.store(3,Relaxed); add(&self.stats[3],1); return; }
        self.field(0).store(dt,Relaxed);
        self.tick.store(now,Relaxed);
        if self.polling.load(Relaxed)!=0 {
            add(self.field(15),now.wrapping_sub(self.poll_tick.load(Relaxed)));
            self.poll_tick.store(now,Relaxed);
        }
    }
    #[inline(never)]
    fn head(&self,key:u32,peer:u32,now:u32) {
        if self.phase.load(Relaxed)==2 && key&65535>1 && self.key.load(Relaxed)==key-1
            && self.peer.load(Relaxed)==peer && self.polling.load(Relaxed)==0 {
            self.span(now);
            if self.phase.load(Relaxed)==2 {
                for (dst,src) in self.totals.iter().zip(&self.sample) {
                    add(dst,src.load(Relaxed));
                    if dst.load(Relaxed)==u32::MAX {self.stats[4].store(1,Relaxed);}
                }
                add(&self.stats[0],1);
            }
        } else if self.phase.load(Relaxed)<3 { add(&self.stats[1],1); }
        for x in &self.sample {x.store(0,Relaxed);}
        self.key.store(key,Relaxed); self.peer.store(peer,Relaxed);
        self.polling.store(0,Relaxed); self.tick.store(now,Relaxed); self.phase.store(0,Relaxed);
    }
    fn ack(&self,key:u32,peer:u32,kind:usize,now:u32) {
        let phase=self.phase.load(Relaxed);
        if self.key.load(Relaxed)==key && self.peer.load(Relaxed)==peer &&
            ((phase==0 && kind==super::ACK_RX) || (phase==1 && kind==super::ACK_APPLIED)) {
            self.span(now);
            if self.phase.load(Relaxed)==phase { self.phase.store(phase+1,Relaxed); }
        }
    }
    fn begin(&self,now:u32) {
        self.polling.store(1,Relaxed); self.poll_tick.store(now,Relaxed);
        add(self.field(12),1);
    }
    fn end(&self,now:u32,idle:bool,pending:bool) {
        if self.polling.load(Relaxed)==0 {add(&self.stats[5],1);return;}
        self.polling.store(0,Relaxed);
        add(self.field(15),now.wrapping_sub(self.poll_tick.load(Relaxed)));
        if idle { add(self.field(13),1); }
        if pending { add(self.field(14),1); }
    }
    #[inline(never)]
    fn operation(&self, category:usize, write:bool, times:&[Option<u64>;4], ok:bool) {
        let [Some(a),Some(b),Some(c),Some(d)]=*times else {add(&self.stats[2],1); return;};
        if !ok || category>3 || a>b || b>c || c>d || d-a>=0x80000000 {
            add(&self.stats[2],1); return;
        }
        let (pre,body,post)=((b-a) as u32,(c-b) as u32,(d-c) as u32);
        add(self.field(1),1); add(self.field(2),pre); add(self.field(3),post); add(self.field(4),body);
        let col=match category { 0=>6, 1=>7, 2=>8, _ if write=>9, _=>10 };
        add(self.field(col),body);
        if self.polling.load(Relaxed)!=0 {
            add(self.field(11),1); add(self.field(16),pre+post); add(self.field(17),body);
        }
        if category==1 { add(self.field(5),1); }
    }
}
pub(super) fn head(key:u32,peer:u32,now:u32) { LOG.head(key,peer,now); }
pub(super) fn ack(key:u32,peer:u32,kind:usize,now:u32) { LOG.ack(key,peer,kind,now); }
pub(crate) fn operation(category:usize,write:bool,times:&[Option<u64>;4],ok:bool) {
    if active() { LOG.operation(category,write,times,ok); }
}
pub(crate) fn poll(clock:Option<fn()->u64>,end:bool,idle:bool,pending:bool) {
    if !active() {return;}
    let Some(clock)=clock else {add(&LOG.stats[5],1); return;};
    if end { LOG.end(clock() as u32,idle,pending); } else { LOG.begin(clock() as u32); }
}
// Called at boot opt-in and on completion/close. Never publish a partial interval.
pub fn stop() {
    LOG.phase.store(3, Relaxed);
    LOG.polling.store(0, Relaxed);
}
