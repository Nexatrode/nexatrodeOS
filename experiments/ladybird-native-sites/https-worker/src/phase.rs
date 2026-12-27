#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Phase {
    DnsStart,
    DnsPoll,
    TcpConnect,
    TlsActive,
    RetryWait,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RetryAction {
    Continue,
    Wait,
    RestartDns,
}

pub const fn retry_action(phase: Phase, now: u64, retry_at: u64) -> RetryAction {
    match phase {
        Phase::RetryWait if now < retry_at => RetryAction::Wait,
        Phase::RetryWait => RetryAction::RestartDns,
        _ => RetryAction::Continue,
    }
}

#[cfg(test)]
mod tests {
    use super::{retry_action, Phase, RetryAction};

    #[test]
    fn active_tls_phase_does_not_restart_dns() {
        assert_eq!(retry_action(Phase::TlsActive, 10, 0), RetryAction::Continue);
    }

    #[test]
    fn dns_retry_wait_resumes_only_after_deadline() {
        assert_eq!(retry_action(Phase::RetryWait, 9, 10), RetryAction::Wait);
        assert_eq!(retry_action(Phase::RetryWait, 10, 10), RetryAction::RestartDns);
    }
}
