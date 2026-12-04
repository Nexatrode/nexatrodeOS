//! Storage-only selected-Linux service inside the existing serialized owner.
#![forbid(unsafe_code)]
use super::*;
use crate::sunfish_linux_rmtfs as resource;
use crate::sunfish_linux_rmtfs_server::{self as server, Server};

impl<I: Io> Owner<I> {
/* STORAGE_GAP_BEGIN */
#[cfg(feature="sunfish-storage-interburst-work")]
    pub fn set_storage_runtime_snapshot(&mut self,s:Option<resource::gap_work::Snapshot>){self.storage_runtime_snapshot=s;}
/* STORAGE_GAP_END */
    /// Make bounded forward progress without repeating the whole QRTR router
    /// between every bounded storage chunk. Each step still performs its own
    /// identity, lifecycle and storage validation. Yield immediately on a
    /// reply, backpressure, idleness or error so other services get a turn.
    pub fn dispatch_linux_rmtfs_burst<P: resource::Io>(
        &mut self,
        s: &mut Server<'_, P>,
        irqs: &mut impl Interrupts,
    ) -> Result<ServiceProgress, Error> {
        const STEPS: usize = 2;
/* STORAGE_GAP_BEGIN */
#[cfg(feature="sunfish-storage-interburst-work")]
        let gap_snapshot=self.storage_runtime_snapshot.take();
/* STORAGE_GAP_END */
        for _ in 0..STEPS {
/* STORAGE_GAP_BEGIN */
#[cfg(feature="sunfish-storage-interburst-work")]
            {self.storage_runtime_snapshot=gap_snapshot;}
/* STORAGE_GAP_END */
            match self.dispatch_linux_rmtfs_step(s, irqs)? {
                ServiceProgress::Progress => {},
                other => return Ok(other),
            }
        }
        Ok(ServiceProgress::Progress)
    }
    fn bind_linux_rmtfs<P: resource::Io>(
        &mut self,
        s: &mut Server<'_, P>,
        activate: bool,
    ) -> Result<(), Error> {
        self.adapter.revalidate(self.generation)?;
        let c = s.configuration();
        let config = self.adapter.configuration();
        let endpoint = self.adapter.endpoint(Service::RemoteStorage);
        if self.handlers_id.is_some()
            || c.generation != self.generation
            || c.local.node != config.local_node
            || c.peer_node != config.peer_node
            || endpoint.is_none_or(|e| e.address != c.local)
            || if activate {
                self.linux_rmtfs_id.is_some() || s.bound().is_some()
            } else {
                self.linux_rmtfs_id != Some(s.id()) || s.bound() != Some(self.identity())
            }
        {
            return Err(Error::LinuxRmtfs(server::Error::Binding));
        }
        if activate {
            s.bind(self.identity()).map_err(Error::LinuxRmtfs)?;
            self.linux_rmtfs_id = Some(s.id());
        }
        s.validate().map_err(Error::LinuxRmtfs)
    }
    /// One activation with real pre-shared resources; no heap dependency.
    /// Retain the server and owner after any failure or uncertain operation.
    pub fn activate_linux_rmtfs<P: resource::Io>(
        &mut self,
        s: &mut Server<'_, P>,
        irqs: &mut impl Interrupts,
    ) -> Result<(), Error> {
/* STARTUP_COSTS_BEGIN */
#[cfg(feature="sunfish-startup-storage-costs")]
        s.set_startup_cost_clock(self.rmtfs_event_clock);
/* STARTUP_COSTS_END */
        let result = (|| {
            self.check()?;
            self.stopped = true;
            self.bind_linux_rmtfs(s, true)?;
            self.stopped = false;
            self.set_service_available(Service::RemoteStorage, true, irqs)
        })();
        if let Err(e) = result {
            s.fault();
            return Err(self.stop(e));
        }
        Ok(())
    }
    /// One bounded chunk or cached reply. Backpressure preserves both request
    /// and response, so disk/memory effects are never rerun just to enqueue.
    pub fn dispatch_linux_rmtfs_step<P: resource::Io>(
        &mut self,
        s: &mut Server<'_, P>,
        irqs: &mut impl Interrupts,
    ) -> Result<ServiceProgress, Error> {
/* STORAGE_GAP_BEGIN */
#[cfg(feature="sunfish-storage-interburst-work")]
        let gap_snapshot=self.storage_runtime_snapshot.take();
/* STORAGE_GAP_END */
/* STARTUP_COSTS_BEGIN */
#[cfg(feature="sunfish-startup-storage-costs")]
        let cost_live=!self.stopped;
#[cfg(feature="sunfish-startup-storage-costs")]
        let mut cost_handle=None;
#[cfg(feature="sunfish-startup-storage-costs")]
        let cost_before=cost_live.then(||s.startup_costs()).flatten();
#[cfg(feature="sunfish-startup-storage-costs")]
        let cost_start=cost_live.then(||self.rmtfs_event_clock.map(|c|c())).flatten();
/* STARTUP_COSTS_END */
        let result = (|| {
            self.check()?;
            self.stopped = true;
            self.bind_linux_rmtfs(s, false)?;
            if s.active_handle().is_none() {
                let mut selected = None;
                for handle in self.requests.iter().flatten().copied() {
                    if self
                        .adapter
                        .request_qmi(self.generation, &handle)?
                        .0
                        .service
                        == Service::RemoteStorage
                    {
                        selected = Some(handle);
                        break;
                    }
                }
                let Some(handle) = selected else {
                    return Ok(server::Progress::Idle);
                };
                let (context, request) = self.adapter.request(self.generation, &handle)?;
/* STARTUP_COSTS_BEGIN */
#[cfg(feature="sunfish-startup-storage-costs")]
                if matches!(request,Request::Storage(_)){cost_handle=Some(handle);}
/* STARTUP_COSTS_END */
/* STORAGE_LEDGER_BEGIN */
                #[cfg(feature="sunfish-storage-startup-ledger")]
                if let Request::Storage(request)=request {
                    self.storage_startup.dispatch(handle,s.trace_partition(request),s.trace_chunks(),self.rmtfs_event_clock);
                }
/* STORAGE_LEDGER_END */
                s.begin(handle, context, request)
                    .map_err(Error::LinuxRmtfs)?;
            }
            if !self.requests.iter().any(|h| *h == s.active_handle()) {
                return Err(Error::LinuxRmtfs(server::Error::Request));
            }
/* STARTUP_COSTS_BEGIN */
#[cfg(feature="sunfish-startup-storage-costs")]
            {cost_handle=s.active_handle();}
/* STARTUP_COSTS_END */
            s.step().map_err(Error::LinuxRmtfs)
        })();
/* STARTUP_COSTS_BEGIN */
/* STORAGE_GAP_BEGIN */
#[cfg(feature="sunfish-storage-interburst-work")]
        if cost_live && let Some(h)=cost_handle{let end=self.rmtfs_event_clock.map(|c|c());self.storage_startup.cost_step(h,cost_start,end,cost_before,s.startup_costs());self.storage_startup.gap_step(h,gap_snapshot);}
#[cfg(not(feature="sunfish-storage-interburst-work"))]
/* STORAGE_GAP_END */
#[cfg(feature="sunfish-startup-storage-costs")]
        if cost_live && let Some(h)=cost_handle{self.storage_startup.cost_step(h,cost_start,self.rmtfs_event_clock.map(|c|c()),cost_before,s.startup_costs());}
/* STARTUP_COSTS_END */
/* STORAGE_LEDGER_BEGIN */
                #[cfg(feature="sunfish-storage-startup-ledger")]
                if let Some(h)=s.active_handle() {self.storage_startup.progress(h,s.trace_chunks());}
/* STORAGE_LEDGER_END */
        let progress = match result {
            Ok(p) => {
                self.stopped = false;
                p
            }
            Err(e) => {
                s.fault();
                return Err(self.stop(e));
            }
        };
        let result = match progress {
            server::Progress::Idle => Ok(ServiceProgress::Idle),
            server::Progress::Progress => self.schedule(irqs).map(|_| ServiceProgress::Progress),
            server::Progress::ReplyReady => {
                let handle = s.active_handle().unwrap();
                let report = s.report();
                let track = self.rmtfs_large_reply.is_none()
                    && report.active_message == Some(3)
                    && report.active_write == Some(false)
                    && report.active_sectors_total == Some(4094);
                let success = s.response().unwrap().is_success();
/* STORAGE_LEDGER_BEGIN */
                #[cfg(feature="sunfish-storage-startup-ledger")]
                self.storage_startup.ready(handle,s.response().unwrap().reply(),self.rmtfs_event_clock);
/* STORAGE_LEDGER_END */
                match self.queue_reply_inner(&handle, s.response().unwrap().reply(), irqs) {
                    Ok(()) => {
                        if track {
                            self.rmtfs_large_reply = Some(handle);
                            self.rmtfs_large_reply_flags |= 1 | (u32::from(success) << 4);
                            self.mark_rmtfs_event(0);
                        }
                        s.reply_queued(&handle)
                            .map(|_| ServiceProgress::ReplyQueued)
                            .map_err(Error::LinuxRmtfs)
                    },
                    Err(Error::Transport(fifo::Error::Session(
                        crate::qcom_glink_qmi::Error::FlowBusy
                        | crate::qcom_glink_qmi::Error::NoCapacity,
                    ))) => Ok(ServiceProgress::WaitingReply),
                    Err(e) => Err(e),
                }
            }
        };
        match result {
            Ok(p) => Ok(p),
            Err(e) => {
                s.fault();
                Err(self.stop(e))
            }
        }
    }
}
