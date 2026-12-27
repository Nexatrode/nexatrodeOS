#!/usr/bin/env python3
"""Archive pristine pinned sources, never the user's edited Ladybird checkout."""
import hashlib
import io
import argparse
import json
import subprocess
import tarfile
from pathlib import Path
from generate import ROOT, STAGE

PIN = '162412c81a44f37b9aa5686a431c1c5b0f9dd31c'
FILES = ['AK', 'Libraries', 'Meta', 'Cargo.toml', 'Cargo.lock', 'LICENSE',
         'CMakeLists.txt', 'vcpkg.json', 'vcpkg-configuration.json', 'rust-toolchain.toml']

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path.home() / 'github/ladybird',
                        help='Git checkout containing the pinned public Ladybird commit')
    args = parser.parse_args()
    assert not STAGE.exists() or (STAGE / '.disposable-build').is_file()
    STAGE.mkdir(exist_ok=True)
    (STAGE / '.disposable-build').touch()
    source = STAGE / 'source'
    try:
        data = subprocess.check_output(['git', '-C', str(args.source), 'archive', PIN, *FILES], stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        # Some local checkouts are intentionally retained as build trees with
        # their Git metadata removed. Reuse the existing upstream snapshot only
        # when its prior composed manifest proves every file byte-for-byte and
        # records this exact upstream commit. This keeps rebuilds possible
        # without treating an unverified source directory as upstream.
        previous_manifest = STAGE / 'build.json'
        if not previous_manifest.is_file() or not source.is_dir():
            raise
        previous = json.loads(previous_manifest.read_text())
        assert previous.get('upstream_commit') == PIN, 'Existing snapshot is not the pinned upstream revision'
        prefix = str(source.resolve()) + '/'
        recorded = {Path(path): digest for path, digest in previous.get('inputs', {}).items()
                    if path.startswith(prefix)}
        actual = {path.resolve(): hashlib.sha256(path.read_bytes()).hexdigest()
                  for path in source.rglob('*') if path.is_file() and '__pycache__' not in str(path)}
        assert len(recorded) == len(actual) and recorded, 'Existing snapshot lacks complete file provenance'
        assert all(actual.get(path) == digest for path, digest in recorded.items()), 'Pinned source snapshot changed'
        data = None
    if data is None:
        prior_preparation = json.loads((STAGE / 'preparation.json').read_text())
        archive_sha256 = prior_preparation.get('archive_sha256')
        assert archive_sha256, 'Existing manifest lacks the original archive digest'
        source_mode = 'reused-manifest-verified-pinned-snapshot'
    else:
        archive_sha256 = hashlib.sha256(data).hexdigest()
        source_mode = 'git-archive'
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
        upstream_commit=PIN, archive_sha256=archive_sha256, source_mode=source_mode,
        archive_paths=FILES, personal_data_used=False, pixel_wifi_touched=False), indent=2) + '\n')
    print('PASS pristine pinned DOM sources')

if __name__ == '__main__':
    main()
