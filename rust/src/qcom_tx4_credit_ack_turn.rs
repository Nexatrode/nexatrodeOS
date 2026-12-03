//! One unused registry loan after a credit attempt and ordinary positive ACK.
use super::*;
impl Session {
    /// CPU-only admission. The caller must have just committed an ordinary
    /// positive ACK; the next publication still performs fresh FIFO checks.
    /// The existing per-transmit loan is spent before that attempt, including
    /// a later veto or WouldBlock. No diagnostic state authorizes the loan.
    #[inline(never)]
    pub(crate) fn take_tx4_credit_ack_turn(&mut self) -> bool {
        if self.quarantined || self.registry_turn_used || !self.intent_ack_yield || self.intent_request_ack.is_some() {
            return false;
        }
        let (wrq, tftp) = self.registry_conversion_protected_work();
        if wrq || tftp { return false; }
        let Some((index, _)) = self.next_transmit_in_order([3]) else { return false; };
        let tx = &self.transmit[index];
        let TxKind::Reply { receive, route, .. } = tx.kind else { return false; };
        if route.service != Service::ServiceRegistry || route.transaction != 4
            || route.source != (Address { node: self.config.local_node, port: crate::qcom_servreg::LOCAL_PORT })
            || route.destination != (Address { node: 0, port: 9 })
            || tx.sent != 0 || tx.glink_done || tx.reference_flow.is_none()
            || !tx.registry_credit_turn_used || tx.registry_grant_turn_used
            || self.receive[receive].state != RxState::ReplyQueued
            || self.receive[receive].done_pending
        { return false; }
        self.transmit[index].registry_grant_turn_used = true;
        // Observation only: a lent attempt is not proof of a reply commit.
        self.transmit[index].registry_publication.mask |= 1 << 23;
        true
    }
}
