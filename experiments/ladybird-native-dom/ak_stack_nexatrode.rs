//! Stack bound for the single-threaded Ladybird Microkit browser domain.
//!
//! The browser protection domain is configured with a fixed 1 MiB stack. The
//! runtime adapter computes its lower bound from seL4's generated user-space
//! top, the Microkit IPC page, and the guard page. Keeping this as a target
//! adapter preserves AK's upstream stack guard instead of disabling it.

unsafe extern "C" {
    fn ladybird_nexatrode_stack_lowest_address() -> usize;
}

/// The lowest mapped address of the statically configured browser stack.
pub fn lowest_address_of_this_thread() -> Option<usize> {
    // SAFETY: The runtime adapter returns a fixed address derived from the
    // generated seL4 user-space top and the Microkit browser stack contract.
    let address = unsafe { ladybird_nexatrode_stack_lowest_address() };
    (address != 0).then_some(address)
}
