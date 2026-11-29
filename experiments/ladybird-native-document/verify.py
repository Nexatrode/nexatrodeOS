#!/usr/bin/env python3
"""Check startup provenance, binding ABI, limited authority and strict linking."""
import importlib.util,json,subprocess,tomllib,unittest
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha
from adapt import function

class NativeDocumentContracts(unittest.TestCase):
    def test_document_lifecycle_is_upstream(self):
        original=(STAGE/'source/Libraries/LibWeb/DOM/Document.cpp').read_text()
        native=(STAGE/'profile/Document.cpp').read_text()
        for signature in ('void Document::initialize(', 'void Document::finalize(', 'void Document::visit_edges('):
            self.assertEqual(function(original,signature),function(native,signature))
        signature='Document::Document(JS::Realm& realm, URL::URL const& url, TemporaryDocumentForFragmentParsing temporary_document_for_fragment_parsing)'
        ctor=function(original,signature)
        ctor=ctor.replace('if (!navigable || !navigable->is_focused())','if (navigable) { printf("LIBWEB|DENY|headless-cursor-navigable\\n");VERIFY_NOT_REACHED(); }\n        if (!navigable)')
        self.assertEqual(ctor,function(native,signature))

    def test_real_style_startup_objects_are_compiled(self):
        sources=json.loads((HERE/'sources.json').read_text())
        for name in ('StyleComputer','FontComputer','FontFaceSet','StyleScope'):
            self.assertIn('LibWeb/CSS/'+name+'.cpp',sources)
        original=(STAGE/'source/Libraries/LibWeb/CSS/Parser/Helpers.cpp').read_text()
        native=(STAGE/'profile/EmptyStyle.cpp').read_text()
        signature='GC::Ref<CSS::CSSStyleSheet> parse_css_stylesheet('
        prefix=function(original,signature).split('    auto style_sheet = CSS::Parser::Parser::create(context, css)')[0]
        self.assertTrue(function(native,signature).startswith(prefix))
        self.assertIn('LIBWEB|DENY|nonempty-stylesheet-unported',native)

    def test_no_undefined_symbol_fallback(self):
        result=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/'libweb_probe.elf')],text=True)
        # Newlib's optional user strerror override is intentionally weak;
        # all strong runtime imports must be satisfied by the native image.
        self.assertLessEqual({line.strip() for line in result.splitlines()},{'w _user_strerror'})
        self.assertEqual(json.loads((STAGE/'missing.json').read_text()),[])
        command=json.loads((STAGE/'link-command.json').read_text())
        self.assertFalse(any('unresolved-symbols' in arg or 'allow-shlib-undefined' in arg for arg in command))

    def test_interface_enum_abi_and_small_binding_surface(self):
        path='generated/LibWeb/Bindings/IntrinsicDefinitions.h'
        self.assertEqual((STAGE/path).read_bytes(),(ROOT/'build/ladybird-native-page'/path).read_bytes())
        text=(STAGE/'generated/LibWeb/Bindings/Document.cpp').read_text()
        for unsupported in ('Document::construct_impl','fullscreen_getter','create_element','cookie_getter','body_setter'):
            self.assertNotIn(unsupported,text)
        for supported in ('url_getter','document_uri_getter','ready_state_getter'):
            self.assertIn(supported,text)

    def test_locked_rust_inputs_preserve_existing_versions(self):
        old=tomllib.loads((ROOT/'build/ladybird-native-web/port/Cargo.lock').read_text())['package']
        new=tomllib.loads((HERE/'port-Cargo.lock').read_text())['package']
        versions={(p['name'],p['version'],p.get('checksum')) for p in new}
        for p in old:
            self.assertIn((p['name'],p['version'],p.get('checksum')),versions)
        self.assertEqual((HERE/'port-Cargo.lock').read_bytes(),(STAGE/'port/Cargo.lock').read_bytes())

    def test_diskless_authority_contract(self):
        spec=importlib.util.spec_from_file_location('document_contract',ROOT/'experiments/ladybird-native-web/contract.py')
        c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
        c.validate((STAGE/'probe.system').read_text())
        manifest=json.loads((STAGE/'build.json').read_text())
        for flag in ('network','storage','saved_data_used','pixel_wifi_touched'):self.assertIs(manifest[flag],False)
        self.assertEqual(sha(STAGE/'assets/Roboto-Regular.ttf'),sha(ROOT/'experiments/slint-notes/assets/fonts/Roboto-Regular.ttf'))

if __name__=='__main__':unittest.main()
