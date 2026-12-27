//! Keyboard actions for the passphrase screen. Entry and verification stay in
//! the lock controller; this only decides when the prompt is revealed/submitted.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LockKeyAction { Ignore, Reveal, Submit, Character }

#[derive(Default)]
pub struct LockKeyboard { enter_down: bool }

impl LockKeyboard {
    pub const fn new() -> Self { Self { enter_down: false } }
    pub fn action(&mut self, welcome: bool, code: u64, value: u64) -> LockKeyAction {
        if value > 2 { return LockKeyAction::Ignore; }
        if code == 28 {
            if value == 0 { self.enter_down = false; return LockKeyAction::Ignore; }
            let fresh = value == 1 && !self.enter_down;
            self.enter_down = true;
            if !fresh { return LockKeyAction::Ignore; }
            return if welcome { LockKeyAction::Reveal } else { LockKeyAction::Submit };
        }
        if value == 0 || welcome { LockKeyAction::Ignore } else { LockKeyAction::Character }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reveal_then_type_then_submit_requires_distinct_presses() {
        let mut keys = LockKeyboard::new();
        assert_eq!(keys.action(true, 30, 1), LockKeyAction::Ignore);
        assert_eq!(keys.action(true, 28, 1), LockKeyAction::Reveal);
        assert_eq!(keys.action(false, 28, 0), LockKeyAction::Ignore);
        assert_eq!(keys.action(false, 30, 1), LockKeyAction::Character);
        assert_eq!(keys.action(false, 30, 2), LockKeyAction::Character);
        assert_eq!(keys.action(false, 28, 1), LockKeyAction::Submit);
    }
    #[test]
    fn repeats_cannot_spend_retries_after_reveal_or_submit() {
        let mut keys = LockKeyboard::new();
        assert_eq!(keys.action(true, 28, 1), LockKeyAction::Reveal);
        for value in [1, 2, 1, 2] { assert_eq!(keys.action(false, 28, value), LockKeyAction::Ignore); }
        keys.action(false, 28, 0);
        assert_eq!(keys.action(false, 28, 1), LockKeyAction::Submit);
        assert_eq!(keys.action(false, 28, 1), LockKeyAction::Ignore);
    }
    #[test]
    fn release_after_unlock_allows_the_next_lock_prompt() {
        let mut keys = LockKeyboard::new();
        assert_eq!(keys.action(false, 28, 1), LockKeyAction::Submit);
        keys.action(false, 28, 0); // Observed even after the lock screen closes.
        assert_eq!(keys.action(true, 28, 1), LockKeyAction::Reveal);
        assert_eq!(keys.action(false, 30, 0), LockKeyAction::Ignore);
        assert_eq!(keys.action(false, 28, u64::MAX), LockKeyAction::Ignore);
    }
}
