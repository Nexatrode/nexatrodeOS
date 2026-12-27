#!/usr/bin/env python3
"""Borrow only fingerprint-verified native layout inputs; never edit that stage."""
import hashlib,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_tool
BASE=ROOT/'build/ladybird-native-layout';STAGE=ROOT/'build/ladybird-native-paint'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
    m=json.loads((BASE/'build.json').read_text());assert not any(m[k] for k in ('saved_data_used','network','storage','denial_test'))
    validation=json.loads((BASE/'validation-positive.json').read_text())
    reused_disposable = (
        validation.get('reused_existing_vm') is True
        and validation.get('vm_stopped_after_validation') is True
        and bool(validation.get('existing_utm_uuid'))
    )
    assert validation['passed'] and validation['mode']=='positive'
    assert validation.get('disposable_fixture_deleted') or reused_disposable
    assert not any(validation[k] for k in ('saved_data_used','pixel_wifi_touched','network','storage'))
    assert validation['loader_sha256']==m['artifacts']['loader.img']
    for group in ('port_sources','inputs'):
        for path,h in m[group].items():assert sha(resolve_pinned_tool(Path(path),h))==h,path
    for path,h in m['artifacts'].items():assert sha(BASE/path)==h,path
    return m
def main():
    m=validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
    STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch();(STAGE/'profile').mkdir(exist_ok=True)
    stb=ROOT/'build/netsurf-native/deps/stb/stb_truetype.h'
    assert sha(stb)=='428cfe93520f2aed5e413a220b0db5bba5b17e2ebe5a64e4a8efa9eeeb67ec5f'
    shutil.copyfile(stb,STAGE/'stb_truetype.h')
    p=(BASE/'profile/Probe.cpp').read_text();needle='    NativeLayout::checks(*document,*page);';assert p.count(needle)==1
    (STAGE/'profile/Probe.cpp').write_text('#include "paint.h"\n'+p.replace(needle,needle+'\n    NativePaint::demo(*document,*page);'))
    p=(BASE/'profile/LayoutHost.cpp').read_text();needle='    NativeLayout::record(state,*m_layout_root);';assert p.count(needle)==1
    (STAGE/'profile/LayoutHost.cpp').write_text('#include "paint.h"\n'+p.replace(needle,needle+'\n    NativePaint::capture(state,*m_layout_root);'))
    p=(BASE/'profile/CSSParser.cpp').read_text();needle='    case PropertyID::MarginBottom:case PropertyID::MarginLeft:\n';assert p.count(needle)==1
    extra=''
    extra+='    case PropertyID::TextShadow:\n'
    for side in ('Top','Right','Bottom','Left'):
        extra+='    case PropertyID::Padding'+side+':\n'
        for kind in ('Width','Style','Color'):extra+='    case PropertyID::Border'+side+kind+':\n'
    (STAGE/'profile/CSSParser.cpp').write_text(p.replace(needle,needle+extra))
    (STAGE/'preparation.json').write_text(json.dumps(dict(base_manifest_sha256=sha(BASE/'build.json'),stb_sha256=sha(stb),saved_data_used=False,network=False,storage=False),indent=2)+'\n')
    print('PASS isolated native paint preparation')
if __name__=='__main__':main()
