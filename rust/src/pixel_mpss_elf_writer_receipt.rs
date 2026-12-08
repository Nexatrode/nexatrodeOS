//! Existing exact writer records and FIFO receipt bounds; no new observations.
/* ELF_ADMISSION_DOMAIN_BEGIN */
#[cfg(feature="sunfish-elf-admission-domain-phases")]
#[path="pixel_mpss_elf_admission_domain.rs"]mod elf_admission_domain;
/* ELF_ADMISSION_DOMAIN_END */
/* ELF_DOMAIN_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-validation-phases")]
#[path="pixel_mpss_elf_validation_phases.rs"]mod elf_validation_phases;
/* ELF_DOMAIN_PHASES_END */
/* STORAGE_GAP_BEGIN */
/* FAST_RECEIPT_BEGIN */
#[cfg(not(feature="sunfish-fast-storage-receipt"))]
/* FAST_RECEIPT_END */
#[cfg(feature="sunfish-storage-interburst-work")]
#[path="pixel_mpss_storage_gap_tx4.rs"]mod storage_gap_tx4;
/* STORAGE_GAP_END */
/* STARTUP_COSTS_BEGIN */
#[cfg(feature="sunfish-startup-storage-costs")]
#[path="pixel_mpss_storage_costs.rs"]mod storage_costs;
/* STARTUP_COSTS_END */
/* STORAGE_LEDGER_BEGIN */
#[cfg(feature="sunfish-storage-startup-ledger")]
#[path="pixel_mpss_storage_startup_ledger.rs"]mod storage_startup_ledger;
/* STORAGE_LEDGER_END */
/* FAST_OUTCOME_BEGIN */
#[cfg(feature="sunfish-fast-startup-outcome")]
#[path="pixel_mpss_fast_startup_outcome.rs"]mod fast_startup_outcome;
/* FAST_OUTCOME_END */
/* ELF_CHAIN_BEGIN */
#[cfg(feature="sunfish-elf-prerequisite-chain")]
#[path="pixel_mpss_elf_prerequisite_chain.rs"]mod prerequisite_chain;
/* ELF_CHAIN_END */
/* REGISTRY_PHASES_BEGIN */
#[cfg(feature="sunfish-registry-validation-phases")]
#[path="pixel_mpss_registry_validation_phases.rs"]mod registry_phases;
/* REGISTRY_PHASES_END */
/* BURST_COSTS_BEGIN */
#[cfg(feature="sunfish-registry-burst-costs")]
#[path="pixel_mpss_registry_burst_costs.rs"]mod burst_costs;
/* BURST_COSTS_END */
/* REGISTRY_FLOW_BEGIN */
#[cfg(feature="sunfish-skip-registry-flow")]
#[path="pixel_mpss_skip_registry_flow.rs"]mod registry_flow;
/* REGISTRY_FLOW_END */
/* SKIP_STARTUP_BEGIN */
#[cfg(feature="sunfish-skip-elf-startup")]
#[path="pixel_mpss_skip_elf_startup.rs"]mod skip_startup;
/* SKIP_STARTUP_END */
/* PEER_SNAPSHOT_BEGIN */
#[cfg(feature="sunfish-tftp-peer-snapshot-skip")]
#[path="pixel_mpss_elf_peer_snapshot.rs"]mod peer_snapshot;
/* PEER_SNAPSHOT_END */
/* ELF_SAMPLES_BEGIN */
#[cfg(feature="sunfish-elf-sample-callers")]
#[path="pixel_mpss_elf_sample_callers.rs"]mod sample_callers;
/* ELF_SAMPLES_END */
/* ELF_COMPLETION_BEGIN */
#[cfg(feature="sunfish-elf-completion-work")]
#[path="pixel_mpss_elf_completion_work.rs"]mod completion_work;
/* ELF_COMPLETION_END */
/* ELF_PRIOR_BEGIN */
#[cfg(feature="sunfish-elf-prior-publication")]
#[path="pixel_mpss_elf_prior_publication.rs"]mod elf_prior_publication;
/* ELF_PRIOR_END */
/* ELF_OWN_STATE_BEGIN */
#[cfg(feature="sunfish-elf-own-return-state")]
#[path="pixel_mpss_elf_own_state.rs"]mod elf_own_state;
/* ELF_OWN_STATE_END */
/* ELF_OWN_RETURN_BEGIN */
#[cfg(feature="sunfish-elf-own-return-turn")]
#[path="pixel_mpss_elf_own_return.rs"]mod elf_own_return;
/* ELF_OWN_RETURN_END */
/* ELF_BETWEEN_BEGIN */
#[cfg(feature="sunfish-elf-between-writers")]
#[path="pixel_mpss_elf_between.rs"]mod between;
/* ELF_BETWEEN_END */
/* ELF_SCHED_RX_BEGIN */
#[cfg(feature="sunfish-elf-scheduling-rx")]
#[path="pixel_mpss_elf_scheduling_rx.rs"]mod scheduling_rx;
/* ELF_SCHED_RX_END */
/* RETURN_CALLERS_BEGIN */
#[cfg(feature="sunfish-return-sample-callers")]
#[path="pixel_mpss_return_callers.rs"]mod return_callers;
/* RETURN_CALLERS_END */
/* ORDINARY_WORK_BEGIN */
#[cfg(feature="sunfish-ordinary-return-work")]
#[path="pixel_mpss_ordinary_work.rs"]
mod ordinary_work;
/* ORDINARY_WORK_END */
/* ELF_CONTROL_BEGIN */
#[cfg(feature="sunfish-elf-queued-control")]
#[path="pixel_mpss_elf_queued_control.rs"]mod elf_queued_control;
/* ELF_CONTROL_END */
/* ELF_NORMAL_BEGIN */
#[cfg(feature="sunfish-elf-normal-announcement")]
#[path="pixel_mpss_elf_normal_announcement.rs"]mod elf_normal_announcement;
/* ELF_NORMAL_END */
use super::*;
/* ORDINARY_RX_BEGIN */
#[cfg(feature="sunfish-ordinary-rx-return")]
#[path="pixel_mpss_ordinary_rx.rs"]mod ordinary_rx;
/* ORDINARY_RX_END */
/* REUSE_CYCLE_IO_BEGIN */
#[cfg(feature="sunfish-reuse-cycle-io")]
#[path="pixel_mpss_reuse_cycle_io.rs"]mod reuse_cycle;
/* REUSE_CYCLE_IO_END */
/* REUSE_ACK_RX_BEGIN */
#[cfg(feature="sunfish-reuse-ack-rx-window")]
#[path="pixel_mpss_reuse_ack_rx_window.rs"]mod reuse_ack_rx;
/* REUSE_ACK_RX_END */
/* TX4_PUBLICATION_CHAIN_BEGIN */
#[cfg(feature="sunfish-tx4-publication-chain")]
#[path="pixel_mpss_tx4_publication_chain.rs"]mod tx4_chain;
/* TX4_PUBLICATION_CHAIN_END */
/* ELF_STARTUP_CHAIN_BEGIN */
#[cfg(feature="sunfish-elf-startup-chain")]
#[path="pixel_mpss_elf_startup_chain.rs"]mod startup_chain;
/* ELF_STARTUP_CHAIN_END */
/* ELF_DENIED_RETURN_BEGIN */
#[cfg(feature="sunfish-elf-denied-return-path")]
#[path="pixel_mpss_elf_denied_return.rs"]mod denied_return;
/* ELF_DENIED_RETURN_END */
/* ELF_QUEUE_IO_COSTS_BEGIN */
#[cfg(feature="sunfish-elf-queue-io-costs")]
#[path="pixel_mpss_elf_queue_io_costs.rs"]mod queue_io_costs;
/* ELF_QUEUE_IO_COSTS_END */
/* ELF_TX4_IO_WORK_BEGIN */
#[cfg(feature="sunfish-elf-tx4-io-work")]
#[path="pixel_mpss_elf_tx4_io.rs"]mod tx4_io;
/* ELF_TX4_IO_WORK_END */
/* ELF_ADMISSION_RX_WORK_BEGIN */
#[cfg(feature="sunfish-elf-admission-rx-work")]
#[path="pixel_mpss_elf_admission_rx.rs"]
mod admission_rx;
/* ELF_ADMISSION_RX_WORK_END */
/* ELF_QUEUE_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-queue-phases")]
#[path="pixel_mpss_elf_queue_phases.rs"]mod queue_phases;
/* ELF_QUEUE_PHASES_END */
/* ELF_ADMISSION_BETWEEN_BEGIN */
#[cfg(feature="sunfish-elf-admission-between")]
#[path="pixel_mpss_elf_admission_between.rs"]mod admission_between;
/* ELF_ADMISSION_BETWEEN_END */
/* TX4_ACK_OUTCOME_BEGIN */
#[cfg(feature="sunfish-tx4-ack-outcome")]
#[path="pixel_mpss_tx4_ack_outcome.rs"]mod tx4_ack_outcome;
/* TX4_ACK_OUTCOME_END */
/* ELF_QUEUED_OUTCOME_BEGIN */
#[cfg(feature="sunfish-elf-queued-turn-outcome")]
#[path="pixel_mpss_elf_queued_turn_outcome.rs"]mod queued_outcome;
/* ELF_QUEUED_OUTCOME_END */
/* ELF_CHECKED_SAMPLES_BEGIN */
#[cfg(feature="sunfish-elf-checked-sample-costs")]
#[path="pixel_mpss_elf_checked_sample_costs.rs"]mod checked_sample_costs;
/* ELF_CHECKED_SAMPLES_END */
/* ELF_RECEIPT_LEDGER_BEGIN */
#[cfg(feature="sunfish-elf-receipt-cost-ledger")]
#[path="pixel_mpss_elf_receipt_cost_ledger.rs"]mod receipt_cost_ledger;
/* ELF_RECEIPT_LEDGER_END */
/* ELF_FULL_OUTCOME_BEGIN */
#[cfg(feature="sunfish-elf-full-control-outcome")]
#[path="pixel_mpss_elf_full_control_outcome.rs"]mod full_outcome;
/* ELF_FULL_OUTCOME_END */
impl RuntimeDomain {
    pub(super) fn show_elf_writer_receipt(&self,d:&Display,owner:&ModemOwner){
/* ELF_RECEIPT_LEDGER_BEGIN */
        #[cfg(feature="sunfish-elf-receipt-cost-ledger")]
        {self.show_elf_receipt_cost_ledger(d,owner);return;}
/* ELF_RECEIPT_LEDGER_END */
/* ELF_FULL_OUTCOME_BEGIN */
        #[cfg(feature="sunfish-elf-full-control-outcome")]
        {self.show_elf_full_control_outcome(d,owner);return;}
/* ELF_FULL_OUTCOME_END */
/* ELF_QUEUED_OUTCOME_BEGIN */
        #[cfg(feature="sunfish-elf-queued-turn-outcome")]
        {self.show_elf_queued_turn_outcome(d,owner);return;}
/* ELF_QUEUED_OUTCOME_END */
/* TX4_ACK_OUTCOME_BEGIN */
        #[cfg(feature="sunfish-tx4-ack-outcome")]
        {self.show_tx4_ack_outcome(d,owner);return;}
/* TX4_ACK_OUTCOME_END */
/* ELF_ADMISSION_BETWEEN_BEGIN */
        #[cfg(feature="sunfish-elf-admission-between")]
        {self.show_elf_admission_between(d,owner);return;}
/* ELF_ADMISSION_BETWEEN_END */
/* ELF_QUEUE_PHASES_BEGIN */
        #[cfg(feature="sunfish-elf-queue-phases")]
        {self.show_elf_queue_phases(d,owner);return;}
/* ELF_QUEUE_PHASES_END */
/* ELF_RUNTIME_PHASES_BEGIN */
  #[cfg(feature="sunfish-elf-runtime-phases")]
  {self.show_elf_completion_work(d,owner);self.show_elf_runtime_phases(d,owner);return;}
/* ELF_RUNTIME_PHASES_END */
/* SERVICE_IO_BEGIN */
        #[cfg(feature="sunfish-elf-service-io")]
        {
            self.show_elf_completion_work(d,owner);
            d.replace_line(1,"FAST STORAGE SERVICE IO");
            d.header_label(4,"SERVICE ELIG OPEN ALREADY ERR");
            d.header_row(4,true,&self.elf_service_io.map(|n|(n,8)));
            return;
        }
/* SERVICE_IO_END */
/* FAST_RX_WORK_BEGIN */
        #[cfg(feature="sunfish-fast-storage-rx-work")]
        {self.show_elf_completion_work(d,owner);d.replace_line(1,"FAST STORAGE RX WORK");}
        #[cfg(not(feature="sunfish-fast-storage-rx-work"))]
        {
/* FAST_RX_WORK_END */
/* FAST_RECEIPT_BEGIN */
        #[cfg(not(feature="sunfish-fast-storage-receipt"))]
        {
/* FAST_RECEIPT_END */
/* STORAGE_GAP_BEGIN */
        #[cfg(feature="sunfish-storage-interburst-work")]
        {self.show_storage_gap_tx4(d,owner);return;}
/* STORAGE_GAP_END */
/* STARTUP_COSTS_BEGIN */
        #[cfg(feature="sunfish-startup-storage-costs")]
        {self.show_storage_costs(d,owner);return;}
/* STARTUP_COSTS_END */
/* STORAGE_LEDGER_BEGIN */
        #[cfg(feature="sunfish-storage-startup-ledger")]
        {self.show_storage_startup_ledger(d,owner);return;}
/* STORAGE_LEDGER_END */
/* FAST_OUTCOME_BEGIN */
        #[cfg(feature="sunfish-fast-startup-outcome")]
        {self.show_fast_startup_outcome(d,owner);return;}
/* FAST_OUTCOME_END */
/* ELF_CHAIN_BEGIN */
        #[cfg(feature="sunfish-elf-prerequisite-chain")]
        {self.show_elf_prerequisite_chain(d,owner);return;}
/* ELF_CHAIN_END */
/* REGISTRY_PHASES_BEGIN */
        #[cfg(feature="sunfish-registry-validation-phases")]
        {self.show_registry_validation_phases(d,owner);return;}
/* REGISTRY_PHASES_END */
/* BURST_COSTS_BEGIN */
        #[cfg(feature="sunfish-registry-burst-costs")]
        {self.show_registry_burst_costs(d,owner);return;}
/* BURST_COSTS_END */
/* REGISTRY_FLOW_BEGIN */
        #[cfg(feature="sunfish-skip-registry-flow")]
        {self.show_skip_registry_flow(d,owner);return;}
/* REGISTRY_FLOW_END */
/* SKIP_STARTUP_BEGIN */
        #[cfg(feature="sunfish-skip-elf-startup")]
        {self.show_skip_elf_startup(d,owner);return;}
/* SKIP_STARTUP_END */
/* PEER_SNAPSHOT_BEGIN */
        #[cfg(feature="sunfish-tftp-peer-snapshot-skip")]
        {self.show_elf_peer_snapshot(d,owner);return;}
/* PEER_SNAPSHOT_END */
/* ELF_SAMPLES_BEGIN */
        #[cfg(feature="sunfish-elf-sample-callers")]
        {self.show_elf_sample_callers(d,owner);return;}
/* ELF_SAMPLES_END */
/* ELF_COMPLETION_BEGIN */
        #[cfg(feature="sunfish-elf-completion-work")]
        {self.show_elf_completion_work(d,owner);return;}
/* ELF_COMPLETION_END */
/* ELF_NORMAL_BEGIN */
        #[cfg(feature="sunfish-elf-normal-announcement")]
        {self.show_elf_normal_announcement(d,owner);return;}
/* ELF_NORMAL_END */
/* ELF_CONTROL_BEGIN */
        #[cfg(feature="sunfish-elf-queued-control")]
        {self.show_elf_queued_control(d,owner);return;}
/* ELF_CONTROL_END */
/* ELF_PRIOR_BEGIN */
        #[cfg(feature="sunfish-elf-prior-publication")]
        {self.show_elf_prior_publication(d,owner);return;}
/* ELF_PRIOR_END */
/* ELF_OWN_STATE_BEGIN */
        #[cfg(feature="sunfish-elf-own-return-state")]
        {self.show_elf_own_state(d,owner);return;}
/* ELF_OWN_STATE_END */
/* ELF_OWN_RETURN_BEGIN */
        #[cfg(feature="sunfish-elf-own-return-turn")]
        {self.show_elf_own_return(d,owner);return;}
/* ELF_OWN_RETURN_END */
/* ELF_BETWEEN_BEGIN */
        #[cfg(feature="sunfish-elf-between-writers")]
        {self.show_elf_between(d,owner);return;}
/* ELF_BETWEEN_END */
/* ELF_SCHED_RX_BEGIN */
        #[cfg(feature="sunfish-elf-scheduling-rx")]
        {self.show_elf_scheduling_rx(d,owner);return;}
/* ELF_SCHED_RX_END */
/* ORDINARY_RX_BEGIN */
/* ORDINARY_WORK_BEGIN */
/* RETURN_CALLERS_BEGIN */
        #[cfg(feature="sunfish-return-sample-callers")]
        {self.show_return_callers(d,owner);return;}
/* RETURN_CALLERS_END */
        #[cfg(feature="sunfish-ordinary-return-work")]
        {self.show_ordinary_work(d,owner);return;}
/* ORDINARY_WORK_END */
        #[cfg(feature="sunfish-ordinary-rx-return")]
        {self.show_ordinary_rx(d,owner);return;}
/* ORDINARY_RX_END */
/* REUSE_CYCLE_IO_BEGIN */
        #[cfg(feature="sunfish-reuse-cycle-io")]
        {self.show_reuse_cycle_io(d,owner);return;}
/* REUSE_CYCLE_IO_END */
/* REUSE_ACK_RX_BEGIN */
        #[cfg(feature="sunfish-reuse-ack-rx-window")]
        {self.show_reuse_ack_rx_window(d,owner);return;}
/* REUSE_ACK_RX_END */
/* TX4_PUBLICATION_CHAIN_BEGIN */
        #[cfg(feature="sunfish-tx4-publication-chain")]
        {self.show_tx4_publication_chain(d,owner);return;}
/* TX4_PUBLICATION_CHAIN_END */
/* ELF_STARTUP_CHAIN_BEGIN */
        #[cfg(feature="sunfish-elf-startup-chain")]
        {self.show_elf_startup_chain(d,owner);return;}
/* ELF_STARTUP_CHAIN_END */
/* ELF_DENIED_RETURN_BEGIN */
        #[cfg(feature="sunfish-elf-denied-return-path")]
        {self.show_elf_denied_return(d,owner);return;}
/* ELF_DENIED_RETURN_END */
/* ELF_QUEUE_IO_COSTS_BEGIN */
        #[cfg(feature="sunfish-elf-queue-io-costs")]
        {self.show_elf_queue_io_costs(d,owner);return;}
/* ELF_QUEUE_IO_COSTS_END */
/* ELF_TX4_IO_WORK_BEGIN */
        #[cfg(feature="sunfish-elf-tx4-io-work")]
        {self.show_elf_tx4_io(d,owner);return;}
/* ELF_TX4_IO_WORK_END */
/* ELF_ADMISSION_RX_WORK_BEGIN */
        #[cfg(feature="sunfish-elf-admission-rx-work")]
        {self.show_elf_admission_rx(d,owner);return;}
/* ELF_ADMISSION_RX_WORK_END */
/* FAST_RECEIPT_BEGIN */
        }
/* FAST_RECEIPT_END */
        self.show_elf_queued_writer(d,owner);
        d.replace_line(1,"ELF WRITER RECEIPT");
/* FAST_RECEIPT_BEGIN */
        #[cfg(feature="sunfish-fast-storage-receipt")]
        d.replace_line(1,"FAST STORAGE ELF RECEIPT");
/* FAST_RECEIPT_END */
        let age=|t|self.time_from_us(Some(self.runtime_started),t);
        let delta=|a,b|self.time_from_us(a,b);
        let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
        let status=owner.elf_bounded_reserve_status();
        row(4,"RES EN SPENT USED SLOT MATCH WIN_FIN",&[status[0],status[1],status[2],status[3],u32::from(owner.elf_bounded_trace_matches()),owner.elf_window_trace().map_or(u32::MAX,|w|u32::from(w.finished))]);
        let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);
        row(5,"FIFO ARM UNREAD INTENT FIN EVICT CORE",&[age(f.and_then(|f|f.armed_at)),f.map_or(u32::MAX,|f|f.unread_at_arm),f.map_or(u32::MAX,|f|f.remote_intent),f.map_or(0,|f|u32::from(f.fifo.finished)),f.map_or(u32::MAX,|f|f.fifo.history_evictions),age(f.and_then(|f|f.core_done_at))]);
        let e=owner.service_registry_trace().elf;
        row(26,"US P_READ R_ABS R_VIS VIS_C C_OWN P_OWN",&[delta(e.and_then(|e|e.published),f.and_then(|f|f.fifo.peer_tail_at)),delta(f.and_then(|f|f.fifo.peer_tail_at),b.and_then(|b|b.last_absent)),delta(f.and_then(|f|f.fifo.peer_tail_at),b.and_then(|b|b.first_visible)),delta(b.and_then(|b|b.first_visible),f.and_then(|f|f.core_done_at)),delta(f.and_then(|f|f.core_done_at),e.and_then(|e|e.done)),delta(e.and_then(|e|e.published),e.and_then(|e|e.done))]);
        let ipa=owner.linux_ipa_report();let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
        row(28,"IPA FLAGS REG DRIVER COMMIT RESP PENDING",&[flags.unwrap_or(u32::MAX),ipa.map_or(u32::MAX,|r|r.registration_requests),ipa.map_or(u32::MAX,|r|r.driver_requests),ipa.map_or(u32::MAX,|r|r.publications_committed),ipa.map_or(u32::MAX,|r|r.responses_accepted),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from)]);
/* FAST_RX_WORK_BEGIN */
        }
/* FAST_RX_WORK_END */
    }
}
