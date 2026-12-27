"""Add one deterministic SVG fixture to the experimental package bundle."""
import json
from pathlib import Path


SVG = (
    b"<svg xmlns='http://www.w3.org/2000/svg' width='32' height='32' "
    b"viewBox='0 0 32 32'><path d='M2 2 H30 V30 H2 Z' fill='#00ff00'/>"
    b"<path d='M16 3 A13 13 0 1 1 15.99 3 Z' fill='#ff0000'/></svg>"
)
URL = 'resource://ladybird-demo/assets/vector.svg'


def add_fixture(stage):
    stage = Path(stage)
    source_path = stage / 'Assets.cpp'
    source = source_path.read_text()
    if URL in source:
        return
    declaration = 'Asset const assets[]={\n'
    terminator = '};\nsize_t const asset_count='
    assert source.count(declaration) == 1
    assert source.count(terminator) == 1
    values = ','.join(str(value) for value in SVG)
    source = source.replace(
        declaration,
        f'static unsigned char const svg_fixture[]={{ {values} }};\n' + declaration,
    )
    source = source.replace(
        terminator,
        f'{{"{URL}"sv,"image/svg+xml"sv,{{svg_fixture,sizeof(svg_fixture)}}}},\n'
        + terminator,
    )
    source_path.write_text(source)
    assets = stage / 'assets'
    assets.mkdir(exist_ok=True)
    (assets / 'vector.svg').write_bytes(SVG)
    manifest_path = stage / 'assets-manifest.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest['vector.svg'] = dict(size=len(SVG))
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
