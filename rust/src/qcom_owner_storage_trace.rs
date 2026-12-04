//! Bounded metadata only. No transport, storage, memory or scheduling authority.
#![forbid(unsafe_code)]
use crate::qcom_glink_qmi::{Reply, RequestHandle};
use crate::qcom_qmi_router::Context;
use crate::qcom_modem_services::{Direction, Partition, StorageRequest};

pub const RECORDS: usize = 12;
pub const VECTORS: usize = 16;

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub struct StorageVector {
    pub request: u32,
    pub index: u32,
    pub sector: u32,
    pub sectors: u32,
    pub physical: u32,
}

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub struct StorageRecord {
/* STORAGE_GAP_BEGIN */
#[cfg(feature="sunfish-storage-interburst-work")]
    pub gap:Option<crate::sunfish_linux_rmtfs::gap_work::GapWork>,
/* STORAGE_GAP_END */
/* STARTUP_COSTS_BEGIN */
#[cfg(feature="sunfish-startup-storage-costs")]
    pub costs:Option<crate::sunfish_linux_rmtfs::costs::StepCosts>,
/* STARTUP_COSTS_END */
    pub ordinal: u32,
    pub node: u32,
    pub port: u32,
    pub transaction: u16,
    pub message: u16,
    pub partition: Option<Partition>,
    pub file: Option<u32>,
    pub argument: Option<u32>,
    pub direction: Option<bool>,
    pub force_sync: Option<bool>,
    pub vector_start: u32,
    pub vectors: u32,
    pub stored_vectors: u32,
    pub omitted_vectors: u32,
    pub result: Option<u16>,
    pub error: Option<u16>,
    pub value: Option<u64>,
    pub flags: u32,
    pub chunks: u64,
    pub received: Option<u64>,
    pub dispatched: Option<u64>,
    pub ready: Option<u64>,
    pub queued: Option<u64>,
    pub published: Option<u64>,
    pub done: Option<u64>,
    pub closed: Option<u64>,
}

#[derive(Clone, Debug, Default, Eq, PartialEq)]
pub struct StorageStartupTrace {
    pub records: [Option<StorageRecord>; RECORDS],
    pub vectors: [Option<StorageVector>; VECTORS],
    pub total: u32,
    pub omitted: u32,
    pub vector_total: u32,
    pub vector_omitted: u32,
}

struct State {
    trace: StorageStartupTrace,
    live: [Option<RequestHandle>; RECORDS],
    chunk_base: [u64; RECORDS],
}

pub(crate) struct Capture(State);
impl Capture {
    // Keep construction's temporary outside persistent runtime handoff frames.
    #[inline(never)]
    pub(crate) fn new() -> Self {
        Self(State { trace: StorageStartupTrace::default(),
            live: [None; RECORDS], chunk_base: [0; RECORDS] })
    }
    pub(crate) fn trace(&self) -> &StorageStartupTrace { &self.0.trace }
/* STARTUP_COSTS_BEGIN */
#[cfg(feature="sunfish-startup-storage-costs")]
    pub(crate) fn cost_step(&mut self,h:RequestHandle,start:Option<u64>,end:Option<u64>,before:Option<crate::sunfish_linux_rmtfs::costs::Snapshot>,after:Option<crate::sunfish_linux_rmtfs::costs::Snapshot>){
        if let Some(i)=self.index(h){let r=self.0.trace.records[i].as_mut().unwrap();if r.flags&4==0{r.costs.get_or_insert_with(Default::default).observe(start,end,before,after);}}
    }
/* STARTUP_COSTS_END */
/* STORAGE_GAP_BEGIN */
#[cfg(feature="sunfish-storage-interburst-work")]
    pub(crate) fn gap_step(&mut self,h:RequestHandle,s:Option<crate::sunfish_linux_rmtfs::gap_work::Snapshot>){
        if let Some(i)=self.index(h){let r=self.0.trace.records[i].as_mut().unwrap();if r.flags&4==0{r.gap.get_or_insert_with(Default::default).step(s);}}
    }
/* STORAGE_GAP_END */
    fn index(&self, handle: RequestHandle) -> Option<usize> {
        self.0.live.iter().position(|h| *h == Some(handle))
    }
    pub(crate) fn accept(&mut self, handle: RequestHandle, c: Context,
                        request: StorageRequest<'_>, clock: Option<fn() -> u64>) {
        if self.index(handle).is_some() { return; }
        let t = &mut self.0.trace;
        t.total = t.total.saturating_add(1);
        let Some(at) = t.records.iter().position(Option::is_none) else {
            t.omitted = t.omitted.saturating_add(1);
            if let StorageRequest::ReadWrite { iovecs, .. } = request {
                t.vector_total = t.vector_total.saturating_add(iovecs.len() as u32);
                t.vector_omitted = t.vector_omitted.saturating_add(iovecs.len() as u32);
            }
            return;
        };
        let mut r = StorageRecord { ordinal: t.total, node: c.peer.node, port: c.peer.port,
            transaction: c.transaction, message: c.message_id, flags: 1,
            received: clock.map(|c| c()), vector_start: t.vectors.iter().filter(|v|v.is_some()).count() as u32,
            ..StorageRecord::default() };
        match request {
            StorageRequest::Open(p) => r.partition = Some(p),
            StorageRequest::Close { handle } | StorageRequest::DeviceError { handle } => r.file = Some(handle),
            StorageRequest::Allocate { handle, bytes } => { r.file=Some(handle); r.argument=Some(bytes); }
            StorageRequest::ReadWrite { handle, direction, iovecs, force_sync } => {
                r.file=Some(handle); r.direction=Some(direction==Direction::Write); r.force_sync=Some(force_sync);
                r.vectors=iovecs.len() as u32;
                t.vector_total=t.vector_total.saturating_add(r.vectors);
                for (index,v) in iovecs.iter().enumerate() {
                    if let Some(slot)=t.vectors.iter_mut().find(|v|v.is_none()) {
                        *slot=Some(StorageVector {request:r.ordinal,index:index as u32,
                            sector:v.sector,sectors:v.sectors,physical:v.physical_address});
                        r.stored_vectors+=1;
                    } else { r.omitted_vectors+=1; }
                }
                t.vector_omitted=t.vector_omitted.saturating_add(r.omitted_vectors);
                if r.omitted_vectors!=0 { r.flags|=128; }
            }
        }
        t.records[at]=Some(r); self.0.live[at]=Some(handle);
    }
    pub(crate) fn dispatch(&mut self, h: RequestHandle, partition: Option<Partition>,
                          chunks: u64, clock: Option<fn()->u64>) {
        let Some(i)=self.index(h) else {return;};
        let r=self.0.trace.records[i].as_mut().unwrap();
        if r.flags&2==0 {
            r.flags|=2; r.partition=partition; r.dispatched=clock.map(|c|c()); self.0.chunk_base[i]=chunks;
        }
    }
    pub(crate) fn progress(&mut self,h:RequestHandle,chunks:u64) {
        if let Some(i)=self.index(h) {
            self.0.trace.records[i].as_mut().unwrap().chunks=chunks.saturating_sub(self.0.chunk_base[i]);
        }
    }
    pub(crate) fn ready(&mut self,h:RequestHandle,reply:Reply<'_>,clock:Option<fn()->u64>) {
        let Some(i)=self.index(h) else {return;};let r=self.0.trace.records[i].as_mut().unwrap();
        if r.flags&4!=0 {return;}
        r.flags|=4; r.ready=clock.map(|c|c());
        match reply {
            Reply::Failure{error}=>{r.result=Some(1);r.error=Some(error);}
            Reply::Success{optional_tlvs}=>{
                r.result=Some(0);r.error=Some(0);
                if optional_tlvs.len()>=3 && optional_tlvs[0]==0x10 {
                    let n=u16::from_le_bytes([optional_tlvs[1],optional_tlvs[2]]) as usize;
                    if [1,4,8].contains(&n) && optional_tlvs.len()==3+n {
                        let mut value=[0;8];value[..n].copy_from_slice(&optional_tlvs[3..]);r.value=Some(u64::from_le_bytes(value));
                    }
                }
            }
        }
    }
    pub(crate) fn queued(&mut self,h:RequestHandle,clock:Option<fn()->u64>) {
        let Some(i)=self.index(h) else {return;};let r=self.0.trace.records[i].as_mut().unwrap();
        if r.flags&4!=0 && r.flags&8==0 {r.flags|=8;r.queued=clock.map(|c|c());}
    }
    pub(crate) fn publication_candidates(&self)->[Option<RequestHandle>;RECORDS] {
        core::array::from_fn(|i|self.0.trace.records[i].filter(|r|r.flags&24==8).and(self.0.live[i]))
    }
    pub(crate) fn published(&mut self,h:RequestHandle,clock:Option<fn()->u64>) {
        let Some(i)=self.index(h) else {return;};let r=self.0.trace.records[i].as_mut().unwrap();
        if r.flags&24==8 {r.flags|=16;r.published=clock.map(|c|c());}
    }
    pub(crate) fn completed(&mut self,h:RequestHandle,clock:Option<fn()->u64>) {
        let Some(i)=self.index(h) else {return;};let r=self.0.trace.records[i].as_mut().unwrap();
        if r.flags&8==0 {return;}
        // Core validates the fully-published TX and exact busy remote intent.
        // An unobserved publication clock remains unknown; never stamp it here.
        r.flags|=16|32;r.done=clock.map(|c|c());
        self.0.live[i]=None;
    }
    pub(crate) fn closed(&mut self,node:u32,port:u32,clock:Option<fn()->u64>) {
        for r in self.0.trace.records.iter_mut().flatten() {
            if r.node==node && r.port==port && r.flags&64==0 {r.flags|=64;r.closed=clock.map(|c|c());}
        }
    }
}
