#!/usr/bin/env python3
"""Strict native Document link: no undefined imports or fabricated object data."""
import argparse,concurrent.futures,json,os,re,subprocess
from pathlib import Path
from prepare import ROOT,HERE,STAGE
from compile import compile_one,flags
INTERFACES=('Document','Node','EventTarget','FontFaceSet','Selection','CSSStyleSheet','StyleSheet','CSSRuleList','MediaList','Element','Text','CharacterData','Comment','DocumentType','Attr','NamedNodeMap','DocumentFragment','NodeList','DOMException','MutationRecord')
def main():
    ap=argparse.ArgumentParser();group=ap.add_mutually_exclusive_group();group.add_argument('--deny-nonempty-css',action='store_true');group.add_argument('--deny-html-namespace',action='store_true');args=ap.parse_args()
    profile=STAGE/'profile';profile.mkdir(exist_ok=True)
    (profile/'Probe.cpp').write_text(('#define NATIVE_DOCUMENT_DENY_CSS 1\n' if args.deny_nonempty_css else '#define NATIVE_HTML_DENY_NAMESPACE 1\n' if args.deny_html_namespace else '')+(HERE/'probe.cpp').read_text())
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
    # Include generated bindings as whole generated implementations.
    names=['profile/Probe.cpp','profile/Intrinsics.cpp']+[f'generated/LibWeb/Bindings/{n}.cpp' for n in INTERFACES]
    names += json.loads((HERE/'sources.json').read_text())
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(compile_one,names))
    link=json.loads((ROOT/'build/ladybird-native-page/link-command.json').read_text())
    out=link.index('-o')+1;link[out]=str(STAGE/'libweb_probe.elf')
    excluded={'probe.o','PlatformObject.o','IntrinsicProfile.o','DOM_NodeList.o','generated_NodeList.o','WebIDL_AbstractOperations.o'}
    link=[p for p in link if not (Path(p).parent.name=='runtime-objects' and Path(p).name in excluded) and not p.endswith('/random-native.cpp.o')]
    # Previous JS staticlib is replaced by the same VM + genuine URL/font Rust.
    link=[str(ROOT/'build/ladybird-native-document/rust-target/aarch64-nexatrode/release/liblibjs_rust.a') if p.endswith('/liblibjs_rust.a') else p for p in link]
    link+=['--error-limit=0',str(profile/'assets.o'),*objects]
    (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
    with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
    missing=re.findall(r'undefined symbol: (.+)',(STAGE/'link.log').read_text());(STAGE/'missing.json').write_text(json.dumps(missing,indent=2)+'\n')
    (STAGE/'profile.json').write_text(json.dumps(dict(denial_test=args.deny_nonempty_css or args.deny_html_namespace,denial_kind='nonempty-css' if args.deny_nonempty_css else 'html-namespace' if args.deny_html_namespace else 'svg'),indent=2)+'\n')
    print('Strict link:',r.returncode,'missing',len(missing))
    if r.returncode:raise SystemExit(1)
if __name__=='__main__':main()
