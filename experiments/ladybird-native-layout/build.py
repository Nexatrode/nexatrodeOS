#!/usr/bin/env python3
"""Strict native Document link: no undefined imports or fabricated object data."""
import argparse,concurrent.futures,json,os,re,subprocess
from pathlib import Path
from prepare import ROOT,HERE,STAGE
from compile import compile_one,flags
INTERFACES=('Document','Node','EventTarget','FontFaceSet','Selection','CSSStyleSheet','StyleSheet','CSSRuleList','MediaList','Element','Text','CharacterData','Comment','DocumentType','Attr','NamedNodeMap','DocumentFragment','NodeList','DOMException','MutationRecord','CSSRule','CSSStyleRule','CSSGroupingRule','CSSNestedDeclarations','CSSStyleDeclaration','CSSStyleProperties','HTMLElement','HTMLHtmlElement','HTMLHeadElement','HTMLBodyElement','HTMLDivElement','HTMLParagraphElement','HTMLSpanElement','HTMLHeadingElement')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--deny-css-state',action='store_true');ap.add_argument('--deny-layout-display',action='store_true');args=ap.parse_args()
    profile=STAGE/'profile';profile.mkdir(exist_ok=True)
    (profile/'Probe.cpp').write_text(('#define NATIVE_CSS_DENY_STATE 1\n' if args.deny_css_state else '')+(HERE/'probe.cpp').read_text())
    (profile/'LayoutHost.cpp').write_text(('#define NATIVE_LAYOUT_DENY_DISPLAY 1\n' if args.deny_layout_display else '')+(HERE/'layout_host.cpp').read_text())
    all_metadata=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
    blocks=[]
    for name in INTERFACES:
        found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',all_metadata,re.M|re.S);assert len(found)==1,name;blocks+=found
    text='#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n'+''.join(f'#include <LibWeb/Bindings/{n}.h>\n' for n in INTERFACES)
    (profile/'Intrinsics.cpp').write_text(text+'namespace Web::Bindings {\n'+'\n'.join(blocks)+'\n}\n')
    assets=STAGE/'assets';entropy=assets/'fixture-entropy.bin'
    if not entropy.exists():entropy.write_bytes(os.urandom(4096))
    assembly=''
    for symbol,p in [('roboto',assets/'Roboto-Regular.ttf'),('entropy',entropy)]:
        assembly+=f'.section .rodata.native_{symbol},"a"\n.balign 16\n.global native_{symbol}_start\n.global native_{symbol}_end\nnative_{symbol}_start:\n.incbin "{p}"\nnative_{symbol}_end:\n'
    (profile/'assets.S').write_text(assembly)
    subprocess.run(['/opt/homebrew/opt/llvm/bin/clang','--target=aarch64-none-elf','-c',str(profile/'assets.S'),'-o',str(profile/'assets.o')],check=True)
    # Replace exactly the two inherited fail-closed helpers implemented by the
    # upstream Segmenter module here. Never create imports from linker errors.
    denials=(ROOT/'build/ladybird-native-vm/unsupported.S').read_text()
    for symbol in ('_ZN7Unicode31segmenter_granularity_to_stringENS_20SegmenterGranularityE','_ZN7Unicode33segmenter_granularity_from_stringEN2AK10StringViewE'):
        a=denials.index('.global '+symbol+'\n');b=denials.index('b native_vm_unsupported\n',a)+len('b native_vm_unsupported\n')
        denials=denials[:a]+denials[b:]
    (profile/'unsupported.S').write_text(denials)
    subprocess.run(['/opt/homebrew/opt/llvm/bin/clang','--target=aarch64-none-elf','-c',str(profile/'unsupported.S'),'-o',str(profile/'unsupported.o')],check=True)
    # Include generated bindings as whole generated implementations.
    names=['profile/Probe.cpp','profile/Intrinsics.cpp']+[f'generated/LibWeb/Bindings/{n}.cpp' for n in INTERFACES]
    names += json.loads((HERE/'sources.json').read_text())
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(compile_one,names))
    link=json.loads((ROOT/'build/ladybird-native-page/link-command.json').read_text())
    out=link.index('-o')+1;link[out]=str(STAGE/'libweb_probe.elf')
    excluded={'probe.o','PlatformObject.o','IntrinsicProfile.o','DOM_NodeList.o','generated_NodeList.o','WebIDL_AbstractOperations.o'}
    link=[p for p in link if not (Path(p).parent.name=='runtime-objects' and Path(p).name in excluded) and not p.endswith('/random-native.cpp.o')]
    # Previous JS staticlib is replaced by the same VM + genuine URL/font Rust.
    link=[str(STAGE/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a') if p.endswith('/liblibjs_rust.a') else p for p in link]
    link=[str(profile/'unsupported.o') if p.endswith('/ladybird-native-vm/unsupported.S.o') else p for p in link]
    link+=['--error-limit=0',str(profile/'assets.o'),*objects]
    (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
    with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
    missing=re.findall(r'undefined symbol: (.+)',(STAGE/'link.log').read_text());(STAGE/'missing.json').write_text(json.dumps(missing,indent=2)+'\n')
    (STAGE/'profile.json').write_text(json.dumps(dict(denial_test=args.deny_css_state or args.deny_layout_display,denial_kind='layout-display' if args.deny_layout_display else 'css-state'),indent=2)+'\n')
    print('Strict link:',r.returncode,'missing',len(missing))
    if r.returncode:raise SystemExit(1)
if __name__=='__main__':main()
