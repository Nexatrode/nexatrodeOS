// SPDX-License-Identifier: BSD-2-Clause
//! Ladybird's existing C allocation ABI, backed by the guest's fixed heap.

use core::{cell::UnsafeCell, ptr};
use dlmalloc::{Allocator, Dlmalloc};

const ENOMEM: core::ffi::c_int = 12;
const EINVAL: core::ffi::c_int = 22;
const PAGE_SIZE: usize = 4096;

unsafe extern "C" {
    fn sbrk(bytes: isize) -> *mut u8;
    static mut errno: core::ffi::c_int;
}

struct GuestHeap;

// sbrk supplies nonoverlapping ranges of the statically mapped native heap.
// Only this allocator requests those ranges within each protection domain.
unsafe impl Allocator for GuestHeap {
    fn alloc(&self, size: usize) -> (*mut u8, usize, u32) {
        let Ok(size_signed) = isize::try_from(size) else {
            return (ptr::null_mut(), 0, 0);
        };
        let base = unsafe { sbrk(size_signed) };
        if base.addr() == usize::MAX {
            return (ptr::null_mut(), 0, 0);
        }
        (base, size, 0)
    }

    fn remap(&self, _: *mut u8, _: usize, _: usize, _: bool) -> *mut u8 {
        ptr::null_mut()
    }

    fn free_part(&self, _: *mut u8, _: usize, _: usize) -> bool {
        false
    }

    fn free(&self, _: *mut u8, _: usize) -> bool {
        false
    }

    fn can_release_part(&self, _: u32) -> bool {
        false
    }

    fn allocates_zeros(&self) -> bool {
        false
    }

    fn page_size(&self) -> usize {
        PAGE_SIZE
    }
}

struct SingleThreadHeap(UnsafeCell<Dlmalloc<GuestHeap>>);

// Each browser or worker protection domain has one executing thread. The
// backing sbrk implementation cannot call back into the allocator.
unsafe impl Sync for SingleThreadHeap {}

static HEAP: SingleThreadHeap = SingleThreadHeap(UnsafeCell::new(const {
    let mut heap = Dlmalloc::new_with_allocator(GuestHeap);
    heap.set_max_release_check_rate(0);
    heap
}));

fn allocation_result(result: *mut u8) -> *mut u8 {
    if result.is_null() {
        unsafe { errno = ENOMEM };
    }
    result
}

#[unsafe(no_mangle)]
unsafe extern "C" fn malloc(size: usize) -> *mut u8 {
    allocation_result(unsafe { (*HEAP.0.get()).c_malloc(size) })
}

#[unsafe(no_mangle)]
unsafe extern "C" fn calloc(count: usize, size: usize) -> *mut u8 {
    let Some(size) = count.checked_mul(size) else {
        return allocation_result(ptr::null_mut());
    };
    allocation_result(unsafe { (*HEAP.0.get()).calloc(size, 16) })
}

#[unsafe(no_mangle)]
unsafe extern "C" fn realloc(address: *mut u8, size: usize) -> *mut u8 {
    allocation_result(unsafe { (*HEAP.0.get()).c_realloc(address, size) })
}

#[unsafe(no_mangle)]
unsafe extern "C" fn free(address: *mut u8) {
    unsafe { (*HEAP.0.get()).c_free(address) }
}

#[unsafe(no_mangle)]
unsafe extern "C" fn memalign(alignment: usize, size: usize) -> *mut u8 {
    if !alignment.is_power_of_two() {
        unsafe { errno = EINVAL };
        return ptr::null_mut();
    }
    allocation_result(unsafe { (*HEAP.0.get()).c_memalign(alignment, size) })
}

#[unsafe(no_mangle)]
unsafe extern "C" fn aligned_alloc(alignment: usize, size: usize) -> *mut u8 {
    unsafe { memalign(alignment, size) }
}
