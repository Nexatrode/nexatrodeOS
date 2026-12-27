#!/usr/bin/env python3
"""Create a successor-owned HTTPS worker without changing the sites worker."""
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DONOR = ROOT / 'experiments/ladybird-native-sites/https-worker'
DEST = HERE / 'https-worker'

def replace_once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)

def main():
    DEST.mkdir(exist_ok=True)
    (DEST / 'src').mkdir(exist_ok=True)
    for name in ('Cargo.toml', 'Cargo.lock'):
        shutil.copyfile(DONOR / name, DEST / name)
    for name in ('http.rs', 'tcp.rs'):
        shutil.copyfile(DONOR / 'src' / name, DEST / 'src' / name)
    http = (DEST / 'src/http.rs').read_text()
    http = replace_once(http, 'User-Agent: NetSurf-NexatrodeOS/0.1', 'User-Agent: Ladybird-NexatrodeOS/0.1')
    (DEST / 'src/http.rs').write_text(http)
    shutil.copyfile(HERE / 'address_policy.rs', DEST / 'src/address_policy.rs')
    shutil.copyfile(HERE / 'origin_header.rs', DEST / 'src/origin_header.rs')
    shutil.copyfile(HERE / 'worker_authority.rs', DEST / 'src/authority.rs')
    source = (DONOR / 'src/main.rs').read_text()
    source = replace_once(source, 'mod authority;\n', 'mod authority;\nmod address_policy;\nmod origin_header;\n')
    source = replace_once(source, '    url: [u8; 2048],\n}', '    url: [u8; 2048],\n    origin_length: u32,\n    origin: [u8; 1024],\n}')
    source = replace_once(source, '    url: http::Url,\n    phase:', '    url: http::Url,\n    origin_header: Option<alloc::vec::Vec<u8>>,\n    phase:')
    source = replace_once(source, '        if !authority::allowed(&url.host, url.port) {', """        let origin_length = unsafe { ptr::read_volatile(ptr::addr_of!(request.origin_length)) } as usize;
        if origin_length > 1023 { self.reply(seq, 1, 0, b"Invalid origin", b""); return; }
        let mut origin_bytes = [0u8; 1024];
        unsafe { ptr::copy_nonoverlapping(request.origin.as_ptr(), origin_bytes.as_mut_ptr(), origin_length); }
        let origin_header = if origin_length == 0 { None } else {
            match core::str::from_utf8(&origin_bytes[..origin_length]).ok().and_then(origin_header::header) {
                Some(header) => Some(header),
                None => { self.reply(seq, 1, 0, b"Invalid origin", b""); return; }
            }
        };
        if !authority::allowed(&url.host, url.port) {""")
    source = replace_once(source, '            url,\n            phase: 0,', '            url,\n            origin_header,\n            phase: 0,')
    source = replace_once(source, '            job.tls = Some(\n', """            let mut wire_request = job.url.request();
            if let Some(header) = &job.origin_header {
                assert!(wire_request.ends_with(b"\\r\\n\\r\\n"));
                wire_request.truncate(wire_request.len()-2);
                wire_request.extend_from_slice(header);
                wire_request.extend_from_slice(b"\\r\\n");
            }
            job.tls = Some(
""")
    assert source.count('&job.url.request()') == 2
    source = source.replace('&job.url.request()', '&wire_request')
    before = '''                self.tcp
                    .open(ip, job.url.port)'''
    after = '''                #[cfg(feature = "test-fixtures")]
                let fixtures = Some((env!("LADYBIRD_GOOD_PORT").parse::<u16>().unwrap(), env!("LADYBIRD_BAD_PORT").parse::<u16>().unwrap()));
                #[cfg(not(feature = "test-fixtures"))]
                let fixtures = None;
                if !address_policy::allowed_destination(&job.url.host, job.url.port, ip, fixtures) {
                    return Err((4, "Destination address denied"));
                }
                self.tcp
                    .open(ip, job.url.port)'''
    source = replace_once(source, before, after)
    (DEST / 'src/main.rs').write_text(source)
    print('Prepared successor worker:', DEST)

if __name__ == '__main__':
    main()
