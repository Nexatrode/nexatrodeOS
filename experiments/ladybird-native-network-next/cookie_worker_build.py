#!/usr/bin/env python3
"""Build a separate HTTPS worker with bounded Cookie header transport."""
import os
import json
import shutil
import subprocess
from pathlib import Path
import network
from csp_worker_profile import prepare_worker

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = Path(os.getenv('LADYBIRD_COOKIE_JS_STAGE', ROOT / 'build/ladybird-cookie-js')).resolve()


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def main():
    worker = STAGE / 'cookie-worker'
    shutil.copytree(HERE / 'https-worker', worker, dirs_exist_ok=True)
    shutil.copyfile(HERE / 'cookie_header.rs', worker / 'src/cookie_header.rs')
    manifest = (worker / 'Cargo.toml').read_text()
    manifest = manifest.replace('path = "../../guest-https"', f'path = "{ROOT / "experiments/guest-https"}"')
    manifest = manifest.replace('path = "../../../rust/vendor/ring-0.17.14"', f'path = "{ROOT / "rust/vendor/ring-0.17.14"}"')
    (worker / 'Cargo.toml').write_text(manifest)
    source = (worker / 'src/main.rs').read_text()
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        source = prepare_worker(source)
        (worker / 'src/http.rs').write_text(prepare_worker((worker / 'src/http.rs').read_text(), http=True))
        (worker / 'src/main.rs').write_text(source)
    source = replace_once(source, 'mod origin_header;', 'mod origin_header;\nmod cookie_header;')
    if '    cookie_length: u32,\n    cookie: [u8; 1000],' not in source:
        source = replace_once(source, '    origin: [u8; 1024],\n}', '    origin: [u8; 1024],\n    cookie_length: u32,\n    cookie: [u8; 1000],\n}')
    source = replace_once(source, '    origin_header: Option<alloc::vec::Vec<u8>>,\n', '    origin_header: Option<alloc::vec::Vec<u8>>,\n    cookie_header: Option<alloc::vec::Vec<u8>>,\n')
    cookie_guard = (
        'if command_kind == request_validation::Command::CspReport { None } else {'
        if os.getenv('LADYBIRD_CSP_REPORT_NATIVE')
        else '{'
    )
    cookie_source = '''        let cookie_length = unsafe { ptr::read_volatile(ptr::addr_of!(request.cookie_length)) } as usize;
        let cookie_header = COOKIE_GUARD
            if cookie_length > cookie_header::COOKIE_MAX { debug_println!("HTTPS|REJECT|cookie-length"); self.reply(seq, 1, 0, b"Invalid cookie", b""); return; }
            let mut cookie_bytes = [0u8; 1000];
            unsafe { ptr::copy_nonoverlapping(request.cookie.as_ptr(), cookie_bytes.as_mut_ptr(), cookie_length); }
            let header = if cookie_length == 0 { None } else {
                match cookie_header::header(&cookie_bytes[..cookie_length]) {
                    Some(header) => Some(header),
                    None => { debug_println!("HTTPS|REJECT|cookie-value"); self.reply(seq, 1, 0, b"Invalid cookie", b""); return; }
                }
            };
            cookie_bytes.fill(0);
            header
        };
        if !authority::allowed(&url.host, url.port) {'''
    cookie_source = cookie_source.replace('COOKIE_GUARD', cookie_guard)
    source = replace_once(source, '        if !authority::allowed(&url.host, url.port) {', cookie_source)
    source = replace_once(source, '            origin_header,\n', '            origin_header,\n            cookie_header,\n')
    marker = '            job.tls = Some(\n'
    source = replace_once(source, marker, '''            if let Some(header) = &job.cookie_header {
                assert!(wire_request.ends_with(b"\\r\\n\\r\\n"));
                wire_request.truncate(wire_request.len()-2);
                wire_request.extend_from_slice(header);
                wire_request.extend_from_slice(b"\\r\\n");
            }
''' + marker)
    (worker / 'src/main.rs').write_text(source)
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        http_builder_tests = STAGE / 'csp-report-http-builder-tests'
        subprocess.run(['rustc', '--edition=2024', '--test', str(worker / 'tests/http_builder.rs'), '-o', str(http_builder_tests)], check=True)
        subprocess.run([str(http_builder_tests)], check=True)
    # Both storage-enabled desktop and phone compositions use the isolated
    # browser sidecar and its private TCP page at slot 4.
    network.build_worker(STAGE, worker_dir=worker, desktop=True)
    shutil.copyfile(STAGE / 'https-worker.elf', STAGE / 'https-worker-desktop.elf')

    # Keep a separately hashed phone artifact so the package manifest proves
    # that its worker matches the phone composer. Its wire layout is still
    # private slot 4, because that composer builds DESKTOP_PRIVATE_TCP.
    mobile_stage = STAGE / 'mobile-network'
    mobile_stage.mkdir(exist_ok=True)
    shutil.copyfile(STAGE / 'fixture.json', mobile_stage / 'fixture.json')
    shutil.copytree(STAGE / 'test-fixture-tls', mobile_stage / 'test-fixture-tls', dirs_exist_ok=True)
    network.build_worker(mobile_stage, worker_dir=worker, desktop=True)
    shutil.copyfile(mobile_stage / 'https-worker.elf', STAGE / 'https-worker-mobile.elf')
    (STAGE / 'https-worker-mobile.json').write_text(json.dumps({
        'features': network.worker_features(desktop=True),
        'tcp_layout': 'private-slot-4',
        'artifact': 'https-worker-mobile.elf',
    }, indent=2) + '\n')
    print('PASS isolated cookie HTTPS worker built')


if __name__ == '__main__':
    main()
