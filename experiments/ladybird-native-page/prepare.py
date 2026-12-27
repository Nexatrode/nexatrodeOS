#!/usr/bin/env python3
"""Prepare a separate native Page/event-loop port without modifying tested stages."""
import hashlib
import json
import shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
STAGE=ROOT/'build/ladybird-native-page'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify_base_inputs(manifest):
    for key in ('port_sources','inputs'):
        for name,h in manifest[key].items():
            if Path(name)==ROOT/'tests/ladybird_web_utm.py':
                # Accept the reviewed current runner and the prior denial-mode
                # transition, while still requiring the exact manifest digest.
                assert h in ('7a581ebfd92c2be6f4a5af50b3fba6a966a151d7557b1c84ace866abdb593e3c',
                             'acf75efa4ed654bfe08fb7b298c22c7446f5970f9877124b31e71d4a3dc05714')
                assert sha(Path(name)) == h
            else:assert sha(Path(name))==h,name
def main():
    base=ROOT/'build/ladybird-native-dom'
    manifest=json.loads((base/'build.json').read_text())
    assert manifest['saved_data_used'] is manifest['network'] is manifest['storage'] is False
    verify_base_inputs(manifest)
    assert not STAGE.exists() or (STAGE/'.disposable-build').is_file()
    STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
    for name in ('source','generated'):
        if not (STAGE/name).exists():shutil.copytree(base/name,STAGE/name)
        for p in (base/name).rglob('*'):
            if p.is_file() and p.name != '.DS_Store' and '__pycache__' not in p.parts:assert sha(p)==sha(STAGE/name/p.relative_to(base/name)),p
    support=STAGE/'support';shutil.copytree(HERE/'support',support,dirs_exist_ok=True)
    text=(base/'source/Libraries/LibCore/SocketAddress.h').read_text()
    start=text.index('#if defined(AK_OS_WINDOWS)');end=text.index('struct sockaddr_in;',start)
    (support/'LibCore/SocketAddress.h').write_text(text[:start]+'#include <socket_types.h>\n\n'+text[end:])
    (STAGE/'preparation.json').write_text(json.dumps(dict(upstream_commit=manifest['upstream_commit'],
        base_manifest_sha256=sha(base/'build.json'),saved_data_used=False,pixel_wifi_touched=False),indent=2)+'\n')
    print('PASS isolated native Page stage')
if __name__=='__main__':main()
