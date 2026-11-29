#!/usr/bin/env python3
"""Record the genuine upstream Web::DOM boundary still outside this fixture."""
import hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def main():
    vm=ROOT/'build/ladybird-native-vm';base=json.loads((vm/'build.json').read_text());src=vm/'source'
    paths=['Libraries/LibWeb/CMakeLists.txt','Libraries/LibWeb/DOM/Document.cpp','Libraries/LibWeb/HTML/Parser/HTMLParser.cpp','Libraries/LibWeb/Bindings/MainThreadVM.cpp','Libraries/LibWeb/Page/Page.h']
    hashes={}
    for name in paths:
        value=hashlib.sha256((src/name).read_bytes()).hexdigest();assert value==base['upstream_files'][name];hashes[name]=value
    cmake=(src/paths[0]).read_text();sources=re.search(r'set\(SOURCES\s+(.*?)\n\)',cmake,re.S).group(1).split()
    dependencies=re.search(r'target_link_libraries\(LibWeb PRIVATE ([^)]*)\)',cmake).group(1).split()
    record=dict(upstream_commit=base['upstream_commit'],scope='Dependency audit, not a successful Web::DOM build',libweb_cpp_sources=len(sources),libweb_direct_dependencies=dependencies,pinned_files=hashes,
      running_here=['LibWeb Rust HTML tokenizer and tree-construction algorithms','bounded native experimental tree callbacks','small real LibJS native bindings and inline-script execution'],
      not_ported=['Web::DOM::Document, Node, Element and EventTarget implementation','generated WebIDL prototypes/constructors and platform-object semantics','MainThreadVM/Window/Page integration and browser event loop','CSS/style/layout, LibGfx/fonts/Skia painting','browser IPC, network/image services, origins and production sandbox'],
      next_boundary='Replace experimental callbacks and test bindings with upstream Web::DOM plus its generated WebIDL bindings; build the necessary Page/realm and graphics dependencies explicitly. Do not count the test-tree prototype as that port.')
    s=ROOT/'build/ladybird-native-web';(s/'libweb-boundary.json').write_text(json.dumps(record,indent=2)+'\n');print('Audited',len(sources),'LibWeb C++ sources and',len(dependencies),'direct dependency entries')
if __name__=='__main__':main()
