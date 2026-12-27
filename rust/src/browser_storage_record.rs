//! Authenticated records for a dedicated browser local-storage log.
//!
//! Records are individually encrypted vault blobs. A transaction consists of
//! ordered fragments followed by a commit record written last. Recovery must
//! ignore every fragment set without a matching, authenticated commit record.
//! This module defines bounded append and recovery primitives over a
//! caller-provided log store. It does not expose the generic raw-file API,
//! allocate physical disk extents, compact the log, or own an IPC endpoint.

use crate::vault_blob_record::{self, DecodedBlob, CIPHERTEXT_OFFSET, MAX_PAYLOAD_SIZE, SLOT_SIZE};
use crate::vault_crypto::{CryptoProviderError, VaultCryptoProvider};

pub const BROWSER_STORAGE_NAMESPACE: usize = 0x42;
pub const RECORD_MAGIC: [u8; 8] = *b"NXLSTOR1";
pub const RECORD_VERSION: u16 = 1;
pub const HEADER_SIZE: usize = 40;
pub const MAX_FRAGMENT_SIZE: usize = MAX_PAYLOAD_SIZE - HEADER_SIZE;
pub const COMMIT_FRAGMENT_INDEX: u16 = u16::MAX;
pub const LOG_RECORD_CAPACITY: usize = 1280;

const VERSION_RANGE: core::ops::Range<usize> = 8..10;
const KIND_OFFSET: usize = 10;
const RESERVED_OFFSET: usize = 11;
const TRANSACTION_RANGE: core::ops::Range<usize> = 12..20;
const FRAGMENT_INDEX_RANGE: core::ops::Range<usize> = 20..22;
const FRAGMENT_COUNT_RANGE: core::ops::Range<usize> = 22..24;
const STREAM_OFFSET_RANGE: core::ops::Range<usize> = 24..32;
const STREAM_LENGTH_RANGE: core::ops::Range<usize> = 32..36;
const DATA_LENGTH_RANGE: core::ops::Range<usize> = 36..40;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u8)]
pub enum RecordKind {
    Fragment = 1,
    Commit = 2,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct DecodedBrowserRecord {
    pub generation: u64,
    pub kind: RecordKind,
    pub transaction_id: u64,
    pub fragment_index: u16,
    pub fragment_count: u16,
    /// Byte offset in the serialized storage operation, or first record
    /// generation for a commit record.
    pub stream_offset: u64,
    pub stream_length: u32,
    pub data_length: usize,
}

/// Encode one transaction fragment into a single 4 KiB disk slot.
///
/// `generation` must be unique and strictly increasing for this namespace,
/// including across fragments from the same transaction. The outer vault
/// record provides authenticated encryption; the inner header is included in
/// that authenticated payload.
pub fn encode_fragment(
    crypto: &impl VaultCryptoProvider,
    generation: u64,
    transaction_id: u64,
    fragment_index: u16,
    fragment_count: u16,
    stream_offset: u64,
    stream_length: u32,
    data: &[u8],
) -> Result<Option<[u8; SLOT_SIZE]>, CryptoProviderError> {
    if transaction_id == 0
        || generation == 0
        || generation.checked_sub(u64::from(fragment_index)) != Some(transaction_id)
        || fragment_count == 0
        || fragment_count == COMMIT_FRAGMENT_INDEX
        || fragment_index >= fragment_count
        || data.is_empty()
        || data.len() > MAX_FRAGMENT_SIZE
        || stream_offset
            .checked_add(data.len() as u64)
            .is_none_or(|end| end > u64::from(stream_length))
    {
        return Ok(None);
    }

    let mut payload = [0; MAX_PAYLOAD_SIZE];
    write_header(
        &mut payload,
        RecordKind::Fragment,
        transaction_id,
        fragment_index,
        fragment_count,
        stream_offset,
        stream_length,
        data.len(),
    );
    payload[HEADER_SIZE..HEADER_SIZE + data.len()].copy_from_slice(data);
    vault_blob_record::encode(
        crypto,
        BROWSER_STORAGE_NAMESPACE,
        generation,
        &payload[..HEADER_SIZE + data.len()],
        true,
    )
}

/// Encode the final record of a transaction after every fragment was written
/// and flushed. Recovery commits only a complete matching fragment set.
pub fn encode_commit(
    crypto: &impl VaultCryptoProvider,
    generation: u64,
    transaction_id: u64,
    first_fragment_generation: u64,
    fragment_count: u16,
    stream_length: u32,
) -> Result<Option<[u8; SLOT_SIZE]>, CryptoProviderError> {
    if transaction_id == 0
        || generation == 0
        || first_fragment_generation == 0
        || transaction_id != first_fragment_generation
        || first_fragment_generation.checked_add(u64::from(fragment_count)) != Some(generation)
        || fragment_count == 0
        || fragment_count == COMMIT_FRAGMENT_INDEX
    {
        return Ok(None);
    }

    let mut payload = [0; HEADER_SIZE];
    write_header(
        &mut payload,
        RecordKind::Commit,
        transaction_id,
        COMMIT_FRAGMENT_INDEX,
        fragment_count,
        first_fragment_generation,
        stream_length,
        0,
    );
    vault_blob_record::encode(
        crypto,
        BROWSER_STORAGE_NAMESPACE,
        generation,
        &payload,
        true,
    )
}

/// Authenticate and decode a browser-storage slot in place. Fragment bytes,
/// when present, remain at `CIPHERTEXT_OFFSET + HEADER_SIZE`.
pub fn decode(
    crypto: &impl VaultCryptoProvider,
    slot: &mut [u8; SLOT_SIZE],
) -> Result<Option<DecodedBrowserRecord>, CryptoProviderError> {
    let Some(DecodedBlob {
        generation,
        payload_length,
    }) = vault_blob_record::decode(crypto, BROWSER_STORAGE_NAMESPACE, slot)?
    else {
        return Ok(None);
    };
    if payload_length < HEADER_SIZE {
        return Ok(None);
    }

    let start = CIPHERTEXT_OFFSET;
    let payload = &slot[start..start + payload_length];
    if payload[..8] != RECORD_MAGIC
        || u16::from_le_bytes(payload[VERSION_RANGE].try_into().unwrap()) != RECORD_VERSION
        || payload[RESERVED_OFFSET] != 0
    {
        return Ok(None);
    }
    let kind = match payload[KIND_OFFSET] {
        value if value == RecordKind::Fragment as u8 => RecordKind::Fragment,
        value if value == RecordKind::Commit as u8 => RecordKind::Commit,
        _ => return Ok(None),
    };
    let transaction_id = u64::from_le_bytes(payload[TRANSACTION_RANGE].try_into().unwrap());
    let fragment_index = u16::from_le_bytes(payload[FRAGMENT_INDEX_RANGE].try_into().unwrap());
    let fragment_count = u16::from_le_bytes(payload[FRAGMENT_COUNT_RANGE].try_into().unwrap());
    let stream_offset = u64::from_le_bytes(payload[STREAM_OFFSET_RANGE].try_into().unwrap());
    let stream_length = u32::from_le_bytes(payload[STREAM_LENGTH_RANGE].try_into().unwrap());
    let data_length = u32::from_le_bytes(payload[DATA_LENGTH_RANGE].try_into().unwrap()) as usize;
    if transaction_id == 0
        || fragment_count == 0
        || fragment_count == COMMIT_FRAGMENT_INDEX
        || HEADER_SIZE.checked_add(data_length) != Some(payload_length)
    {
        return Ok(None);
    }

    match kind {
        RecordKind::Fragment => {
            if fragment_index >= fragment_count
                || data_length == 0
                || data_length > MAX_FRAGMENT_SIZE
                || stream_offset
                    .checked_add(data_length as u64)
                    .is_none_or(|end| end > u64::from(stream_length))
            {
                return Ok(None);
            }
        }
        RecordKind::Commit => {
            if fragment_index != COMMIT_FRAGMENT_INDEX
                || data_length != 0
                || stream_offset == 0
                || generation <= stream_offset
            {
                return Ok(None);
            }
        }
    }

    Ok(Some(DecodedBrowserRecord {
        generation,
        kind,
        transaction_id,
        fragment_index,
        fragment_count,
        stream_offset,
        stream_length,
        data_length,
    }))
}

/// Bounded read access to the visible prefix of the browser log. `visible_slots`
/// comes from the vault's atomically persisted file metadata, so records after
/// that prefix are treated as an interrupted append and ignored.
pub trait BrowserRecordSource {
    type Error;

    fn read_slot(&mut self, index: usize, slot: &mut [u8; SLOT_SIZE]) -> Result<(), Self::Error>;
}

/// Append-side storage contract. `commit_visible_slots` must atomically persist
/// the new visible prefix; records written before that call remain unreachable
/// after a reset.
pub trait BrowserLogStore: BrowserRecordSource {
    fn visible_slots(&mut self) -> Result<usize, Self::Error>;
    /// Starting slot for the next transaction. Append-only stores default to
    /// the visible prefix; copy-on-write snapshot stores can return zero.
    fn append_base_slot(&mut self) -> Result<usize, Self::Error> {
        self.visible_slots()
    }
    fn write_slot(&mut self, index: usize, slot: &[u8; SLOT_SIZE]) -> Result<(), Self::Error>;
    fn flush(&mut self) -> Result<(), Self::Error>;
    fn commit_visible_slots(&mut self, slots: usize) -> Result<(), Self::Error>;

    /// Disposable vault builds use this boundary to force a reset after the
    /// commit record is durable but before metadata makes it visible.
    fn before_visibility_commit(&mut self) -> Result<(), Self::Error> {
        Ok(())
    }

    /// Persist a high-water mark before encrypting any record in this range.
    /// Implementations with durable storage override this; simple in-memory
    /// stores can use the visible-prefix-derived generation.
    fn reserve_generations(&mut self, _count: u64, minimum_next: u64) -> Result<u64, Self::Error> {
        Ok(minimum_next)
    }
}

#[derive(Debug, Eq, PartialEq)]
pub enum AppendError<StoreError> {
    Capacity,
    EmptyTransaction,
    Crypto(CryptoProviderError),
    Store(StoreError),
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct AppendSummary {
    pub transaction_id: u64,
    pub visible_slots: usize,
    pub next_generation: u64,
}

/// Fixed-memory state for one streamed append. It retains one encrypted-record
/// payload at a time, so the caller can send a larger serialized operation in
/// shared-page chunks without allocating the whole value in the vault.
pub struct BrowserAppendState {
    visible_slots: usize,
    first_generation: u64,
    stream_length: u32,
    fragment_count: u16,
    fragment_index: u16,
    stream_offset: u32,
    buffered: usize,
    fragment: [u8; MAX_FRAGMENT_SIZE],
    active: bool,
}

impl BrowserAppendState {
    pub const fn new() -> Self {
        Self {
            visible_slots: 0,
            first_generation: 0,
            stream_length: 0,
            fragment_count: 0,
            fragment_index: 0,
            stream_offset: 0,
            buffered: 0,
            fragment: [0; MAX_FRAGMENT_SIZE],
            active: false,
        }
    }

    pub const fn is_active(&self) -> bool {
        self.active
    }

    pub const fn written_fragments(&self) -> u16 {
        self.fragment_index
    }

    pub fn abort(&mut self) {
        self.fragment.fill(0);
        self.visible_slots = 0;
        self.first_generation = 0;
        self.stream_length = 0;
        self.fragment_count = 0;
        self.fragment_index = 0;
        self.stream_offset = 0;
        self.buffered = 0;
        self.active = false;
    }
}

/// Begin a bounded append after the caller has recovered the visible prefix.
pub fn begin_streamed_append<S: BrowserLogStore>(
    state: &mut BrowserAppendState,
    store: &mut S,
    stream_length: u32,
) -> Result<(), AppendError<S::Error>> {
    if state.active {
        return Err(AppendError::Capacity);
    }
    if stream_length == 0 {
        return Err(AppendError::EmptyTransaction);
    }
    let _visible_slots = store.visible_slots().map_err(AppendError::Store)?;
    let visible_slots = store.append_base_slot().map_err(AppendError::Store)?;
    let fragment_count = (stream_length as usize)
        .checked_add(MAX_FRAGMENT_SIZE - 1)
        .ok_or(AppendError::Capacity)?
        / MAX_FRAGMENT_SIZE;
    let new_visible_slots = visible_slots
        .checked_add(fragment_count)
        .and_then(|slots| slots.checked_add(1))
        .filter(|slots| *slots <= LOG_RECORD_CAPACITY)
        .ok_or(AppendError::Capacity)?;
    let _ = new_visible_slots;
    let fragment_count = u16::try_from(fragment_count).map_err(|_| AppendError::Capacity)?;
    let minimum_next = u64::try_from(visible_slots)
        .ok()
        .and_then(|slots| slots.checked_add(1))
        .ok_or(AppendError::Capacity)?;
    let first_generation = store
        .reserve_generations(u64::from(fragment_count) + 1, minimum_next)
        .map_err(AppendError::Store)?;
    state.visible_slots = visible_slots;
    state.first_generation = first_generation;
    state.stream_length = stream_length;
    state.fragment_count = fragment_count;
    state.fragment_index = 0;
    state.stream_offset = 0;
    state.buffered = 0;
    state.active = true;
    Ok(())
}

/// Append the next sequential byte range. A full fragment is encrypted and
/// written immediately; all such records remain invisible until commit.
pub fn push_streamed_append<C, S>(
    crypto: &C,
    store: &mut S,
    state: &mut BrowserAppendState,
    offset: u32,
    bytes: &[u8],
) -> Result<(), AppendError<S::Error>>
where
    C: VaultCryptoProvider,
    S: BrowserLogStore,
{
    let result = push_streamed_append_inner(crypto, store, state, offset, bytes);
    if result.is_err() {
        state.abort();
    }
    result
}

fn push_streamed_append_inner<C, S>(
    crypto: &C,
    store: &mut S,
    state: &mut BrowserAppendState,
    offset: u32,
    mut bytes: &[u8],
) -> Result<(), AppendError<S::Error>>
where
    C: VaultCryptoProvider,
    S: BrowserLogStore,
{
    if !state.active
        || offset != state.stream_offset
        || bytes.is_empty()
        || bytes.len() > (state.stream_length - state.stream_offset) as usize
    {
        return Err(AppendError::Capacity);
    }
    while !bytes.is_empty() {
        let count = (MAX_FRAGMENT_SIZE - state.buffered).min(bytes.len());
        let buffered_end = state.buffered + count;
        state.fragment[state.buffered..buffered_end].copy_from_slice(&bytes[..count]);
        state.buffered = buffered_end;
        state.stream_offset += count as u32;
        bytes = &bytes[count..];
        if state.buffered == MAX_FRAGMENT_SIZE || state.stream_offset == state.stream_length {
            write_stream_fragment(crypto, store, state)?;
        }
    }
    Ok(())
}

/// Flush the data fragments, write and flush the authenticated commit record,
/// and finally publish the new visible prefix in vault metadata.
pub fn commit_streamed_append<C, S>(
    crypto: &C,
    store: &mut S,
    state: &mut BrowserAppendState,
) -> Result<AppendSummary, AppendError<S::Error>>
where
    C: VaultCryptoProvider,
    S: BrowserLogStore,
{
    let result = commit_streamed_append_inner(crypto, store, state);
    if result.is_err() {
        state.abort();
    }
    result
}

fn commit_streamed_append_inner<C, S>(
    crypto: &C,
    store: &mut S,
    state: &mut BrowserAppendState,
) -> Result<AppendSummary, AppendError<S::Error>>
where
    C: VaultCryptoProvider,
    S: BrowserLogStore,
{
    if !state.active
        || state.stream_offset != state.stream_length
        || state.buffered != 0
        || state.fragment_index != state.fragment_count
    {
        return Err(AppendError::Capacity);
    }
    let new_visible_slots = state.visible_slots + usize::from(state.fragment_count) + 1;
    store.flush().map_err(AppendError::Store)?;
    let commit_generation = state
        .first_generation
        .checked_add(u64::from(state.fragment_count))
        .ok_or(AppendError::Capacity)?;
    let commit = encode_commit(
        crypto,
        commit_generation,
        state.first_generation,
        state.first_generation,
        state.fragment_count,
        state.stream_length,
    )
    .map_err(AppendError::Crypto)?
    .ok_or(AppendError::Capacity)?;
    store
        .write_slot(
            state.visible_slots + usize::from(state.fragment_count),
            &commit,
        )
        .map_err(AppendError::Store)?;
    store.flush().map_err(AppendError::Store)?;
    store
        .before_visibility_commit()
        .map_err(AppendError::Store)?;
    store
        .commit_visible_slots(new_visible_slots)
        .map_err(AppendError::Store)?;
    let summary = AppendSummary {
        transaction_id: state.first_generation,
        visible_slots: new_visible_slots,
        next_generation: commit_generation
            .checked_add(1)
            .ok_or(AppendError::Capacity)?,
    };
    state.abort();
    Ok(summary)
}

fn write_stream_fragment<C, S>(
    crypto: &C,
    store: &mut S,
    state: &mut BrowserAppendState,
) -> Result<(), AppendError<S::Error>>
where
    C: VaultCryptoProvider,
    S: BrowserLogStore,
{
    if state.fragment_index >= state.fragment_count || state.buffered == 0 {
        return Err(AppendError::Capacity);
    }
    let generation = state
        .first_generation
        .checked_add(u64::from(state.fragment_index))
        .ok_or(AppendError::Capacity)?;
    let fragment_offset = state.stream_offset - state.buffered as u32;
    let slot = encode_fragment(
        crypto,
        generation,
        state.first_generation,
        state.fragment_index,
        state.fragment_count,
        u64::from(fragment_offset),
        state.stream_length,
        &state.fragment[..state.buffered],
    )
    .map_err(AppendError::Crypto)?
    .ok_or(AppendError::Capacity)?;
    store
        .write_slot(
            state.visible_slots + usize::from(state.fragment_index),
            &slot,
        )
        .map_err(AppendError::Store)?;
    state.fragment.fill(0);
    state.buffered = 0;
    state.fragment_index += 1;
    Ok(())
}

/// Append an opaque serialized storage operation. Encrypted fragments are
/// flushed first, then the authenticated commit record, and only then is the
/// visible prefix advanced. A reset before the last step leaves the prior log
/// authoritative. The caller must run `recover_log` before appending to an
/// existing log so corrupt visible records fail closed.
pub fn append_transaction<C, S>(
    crypto: &C,
    store: &mut S,
    operation: &[u8],
) -> Result<AppendSummary, AppendError<S::Error>>
where
    C: VaultCryptoProvider,
    S: BrowserLogStore,
{
    if operation.is_empty() {
        return Err(AppendError::EmptyTransaction);
    }
    let _visible_slots = store.visible_slots().map_err(AppendError::Store)?;
    let visible_slots = store.append_base_slot().map_err(AppendError::Store)?;
    if visible_slots > LOG_RECORD_CAPACITY {
        return Err(AppendError::Capacity);
    }
    let fragment_count = operation
        .len()
        .checked_add(MAX_FRAGMENT_SIZE - 1)
        .ok_or(AppendError::Capacity)?
        / MAX_FRAGMENT_SIZE;
    let new_visible_slots = visible_slots
        .checked_add(fragment_count)
        .and_then(|slots| slots.checked_add(1))
        .filter(|slots| *slots <= LOG_RECORD_CAPACITY)
        .ok_or(AppendError::Capacity)?;
    let fragment_count_u16 = u16::try_from(fragment_count).map_err(|_| AppendError::Capacity)?;
    let stream_length = u32::try_from(operation.len()).map_err(|_| AppendError::Capacity)?;
    let minimum_next = u64::try_from(visible_slots)
        .ok()
        .and_then(|slots| slots.checked_add(1))
        .ok_or(AppendError::Capacity)?;
    let first_generation = store
        .reserve_generations(fragment_count as u64 + 1, minimum_next)
        .map_err(AppendError::Store)?;

    let mut offset = 0usize;
    for fragment_index in 0..fragment_count {
        let end = (offset + MAX_FRAGMENT_SIZE).min(operation.len());
        let generation = first_generation
            .checked_add(fragment_index as u64)
            .ok_or(AppendError::Capacity)?;
        let slot = encode_fragment(
            crypto,
            generation,
            first_generation,
            fragment_index as u16,
            fragment_count_u16,
            offset as u64,
            stream_length,
            &operation[offset..end],
        )
        .map_err(AppendError::Crypto)?
        .ok_or(AppendError::Capacity)?;
        store
            .write_slot(visible_slots + fragment_index, &slot)
            .map_err(AppendError::Store)?;
        offset = end;
    }
    store.flush().map_err(AppendError::Store)?;

    let commit_generation = first_generation
        .checked_add(fragment_count as u64)
        .ok_or(AppendError::Capacity)?;
    let commit = encode_commit(
        crypto,
        commit_generation,
        first_generation,
        first_generation,
        fragment_count_u16,
        stream_length,
    )
    .map_err(AppendError::Crypto)?
    .ok_or(AppendError::Capacity)?;
    store
        .write_slot(visible_slots + fragment_count, &commit)
        .map_err(AppendError::Store)?;
    store.flush().map_err(AppendError::Store)?;
    store
        .before_visibility_commit()
        .map_err(AppendError::Store)?;
    store
        .commit_visible_slots(new_visible_slots)
        .map_err(AppendError::Store)?;

    Ok(AppendSummary {
        transaction_id: first_generation,
        visible_slots: new_visible_slots,
        next_generation: commit_generation + 1,
    })
}

/// Transactional replay target. Implementations must keep writes private until
/// `commit`, and discard pending state on `abort`.
pub trait BrowserTransactionSink {
    type Error;

    fn begin(&mut self, transaction_id: u64, stream_length: u32) -> Result<(), Self::Error>;
    fn write(&mut self, offset: u32, bytes: &[u8]) -> Result<(), Self::Error>;
    fn commit(&mut self) -> Result<(), Self::Error>;
    fn abort(&mut self);
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RecoverySummary {
    pub transactions: usize,
    pub recovered_slots: usize,
    pub next_generation: u64,
}

#[derive(Debug, Eq, PartialEq)]
pub enum RecoveryError<SourceError, SinkError> {
    Capacity,
    Corrupt,
    Crypto(CryptoProviderError),
    Source(SourceError),
    Sink(SinkError),
}

/// Validate and replay the metadata-visible log prefix using fixed-size
/// buffers. Each transaction is fully authenticated and checked before its
/// bytes are offered to the sink. A trailing fragment without a commit is
/// corruption if visible; interrupted appends beyond `visible_slots` are not
/// inspected.
pub fn recover_log<C, S, T>(
    crypto: &C,
    source: &mut S,
    visible_slots: usize,
    sink: &mut T,
) -> Result<RecoverySummary, RecoveryError<S::Error, T::Error>>
where
    C: VaultCryptoProvider,
    S: BrowserRecordSource,
    T: BrowserTransactionSink,
{
    if visible_slots > LOG_RECORD_CAPACITY {
        return Err(RecoveryError::Capacity);
    }

    let mut cursor = 0usize;
    let mut transactions = 0usize;
    while cursor < visible_slots {
        let first = read_record::<C, S, T>(crypto, source, cursor)?;
        let Some(first) = first else {
            return Err(RecoveryError::Corrupt);
        };
        if first.kind != RecordKind::Fragment
            || first.fragment_index != 0
            || first.transaction_id != first.generation
        {
            return Err(RecoveryError::Corrupt);
        }
        let fragment_count = usize::from(first.fragment_count);
        let commit_index = cursor
            .checked_add(fragment_count)
            .ok_or(RecoveryError::Corrupt)?;
        if fragment_count == 0 || commit_index >= visible_slots {
            return Err(RecoveryError::Corrupt);
        }

        let mut expected_offset = 0u64;
        for fragment_index in 0..fragment_count {
            let record = read_record::<C, S, T>(crypto, source, cursor + fragment_index)?
                .ok_or(RecoveryError::Corrupt)?;
            let expected_generation = first
                .generation
                .checked_add(fragment_index as u64)
                .ok_or(RecoveryError::Corrupt)?;
            if record.kind != RecordKind::Fragment
                || record.generation != expected_generation
                || record.transaction_id != first.transaction_id
                || usize::from(record.fragment_index) != fragment_index
                || record.fragment_count != first.fragment_count
                || record.stream_length != first.stream_length
                || record.stream_offset != expected_offset
            {
                return Err(RecoveryError::Corrupt);
            }
            expected_offset = expected_offset
                .checked_add(record.data_length as u64)
                .ok_or(RecoveryError::Corrupt)?;
        }
        if expected_offset != u64::from(first.stream_length) {
            return Err(RecoveryError::Corrupt);
        }

        let commit =
            read_record::<C, S, T>(crypto, source, commit_index)?.ok_or(RecoveryError::Corrupt)?;
        let commit_generation = first
            .generation
            .checked_add(fragment_count as u64)
            .ok_or(RecoveryError::Corrupt)?;
        if commit.kind != RecordKind::Commit
            || commit.generation != commit_generation
            || commit.transaction_id != first.transaction_id
            || usize::from(commit.fragment_count) != fragment_count
            || commit.stream_offset != first.generation
            || commit.stream_length != first.stream_length
        {
            return Err(RecoveryError::Corrupt);
        }

        if let Err(error) = sink.begin(first.transaction_id, first.stream_length) {
            return Err(RecoveryError::Sink(error));
        }
        for fragment_index in 0..fragment_count {
            let mut slot = [0; SLOT_SIZE];
            if let Err(error) = source.read_slot(cursor + fragment_index, &mut slot) {
                sink.abort();
                return Err(RecoveryError::Source(error));
            }
            let record = match decode(crypto, &mut slot) {
                Ok(Some(record)) => record,
                Ok(None) => {
                    sink.abort();
                    return Err(RecoveryError::Corrupt);
                }
                Err(error) => {
                    sink.abort();
                    return Err(RecoveryError::Crypto(error));
                }
            };
            if record.kind != RecordKind::Fragment
                || record.generation != first.generation + fragment_index as u64
                || record.transaction_id != first.transaction_id
                || usize::from(record.fragment_index) != fragment_index
                || record.fragment_count != first.fragment_count
                || record.stream_length != first.stream_length
            {
                sink.abort();
                return Err(RecoveryError::Corrupt);
            }
            let start = CIPHERTEXT_OFFSET + HEADER_SIZE;
            let end = start + record.data_length;
            if let Err(error) = sink.write(record.stream_offset as u32, &slot[start..end]) {
                sink.abort();
                return Err(RecoveryError::Sink(error));
            }
        }
        if let Err(error) = sink.commit() {
            sink.abort();
            return Err(RecoveryError::Sink(error));
        }
        cursor = commit_index + 1;
        transactions += 1;
    }

    let next_generation = if visible_slots == 0 {
        1
    } else {
        let last = read_record::<C, S, T>(crypto, source, visible_slots - 1)?
            .ok_or(RecoveryError::Corrupt)?;
        last.generation
            .checked_add(1)
            .ok_or(RecoveryError::Corrupt)?
    };
    Ok(RecoverySummary {
        transactions,
        recovered_slots: visible_slots,
        next_generation,
    })
}

fn read_record<C, S, T>(
    crypto: &C,
    source: &mut S,
    index: usize,
) -> Result<Option<DecodedBrowserRecord>, RecoveryError<S::Error, T::Error>>
where
    C: VaultCryptoProvider,
    S: BrowserRecordSource,
    T: BrowserTransactionSink,
{
    let mut slot = [0; SLOT_SIZE];
    source
        .read_slot(index, &mut slot)
        .map_err(RecoveryError::Source)?;
    decode(crypto, &mut slot).map_err(RecoveryError::Crypto)
}

fn write_header(
    payload: &mut [u8],
    kind: RecordKind,
    transaction_id: u64,
    fragment_index: u16,
    fragment_count: u16,
    stream_offset: u64,
    stream_length: u32,
    data_length: usize,
) {
    payload[..8].copy_from_slice(&RECORD_MAGIC);
    payload[VERSION_RANGE].copy_from_slice(&RECORD_VERSION.to_le_bytes());
    payload[KIND_OFFSET] = kind as u8;
    payload[RESERVED_OFFSET] = 0;
    payload[TRANSACTION_RANGE].copy_from_slice(&transaction_id.to_le_bytes());
    payload[FRAGMENT_INDEX_RANGE].copy_from_slice(&fragment_index.to_le_bytes());
    payload[FRAGMENT_COUNT_RANGE].copy_from_slice(&fragment_count.to_le_bytes());
    payload[STREAM_OFFSET_RANGE].copy_from_slice(&stream_offset.to_le_bytes());
    payload[STREAM_LENGTH_RANGE].copy_from_slice(&stream_length.to_le_bytes());
    payload[DATA_LENGTH_RANGE].copy_from_slice(&(data_length as u32).to_le_bytes());
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::vault_crypto::TestCryptoProvider;
    use crate::vault_record::TEST_KEY;

    fn crypto() -> TestCryptoProvider {
        TestCryptoProvider::new(TEST_KEY)
    }

    #[test]
    fn encrypted_fragment_and_commit_round_trip() {
        let fragment = encode_fragment(&crypto(), 10, 10, 0, 1, 0, 5, b"hello")
            .unwrap()
            .unwrap();
        let mut opened = fragment;
        let record = decode(&crypto(), &mut opened).unwrap().unwrap();
        assert_eq!(record.kind, RecordKind::Fragment);
        assert_eq!(record.generation, 10);
        assert_eq!(record.transaction_id, 10);
        assert_eq!(record.fragment_index, 0);
        assert_eq!(record.fragment_count, 1);
        assert_eq!(record.stream_offset, 0);
        assert_eq!(record.stream_length, 5);
        assert_eq!(record.data_length, 5);
        assert_eq!(
            &opened[CIPHERTEXT_OFFSET + HEADER_SIZE..CIPHERTEXT_OFFSET + HEADER_SIZE + 5],
            b"hello"
        );

        let commit = encode_commit(&crypto(), 11, 10, 10, 1, 5).unwrap().unwrap();
        let mut opened = commit;
        let record = decode(&crypto(), &mut opened).unwrap().unwrap();
        assert_eq!(record.kind, RecordKind::Commit);
        assert_eq!(record.generation, 11);
        assert_eq!(record.transaction_id, 10);
        assert_eq!(record.fragment_index, COMMIT_FRAGMENT_INDEX);
        assert_eq!(record.fragment_count, 1);
        assert_eq!(record.stream_offset, 10);
        assert_eq!(record.stream_length, 5);
        assert_eq!(record.data_length, 0);
    }

    #[test]
    fn incomplete_or_invalid_fragments_are_rejected() {
        assert!(encode_fragment(&crypto(), 1, 1, 0, 0, 0, 1, b"x")
            .unwrap()
            .is_none());
        assert!(encode_fragment(&crypto(), 1, 1, 1, 1, 0, 1, b"x")
            .unwrap()
            .is_none());
        assert!(encode_fragment(&crypto(), 1, 1, 0, 1, 1, 1, b"x")
            .unwrap()
            .is_none());
        assert!(encode_commit(&crypto(), 2, 2, 2, 1, 1).unwrap().is_none());

        let mut staged = encode_fragment(&crypto(), 9, 9, 0, 1, 0, 1, b"x")
            .unwrap()
            .unwrap();
        staged[CIPHERTEXT_OFFSET] ^= 1;
        assert_eq!(decode(&crypto(), &mut staged), Ok(None));
    }

    #[test]
    fn maximum_fragment_fits_and_plaintext_is_not_visible() {
        let data = [0x5a; MAX_FRAGMENT_SIZE];
        let slot = encode_fragment(&crypto(), 2, 2, 0, 1, 0, MAX_FRAGMENT_SIZE as u32, &data)
            .unwrap()
            .unwrap();
        assert!(!slot.windows(8).any(|window| window == &data[..8]));
        let mut opened = slot;
        assert_eq!(
            decode(&crypto(), &mut opened).unwrap().unwrap().data_length,
            data.len()
        );
    }

    #[test]
    fn log_recovery_replays_only_complete_committed_transactions() {
        let crypto = crypto();
        let first = encode_fragment(&crypto, 1, 1, 0, 2, 0, 5, b"hel")
            .unwrap()
            .unwrap();
        let second = encode_fragment(&crypto, 2, 1, 1, 2, 3, 5, b"lo")
            .unwrap()
            .unwrap();
        let commit = encode_commit(&crypto, 3, 1, 1, 2, 5).unwrap().unwrap();
        let torn = encode_fragment(&crypto, 4, 4, 0, 1, 0, 4, b"lost")
            .unwrap()
            .unwrap();
        let mut source = MemoryLog(vec![first, second, commit, torn]);
        let mut sink = CollectingSink::default();

        let summary = recover_log(&crypto, &mut source, 3, &mut sink).unwrap();

        assert_eq!(summary.transactions, 1);
        assert_eq!(summary.recovered_slots, 3);
        assert_eq!(summary.next_generation, 4);
        assert_eq!(sink.committed, [b"hello".to_vec()]);
    }

    #[test]
    fn corrupt_record_in_visible_log_fails_closed_before_replay() {
        let crypto = crypto();
        let first = encode_fragment(&crypto, 1, 1, 0, 1, 0, 1, b"x")
            .unwrap()
            .unwrap();
        let commit = encode_commit(&crypto, 2, 1, 1, 1, 1).unwrap().unwrap();
        let mut source = MemoryLog(vec![first, commit]);
        source.0[1][CIPHERTEXT_OFFSET] ^= 1;
        let mut sink = CollectingSink::default();

        assert_eq!(
            recover_log(&crypto, &mut source, 2, &mut sink),
            Err(RecoveryError::Corrupt)
        );
        assert!(sink.committed.is_empty());
    }

    #[test]
    fn append_writes_and_flushes_commit_before_advancing_visible_prefix() {
        let crypto = crypto();
        let operation = [0x6b; MAX_FRAGMENT_SIZE + 1];
        let mut store = AppendLog::default();
        let appended = append_transaction(&crypto, &mut store, &operation).unwrap();
        assert_eq!(appended.transaction_id, 1);
        assert_eq!(appended.visible_slots, 3);
        assert_eq!(appended.next_generation, 4);
        assert_eq!(store.flush_count, 2);
        assert_eq!(store.visible, 3);

        let mut sink = CollectingSink::default();
        let visible = store.visible;
        let summary = recover_log(&crypto, &mut store, visible, &mut sink).unwrap();
        assert_eq!(summary.transactions, 1);
        assert_eq!(sink.committed, [operation.to_vec()]);
    }

    #[test]
    fn aborted_stream_reserves_a_fresh_nonce_range_before_retry() {
        let mut store = AppendLog::default();
        let mut state = BrowserAppendState::new();
        begin_streamed_append(&mut state, &mut store, 1).unwrap();
        assert_eq!(state.first_generation, 1);
        state.abort();

        begin_streamed_append(&mut state, &mut store, 1).unwrap();
        assert_eq!(state.first_generation, 3);
    }

    #[test]
    fn failed_generation_reservation_writes_no_records() {
        let mut store = AppendLog {
            reserved_through: u64::MAX,
            ..AppendLog::default()
        };
        let mut state = BrowserAppendState::new();

        assert_eq!(
            begin_streamed_append(&mut state, &mut store, 1),
            Err(AppendError::Store(TestError::Store))
        );
        assert!(!state.is_active());
        assert!(store.slots.is_empty());
        assert_eq!(store.visible, 0);
    }

    #[test]
    fn cow_snapshots_reuse_banks_and_keep_old_snapshot_until_switch() {
        let crypto = crypto();
        let mut store = CowSnapshotLog::default();
        append_transaction(&crypto, &mut store, b"snapshot-0").unwrap();
        assert_eq!(store.visible, 2);
        let old_bank = store.active_bank;

        store.fail_switch = true;
        assert_eq!(
            append_transaction(&crypto, &mut store, b"interrupted"),
            Err(AppendError::Store(TestError::Store))
        );
        assert_eq!(store.active_bank, old_bank);
        let mut sink = CollectingSink::default();
        let visible = store.visible;
        recover_log(&crypto, &mut store, visible, &mut sink).unwrap();
        assert_eq!(sink.committed, [b"snapshot-0".to_vec()]);

        store.fail_switch = false;
        for index in 1..700 {
            let snapshot = format!("snapshot-{index}");
            append_transaction(&crypto, &mut store, snapshot.as_bytes()).unwrap();
            assert_eq!(store.visible, 2);
        }
        let mut sink = CollectingSink::default();
        let visible = store.visible;
        recover_log(&crypto, &mut store, visible, &mut sink).unwrap();
        assert_eq!(sink.committed, [b"snapshot-699".to_vec()]);
    }

    #[test]
    fn pre_visibility_reset_keeps_old_snapshot_and_retry_uses_fresh_generations() {
        let crypto = crypto();
        let mut store = CowSnapshotLog::default();
        append_transaction(&crypto, &mut store, b"committed-old").unwrap();
        let old_bank = store.active_bank;
        let mut interrupted = BrowserAppendState::new();
        let payload = [0x71; MAX_FRAGMENT_SIZE + 9];

        store.fail_before_visibility = true;
        begin_streamed_append(&mut interrupted, &mut store, payload.len() as u32).unwrap();
        let reserved_through = store.reserved_through;
        for (chunk_index, chunk) in payload.chunks(700).enumerate() {
            push_streamed_append(
                &crypto,
                &mut store,
                &mut interrupted,
                (chunk_index * 700) as u32,
                chunk,
            )
            .unwrap();
        }
        assert_eq!(
            commit_streamed_append(&crypto, &mut store, &mut interrupted),
            Err(AppendError::Store(TestError::Store))
        );
        assert_eq!(store.active_bank, old_bank);
        assert_eq!(store.visible, 2);
        assert_eq!(
            store.banks[1 - old_bank].len(),
            3,
            "both encrypted fragments and the commit record reached the inactive bank"
        );
        let mut sink = CollectingSink::default();
        let visible = store.visible;
        recover_log(&crypto, &mut store, visible, &mut sink).unwrap();
        assert_eq!(sink.committed, [b"committed-old".to_vec()]);

        store.fail_before_visibility = false;
        let retry = append_transaction(&crypto, &mut store, b"recovered-new").unwrap();
        assert!(retry.transaction_id > reserved_through);
        let mut sink = CollectingSink::default();
        let visible = store.visible;
        recover_log(&crypto, &mut store, visible, &mut sink).unwrap();
        assert_eq!(sink.committed, [b"recovered-new".to_vec()]);
    }

    #[test]
    fn failed_final_flush_or_metadata_commit_keeps_old_prefix_visible() {
        let crypto = crypto();
        let operation = [0x2a; MAX_FRAGMENT_SIZE + 1];
        for failure in [AppendFailure::SecondFlush, AppendFailure::Metadata] {
            let mut store = AppendLog {
                failure,
                ..AppendLog::default()
            };
            assert!(append_transaction(&crypto, &mut store, &operation).is_err());
            assert_eq!(store.visible, 0);
            let mut sink = CollectingSink::default();
            assert_eq!(
                recover_log(&crypto, &mut store, 0, &mut sink)
                    .unwrap()
                    .transactions,
                0
            );
            assert!(sink.committed.is_empty());
        }
    }

    #[test]
    fn streamed_append_handles_shared_page_sized_chunks_without_whole_value_buffer() {
        let crypto = crypto();
        let operation = [0x35; MAX_FRAGMENT_SIZE * 2 + 17];
        let mut store = AppendLog::default();
        let mut state = BrowserAppendState::new();
        begin_streamed_append(&mut state, &mut store, operation.len() as u32).unwrap();
        for (index, chunk) in operation.chunks(700).enumerate() {
            let offset = (index * 700) as u32;
            push_streamed_append(&crypto, &mut store, &mut state, offset, chunk).unwrap();
        }
        let appended = commit_streamed_append(&crypto, &mut store, &mut state).unwrap();
        assert_eq!(appended.visible_slots, 4);
        assert!(!state.is_active());

        let mut sink = CollectingSink::default();
        let visible = store.visible;
        let summary = recover_log(&crypto, &mut store, visible, &mut sink).unwrap();
        assert_eq!(summary.transactions, 1);
        assert_eq!(sink.committed, [operation.to_vec()]);
    }

    #[derive(Debug, Eq, PartialEq)]
    enum TestError {
        Source,
        Store,
    }

    struct MemoryLog(Vec<[u8; SLOT_SIZE]>);

    impl BrowserRecordSource for MemoryLog {
        type Error = TestError;
        fn read_slot(
            &mut self,
            index: usize,
            slot: &mut [u8; SLOT_SIZE],
        ) -> Result<(), Self::Error> {
            *slot = *self.0.get(index).ok_or(TestError::Source)?;
            Ok(())
        }
    }

    #[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
    enum AppendFailure {
        #[default]
        None,
        SecondFlush,
        Metadata,
    }

    #[derive(Default)]
    struct AppendLog {
        slots: Vec<[u8; SLOT_SIZE]>,
        visible: usize,
        reserved_through: u64,
        flush_count: usize,
        failure: AppendFailure,
    }

    impl BrowserRecordSource for AppendLog {
        type Error = TestError;
        fn read_slot(
            &mut self,
            index: usize,
            slot: &mut [u8; SLOT_SIZE],
        ) -> Result<(), Self::Error> {
            *slot = *self.slots.get(index).ok_or(TestError::Source)?;
            Ok(())
        }
    }

    impl BrowserLogStore for AppendLog {
        fn visible_slots(&mut self) -> Result<usize, Self::Error> {
            Ok(self.visible)
        }
        fn write_slot(&mut self, index: usize, slot: &[u8; SLOT_SIZE]) -> Result<(), Self::Error> {
            if self.slots.len() <= index {
                self.slots.resize(index + 1, [0; SLOT_SIZE]);
            }
            self.slots[index] = *slot;
            Ok(())
        }
        fn flush(&mut self) -> Result<(), Self::Error> {
            self.flush_count += 1;
            if self.failure == AppendFailure::SecondFlush && self.flush_count == 2 {
                return Err(TestError::Store);
            }
            Ok(())
        }
        fn commit_visible_slots(&mut self, slots: usize) -> Result<(), Self::Error> {
            if self.failure == AppendFailure::Metadata {
                return Err(TestError::Store);
            }
            self.visible = slots;
            Ok(())
        }
        fn reserve_generations(
            &mut self,
            count: u64,
            minimum_next: u64,
        ) -> Result<u64, Self::Error> {
            let first = minimum_next.max(self.reserved_through.saturating_add(1));
            self.reserved_through = first
                .checked_add(count.saturating_sub(1))
                .ok_or(TestError::Store)?;
            Ok(first)
        }
    }

    #[derive(Default)]
    struct CowSnapshotLog {
        banks: [Vec<[u8; SLOT_SIZE]>; 2],
        active_bank: usize,
        visible: usize,
        reserved_through: u64,
        fail_switch: bool,
        fail_before_visibility: bool,
    }

    impl BrowserRecordSource for CowSnapshotLog {
        type Error = TestError;
        fn read_slot(
            &mut self,
            index: usize,
            slot: &mut [u8; SLOT_SIZE],
        ) -> Result<(), Self::Error> {
            *slot = *self.banks[self.active_bank]
                .get(index)
                .ok_or(TestError::Source)?;
            Ok(())
        }
    }

    impl BrowserLogStore for CowSnapshotLog {
        fn visible_slots(&mut self) -> Result<usize, Self::Error> {
            Ok(self.visible)
        }
        fn append_base_slot(&mut self) -> Result<usize, Self::Error> {
            Ok(0)
        }
        fn write_slot(&mut self, index: usize, slot: &[u8; SLOT_SIZE]) -> Result<(), Self::Error> {
            let target = 1 - self.active_bank;
            if self.banks[target].len() <= index {
                self.banks[target].resize(index + 1, [0; SLOT_SIZE]);
            }
            self.banks[target][index] = *slot;
            Ok(())
        }
        fn flush(&mut self) -> Result<(), Self::Error> {
            Ok(())
        }
        fn before_visibility_commit(&mut self) -> Result<(), Self::Error> {
            if self.fail_before_visibility {
                return Err(TestError::Store);
            }
            Ok(())
        }
        fn commit_visible_slots(&mut self, slots: usize) -> Result<(), Self::Error> {
            if self.fail_switch {
                return Err(TestError::Store);
            }
            self.active_bank = 1 - self.active_bank;
            self.visible = slots;
            Ok(())
        }
        fn reserve_generations(
            &mut self,
            count: u64,
            minimum_next: u64,
        ) -> Result<u64, Self::Error> {
            let first = minimum_next.max(self.reserved_through.saturating_add(1));
            self.reserved_through = first
                .checked_add(count.saturating_sub(1))
                .ok_or(TestError::Store)?;
            Ok(first)
        }
    }

    #[derive(Default)]
    struct CollectingSink {
        current: Vec<u8>,
        committed: Vec<Vec<u8>>,
    }

    impl BrowserTransactionSink for CollectingSink {
        type Error = TestError;
        fn begin(&mut self, _transaction_id: u64, _stream_length: u32) -> Result<(), Self::Error> {
            self.current.clear();
            Ok(())
        }
        fn write(&mut self, _offset: u32, bytes: &[u8]) -> Result<(), Self::Error> {
            self.current.extend_from_slice(bytes);
            Ok(())
        }
        fn commit(&mut self) -> Result<(), Self::Error> {
            self.committed.push(core::mem::take(&mut self.current));
            Ok(())
        }
        fn abort(&mut self) {
            self.current.clear();
        }
    }
}
