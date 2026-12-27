#!/usr/bin/env python3
"""Fork the public painted-page fixture and add genuine limited anchor cells."""
import sys
import hashlib,json,shutil,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_tool
BASE=ROOT/'build/ladybird-native-paint';LAYOUT=ROOT/'build/ladybird-native-layout';STAGE=ROOT/'build/ladybird-native-input'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
    m=json.loads((BASE/'build.json').read_text())
    assert all(not m[k] for k in ('saved_data_used','network','storage'))
    for group in ('inputs','port_sources'):
        for p,h in m[group].items():assert sha(resolve_pinned_tool(Path(p),h))==h,p
    for p,h in m['artifacts'].items():assert sha(BASE/p)==h,p
    return m
def main():
    validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
    STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch();(STAGE/'profile').mkdir(exist_ok=True)
    for name in ('source','generated'):
        if not (STAGE/name).exists():shutil.copytree(LAYOUT/name,STAGE/name)
    # Reuse the tested narrowed binding profile; only Anchor's href is new.
    spec=importlib.util.spec_from_file_location('layout_generate',ROOT/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.PROFILES['HTML/HTMLAnchorElement']='attribute USVString href;';g.STAGE=STAGE;g.HERE=HERE;g.main()
    web=STAGE/'source/Libraries/LibWeb';sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
    from extend import patch
    text=(web/'HTML/HTMLAnchorElement.cpp').read_text()
    text=patch(text,'void HTMLAnchorElement::activation_behavior(', 'printf("BROWSER|DENY|Window-navigation-unprovided\\n");VERIFY_NOT_REACHED(); // Native host mediates packaged local-link navigation.')
    (STAGE/'profile/HTMLAnchorElement.cpp').write_text(text)
    node=(LAYOUT/'profile/Node.cpp').read_text()
    node=patch(node,'void Node::invalidate_style(StyleInvalidationReason reason, Vector', 'document().set_needs_style_update(true);set_needs_style_update(true); // Native CSS conservatively recomputes the whole tree.')
    (STAGE/'profile/Node.cpp').write_text(node)
    # The layout-only profile deliberately asserts that Documents never have a
    # Navigable. This stage creates one for browser navigation, so retain
    # Ladybird's actual base-URL-change algorithm when local navigation updates
    # the Document URL (including :local-link style invalidation).
    from adapt import function
    document=(LAYOUT/'profile/Document.cpp').read_text()
    upstream_document=(LAYOUT/'source/Libraries/LibWeb/DOM/Document.cpp').read_text()
    old_base_url_handler=function(document,'void Document::respond_to_base_url_changes(')
    upstream_base_url_handler=function(upstream_document,'void Document::respond_to_base_url_changes(')
    if 'VERIFY(!navigable())' in old_base_url_handler:
        assert document.count(old_base_url_handler)==1
        document=document.replace(old_base_url_handler,upstream_base_url_handler,1)
    else:
        # A refreshed layout prerequisite may already carry the upstream
        # algorithm. Accept it only when the whole function matches exactly.
        assert old_base_url_handler==upstream_base_url_handler
    old_encoding_parser=function(document,'Optional<URL::URL> Document::encoding_parse_url(')
    upstream_encoding_parser=function(upstream_document,'Optional<URL::URL> Document::encoding_parse_url(')
    if 'VERIFY_NOT_REACHED()' in old_encoding_parser:
        assert document.count(old_encoding_parser)==1
        document=document.replace(old_encoding_parser,upstream_encoding_parser,1)
    else:
        assert old_encoding_parser==upstream_encoding_parser
    (STAGE/'profile/Document.cpp').write_text(document)
    original=(web/'DOMURL/DOMURL.cpp').read_text();original_function=function(original,'Optional<URL::URL> parse(StringView')
    replacement=original_function[:original_function.index('    // 4.')]+'''    printf("BROWSER|DENY|blob-URL-service-unprovided\\n");VERIFY_NOT_REACHED();
}'''
    assert original.count(original_function)==1
    # Keep every upstream DOMURL definition and change only the method whose
    # BlobURLStore service is deliberately absent in this profile.
    (STAGE/'profile/URLParse.cpp').write_text(original.replace(original_function,replacement,1))
    factory=(ROOT/'experiments/ladybird-native-layout/element_factory.cpp').read_text()
    factory='#include <LibWeb/HTML/HTMLAnchorElement.h>\n'+factory
    needle='    if(NativeLayout::real_elements_enabled()) {';assert factory.count(needle)==1
    factory=factory.replace(needle,needle+'\n        if(local=="a"sv)return document.realm().create<HTML::HTMLAnchorElement>(document,move(name));')
    (STAGE/'profile/ElementFactory.cpp').write_text(factory)
    driver=(ROOT/'tests/input/driver.c').read_text().replace('#define VIRTIO_MMIO_KEYBOARD_OFFSET 0xc00','#define VIRTIO_MMIO_KEYBOARD_OFFSET 0x3c00').replace('#define VIRTIO_MMIO_TABLET_OFFSET 0xa00','#define VIRTIO_MMIO_TABLET_OFFSET 0x3a00')
    success='    sddf_dprintf("INPUT|READY: %s VirtIO event queue active (%u descriptors)\\n",\n                 name, INPUT_QUEUE_SIZE);'
    assert driver.count(success)==1
    driver=driver.replace(success,'    /* Success is verified by end-to-end input; keep startup serial diagnostics unambiguous. */')
    (STAGE/'profile/InputDriver.c').write_text(driver)
    shutil.copyfile(ROOT/'tests/input/input_handoff.h',STAGE/'input_handoff.h')
    print('PASS isolated interactive native-page preparation')
if __name__=='__main__':main()
