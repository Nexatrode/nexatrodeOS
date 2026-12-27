//! Exact first published ELF reply: transport consumption and RX_DONE visibility.
//! Observations only; no selector, buffer-retirement or credit decisions.
use super::*;
/* ELF_QUEUE_IO_COSTS_BEGIN */
#[cfg(feature="sunfish-elf-queue-io-costs")]
#[path="qcom_elf_checked_costs.rs"]mod checked_costs;
#[cfg(feature="sunfish-elf-queue-io-costs")]
pub use checked_costs::ElfCheckedCosts;
/* ELF_QUEUE_IO_COSTS_END */
/* ELF_TX4_IO_WORK_BEGIN */
#[cfg(feature="sunfish-elf-tx4-io-work")]
#[path="qcom_elf_transmit_work.rs"]mod transmit_work;
#[cfg(feature="sunfish-elf-tx4-io-work")]
pub use transmit_work::{ElfTransmitWork,ElfTransmitRecord};
/* ELF_TX4_IO_WORK_END */
/* ELF_ADMISSION_RX_WORK_BEGIN */
#[cfg(feature="sunfish-elf-admission-rx-work")]
#[path="qcom_elf_receive_work.rs"]
mod receive_work;
#[cfg(feature="sunfish-elf-admission-rx-work")]
pub use receive_work::{ElfReceiveWork,ElfReceiveRecord};
/* ELF_ADMISSION_RX_WORK_END */
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct ElfReplyFifo {
    pub remote_intent:u32,
    pub armed_at:Option<u64>,
    pub unread_at_arm:u32,
    pub core_done_at:Option<u64>,
    pub fifo:RegistryReplyFifo,
}
pub(super) struct ElfReplyWatch {
/* ELF_SAMPLES_BEGIN */
    #[cfg(feature="sunfish-elf-sample-callers")]
    pub(super) sample_costs:ElfSampleCosts,
/* ELF_SAMPLES_END */
/* ELF_QUEUE_IO_COSTS_BEGIN */
    #[cfg(feature="sunfish-elf-queue-io-costs")]
    costs:ElfCheckedCosts,
/* ELF_QUEUE_IO_COSTS_END */
/* ELF_TX4_IO_WORK_BEGIN */
    #[cfg(feature="sunfish-elf-tx4-io-work")]
    tx_work:ElfTransmitWork,
/* ELF_TX4_IO_WORK_END */
    pub(super) window:RegistryReplyWindow,
/* ELF_ADMISSION_RX_WORK_BEGIN */
    #[cfg(feature="sunfish-elf-admission-rx-work")]
    work:ElfReceiveWork,
/* ELF_ADMISSION_RX_WORK_END */
    request:RequestHandle,
    remote_intent:u32,
    armed_at:Option<u64>,
    unread_at_arm:u32,
    core_done_at:Option<u64>,
}
impl<I:Io> Adapter<I> {
/* ELF_ADMISSION_RECEIPT_BEGIN */
    #[cfg(feature="sunfish-elf-admission-receipt")]
    pub(super) fn active_receipt(&self, request: RequestHandle) -> bool {
        self.ring.elf_reply.as_ref().is_some_and(|watch|
            watch.request == request && !watch.window.trace.finished)
    }

    #[cfg(feature="sunfish-elf-admission-receipt")]
    pub(super) fn record_receipt_check(
        &mut self, request: RequestHandle, before: ElfRetryCounters,
        after: ElfRetryCounters, site: [u32; 2], failed: bool,
    ) {
        if let Some(watch) = self.ring.elf_reply.as_mut()
            .filter(|watch| watch.request == request && !watch.window.trace.finished)
        {
            watch.tx_work.record_receipt_check(site, failed,
                [before.all, after.all], [before.profile, after.profile]);
        }
    }
/* ELF_ADMISSION_RECEIPT_END */
/* ELF_SAMPLES_BEGIN */
    #[cfg(feature="sunfish-elf-sample-callers")]
    pub fn elf_sample_costs(&self)->Option<&ElfSampleCosts>{self.ring.elf_reply.as_ref().map(|w|&w.sample_costs)}
/* ELF_SAMPLES_END */
/* ELF_QUEUE_IO_COSTS_BEGIN */
    #[cfg(feature="sunfish-elf-queue-io-costs")]
    pub fn elf_checked_costs(&self)->Option<&ElfCheckedCosts>{self.ring.elf_reply.as_ref().map(|w|&w.costs)}
/* ELF_QUEUE_IO_COSTS_END */
/* ELF_TX4_IO_WORK_BEGIN */
    #[cfg(feature="sunfish-elf-tx4-io-work")]
    pub fn elf_transmit_work(&self)->Option<&ElfTransmitWork>{self.ring.elf_reply.as_ref().map(|w|&w.tx_work)}
/* ELF_TX4_IO_WORK_END */
/* ELF_ADMISSION_RX_WORK_BEGIN */
    #[cfg(feature="sunfish-elf-admission-rx-work")]
    pub fn elf_receive_work(&self)->Option<&ElfReceiveWork>{self.ring.elf_reply.as_ref().map(|w|&w.work)}
/* ELF_ADMISSION_RX_WORK_END */
    pub fn elf_reply_fifo(&self)->Option<ElfReplyFifo> {
        self.ring.elf_reply.as_ref().map(|w|ElfReplyFifo {
            remote_intent:w.remote_intent,armed_at:w.armed_at,
            unread_at_arm:w.unread_at_arm,core_done_at:w.core_done_at,fifo:w.window.trace,
        })
    }
    pub(super) fn arm_elf_reply_fifo(&mut self,published:Transmit) {
        if self.ring.elf_reply.is_some(){return;}
        let Transmit::Session(Published::Data{remote_intent,last_fragment:true})=published else{return;};
        let Some((request,_))=self.session.elf_reply_fifo_target() else{return;};
        let Some(length)=self.ring.rx_bytes else{return;};
        // Reuse the successful checked writer's validated cursor pair.
        let unread=ring_distance(self.ring.words[2],self.ring.words[3],length);
        let at=self.ring.first_server_check_clock.map(|clock|clock());
/* ELF_QUEUED_WORK_BEGIN */
        #[cfg(feature="sunfish-elf-queued-work")]
        self.finish_elf_queued_work(request,at,self.ring.first_server_check_clock);
/* ELF_QUEUED_WORK_END */
        self.ring.elf_reply=Some(ElfReplyWatch {
/* ELF_QUEUE_IO_COSTS_BEGIN */
            #[cfg(feature="sunfish-elf-queue-io-costs")]
            costs:ElfCheckedCosts::new(self.ring.io.elf_io_totals(),self.ring.io.elf_io_detail_calls()),
/* ELF_QUEUE_IO_COSTS_END */
/* ELF_TX4_IO_WORK_BEGIN */
            #[cfg(feature="sunfish-elf-tx4-io-work")]
            tx_work:ElfTransmitWork{/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
window_calls:[self.ring.io.ordinary_return_io_calls(),None],
/* ELF_WINDOW_COVERAGE_END */
bytes:Some(0),arm_calls:self.ring.io.elf_io_calls(),..Default::default()},
/* ELF_TX4_IO_WORK_END */
/* ELF_SAMPLES_BEGIN */
            #[cfg(feature="sunfish-elf-sample-callers")]
            sample_costs:ElfSampleCosts::default(),
/* ELF_SAMPLES_END */
            window:RegistryReplyWindow::new(distance(self.ring.words[0],self.ring.words[1]),unread,at),
/* ELF_ADMISSION_RX_WORK_BEGIN */
            #[cfg(feature="sunfish-elf-admission-rx-work")]
            work:ElfReceiveWork{arm_io:self.ring.io.elf_io_totals().map(|v|[v[0],v[1],v[2],v[3]]),..ElfReceiveWork::default()},
/* ELF_ADMISSION_RX_WORK_END */
            request,remote_intent,armed_at:at,unread_at_arm:unread as u32,core_done_at:None,
        });
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
        self.ring.io.elf_domain_begin();
/* ELF_DOMAIN_PHASES_END */
    }
    pub(super) fn observe_elf_reply_receipt(&mut self,event:&Receive,size:usize) {
        let Some(w)=self.ring.elf_reply.as_mut().filter(|w|!w.window.trace.finished)else{return;};
/* ELF_QUEUE_IO_COSTS_BEGIN */
        #[cfg(feature="sunfish-elf-queue-io-costs")]
        w.costs.observe(self.ring.io.elf_io_totals(),self.ring.io.elf_io_detail_calls());
/* ELF_QUEUE_IO_COSTS_END */
/* ELF_TX4_IO_WORK_BEGIN */
        #[cfg(feature="sunfish-elf-tx4-io-work")]
        {w.tx_work.last_rx_calls=self.ring.io.elf_io_calls();}
/* ELF_TX4_IO_WORK_END */
/* ELF_ADMISSION_RX_WORK_BEGIN */
        #[cfg(feature="sunfish-elf-admission-rx-work")]
        {
            // This is the latest successful cursor-sample START, not decode time.
            let h=RegistryWireHeader::read(&self.ring.record[..size],false,w.window.rx.last_sample_start);
            let io=self.ring.io.elf_io_totals().map(|v|[v[0],v[1],v[2],v[3]]);
            w.work.record(h,size,io,matches!(event,Receive::Session(Event::ReplyRxDone(h))if *h==w.request));
        }
/* ELF_ADMISSION_RX_WORK_END */
        // Accept only the normal decoder's generation/session-bound receipt.
        // A remote-intent number alone can be reused and is not an identity.
        if !matches!(event,Receive::Session(Event::ReplyRxDone(h))if *h==w.request){return;}
/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
{w.tx_work.window_calls[1]=self.ring.io.ordinary_return_io_calls();}
/* ELF_WINDOW_COVERAGE_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
        self.ring.io.elf_domain_finish();
/* ELF_DOMAIN_PHASES_END */
        let Some(length)=self.ring.rx_bytes else{return;};
        w.core_done_at=self.session.elf_window_trace()
            .and_then(|t|t.receipts.iter().flatten().find(|r|r.target)).and_then(|r|r.at);
        w.window.finish(ring_distance(self.ring.words[2],self.ring.words[3],length),size);
    }
}
/* ELF_ADMISSION_RX_WORK_BEGIN */
#[cfg(not(feature="sunfish-elf-admission-rx-work"))]
/* ELF_ADMISSION_RX_WORK_END */
const _:()={assert!(::core::mem::size_of::<ElfReplyWatch>()<=4096);};
/* ELF_ADMISSION_RX_WORK_BEGIN */
#[cfg(feature="sunfish-elf-admission-rx-work")]
/* ELF_SAMPLES_BEGIN */
#[cfg(not(feature="sunfish-elf-sample-callers"))]
/* ELF_SAMPLES_END */
const _:()={assert!(::core::mem::size_of::<ElfReplyWatch>()<=8192);};
/* ELF_SAMPLES_BEGIN */
#[cfg(feature="sunfish-elf-sample-callers")]
const _:()={assert!(::core::mem::size_of::<ElfReplyWatch>()<=12288);};
/* ELF_SAMPLES_END */
/* ELF_ADMISSION_RX_WORK_END */
/* ELF_TX4_IO_WORK_BEGIN */
#[cfg(feature="sunfish-elf-tx4-io-work")]
impl<I:Io> Ring<I>{
 pub(super) fn observe_elf_committed_tx(&mut self,record:&[u8]){
  let Some(w)=self.elf_reply.as_mut().filter(|w|!w.window.trace.finished)else{return;};
  let h=RegistryWireHeader::read(record,true,w.window.rx.last_sample_start);
  w.tx_work.record(h,record.len(),self.io.elf_io_totals().map(|v|[v[0],v[1],v[2],v[3]]),self.io.elf_io_calls());
 }
}
/* ELF_TX4_IO_WORK_END */
