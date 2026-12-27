//! Own the checked SMMU gate for the live transport.
//! No raw mapping, cloned native writer or status-as-authority constructor.
#![forbid(unsafe_code)]
use crate::{
    qcom_glink_fifo as fifo,
    qcom_glink_qmi::Session,
    sunfish_mpss_linux_loader::AuthReturned,
    sunfish_mpss_linux_smp2p as smp,
    sunfish_mpss_live_domain::{GateError, NativeGate},
    sunfish_smmu_native::{self as domain, Native},
};
use core::mem::ManuallyDrop;
#[cfg(feature = "sunfish-native-startup-mpss-runtime")]
#[path = "sunfish_mpss_io_timing.rs"]
mod io_timing;
#[cfg(feature = "sunfish-native-startup-mpss-runtime")]
pub use io_timing::IoTiming;
/// Low byte is the GLINK failure; the next byte preserves the first
/// controller failure when one exists. Zero in the next byte means absent.
pub(crate) fn encode_glink_diagnostic(error: smp::GlinkError, peer: Option<smp::Error>) -> u32 {
    1 + error as u32 | peer.map_or(0, |value| (1 + value as u32) << 8)
}
type Owner<'a> = smp::Controller<
    crate::sunfish_ipa_smem_native::Window<'a>,
    crate::sunfish_mpss_linux_smem_native::Native<
        'a,
        fn(u64) -> Result<(), crate::sunfish_mpss_linux_smem::Error>,
    >,
    crate::sunfish_mpss_linux_smp2p_native::Platform<'a>,
>;
pub struct Retained<'memory, F: FnMut(usize) -> Result<(), domain::Error>> {
    gate: NativeGate<Native<'memory, F>>,
    #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
    clock: Option<fn() -> u64>,
    #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
    timing: IoTiming,
    #[cfg(all(feature="sunfish-registry-prearm-io-trace",feature="sunfish-native-startup-mpss-runtime"))]
    prearm_timing: io_timing::WindowTiming,
/* REGISTRY_PHASES_BEGIN */
    #[cfg(feature="sunfish-registry-validation-phases")]
    prearm_domain:fifo::RegistryDomainCosts,
/* REGISTRY_PHASES_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
    elf_domain:fifo::RegistryDomainCosts,
/* ELF_OPERATION_PHASES_BEGIN */
    #[cfg(feature="sunfish-elf-operation-phases")]
    elf_categories:[fifo::RegistryDomainCosts;4],
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg(feature="sunfish-elf-control-sites")]
    control_sites:fifo::ElfControlSites,
/* ELF_CONTROL_SITES_END */
/* ELF_OPERATION_PHASES_END */
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
    admission_domain:fifo::AdmissionDomainCosts,
#[cfg(feature="sunfish-elf-admission-domain-phases")]
    admission_clock:Option<fn()->u64>,
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_END */
    #[cfg(feature = "sunfish-wrq-validation-path")]
    validation_clock: Option<fn()->u64>,
    #[cfg(feature = "sunfish-wrq-validation-path")]
    validation_samples: [[Option<u64>;4];3],
    #[cfg(feature = "sunfish-wrq-validation-path")]
    validation_count: usize,
    #[cfg(feature="sunfish-wrq-domain-costs")]
    validation_parts:[[fifo::DomainEdges;2];3],
    auth: Option<ManuallyDrop<AuthReturned>>,
    #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
    wlan_stage_enabled: bool,
    failed: bool,
    diagnostic: u32,
    #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
    crash_evidence: Option<crate::qcom_modem_crash::Evidence>,
}
/// The original prepared session, actual AUTH receipt, and sole checked
/// native gate move into the transport. No borrow into `Startup` survives.
pub fn start_live<'m, F: FnMut(usize) -> Result<(), domain::Error>>(
    gate: NativeGate<Native<'m, F>>,
    auth: AuthReturned,
    session: Session,
    hz: u64,
) -> fifo::BootTransport<Retained<'m, F>> {
    let generation = auth.generation();
    fifo::BootTransport::new(
        Retained {
            gate,
            #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
            clock: None,
            #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
            timing: IoTiming::default(),
            #[cfg(all(feature="sunfish-registry-prearm-io-trace",feature="sunfish-native-startup-mpss-runtime"))]
            prearm_timing: io_timing::WindowTiming::default(),
/* REGISTRY_PHASES_BEGIN */
            #[cfg(feature="sunfish-registry-validation-phases")]
            prearm_domain:fifo::RegistryDomainCosts::default(),
/* REGISTRY_PHASES_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
            elf_domain:fifo::RegistryDomainCosts::default(),
/* ELF_OPERATION_PHASES_BEGIN */
            #[cfg(feature="sunfish-elf-operation-phases")]
            elf_categories:[fifo::RegistryDomainCosts::default();4],
/* ELF_CONTROL_SITES_BEGIN */
            #[cfg(feature="sunfish-elf-control-sites")]
            control_sites:fifo::ElfControlSites::default(),
/* ELF_CONTROL_SITES_END */
/* ELF_OPERATION_PHASES_END */
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
            admission_domain:fifo::AdmissionDomainCosts::default(),
#[cfg(feature="sunfish-elf-admission-domain-phases")]
            admission_clock:None,
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_END */
            #[cfg(feature = "sunfish-wrq-validation-path")] validation_clock:None,
            #[cfg(feature = "sunfish-wrq-validation-path")] validation_samples:[[None;4];3],
            #[cfg(feature = "sunfish-wrq-validation-path")] validation_count:0,
            #[cfg(feature="sunfish-wrq-domain-costs")] validation_parts:[[fifo::DomainEdges::default();2];3],
            auth: Some(ManuallyDrop::new(auth)),
    #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
            wlan_stage_enabled: false,
            failed: false,
            diagnostic: 0,
            #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
            crash_evidence: None,
        },
        session,
        generation,
        hz,
    )
}
impl<'m, F: FnMut(usize) -> Result<(), domain::Error>> Retained<'m, F> {
    pub fn with_native<T>(
        &mut self,
        action: impl FnOnce(&mut Native<'m, F>) -> T,
    ) -> Result<T, GateError> {
        if self.failed {
            return Err(GateError::Quarantined);
        }
        self.gate.try_borrow_mut(action)
    }

    pub(crate) fn gate_quarantined(&self) -> bool {
        self.gate.is_quarantined()
    }

    #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
    pub fn owner_timing_clock(&mut self, clock: fn() -> u64) { self.clock = Some(clock); }
    #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
    pub fn enable_wlan_stage_costs(&mut self) {
        crate::qcom_glink_qmi::wlan_receipt::costs::stop();
        self.wlan_stage_enabled=true;
    }
    #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
    pub fn owner_timing_enable(&mut self, enabled: bool) { self.timing.enable(enabled); }
    #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
    pub fn owner_timing(&self) -> IoTiming { self.timing }

/* ELF_CONTROL_SITES_BEGIN */
    #[cfg_attr(feature="sunfish-elf-control-sites",track_caller)]
/* ELF_CONTROL_SITES_END */
    fn run_profiled<T>(
        &mut self,
        category: usize,
        detail: Option<usize>,
        action: impl FnOnce(&mut Owner<'m>) -> Result<T, smp::GlinkError>,
    ) -> Result<T, fifo::Fault> {
/* ELF_CONTROL_SITES_BEGIN */
        #[cfg(feature="sunfish-elf-control-sites")]
        let control_site=if category==3&&self.control_sites.active(){Some(fifo::SampleSite::caller())}else{None};
        #[cfg(feature="sunfish-elf-control-sites")]
        let mut control_elapsed=None;
        #[cfg(feature="sunfish-elf-control-sites")]
        let control_before=control_site.map(|_|(self.elf_categories[3].operations,self.elf_categories[3].spans));
/* ELF_CONTROL_SITES_END */
/* ORDINARY_RX_BEGIN */
        #[cfg(feature="sunfish-ordinary-rx-return")]
        self.timing.note_ordinary_io(self.clock.is_some()&&self.timing.enabled());
/* ORDINARY_WORK_BEGIN */
        #[cfg(feature="sunfish-ordinary-return-work")]
        self.timing.note_return_io(category);
/* ORDINARY_WORK_END */
/* ORDINARY_RX_END */
        #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
        let enabled = self.timing.enabled();
        #[cfg(all(feature="sunfish-registry-prearm-io-trace",feature="sunfish-native-startup-mpss-runtime"))]
        let enabled = enabled || self.prearm_timing.enabled();
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
        let enabled=enabled||self.elf_domain.active();
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
        let enabled=enabled||self.admission_domain.active();
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_END */
        #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
        let started = self.clock.filter(|_| enabled).map(|clock| (clock, clock()));
        #[cfg(not(feature = "sunfish-native-startup-mpss-runtime"))]
        let _ = category;
        #[cfg(not(feature = "sunfish-tftp-publish-op-observer"))]
        let _ = detail;
        #[cfg(feature = "sunfish-tftp-barrier-domain-observer")]
        let domain_clock = if detail == Some(4) && self.timing.enabled() { started.map(|(clock, _)| clock) } else { None };
/* REGISTRY_PHASES_BEGIN */
        #[cfg(feature="sunfish-registry-validation-phases")]
        let mut registry_bounds=[None;2];
/* REGISTRY_PHASES_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
        let mut elf_bounds=[None;2];
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
        let mut admission_bounds=[None;2];
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_END */
        let result = self.run(action,
            #[cfg(feature = "sunfish-tftp-barrier-domain-observer")]
            domain_clock,
/* REGISTRY_PHASES_BEGIN */
            #[cfg(feature="sunfish-registry-validation-phases")]
            &mut registry_bounds,
/* REGISTRY_PHASES_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
            &mut elf_bounds,
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
            &mut admission_bounds,
#[cfg(feature="sunfish-elf-admission-domain-phases")]
            category,
        #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
            (detail==Some(1)),
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_END */
        );
/* REGISTRY_PHASES_BEGIN */
        #[cfg(feature="sunfish-registry-validation-phases")]
        let mut result=result;
/* REGISTRY_PHASES_END */
/* REGISTRY_PHASES_BEGIN */
        #[cfg(feature="sunfish-registry-validation-phases")]
        if result.is_err(){self.prearm_domain.note_fault();}
/* REGISTRY_PHASES_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
        if result.is_err(){self.elf_domain.note_fault();}
/* ELF_OPERATION_PHASES_BEGIN */
        #[cfg(feature="sunfish-elf-operation-phases")]
        if result.is_err(){if let Some(row)=self.elf_categories.get_mut(category){row.note_fault();}}
/* ELF_OPERATION_PHASES_END */
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
        if result.is_err(){self.admission_domain.note_fault();}
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_END */
        #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
        if let Some((clock, started)) = started {
/* REGISTRY_PHASES_BEGIN */
            #[cfg(feature="sunfish-registry-validation-phases")]
/* ELF_DOMAIN_PHASES_BEGIN */
            #[cfg(feature="sunfish-elf-validation-phases")]
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(not(feature="sunfish-elf-admission-domain-phases"))]
/* ELF_ADMISSION_DOMAIN_END */
            let elapsed={let ended=clock();result=self.prearm_domain.close_outer(result,[Some(started),Some(ended)],registry_bounds);result=self.elf_domain.close_outer(result,[Some(started),Some(ended)],elf_bounds);ended.wrapping_sub(started)};
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
            let elapsed={let ended=clock();result=self.prearm_domain.close_outer(result,[Some(started),Some(ended)],registry_bounds);result=self.elf_domain.close_outer(result,[Some(started),Some(ended)],elf_bounds);result=self.admission_domain.close_outer(result,[Some(started),Some(ended)],admission_bounds);ended.wrapping_sub(started)};
/* ELF_OPERATION_PHASES_BEGIN */
            #[cfg(feature="sunfish-elf-operation-phases")]
            if let Some(row)=self.elf_categories.get_mut(category){row.close_outer((),[Some(started),Some(started.wrapping_add(elapsed))],elf_bounds);}
/* ELF_OPERATION_PHASES_END */
/* ELF_ADMISSION_DOMAIN_END */
            #[cfg(feature="sunfish-registry-validation-phases")]
            #[cfg(not(feature="sunfish-elf-validation-phases"))]
/* ELF_DOMAIN_PHASES_END */
            let elapsed={let ended=clock();result=self.prearm_domain.close_outer(result,[Some(started),Some(ended)],registry_bounds);ended.wrapping_sub(started)};
            #[cfg(not(feature="sunfish-registry-validation-phases"))]
/* REGISTRY_PHASES_END */
            let elapsed = clock().wrapping_sub(started);
/* ELF_CONTROL_SITES_BEGIN */
            #[cfg(feature="sunfish-elf-control-sites")]
            {control_elapsed=(started.wrapping_add(elapsed)>=started).then_some(elapsed);}
/* ELF_CONTROL_SITES_END */
            self.timing.record(category, elapsed);
            #[cfg(feature="sunfish-registry-prearm-io-trace")]
/* TX4_PREARM_OPS_BEGIN */
            #[cfg(feature="sunfish-tx4-prearm-ops")]
            self.prearm_timing.record_operation(category,detail,elapsed);
            #[cfg(feature="sunfish-registry-prearm-io-trace")]
            #[cfg(not(feature="sunfish-tx4-prearm-ops"))]
/* TX4_PREARM_OPS_END */
            self.prearm_timing.record(category, elapsed);
            #[cfg(feature = "sunfish-tftp-publish-op-observer")]
            if let Some(detail) = detail { self.timing.record_detail(detail, elapsed); }
        }
/* ELF_CONTROL_SITES_BEGIN */
        #[cfg(feature="sunfish-elf-control-sites")]
        if let Some(site)=control_site{
            let spans=(||{let(n,before)=control_before?;let after=self.elf_categories[3];
                if !after.active()||after.bad||after.faults||Some(after.operations)!=n.checked_add(1){return None;}
                Some([after.spans[0].checked_sub(before[0])?,after.spans[1].checked_sub(before[1])?,after.spans[2].checked_sub(before[2])?])})();
            self.control_sites.record_with_spans([site.file,site.line],detail,control_elapsed,result.is_err(),spans);
        }
/* ELF_CONTROL_SITES_END */
        result
    }
    fn run<T>(
        &mut self,
        action: impl FnOnce(&mut Owner<'m>) -> Result<T, smp::GlinkError>,
        #[cfg(feature = "sunfish-tftp-barrier-domain-observer")]
        domain_clock: Option<fn() -> u64>,
/* REGISTRY_PHASES_BEGIN */
        #[cfg(feature="sunfish-registry-validation-phases")]
        registry_bounds:&mut[Option<u64>;2],
/* REGISTRY_PHASES_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
        elf_bounds:&mut[Option<u64>;2],
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
        admission_bounds:&mut[Option<u64>;2],
#[cfg(feature="sunfish-elf-admission-domain-phases")]
        admission_category:usize,
        #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
        wlan_write:bool,
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_END */
    ) -> Result<T, fifo::Fault> {
        if self.failed {
            return Err(fifo::Fault);
        }
        self.failed = true;
        let mut peer_error = None;
        #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
        let mut crash_evidence = None;
        #[cfg(feature = "sunfish-tftp-barrier-domain-observer")]
        let mut samples = [None; 4];
        #[cfg(feature = "sunfish-wrq-validation-path")]
        let validation_clock=self.validation_clock;
/* REGISTRY_PHASES_BEGIN */
        #[cfg(feature="sunfish-registry-validation-phases")]
        let registry_phase_clock=self.clock.filter(|_|self.prearm_domain.active());
        #[cfg(feature="sunfish-registry-validation-phases")]
        let validation_clock=validation_clock.or(registry_phase_clock);
/* REGISTRY_PHASES_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
        let elf_phase_clock=self.clock.filter(|_|self.elf_domain.active());
#[cfg(feature="sunfish-elf-validation-phases")]
        let validation_clock=validation_clock.or(elf_phase_clock);
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
        let admission_phase_clock=self.clock.filter(|_|self.admission_domain.active());
#[cfg(feature="sunfish-elf-admission-domain-phases")]
        let validation_clock=validation_clock.or(admission_phase_clock);
        #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
        let wlan_active=self.wlan_stage_enabled && crate::qcom_glink_qmi::wlan_receipt::costs::active();
        #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
        let original_observer=validation_clock.is_some();
        #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
        let validation_clock=validation_clock.or(self.clock.filter(|_|wlan_active));
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_END */
        #[cfg(feature = "sunfish-wrq-validation-path")]
        let mut validation_samples=[None;4];
        #[cfg(feature="sunfish-wrq-domain-costs")]
        let mut parts=[fifo::DomainEdges::default();2];
        let result = self.gate.try_borrow_mut(|native| {
            let action = |owner: &mut Owner<'m>| {
                let result = action(owner);
                if result.is_err() {
                    peer_error = owner.report().error;
                    #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
                    { crash_evidence = Some(owner.crash_evidence()); }
                }
                result
            };
            #[cfg(feature = "sunfish-wrq-validation-path")]
            if validation_clock.is_some() {
                #[cfg(feature="sunfish-wrq-domain-costs")]
                let stage_capture=|which:usize,stage:domain::RetainedDomainStage,_index:usize| {
        #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
                    if !original_observer {return;}
                    use domain::RetainedDomainStage as S;
                    let category=match stage {
                        S::Entry|S::GlobalFaultStatus|S::ContextControl|S::ContextControlValue|S::ContextFaultStatus|S::ContextFaultStatusValue=>0,
                        S::AsidBank=>1,S::RouteSlot=>2,S::Register=>3,S::TableSetup=>4,S::TablePage=>5,S::Complete=>6,
                        _=>return,
                    };
                    if parts[which].needs_stamp(category) && let Some(clock)=validation_clock {parts[which].mark(category,clock());}
                };
                return native.with_glink_observed(action,|index| {
                    if let Some(clock)=domain_clock {samples[index]=Some(clock());}
                    if let Some(clock)=validation_clock {validation_samples[index]=Some(clock());}
                },
                #[cfg(feature="sunfish-wrq-domain-costs")]
                stage_capture,
                );
            }
            #[cfg(feature = "sunfish-tftp-barrier-domain-observer")]
            if let Some(clock) = domain_clock {
                #[cfg(feature="sunfish-wrq-domain-costs")]
                let no_stage=|_,_,_|{};
                return native.with_glink_observed(action, |index| samples[index] = Some(clock()),
                    #[cfg(feature="sunfish-wrq-domain-costs")]
                    no_stage,
                );
            }
            native.with_glink(action)
        });
        #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
        if wlan_active {
            crate::qcom_glink_qmi::wlan_receipt::costs::operation(admission_category,wlan_write,
                &validation_samples,result.is_ok() && registry_clocks_match(self.clock,validation_clock));
        }
/* REGISTRY_PHASES_BEGIN */
        #[cfg(feature="sunfish-registry-validation-phases")]
        if self.prearm_domain.active(){
            let compatible=registry_clocks_match(registry_phase_clock,validation_clock);
            if compatible{*registry_bounds=[validation_samples[0],validation_samples[3]];self.prearm_domain.record(validation_samples,parts.map(|p|p.complete()));}
            else{self.prearm_domain.record([None;4],[None;2]);}
        }
/* REGISTRY_PHASES_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
        if self.elf_domain.active(){
/* ELF_OPERATION_PHASES_BEGIN */
            #[cfg(feature="sunfish-elf-operation-phases")]
            if let Some(row)=self.elf_categories.get_mut(admission_category){
                if registry_clocks_match(elf_phase_clock,validation_clock){row.record(validation_samples,parts.map(|p|p.complete()));}
                else{row.record([None;4],[None;2]);}
            }else{for row in &mut self.elf_categories{row.bad=true;}}
/* ELF_OPERATION_PHASES_END */
            if registry_clocks_match(elf_phase_clock,validation_clock){*elf_bounds=[validation_samples[0],validation_samples[3]];self.elf_domain.record(validation_samples,parts.map(|p|p.complete()));}
            else{self.elf_domain.record([None;4],[None;2]);}
        }
/* ELF_DOMAIN_PHASES_END */
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
        if self.admission_domain.active(){
            if registry_clocks_match(self.admission_clock,validation_clock)&&registry_clocks_match(admission_phase_clock,validation_clock){*admission_bounds=[validation_samples[0],validation_samples[3]];self.admission_domain.record(admission_category,validation_samples,parts.map(|p|p.complete()));}
            else{self.admission_domain.record(admission_category,[None;4],[None;2]);}
        }
/* ELF_ADMISSION_DOMAIN_END */
        #[cfg(feature = "sunfish-tftp-barrier-domain-observer")]
        self.timing.record_barrier_domains(samples);
        #[cfg(feature = "sunfish-wrq-validation-path")]
        if self.validation_clock.is_some() {
            if self.validation_count<3 {
                self.validation_samples[self.validation_count]=validation_samples;
                #[cfg(feature="sunfish-wrq-domain-costs")]
                {self.validation_parts[self.validation_count]=parts;}
            }
            self.validation_count=self.validation_count.saturating_add(1);
        }
        #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
        { if crash_evidence.is_some() { self.crash_evidence = crash_evidence; } }
        match result {
            Ok(Ok(value)) => {
                self.failed = false;
                Ok(value)
            }
            Ok(Err(e)) => {
                self.gate.quarantine();
                self.diagnostic = match e {
                    domain::Error::SharedMemory(
                        crate::sunfish_ipa_shared_memory::Error::Glink(e),
                    ) => encode_glink_diagnostic(e, peer_error),
                    domain::Error::Fault(_) => 0x101,
                    _ => 0x100,
                };
                Err(fifo::Fault)
            }
            Err(GateError::BorrowConflict | GateError::Quarantined) => {
                self.failed = true;
                self.diagnostic = 0x102;
                Err(fifo::Fault)
            }
        }
    }
}
impl<F: FnMut(usize) -> Result<(), domain::Error>> fifo::BootIo for Retained<'_, F> {
    fn fault_boot(&mut self) {
        self.failed = true;
        let _ = self.gate.try_borrow_mut(|native| native.quarantine_glink());
        self.gate.quarantine();
        if self.diagnostic == 0 {
            self.diagnostic = 0x200;
        }
    }
    fn claim_boot(&mut self) -> Result<(), fifo::Fault> {
        let auth = self.auth.take().ok_or(fifo::Fault)?;
        self.run(|c| c.claim_glink(ManuallyDrop::into_inner(auth)),
            #[cfg(feature = "sunfish-tftp-barrier-domain-observer")]
            None,
/* REGISTRY_PHASES_BEGIN */
            #[cfg(feature="sunfish-registry-validation-phases")]
            &mut[None;2],
/* REGISTRY_PHASES_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
            &mut[None;2],
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
            &mut[None;2],
#[cfg(feature="sunfish-elf-admission-domain-phases")]
            4,
        #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]
            false,
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_END */
        )
    }
}
impl<F: FnMut(usize) -> Result<(), domain::Error>> fifo::Io for Retained<'_, F> {
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
/* ELF_OPERATION_PHASES_BEGIN */
#[cfg(not(feature="sunfish-elf-operation-phases"))]
/* ELF_OPERATION_PHASES_END */
    fn elf_domain_begin(&mut self){self.elf_domain.begin();}
/* ELF_OPERATION_PHASES_BEGIN */
    #[cfg(feature="sunfish-elf-operation-phases")]
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg(not(feature="sunfish-elf-control-sites"))]
/* ELF_CONTROL_SITES_END */
    fn elf_domain_begin(&mut self){self.elf_domain.begin();for row in &mut self.elf_categories{row.begin();}}
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg(feature="sunfish-elf-control-sites")]
    fn elf_domain_begin(&mut self){self.elf_domain.begin();for row in &mut self.elf_categories{row.begin();}self.control_sites.begin();}
/* ELF_CONTROL_SITES_END */
/* ELF_OPERATION_PHASES_END */
#[cfg(feature="sunfish-elf-validation-phases")]
/* ELF_OPERATION_PHASES_BEGIN */
#[cfg(not(feature="sunfish-elf-operation-phases"))]
/* ELF_OPERATION_PHASES_END */
    fn elf_domain_finish(&mut self){self.elf_domain.finish();}
/* ELF_OPERATION_PHASES_BEGIN */
    #[cfg(feature="sunfish-elf-operation-phases")]
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg(not(feature="sunfish-elf-control-sites"))]
/* ELF_CONTROL_SITES_END */
    fn elf_domain_finish(&mut self){self.elf_domain.finish();for row in &mut self.elf_categories{row.finish();}}
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg(feature="sunfish-elf-control-sites")]
    fn elf_domain_finish(&mut self){self.elf_domain.finish();for row in &mut self.elf_categories{row.finish();}self.control_sites.finish();}
/* ELF_CONTROL_SITES_END */
/* ELF_OPERATION_PHASES_END */
#[cfg(feature="sunfish-elf-validation-phases")]
/* ELF_OPERATION_PHASES_BEGIN */
#[cfg(not(feature="sunfish-elf-operation-phases"))]
/* ELF_OPERATION_PHASES_END */
    fn elf_domain_reset(&mut self){self.elf_domain=Default::default();}
/* ELF_OPERATION_PHASES_BEGIN */
    #[cfg(feature="sunfish-elf-operation-phases")]
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg(not(feature="sunfish-elf-control-sites"))]
/* ELF_CONTROL_SITES_END */
    fn elf_domain_reset(&mut self){self.elf_domain=Default::default();self.elf_categories=Default::default();}
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg(feature="sunfish-elf-control-sites")]
    fn elf_domain_reset(&mut self){self.elf_domain=Default::default();self.elf_categories=Default::default();self.control_sites=Default::default();}
    #[cfg(feature="sunfish-elf-control-sites")]
    fn elf_control_sites(&self)->Option<fifo::ElfControlSites>{self.control_sites.seen.then_some(self.control_sites)}
/* ELF_CONTROL_SITES_END */
    #[cfg(feature="sunfish-elf-operation-phases")]
    fn elf_category_costs(&self)->Option<[fifo::RegistryDomainCosts;4]>{self.elf_domain.seen.then_some(self.elf_categories)}
/* ELF_OPERATION_PHASES_END */
#[cfg(feature="sunfish-elf-validation-phases")]
    fn elf_domain_costs(&self)->Option<fifo::RegistryDomainCosts>{self.elf_domain.seen.then_some(self.elf_domain)}
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
    fn elf_admission_domain_begin(&mut self){self.admission_clock=self.clock;self.admission_domain.begin();}
#[cfg(feature="sunfish-elf-admission-domain-phases")]
    fn elf_admission_domain_finish(&mut self){self.admission_domain.finish();}
#[cfg(feature="sunfish-elf-admission-domain-phases")]
    fn elf_admission_domain_reset(&mut self){self.admission_clock=None;self.admission_domain.reset();}
#[cfg(feature="sunfish-elf-admission-domain-phases")]
    fn elf_admission_domain_costs(&self)->Option<fifo::RegistryDomainCosts>{self.admission_domain.snapshot()}
#[cfg(feature="sunfish-elf-admission-domain-phases")]
    fn elf_admission_domain_saturated(&self)->bool{self.admission_domain.saturated()}
#[cfg(feature="sunfish-elf-admission-domain-phases")]
 fn elf_admission_domain_bounds(&self)->[Option<u64>;2]{self.admission_domain.bounds()}
#[cfg(feature="sunfish-elf-admission-domain-phases")]
    fn elf_admission_domain_calls(&self)->Option<[u32;4]>{self.admission_domain.calls()}
#[cfg(feature="sunfish-elf-admission-domain-phases")]
    fn elf_admission_domain_clock(&self)->Option<fn()->u64>{self.clock}
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_END */
/* ORDINARY_WORK_BEGIN */
#[cfg(feature="sunfish-ordinary-return-work")]
    fn ordinary_return_io_calls(&self)->Option<[u32;4]>{Some(self.timing.ordinary_return_calls())}
/* ORDINARY_WORK_END */
/* ORDINARY_RX_BEGIN */
    #[cfg(feature="sunfish-ordinary-rx-return")]
    fn ordinary_io_epoch(&self)->Option<u64>{self.clock.and(self.timing.ordinary_epoch())}
/* ORDINARY_RX_END */
/* ELF_QUEUE_IO_COSTS_BEGIN */
    #[cfg(feature="sunfish-elf-queue-io-costs")]
    fn elf_io_detail_calls(&self)->Option<[u32;8]>{self.clock.map(|_|core::array::from_fn(|i|if i<6{self.timing.detail_calls[i]}else{self.timing.barrier_domain_calls[i-6]}))}
/* ELF_QUEUE_IO_COSTS_END */
/* ELF_TX4_IO_WORK_BEGIN */
    #[cfg(feature="sunfish-elf-tx4-io-work")]
    fn elf_io_calls(&self)->Option<[u32;4]>{self.clock.map(|_|self.timing.calls)}
/* ELF_TX4_IO_WORK_END */
    #[cfg(feature = "sunfish-wlan-elf-phase-io")]
    fn elf_io_totals(&self) -> Option<[u64; 12]> {
        self.clock.map(|_| [
            self.timing.total[0], self.timing.total[1], self.timing.total[2], self.timing.total[3],
            self.timing.detail_total[0], self.timing.detail_total[1], self.timing.detail_total[2],
            self.timing.detail_total[3], self.timing.detail_total[4], self.timing.detail_total[5],
            self.timing.barrier_domain_total[0], self.timing.barrier_domain_total[1],
        ])
    }
    #[cfg(all(feature="sunfish-registry-prearm-io-trace",feature="sunfish-native-startup-mpss-runtime"))]
    fn registry_prearm_timing(&mut self,enabled:bool){/* REGISTRY_PHASES_BEGIN */
#[cfg(feature="sunfish-registry-validation-phases")]
if enabled{self.prearm_domain.begin();}else{self.prearm_domain.finish();}
/* REGISTRY_PHASES_END */
if enabled{self.prearm_timing.begin();}else{self.prearm_timing.finish();}}
    #[cfg(all(feature="sunfish-registry-prearm-io-trace",feature="sunfish-native-startup-mpss-runtime"))]
    fn registry_prearm_totals(&self)->Option<[u64;12]>{self.clock.and(self.prearm_timing.snapshot())}
/* TX4_PREARM_OPS_BEGIN */
    #[cfg(feature="sunfish-tx4-prearm-ops")]
    fn registry_prearm_operations(&self)->Option<[u32;11]>{self.clock.and(self.prearm_timing.completed_operation_calls())}
/* REGISTRY_PHASES_BEGIN */
    #[cfg(feature="sunfish-registry-validation-phases")]
    fn registry_domain_costs(&self)->Option<fifo::RegistryDomainCosts>{self.prearm_domain.seen.then_some(self.prearm_domain)}
/* REGISTRY_PHASES_END */
/* TX4_PREARM_OPS_END */
    #[cfg(feature = "sunfish-tftp-reserved-writer-io")]
    fn reserved_io_totals(&self) -> Option<[u64; 12]> {
        self.timing.enabled().then(|| self.elf_io_totals()).flatten()
    }
    #[cfg(feature = "sunfish-wrq-validation-path")]
    fn validation_cost_begin(&mut self, clock:Option<fn()->u64>) {
        self.validation_clock=clock;self.validation_samples=[[None;4];3];self.validation_count=0;
        #[cfg(feature="sunfish-wrq-domain-costs")]
        {self.validation_parts=[[fifo::DomainEdges::default();2];3];}
    }
    #[cfg(feature="sunfish-wrq-domain-costs")]
    fn validation_cost_parts(&self)->Option<[[[u64;7];2];3]> {
        if self.validation_clock.is_none() || self.validation_count!=3 {return None;}
        let mut out=[[[0;7];2];3];
        for (i,groups) in self.validation_parts.iter().enumerate(){for (j,g) in groups.iter().enumerate(){out[i][j]=g.complete()?;}}
        Some(out)
    }
    #[cfg(feature = "sunfish-wrq-validation-path")]
    fn validation_cost_end(&mut self)->Option<[[u64;4];3]> {
        let active=self.validation_clock.take().is_some();
        if !active || self.validation_count!=3 {return None;}
        let mut result=[[0;4];3];
        for (i,group) in self.validation_samples.iter().enumerate() {
            for (j,t) in group.iter().enumerate() {result[i][j]=(*t)?;}
        }
        Some(result)
    }
    fn diagnostic(&self) -> u32 {
        self.diagnostic
    }
    #[cfg(feature = "sunfish-native-startup-mpss-runtime")]
    fn crash_evidence(&self) -> Option<crate::qcom_modem_crash::Evidence> {
        self.crash_evidence
    }
    fn observe(&mut self) -> Result<fifo::Observation, fifo::Fault> {
        self.run_profiled(0, None, |c| {
            let p = c.glink_poll()?;
            let r = c.glink_report().ok_or(smp::GlinkError::Predecessor)?;
            Ok(fifo::Observation {
                generation: r.generation,
                identity: r.identity,
                ready: p != smp::GlinkPoll::Unstable,
                fatal: false,
            })
        })
    }
    fn descriptors(&mut self) -> Result<[u32; 8], fifo::Fault> {
        self.run_profiled(1, None, |c| c.glink_descriptor())
    }
    fn descriptor(&mut self, n: usize) -> Result<u32, fifo::Fault> {
        if n >= 8 {
            self.failed = true;
            return Err(fifo::Fault);
        }
        Ok(self.descriptors()?[n])
    }
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg_attr(feature="sunfish-elf-control-sites",track_caller)]
/* ELF_CONTROL_SITES_END */
    fn rx_length(&mut self) -> Result<Option<usize>, fifo::Fault> {
        self.run_profiled(3, Some(0), |c| {
            let r = c.glink_report().ok_or(smp::GlinkError::Predecessor)?;
            if r.error.is_some() {
                return Err(smp::GlinkError::Consumed);
            }
            Ok(r.rx.map(|i| i.size))
        })
    }
    #[cfg(feature = "sunfish-glink-combined-cursor-sample")]
    fn cursor_snapshot(&mut self) -> Result<(Option<usize>, [u32; 8]), fifo::Fault> {
        // glink_report is local immutable state, with no shared-memory access.
        // Keep its original order before glink_descriptor, but share the latter's
        // full pre/post domain validation. The descriptor action retains its
        // own live-peer, SMEM lock/directory and owned-cursor checks. Barriers,
        // FIFO accesses and publication remain separately checked operations.
        // The whole interval is classified as descriptor I/O by the profiler.
        self.run_profiled(1, None, |c| c.glink_cursor_snapshot())
    }
    fn read_rx(&mut self, at: usize, out: &mut [u8]) -> Result<(), fifo::Fault> {
        self.run_profiled(2, None, |c| c.glink_read_rx(at, out))
    }
    fn read_tx(&mut self, at: usize, out: &mut [u8]) -> Result<(), fifo::Fault> {
        self.run_profiled(2, None, |c| c.glink_read_tx(at, out))
    }
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg_attr(feature="sunfish-elf-control-sites",track_caller)]
/* ELF_CONTROL_SITES_END */
    fn write_tx(&mut self, at: usize, data: &[u8]) -> Result<(), fifo::Fault> {
        self.run_profiled(3, Some(1), |c| c.glink_write_tx(at, data))
    }
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg_attr(feature="sunfish-elf-control-sites",track_caller)]
/* ELF_CONTROL_SITES_END */
    fn store_tx_head(&mut self, v: u32) -> Result<(), fifo::Fault> {
        self.run_profiled(3, Some(2), |c| c.glink_store_tx_head(v))
    }
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg_attr(feature="sunfish-elf-control-sites",track_caller)]
/* ELF_CONTROL_SITES_END */
    fn store_rx_tail(&mut self, v: u32) -> Result<(), fifo::Fault> {
        self.run_profiled(3, Some(3), |c| c.glink_store_rx_tail(v))
    }
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg_attr(feature="sunfish-elf-control-sites",track_caller)]
/* ELF_CONTROL_SITES_END */
    fn barrier(&mut self, _: fifo::Barrier) -> Result<(), fifo::Fault> {
        self.run_profiled(3, Some(4), |c| c.glink_barrier())
    }
    #[cfg(feature = "sunfish-glink-barrier-observe-pair")]
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg_attr(feature="sunfish-elf-control-sites",track_caller)]
/* ELF_CONTROL_SITES_END */
    fn barrier_observe(&mut self, _: fifo::Barrier) -> Result<fifo::Observation, fifo::Fault> {
        // Both existing controller operations retain their own live-peer,
        // lock, directory and cursor checks. The shared outer domain checks
        // bracket this bounded pair, including any existing SMP acknowledgement.
        // No FIFO head/tail or payload store
        // can occur here. The whole interval is profiled as barrier work.
        self.run_profiled(3, Some(4), |c| {
            c.glink_barrier()?;
            let p = c.glink_poll()?;
            let r = c.glink_report().ok_or(smp::GlinkError::Predecessor)?;
            Ok(fifo::Observation {
                generation: r.generation,
                identity: r.identity,
                ready: p != smp::GlinkPoll::Unstable,
                fatal: false,
            })
        })
    }
/* ELF_CONTROL_SITES_BEGIN */
    #[cfg_attr(feature="sunfish-elf-control-sites",track_caller)]
/* ELF_CONTROL_SITES_END */
    fn notify_peer(&mut self) -> Result<(), fifo::Fault> {
        self.run_profiled(3, Some(5), |c| c.glink_notify())
    }
}
/* REGISTRY_PHASES_BEGIN */
#[cfg(feature="sunfish-registry-validation-phases")]
fn registry_clocks_match(a:Option<fn()->u64>,b:Option<fn()->u64>)->bool{a.zip(b).is_some_and(|(a,b)|core::ptr::fn_addr_eq(a,b))}
#[cfg(feature="sunfish-registry-validation-phases")]
#[cfg(test)]
#[test]fn registry_phase_clocks_never_mix_distinct_functions(){fn a()->u64{1}fn b()->u64{2}assert!(registry_clocks_match(Some(a),Some(a)));assert!(!registry_clocks_match(Some(a),Some(b)));assert!(!registry_clocks_match(None,Some(a)));assert!(!registry_clocks_match(Some(a),None));}
/* REGISTRY_PHASES_END */
