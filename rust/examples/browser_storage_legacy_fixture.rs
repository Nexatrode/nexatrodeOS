//! Build a real authenticated V1 BrowserStorage profile for disposable disk tests.
//!
//! Output is three 4 KiB blocks in order: legacy metadata, profile fragment,
//! and commit. This host-side fixture generator uses the same codecs and
//! development key as the disposable UTM image; it is never linked into the OS.

use std::{env, fs, process};

use personal_os_rust_server::{
    browser_storage_record,
    vault_blob_record::SLOT_SIZE,
    vault_crypto::DevelopmentCryptoProvider,
    vault_file::{self, FileMetadata, VaultFileId},
};

fn append_u32(bytes: &mut Vec<u8>, value: u32) {
    bytes.extend_from_slice(&value.to_le_bytes());
}

fn append_string(bytes: &mut Vec<u8>, value: &str) {
    append_u32(bytes, value.len() as u32);
    bytes.extend_from_slice(value.as_bytes());
}

fn run(mode: &str, path: &str) -> Result<(), Box<dyn std::error::Error>> {
    let crypto = DevelopmentCryptoProvider::new();
    if mode == "staged-bootstrap" {
        let metadata = FileMetadata {
            generation: 0,
            length: 0,
            exists: false,
            storage_bank: 1,
            nonce_reservations: true,
        };
        let metadata_block = vault_file::encode_metadata(
            &crypto,
            VaultFileId::BrowserStorage,
            metadata,
            false,
        )
        .map_err(|error| format!("staged metadata crypto: {error:?}"))?
        .ok_or("staged metadata encode rejected fixture")?;
        let mut check = metadata_block;
        let decoded = vault_file::decode_staged_browser_metadata(&crypto, &mut check)
            .map_err(|error| format!("staged metadata decode crypto: {error:?}"))?
            .ok_or("generated staged bootstrap metadata did not authenticate")?;
        if decoded != metadata {
            return Err("staged bootstrap metadata differs after decode".into());
        }
        fs::write(path, metadata_block)?;
        return Ok(());
    }
    if mode != "legacy" {
        return Err(format!("unsupported fixture mode: {mode}").into());
    }
    let mut profile = b"NXBP0001".to_vec();
    append_u32(&mut profile, 1);
    append_string(&mut profile, "https://storage.nexatrode.test");
    append_u32(&mut profile, 1);
    append_string(&mut profile, "legacy-key");
    append_string(&mut profile, "legacy-value");
    append_u32(&mut profile, 0);

    let metadata = FileMetadata {
        generation: 7,
        length: (2 * SLOT_SIZE) as u32,
        exists: true,
        storage_bank: 1,
        nonce_reservations: false,
    };
    let metadata_block = vault_file::encode_metadata(
        &crypto,
        VaultFileId::BrowserStorage,
        metadata,
        true,
    )
    .map_err(|error| format!("metadata crypto: {error:?}"))?
    .ok_or("V1 metadata encode rejected fixture")?;
    let fragment = browser_storage_record::encode_fragment(
        &crypto,
        1,
        1,
        0,
        1,
        0,
        profile.len() as u32,
        &profile,
    )
    .map_err(|error| format!("fragment crypto: {error:?}"))?
    .ok_or("legacy profile fragment encode rejected fixture")?;
    let commit = browser_storage_record::encode_commit(
        &crypto,
        2,
        1,
        1,
        1,
        profile.len() as u32,
    )
    .map_err(|error| format!("commit crypto: {error:?}"))?
    .ok_or("legacy profile commit encode rejected fixture")?;

    let mut check_metadata = metadata_block;
    let decoded = vault_file::decode_metadata(
        &crypto,
        VaultFileId::BrowserStorage,
        &mut check_metadata,
    )
    .map_err(|error| format!("metadata decode crypto: {error:?}"))?
    .ok_or("generated V1 metadata did not authenticate")?;
    if decoded != metadata {
        return Err("generated metadata differs after decode".into());
    }
    let mut check_fragment = fragment;
    let decoded_fragment = browser_storage_record::decode(&crypto, &mut check_fragment)
        .map_err(|error| format!("fragment decode crypto: {error:?}"))?
        .ok_or("generated profile fragment did not authenticate")?;
    if decoded_fragment.kind != browser_storage_record::RecordKind::Fragment
        || decoded_fragment.transaction_id != 1
        || decoded_fragment.stream_length as usize != profile.len()
    {
        return Err("generated fragment metadata differs after decode".into());
    }
    let mut check_commit = commit;
    let decoded_commit = browser_storage_record::decode(&crypto, &mut check_commit)
        .map_err(|error| format!("commit decode crypto: {error:?}"))?
        .ok_or("generated profile commit did not authenticate")?;
    if decoded_commit.kind != browser_storage_record::RecordKind::Commit
        || decoded_commit.transaction_id != 1
    {
        return Err("generated commit metadata differs after decode".into());
    }

    let mut fixture = Vec::with_capacity(3 * SLOT_SIZE);
    fixture.extend_from_slice(&metadata_block);
    fixture.extend_from_slice(&fragment);
    fixture.extend_from_slice(&commit);
    fs::write(path, fixture)?;
    Ok(())
}

fn main() {
    let mut args = env::args().skip(1);
    let mode = args.next().unwrap_or_else(|| {
        eprintln!("usage: browser_storage_legacy_fixture <legacy|staged-bootstrap> <output.bin>");
        process::exit(2);
    });
    let path = args.next().unwrap_or_else(|| {
        eprintln!("usage: browser_storage_legacy_fixture <legacy|staged-bootstrap> <output.bin>");
        process::exit(2);
    });
    if let Err(error) = run(&mode, &path) {
        eprintln!("legacy fixture generation failed: {error}");
        process::exit(1);
    }
}
