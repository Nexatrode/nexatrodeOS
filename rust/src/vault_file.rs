//! Fixed, app-scoped database and rollback-journal extents for the vault.
//!
//! The format deliberately starts with one SimpleX agent database and its
//! SQLite rollback journal. It is not a general filesystem: file IDs map to
//! fixed extents, and lengths are authenticated metadata records committed
//! with the same two-slot protocol as other vault blobs.

use crate::vault_blob_record::{self, DecodedBlob, SLOT_SIZE};
use crate::vault_crypto::{CryptoProviderError, VaultCryptoProvider};

pub const BLOCK_SIZE: usize = 4096;
pub const METADATA_FIRST_BLOCK: usize = 10;
pub const DATABASE_FIRST_BLOCK: usize = 14;
pub const FILE_BLOCKS: usize = 1024;
pub const FILE_CAPACITY: usize = FILE_BLOCKS * BLOCK_SIZE;
pub const JOURNAL_FIRST_BLOCK: usize = DATABASE_FIRST_BLOCK + FILE_BLOCKS;
pub const REQUIRED_BLOCKS: usize = JOURNAL_FIRST_BLOCK + FILE_BLOCKS;
pub const METADATA_SLOT_COUNT: usize = 2;
/// NexaWal durable blob lives past the agent DB/journal extents.
pub const WALLET_METADATA_FIRST_BLOCK: usize = REQUIRED_BLOCKS;
pub const WALLET_BLOCKS: usize = 16;
pub const WALLET_FIRST_BLOCK: usize = WALLET_METADATA_FIRST_BLOCK + METADATA_SLOT_COUNT;
pub const WALLET_CAPACITY: usize = WALLET_BLOCKS * BLOCK_SIZE;
pub const PHOTO_SLOT_CHUNKS: usize = 4;
pub const PHOTO_BLOCKS: usize = PHOTO_SLOT_CHUNKS;
pub const PHOTO_FIRST_BLOCK: usize = WALLET_FIRST_BLOCK + WALLET_BLOCKS;
pub const PHOTO_SEQUENCE_BLOCK: usize = PHOTO_FIRST_BLOCK + 2 * PHOTO_BLOCKS;
pub const MESSAGE_PHOTO_FIRST_BLOCK: usize = PHOTO_SEQUENCE_BLOCK + 2;
pub const BROWSER_BLOCKS: usize = crate::vault_layout::BROWSER_STORAGE_BLOCKS;
pub const BROWSER_CAPACITY: usize = BROWSER_BLOCKS * BLOCK_SIZE;
pub const MAX_FILE_CAPACITY: usize = if BROWSER_CAPACITY > FILE_CAPACITY {
    BROWSER_CAPACITY
} else {
    FILE_CAPACITY
};
pub const FILE_COUNT: usize = 4;
pub const METADATA_NAMESPACE_BASE: usize = 0x20;
pub const FILE_METADATA_SIZE: usize = 16;
pub const FILE_TRANSFER_MAX: usize = vault_blob_record::MAX_PAYLOAD_SIZE;

const FILE_METADATA_MAGIC_V1: [u8; 8] = *b"PVLTFM1\0";
const FILE_METADATA_MAGIC_V2: [u8; 8] = *b"PVLTFM2\0";

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u32)]
pub enum VaultFileId {
    AgentDatabase = 0,
    AgentJournal = 1,
    WalletState = 2,
    BrowserStorage = 3,
}

/// Authority carried by a vault IPC endpoint. File access stays app-scoped;
/// adding a new file ID does not silently widen an existing app's capability.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum VaultFileAuthority {
    Messages,
    Wallet,
    Browser,
}

impl VaultFileAuthority {
    pub const fn permits(self, file: VaultFileId) -> bool {
        match self {
            Self::Messages => {
                matches!(file, VaultFileId::AgentDatabase | VaultFileId::AgentJournal)
            }
            Self::Wallet => matches!(file, VaultFileId::WalletState),
            Self::Browser => matches!(file, VaultFileId::BrowserStorage),
        }
    }
}

impl VaultFileId {
    pub const fn from_u32(value: u32) -> Option<Self> {
        match value {
            0 => Some(Self::AgentDatabase),
            1 => Some(Self::AgentJournal),
            2 => Some(Self::WalletState),
            3 => Some(Self::BrowserStorage),
            _ => None,
        }
    }

    pub const fn index(self) -> usize {
        self as usize
    }

    pub const fn metadata_namespace(self) -> usize {
        METADATA_NAMESPACE_BASE + self as usize
    }

    pub const fn first_block(self) -> usize {
        match self {
            Self::AgentDatabase => DATABASE_FIRST_BLOCK,
            Self::AgentJournal => JOURNAL_FIRST_BLOCK,
            Self::WalletState => WALLET_FIRST_BLOCK,
            Self::BrowserStorage => 0,
        }
    }

    pub const fn block_limit(self) -> usize {
        match self {
            Self::WalletState => WALLET_BLOCKS,
            Self::AgentDatabase | Self::AgentJournal => FILE_BLOCKS,
            Self::BrowserStorage => BROWSER_BLOCKS,
        }
    }

    pub const fn capacity(self) -> usize {
        self.block_limit() * BLOCK_SIZE
    }

    /// Resolve a fixed extent, or the tail-reserved browser extent in the
    /// opt-in versioned layout. Browser storage has no legacy fixed address.
    pub const fn physical_block_in(
        self,
        logical_block: usize,
        partition_blocks: usize,
    ) -> Option<usize> {
        if let Self::BrowserStorage = self {
            #[cfg(feature = "utm-browser-storage")]
            {
                let layout = match crate::vault_layout::BrowserVaultLayout::new(
                    partition_blocks,
                    MESSAGE_PHOTO_FIRST_BLOCK,
                ) {
                    Some(layout) => layout,
                    None => return None,
                };
                if logical_block >= BROWSER_BLOCKS {
                    return None;
                }
                return Some(layout.browser_data_range().0 + logical_block);
            }
            #[cfg(not(feature = "utm-browser-storage"))]
            {
                let _ = partition_blocks;
                return None;
            }
        }
        self.physical_block(logical_block)
    }

    /// Resolve metadata blocks for either a fixed file or BrowserStorage.
    pub const fn metadata_block_in(self, slot: usize, partition_blocks: usize) -> Option<usize> {
        if let Self::BrowserStorage = self {
            #[cfg(feature = "utm-browser-storage")]
            {
                return match crate::vault_layout::BrowserVaultLayout::new(
                    partition_blocks,
                    MESSAGE_PHOTO_FIRST_BLOCK,
                ) {
                    Some(layout) => layout.browser_metadata_block(slot),
                    None => None,
                };
            }
            #[cfg(not(feature = "utm-browser-storage"))]
            {
                let _ = (slot, partition_blocks);
                return None;
            }
        }
        self.metadata_block(slot)
    }

    pub const fn physical_block(self, logical_block: usize) -> Option<usize> {
        if let Self::BrowserStorage = self {
            return None;
        }
        if logical_block < self.block_limit() {
            Some(self.first_block() + logical_block)
        } else {
            None
        }
    }

    pub const fn metadata_block(self, slot: usize) -> Option<usize> {
        if let Self::BrowserStorage = self {
            return None;
        }
        if slot >= METADATA_SLOT_COUNT {
            return None;
        }
        Some(match self {
            Self::WalletState => WALLET_METADATA_FIRST_BLOCK + slot,
            other => METADATA_FIRST_BLOCK + other.index() * METADATA_SLOT_COUNT + slot,
        })
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct FileMetadata {
    pub generation: u64,
    pub length: u32,
    pub exists: bool,
    /// Browser snapshots live in one of two copy-on-write banks. Legacy
    /// metadata decodes as bank 1, whose address matches the old single bank.
    pub storage_bank: u8,
    /// V2 metadata records that browser record nonce ranges are reserved
    /// durably before use.
    pub nonce_reservations: bool,
}

impl FileMetadata {
    pub fn new(generation: u64, length: usize) -> Option<Self> {
        // Upper bound is the largest fixed extent (agent DB); callers still
        // enforce per-file capacity via VaultFileId::capacity when writing.
        if length > MAX_FILE_CAPACITY {
            return None;
        }
        Some(Self {
            generation,
            length: length as u32,
            exists: true,
            storage_bank: 0,
            nonce_reservations: false,
        })
    }

    pub const fn length(self) -> usize {
        self.length as usize
    }
}

/// Encode file length metadata into one authenticated vault block.
pub fn encode_metadata(
    crypto: &impl VaultCryptoProvider,
    file: VaultFileId,
    metadata: FileMetadata,
    committed: bool,
) -> Result<Option<[u8; SLOT_SIZE]>, CryptoProviderError> {
    if metadata.length() > MAX_FILE_CAPACITY
        || (file == VaultFileId::BrowserStorage && metadata.storage_bank > 1)
    {
        return Ok(None);
    }
    let mut payload = [0; FILE_METADATA_SIZE];
    payload[..8].copy_from_slice(if metadata.nonce_reservations {
        &FILE_METADATA_MAGIC_V2
    } else {
        &FILE_METADATA_MAGIC_V1
    });
    payload[8..12].copy_from_slice(&(file as u32).to_le_bytes());
    let bank_zero = file == VaultFileId::BrowserStorage && metadata.storage_bank == 0;
    let encoded_length =
        metadata.length | (u32::from(bank_zero) << 30) | (u32::from(metadata.exists) << 31);
    payload[12..16].copy_from_slice(&encoded_length.to_le_bytes());
    vault_blob_record::encode(
        crypto,
        file.metadata_namespace(),
        metadata.generation,
        &payload,
        committed,
    )
}

/// Decode an authenticated file-length metadata block.
pub fn decode_metadata(
    crypto: &impl VaultCryptoProvider,
    file: VaultFileId,
    block: &mut [u8; SLOT_SIZE],
) -> Result<Option<FileMetadata>, CryptoProviderError> {
    let decoded = vault_blob_record::decode(crypto, file.metadata_namespace(), block)?;
    decode_metadata_payload(file, block, decoded)
}

/// Decode an authenticated but uncommitted browser metadata record.
///
/// This exists only so blank-layout bootstrap can recover its staged empty
/// metadata after a reset. Callers must restrict promotion to that exact
/// empty bootstrap state; staged nonempty profile selectors must remain
/// invisible.
pub fn decode_staged_browser_metadata(
    crypto: &impl VaultCryptoProvider,
    block: &mut [u8; SLOT_SIZE],
) -> Result<Option<FileMetadata>, CryptoProviderError> {
    let file = VaultFileId::BrowserStorage;
    let decoded = vault_blob_record::decode_staged(crypto, file.metadata_namespace(), block)?;
    Ok(
        decode_metadata_payload(file, block, decoded)?.filter(|metadata| {
            metadata.generation == 0
                && !metadata.exists
                && metadata.length == 0
                && metadata.storage_bank == 1
        }),
    )
}

fn decode_metadata_payload(
    file: VaultFileId,
    block: &[u8; SLOT_SIZE],
    decoded: Option<DecodedBlob>,
) -> Result<Option<FileMetadata>, CryptoProviderError> {
    let Some(DecodedBlob {
        generation,
        payload_length,
    }) = decoded
    else {
        return Ok(None);
    };
    if payload_length != FILE_METADATA_SIZE {
        return Ok(None);
    }
    let payload = &block[vault_blob_record::CIPHERTEXT_OFFSET
        ..vault_blob_record::CIPHERTEXT_OFFSET + FILE_METADATA_SIZE];
    let nonce_reservations = payload[..8] == FILE_METADATA_MAGIC_V2;
    if (!nonce_reservations && payload[..8] != FILE_METADATA_MAGIC_V1)
        || u32::from_le_bytes(payload[8..12].try_into().unwrap()) != file as u32
    {
        return Ok(None);
    }
    let encoded_length = u32::from_le_bytes(payload[12..16].try_into().unwrap());
    let length = encoded_length & 0x3fff_ffff;
    if length as usize > MAX_FILE_CAPACITY {
        return Ok(None);
    }
    Ok(Some(FileMetadata {
        generation,
        length,
        exists: encoded_length & 0x8000_0000 != 0,
        storage_bank: if file == VaultFileId::BrowserStorage {
            u8::from(encoded_length & (1 << 30) == 0)
        } else {
            0
        },
        nonce_reservations,
    }))
}

/// Update a staged metadata block's commit marker after its body is durable.
pub fn set_metadata_committed(block: &mut [u8; SLOT_SIZE]) -> bool {
    vault_blob_record::set_committed(block)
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
    fn database_journal_and_wallet_extents_are_disjoint_and_bounded() {
        let db = VaultFileId::AgentDatabase;
        let journal = VaultFileId::AgentJournal;
        assert_eq!(db.physical_block(0), Some(14));
        assert_eq!(db.physical_block(FILE_BLOCKS - 1), Some(1037));
        assert_eq!(journal.physical_block(0), Some(1038));
        assert_eq!(journal.physical_block(FILE_BLOCKS - 1), Some(2061));
        assert_eq!(db.physical_block(FILE_BLOCKS), None);
        assert!(db.first_block() + FILE_BLOCKS <= journal.first_block());
        assert_eq!(db.metadata_block(0), Some(10));
        assert_eq!(db.metadata_block(1), Some(11));
        assert_eq!(journal.metadata_block(0), Some(12));
        assert_eq!(journal.metadata_block(1), Some(13));
        let wallet = VaultFileId::WalletState;
        assert_eq!(VaultFileId::from_u32(2), Some(wallet));
        assert_eq!(VaultFileId::from_u32(3), Some(VaultFileId::BrowserStorage));
        assert_eq!(wallet.metadata_block(0), Some(2062));
        assert_eq!(wallet.metadata_block(1), Some(2063));
        assert_eq!(wallet.physical_block(0), Some(2064));
        assert_eq!(wallet.physical_block(WALLET_BLOCKS - 1), Some(2079));
        assert_eq!(wallet.physical_block(WALLET_BLOCKS), None);
    }

    #[test]
    fn browser_file_has_only_a_versioned_tail_extent() {
        let browser = VaultFileId::BrowserStorage;
        assert_eq!(browser.capacity(), 5 * 1024 * 1024);
        assert_eq!(browser.physical_block(0), None);
        assert_eq!(browser.metadata_block(0), None);
        #[cfg(feature = "utm-browser-storage")]
        {
            assert_eq!(browser.physical_block_in(0, 15_872), Some(14_590));
            assert_eq!(
                browser.physical_block_in(BROWSER_BLOCKS - 1, 15_872),
                Some(15_869)
            );
            assert_eq!(browser.physical_block_in(BROWSER_BLOCKS, 15_872), None);
            assert_eq!(browser.metadata_block_in(0, 15_872), Some(15_870));
            assert_eq!(browser.metadata_block_in(1, 15_872), Some(15_871));
            assert_eq!(browser.metadata_block_in(2, 15_872), None);
        }
        #[cfg(not(feature = "utm-browser-storage"))]
        {
            assert_eq!(browser.physical_block_in(0, 15_872), None);
            assert_eq!(browser.metadata_block_in(0, 15_872), None);
        }
    }

    #[test]
    fn file_capabilities_are_isolated_between_apps() {
        use VaultFileAuthority::{Browser, Messages, Wallet};
        assert!(Messages.permits(VaultFileId::AgentDatabase));
        assert!(Messages.permits(VaultFileId::AgentJournal));
        assert!(!Messages.permits(VaultFileId::WalletState));
        assert!(!Messages.permits(VaultFileId::BrowserStorage));
        assert!(Wallet.permits(VaultFileId::WalletState));
        assert!(!Wallet.permits(VaultFileId::AgentDatabase));
        assert!(!Wallet.permits(VaultFileId::BrowserStorage));
        assert!(Browser.permits(VaultFileId::BrowserStorage));
        assert!(!Browser.permits(VaultFileId::AgentDatabase));
        assert!(!Browser.permits(VaultFileId::WalletState));
    }

    #[test]
    fn metadata_round_trips_and_rejects_uncommitted_or_wrong_file_records() {
        let crypto = crypto();
        let db_metadata = FileMetadata::new(7, 8193).unwrap();
        let mut staged = encode_metadata(&crypto, VaultFileId::AgentDatabase, db_metadata, false)
            .unwrap()
            .unwrap();
        assert_eq!(
            decode_metadata(&crypto, VaultFileId::AgentDatabase, &mut staged).unwrap(),
            None
        );
        assert!(set_metadata_committed(&mut staged));
        assert_eq!(
            decode_metadata(&crypto, VaultFileId::AgentDatabase, &mut staged).unwrap(),
            Some(db_metadata)
        );
        assert_eq!(
            decode_metadata(&crypto, VaultFileId::AgentJournal, &mut staged).unwrap(),
            None
        );
        assert_eq!(FileMetadata::new(1, MAX_FILE_CAPACITY + 1), None);
    }

    #[test]
    fn metadata_is_authenticated_and_file_namespaces_are_separate() {
        let crypto = crypto();
        let metadata = FileMetadata::new(2, 4096).unwrap();
        let mut db = encode_metadata(&crypto, VaultFileId::AgentDatabase, metadata, true)
            .unwrap()
            .unwrap();
        let journal = encode_metadata(&crypto, VaultFileId::AgentJournal, metadata, true)
            .unwrap()
            .unwrap();
        assert_ne!(db, journal);
        db[vault_blob_record::CIPHERTEXT_OFFSET] ^= 1;
        assert_eq!(
            decode_metadata(&crypto, VaultFileId::AgentDatabase, &mut db).unwrap(),
            None
        );
    }

    #[test]
    fn browser_metadata_preserves_legacy_bank_and_round_trips_bank_zero() {
        let crypto = crypto();
        let mut legacy = encode_metadata(
            &crypto,
            VaultFileId::BrowserStorage,
            FileMetadata {
                generation: 5,
                length: 4096,
                exists: true,
                storage_bank: 1,
                nonce_reservations: false,
            },
            true,
        )
        .unwrap()
        .unwrap();
        assert_eq!(
            decode_metadata(&crypto, VaultFileId::BrowserStorage, &mut legacy).unwrap(),
            Some(FileMetadata {
                generation: 5,
                length: 4096,
                exists: true,
                storage_bank: 1,
                nonce_reservations: false,
            })
        );

        let mut compacted = encode_metadata(
            &crypto,
            VaultFileId::BrowserStorage,
            FileMetadata {
                generation: 6,
                length: 8192,
                exists: true,
                storage_bank: 0,
                nonce_reservations: true,
            },
            true,
        )
        .unwrap()
        .unwrap();
        assert_eq!(
            decode_metadata(&crypto, VaultFileId::BrowserStorage, &mut compacted).unwrap(),
            Some(FileMetadata {
                generation: 6,
                length: 8192,
                exists: true,
                storage_bank: 0,
                nonce_reservations: true,
            })
        );
    }

    #[test]
    fn only_authenticated_empty_browser_bootstrap_can_be_read_as_staged() {
        let crypto = crypto();
        let mut empty = encode_metadata(
            &crypto,
            VaultFileId::BrowserStorage,
            FileMetadata {
                generation: 0,
                length: 0,
                exists: false,
                storage_bank: 1,
                nonce_reservations: false,
            },
            false,
        )
        .unwrap()
        .unwrap();
        let decoded = decode_staged_browser_metadata(&crypto, &mut empty).unwrap();
        assert_eq!(
            decoded,
            Some(FileMetadata {
                generation: 0,
                length: 0,
                exists: false,
                storage_bank: 1,
                nonce_reservations: false,
            })
        );

        // New bootstrap records can mark nonce reservations ready after the
        // one-time layout scan proved both COW banks empty. A reset after the
        // staged metadata flush must still recover that safe fast path.
        let mut reserved = encode_metadata(
            &crypto,
            VaultFileId::BrowserStorage,
            FileMetadata {
                generation: 0,
                length: 0,
                exists: false,
                storage_bank: 1,
                nonce_reservations: true,
            },
            false,
        )
        .unwrap()
        .unwrap();
        assert_eq!(
            decode_staged_browser_metadata(&crypto, &mut reserved).unwrap(),
            Some(FileMetadata {
                generation: 0,
                length: 0,
                exists: false,
                storage_bank: 1,
                nonce_reservations: true,
            })
        );

        let mut nonempty = encode_metadata(
            &crypto,
            VaultFileId::BrowserStorage,
            FileMetadata {
                generation: 2,
                length: 4096,
                exists: true,
                storage_bank: 0,
                nonce_reservations: true,
            },
            false,
        )
        .unwrap()
        .unwrap();
        assert_eq!(
            decode_staged_browser_metadata(&crypto, &mut nonempty).unwrap(),
            None
        );
    }
}
