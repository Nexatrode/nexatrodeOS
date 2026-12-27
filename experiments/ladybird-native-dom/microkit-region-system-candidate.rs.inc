// Candidate AK::region::system backend for a single-threaded Microkit domain.
//
// This deliberately does not claim demand-paged memory or page protection. The
// native runtime reserves the whole range from its bounded malloc/sbrk heap;
// commit/decommit scrub ranges to preserve AK's zero-fill behavior. The C
// functions below must be linked only with a runtime that enforces that heap
// bound and single-mutator contract.

#[cfg(all(target_os = "none", not(miri)))]
pub(crate) mod system {
    use core::ffi::CStr;
    use core::ptr::NonNull;

    unsafe extern "C" {
        fn nexatrode_region_reserve(size: usize, name: *const core::ffi::c_char) -> *mut u8;
        fn nexatrode_region_try_commit(address: *mut u8, size: usize) -> bool;
        fn nexatrode_region_decommit(address: *mut u8, size: usize);
        fn nexatrode_region_release(address: *mut u8, size: usize);
    }

    pub fn page_size() -> usize {
        4096
    }

    pub fn try_reserve(size: usize, name: &CStr) -> Option<NonNull<u8>> {
        // SAFETY: The runtime copies no name data and returns either an owned
        // page-aligned reservation or null. The reservation is released below.
        NonNull::new(unsafe { nexatrode_region_reserve(size, name.as_ptr()) })
    }

    /// Makes a range readable and writable and zeroes it. The runtime's heap is
    /// already mapped, so this changes AK's logical commitment only.
    ///
    /// # Safety
    /// `address..address + size` must be a currently decommitted range in a
    /// reservation returned by `try_reserve`.
    pub unsafe fn commit(address: NonNull<u8>, size: usize) {
        assert!(unsafe { try_commit(address, size) }, "Microkit region commit failed");
    }

    /// # Safety
    /// Same range and ownership requirements as `commit`.
    pub unsafe fn try_commit(address: NonNull<u8>, size: usize) -> bool {
        unsafe { nexatrode_region_try_commit(address.as_ptr(), size) }
    }

    /// Zeroes a range so a later recommit cannot observe old contents.
    ///
    /// # Safety
    /// `address..address + size` must be a committed range in a live reservation.
    pub unsafe fn decommit(address: NonNull<u8>, size: usize, _name: &CStr) {
        unsafe { nexatrode_region_decommit(address.as_ptr(), size) };
    }

    /// # Safety
    /// `address` and `size` must exactly match a live reservation.
    pub unsafe fn release(address: NonNull<u8>, size: usize) {
        unsafe { nexatrode_region_release(address.as_ptr(), size) };
    }
}
