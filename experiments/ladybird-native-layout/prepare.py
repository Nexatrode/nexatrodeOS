#!/usr/bin/env python3
"""Fork only fingerprint-verified public Document fixture inputs."""
import hashlib,json,shutil
from pathlib import Path
from toolchain import resolve_pinned_tool
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
STAGE=ROOT/'build/ladybird-native-layout'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    base=ROOT/'build/ladybird-native-css';m=json.loads((base/'build.json').read_text())
    assert m['saved_data_used'] is m['storage'] is m['network'] is False
    for group in ('port_sources','inputs'):
        for name,h in m[group].items():assert sha(resolve_pinned_tool(Path(name),h))==h,name
    assert not STAGE.exists() or (STAGE/'.disposable-build').is_file()
    STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
    for name in ('source','generated','support','assets','profile'):
        if not (STAGE/name).exists():shutil.copytree(base/name,STAGE/name)
    for font in ('Roboto-Bold.ttf', 'Roboto-Italic.ttf', 'Roboto-BoldItalic.ttf',
                 'SourceCodePro-Regular.ttf', 'SourceCodePro-Bold.ttf', 'SourceCodePro-It.ttf', 'SourceCodePro-BoldIt.ttf'):
        shutil.copyfile(HERE/'assets'/font, STAGE/'assets'/font)
    shutil.copyfile(HERE/'assets/Roboto-OFL.txt',STAGE/'assets/Roboto-OFL.txt')
    shutil.copyfile(HERE/'assets/SourceCodePro-OFL.txt',STAGE/'assets/SourceCodePro-OFL.txt')
    # The same immutable Rust staticlib already contains the upstream HTML
    # tokenizer/tree builder. No private host files or new OS services are added.
    shutil.copyfile(ROOT/'build/ladybird-native-web/generated/HTMLTokenizerRustFFI.h',STAGE/'generated/HTMLTokenizerRustFFI.h')
    (STAGE/'preparation.json').write_text(json.dumps(dict(base_manifest_sha256=sha(base/'build.json'),upstream_commit=m['upstream_commit'],saved_data_used=False,storage=False,network=False),indent=2)+'\n')
    print('PASS isolated native layout preparation')
if __name__=='__main__':main()
