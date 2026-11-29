#!/usr/bin/env python3
"""Archive pristine pinned sources, never the user's edited Ladybird checkout."""
import hashlib
import io
import json
import subprocess
import tarfile
from pathlib import Path
from generate import ROOT, STAGE

PIN = '162412c81a44f37b9aa5686a431c1c5b0f9dd31c'
FILES = ['AK', 'Libraries', 'Meta', 'Cargo.toml', 'Cargo.lock', 'LICENSE',
         'CMakeLists.txt', 'vcpkg.json', 'vcpkg-configuration.json', 'rust-toolchain.toml']

def main():
    assert not STAGE.exists() or (STAGE / '.disposable-build').is_file()
    STAGE.mkdir(exist_ok=True)
    (STAGE / '.disposable-build').touch()
    data = subprocess.check_output(['git', '-C', str(Path.home() / 'github/ladybird'), 'archive', PIN, *FILES])
    source = STAGE / 'source'
    source.mkdir(exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for item in archive:
            if item.isfile():
                content = archive.extractfile(item).read()
                p = source / item.name
                if p.exists():
                    assert p.read_bytes() == content, f'Pinned source changed: {item.name}'
                else:
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(content)
    (STAGE / 'preparation.json').write_text(json.dumps(dict(
        upstream_commit=PIN, archive_sha256=hashlib.sha256(data).hexdigest(),
        archive_paths=FILES, personal_data_used=False, pixel_wifi_touched=False), indent=2) + '\n')
    print('PASS pristine pinned DOM sources')

if __name__ == '__main__':
    main()
