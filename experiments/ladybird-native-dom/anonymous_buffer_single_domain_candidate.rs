//! In-process AnonymousBuffer backend for a single-mutator NexatrodeOS browser PD.
//!
//! This backend owns bytes in the browser's bounded allocator. It intentionally
//! cannot turn a buffer into an inter-PD handle. The browser and its C++ code
//! may share these buffers inside one protection domain; a separate decoder PD
//! requires an explicit Microkit memory-region/capability protocol.

#![allow(unsafe_code)]

extern crate alloc;

use alloc::boxed::Box;
use alloc::rc::Rc;
use alloc::vec::Vec;
use core::cell::UnsafeCell;
use core::fmt;
use core::ops::Deref;
use core::ptr::NonNull;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum BufferError {
    Allocation,
    OutOfBounds,
    Immutable,
    UnsupportedTransfer,
}

impl fmt::Display for BufferError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(match self {
            Self::Allocation => "anonymous buffer allocation failed",
            Self::OutOfBounds => "anonymous buffer range is out of bounds",
            Self::Immutable => "anonymous buffer is immutable",
            Self::UnsupportedTransfer => "cross-domain anonymous-buffer transfer is unavailable",
        })
    }
}

impl core::error::Error for BufferError {}

impl BufferError {
    pub fn raw_os_error(&self) -> Option<i32> {
        None
    }

    pub fn kind(&self) -> BufferErrorKind {
        match self {
            Self::Allocation => BufferErrorKind::OutOfMemory,
            Self::OutOfBounds => BufferErrorKind::InvalidData,
            Self::Immutable => BufferErrorKind::PermissionDenied,
            Self::UnsupportedTransfer => BufferErrorKind::Unsupported,
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum BufferErrorKind {
    OutOfMemory,
    InvalidData,
    PermissionDenied,
    Unsupported,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct OutOfBounds;

pub struct Backing {
    bytes: Box<[UnsafeCell<u8>]>,
    immutable: bool,
}

impl Backing {
    fn create(bytes: &[u8], immutable: bool) -> Result<Rc<Self>, BufferError> {
        let mut storage = Vec::new();
        storage.try_reserve_exact(bytes.len()).map_err(|_| BufferError::Allocation)?;
        storage.extend(bytes.iter().copied().map(UnsafeCell::new));
        Ok(Rc::new(Self {
            bytes: storage.into_boxed_slice(),
            immutable,
        }))
    }

    fn zeroed(size: usize) -> Result<Rc<Self>, BufferError> {
        let mut storage = Vec::new();
        storage.try_reserve_exact(size).map_err(|_| BufferError::Allocation)?;
        storage.resize_with(size, || UnsafeCell::new(0));
        Ok(Rc::new(Self {
            bytes: storage.into_boxed_slice(),
            immutable: false,
        }))
    }

    fn data(&self) -> *mut u8 {
        // UnsafeCell<u8> has the same layout as u8. The allocation remains
        // stable for the lifetime of this Arc.
        self.bytes.as_ptr().cast::<u8>().cast_mut()
    }
}

pub type SharedMemoryHandle = Rc<Backing>;
pub type RawSharedMemoryHandle = *const Backing;

#[derive(Clone)]
pub struct AnonymousBuffer {
    pub shared_memory: Option<(u64, SharedMemoryHandle)>,
}

pub struct SharedMemoryMapping {
    backing: Option<SharedMemoryHandle>,
    address: NonNull<u8>,
    size: usize,
}

pub struct WritableSharedMemoryMapping(SharedMemoryMapping);

impl AnonymousBuffer {
    pub fn empty() -> Self {
        Self { shared_memory: None }
    }

    /// The supplied raw pointer must be a live handle previously lent from this
    /// same browser PD by C++ through `into_raw_shared_memory_handle`.
    #[allow(clippy::missing_safety_doc)]
    pub unsafe fn share_lent(handle: RawSharedMemoryHandle, size: u64) -> Self {
        if handle.is_null() {
            return Self::empty();
        }
        // SAFETY: The caller promises the pointer is a live Arc allocation and
        // this function takes one additional strong reference to it.
        unsafe { Rc::increment_strong_count(handle) };
        // SAFETY: The increment above creates this owned Rc reference.
        let backing = unsafe { Rc::from_raw(handle) };
        if u64::try_from(backing.bytes.len()).ok() != Some(size) {
            return Self::empty();
        }
        Self { shared_memory: Some((size, backing)) }
    }

    pub fn share(&self) -> Self {
        self.clone()
    }

    pub fn create(size: usize) -> Result<Self, BufferError> {
        let backing = Backing::zeroed(size)?;
        Ok(Self { shared_memory: Some((size as u64, backing)) })
    }

    pub fn create_with_bytes(bytes: &[u8]) -> Result<Self, BufferError> {
        let backing = Backing::create(bytes, false)?;
        Ok(Self { shared_memory: Some((bytes.len() as u64, backing)) })
    }

    pub fn create_immutable(bytes: &[u8]) -> Result<Self, BufferError> {
        let backing = Backing::create(bytes, true)?;
        Ok(Self { shared_memory: Some((bytes.len() as u64, backing)) })
    }

    pub fn size(&self) -> u64 {
        self.shared_memory.as_ref().map_or(0, |(size, _)| *size)
    }

    pub fn map_read_only(&self) -> Result<SharedMemoryMapping, BufferError> {
        self.map(false)
    }

    pub fn map_read_write(&self) -> Result<WritableSharedMemoryMapping, BufferError> {
        self.map(true).map(WritableSharedMemoryMapping)
    }

    fn map(&self, write: bool) -> Result<SharedMemoryMapping, BufferError> {
        let Some((size, backing)) = &self.shared_memory else {
            return Ok(SharedMemoryMapping::of_nothing());
        };
        let size = usize::try_from(*size).map_err(|_| BufferError::OutOfBounds)?;
        if size != backing.bytes.len() {
            return Err(BufferError::OutOfBounds);
        }
        if write && backing.immutable {
            return Err(BufferError::Immutable);
        }
        let address = if size == 0 {
            NonNull::dangling()
        } else {
            // SAFETY: Backing::data() is non-null for every nonempty Box slice.
            NonNull::new(backing.data()).ok_or(BufferError::Allocation)?
        };
        Ok(SharedMemoryMapping { backing: Some(backing.clone()), address, size })
    }
}

impl SharedMemoryMapping {
    fn of_nothing() -> Self {
        Self { backing: None, address: NonNull::dangling(), size: 0 }
    }

    pub fn as_ptr(&self) -> *const u8 {
        self.address.as_ptr()
    }

    pub fn len(&self) -> usize {
        self.size
    }

    pub fn is_empty(&self) -> bool {
        self.size == 0
    }

    fn range(&self, offset: usize, length: usize) -> Result<*mut u8, OutOfBounds> {
        if offset > self.size || length > self.size - offset {
            return Err(OutOfBounds);
        }
        // SAFETY: The requested range is inside the owned backing allocation.
        Ok(unsafe { self.address.as_ptr().add(offset) })
    }

    pub fn copy_to(&self, offset: usize, destination: &mut [u8]) -> Result<(), OutOfBounds> {
        let source = self.range(offset, destination.len())?;
        // SAFETY: The source and destination are distinct allocations by API contract.
        unsafe { core::ptr::copy_nonoverlapping(source, destination.as_mut_ptr(), destination.len()) };
        Ok(())
    }

    pub fn to_vec(&self) -> Vec<u8> {
        let mut bytes = alloc::vec![0; self.size];
        let _ = self.copy_to(0, &mut bytes);
        bytes
    }

    pub fn try_to_vec(&self) -> Result<Vec<u8>, alloc::collections::TryReserveError> {
        let mut bytes = Vec::new();
        bytes.try_reserve_exact(self.size)?;
        for index in 0..self.size {
            // SAFETY: index is strictly less than the live allocation's size.
            bytes.push(unsafe { *self.address.as_ptr().add(index) });
        }
        Ok(bytes)
    }
}

impl WritableSharedMemoryMapping {
    pub fn as_mut_ptr(&self) -> *mut u8 {
        self.0.address.as_ptr()
    }

    pub fn copy_from(&self, offset: usize, source: &[u8]) -> Result<(), OutOfBounds> {
        let destination = self.0.range(offset, source.len())?;
        // SAFETY: The mapping is writable and the source is a separate slice.
        unsafe { core::ptr::copy_nonoverlapping(source.as_ptr(), destination, source.len()) };
        Ok(())
    }
}

impl Deref for WritableSharedMemoryMapping {
    type Target = SharedMemoryMapping;

    fn deref(&self) -> &SharedMemoryMapping {
        &self.0
    }
}

pub fn into_raw_shared_memory_handle(handle: SharedMemoryHandle) -> RawSharedMemoryHandle {
        Rc::into_raw(handle)
}

pub fn duplicate_anonymous_buffer(buffer: &AnonymousBuffer) -> Result<AnonymousBuffer, BufferError> {
    Ok(buffer.clone())
}

pub fn populate_for_reading(_mapping: &SharedMemoryMapping, _byte_count: usize) {}
