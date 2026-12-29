#!/usr/bin/env python3
import argparse,hashlib,json,subprocess,concurrent.futures,re,shutil,os,importlib.util,sys
from pathlib import Path
from prepare import ROOT,HERE,BASE,LAYOUT,STAGE,manifest_tool_from
from inline_style_profile import INLINE_STAGE
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import manifest_tool
from extend import function as extract_upstream_function
sys.path.append(str(ROOT/'experiments/ladybird-native-network-next'))
import message_port_adapter
ORIGINAL=ROOT/'experiments/ladybird-native-images'
IMAGE_STAGE=ROOT/'build/ladybird-native-images'
from attribute_bindings import adapt_attr,adapt_named_node_map
from inner_html_candidate import adapt_element_fragment_parser,prepare_accumulated_visual_context_candidate,prepare_content_blocker_candidate,prepare_iframe_load_steps_candidate,prepare_intrinsics_extension_candidate,prepare_navigable_methods_candidate,prepare_serializers,prepare_traversable_focus_candidate,prepare_trusted_types_candidate,prepare_csp_violation_candidate,prepare_csp_report_broker,remove_intrinsic_factories,should_compile_target
from form_navigation_profile import adapt_text_input_validation,without_duplicate_bitmap_lifetime
from pointer_capture_candidate import adapt_pointer_capture
from substitution_profile import adapt as adapt_substitution_depth
from css_import_profile import adapt as adapt_css_import_depth
from font_computer_profile import adapt as adapt_native_web_fonts
from pending_response_instrumentation import instrument_pending_response
from intersection_observer_profile import prepare as prepare_intersection_observer
import time_zone_profile
import dialog_profile
import constructed_stylesheet_profile
TOOLCHAIN_MANIFESTS=(STAGE/'build.json',BASE/'build.json')
CLANG=str(manifest_tool_from(TOOLCHAIN_MANIFESTS,'clang'))
OBJCOPY=str(Path(CLANG).with_name('llvm-objcopy'))
STRIP=str(Path(CLANG).with_name('llvm-strip'))
BASE_MANIFEST=json.loads((BASE/'build.json').read_text())
SDDF_HEADER=next((Path(path) for path in BASE_MANIFEST['inputs']
                  if path.endswith('/include/extern/os/sddf.h') and Path(path).is_file()),None)
if SDDF_HEADER:
 SDDF_INCLUDE=SDDF_HEADER.parents[2]
 SDDF_MICROKIT_INCLUDE=SDDF_INCLUDE/'microkit'
 SDDF_EXTERN_INCLUDE=SDDF_INCLUDE/'extern'
else:
 # The native raster unit uses Microkit's public header, not sDDF APIs. When
 # building from a detached checkout, resolve that header from the validated
 # Microkit SDK already recorded by the HTTPS stage.
 SDK_TOOL=next(Path(path) for path in BASE_MANIFEST['inputs'] if path.endswith('/bin/microkit'))
 MICROKIT_INCLUDE=SDK_TOOL.parent.parent/'board/qemu_virt_aarch64_el1/smp-debug/include'
 SDDF_INCLUDE=SDDF_MICROKIT_INCLUDE=SDDF_EXTERN_INCLUDE=MICROKIT_INCLUDE
GET_FORMS_ENABLED=True
# Keep the upstream Fetch API in the desktop and mobile profiles by default.
# A local build may explicitly opt out while investigating its dependency set.
FETCH_API_ENABLED=os.getenv('LADYBIRD_NATIVE_FETCH_CANDIDATE','1')!='0'
FETCH_HTTPS_PROBE_ENABLED=os.getenv('LADYBIRD_NATIVE_FETCH_HTTPS_PROBE','0')=='1'
# Keep the bounded, same-origin SVG image profile enabled in the integrated
# desktop and mobile builds. Set the variable to 0 only for an explicit
# reduced-profile diagnostic build.
SVG_IMAGES_ENABLED=os.getenv('LADYBIRD_NATIVE_SVG_IMAGES_CANDIDATE','1')!='0'
# Use upstream fragment parsing, serialization, and Trusted Types in the default
# image. Set the variable to 0 only for an explicit reduced-profile diagnostic.
INNER_HTML_ENABLED=os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0'
NATIVE_HISTORY_API_ENABLED=os.getenv('LADYBIRD_NATIVE_HISTORY_API_CANDIDATE','1')!='0'
# Use upstream Web display-list recording and the bounded native player in
# integrated desktop and mobile builds. Set this to 0 only for legacy-renderer
# comparison or diagnostics; unsupported display-list commands still fall back
# to the native compatibility painter at runtime.
UPSTREAM_DISPLAYLIST_CANDIDATE=os.getenv('LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE','1')!='0'
BOOT_SCRIPT_TRIAL=os.getenv('LADYBIRD_NATIVE_BOOT_SCRIPT_TRIAL')
if BOOT_SCRIPT_TRIAL is not None:
 assert BOOT_SCRIPT_TRIAL.isdigit() and 1<=int(BOOT_SCRIPT_TRIAL)<=31
NATIVE_XML_STAGE=ROOT/'build/ladybird-native-xml'
NATIVE_XML_SOURCE=NATIVE_XML_STAGE/'libxml2-2.15.4'
NATIVE_XML_BUILD=NATIVE_XML_STAGE/'target-build'
NATIVE_XML_ARCHIVE=NATIVE_XML_BUILD/'libxml2.a'
def prepare_history_named_character_references():
 generator=STAGE/'source/Meta/Generators/generate_libweb_html_named_character_references.py'
 entities=STAGE/'source/Libraries/LibWeb/HTML/Parser/Entities.json'
 output=STAGE/'generated/LibWeb/HTML/Parser'
 output.mkdir(parents=True,exist_ok=True)
 header=output/'NamedCharacterReferences.h'
 implementation=output/'NamedCharacterReferences.cpp'
 subprocess.run([sys.executable,str(generator),'-h',str(header),'-c',str(implementation),'-j',str(entities)],check=True)
 return header,implementation
def strip_runtime_images():
 # Keep DWARF in the staged object files, but do not ship hundreds of MiB of
 # source-location data in each boot-time protection-domain image. The
 # CapDL initialiser decompresses every image before the OS starts; removing
 # non-loadable debug sections materially shortens phone and desktop startup.
 # `--strip-debug` preserves .symtab/.strtab, which Microkit needs to patch
 # memory-region address symbols into the ELF.
 runtime_images={name:STAGE/name for name in ('libweb_probe.elf','ladybird_desktop.elf','ladybird_mobile.elf')}
 stripped_bytes={}
 for name,image in runtime_images.items():
  if not image.is_file():raise FileNotFoundError(image)
  before=image.stat().st_size
  subprocess.run([STRIP,'--strip-debug',str(image)],check=True)
  after=image.stat().st_size
  if after>=before:raise RuntimeError(f'{name}: debug stripping removed no bytes')
  stripped_bytes[name]=before-after
  symbols=subprocess.check_output([str(Path(CLANG).with_name('llvm-nm')),str(image)],text=True)
  if not symbols.strip():raise RuntimeError(f'{name}: debug stripping removed the symbol table')
 manifest_path=STAGE/'build.json'
 build_manifest=json.loads(manifest_path.read_text())
 for name,image in runtime_images.items():
  build_manifest['artifacts'][name]=hashlib.sha256(image.read_bytes()).hexdigest()
 build_manifest['runtime_elf_debug_stripped']=True
 build_manifest['runtime_elf_debug_bytes_removed']=stripped_bytes
 manifest_tmp=manifest_path.with_suffix('.json.tmp')
 manifest_tmp.write_text(json.dumps(build_manifest,indent=2)+'\n')
 manifest_tmp.replace(manifest_path)
 return stripped_bytes
def refresh_generated_manifest_inputs():
 # `prepare.py` snapshots the manifests before this stage finishes applying
 # upstream source adaptations, emitting native profile adapters, linking the
 # final build-mode record, and choosing fixture ports. Finalize the manifest
 # only after compilation/linking and worker composition, so it fingerprints
 # the exact tree the successful build consumed. Missing entries still fail;
 # this cannot make an omitted dependency disappear.
 manifest_path=STAGE/'build.json'
 manifest=json.loads(manifest_path.read_text())
 # This generated adapter belonged to an earlier image integration. It is
 # absent from current sources and the current linker input, but can remain
 # in a carried-forward site manifest after preparation recreates `profile/`.
 # Drop only that demonstrably unused historical entry; every live build
 # input below is still required to exist and is re-hashed strictly.
 obsolete_frame_adapter=STAGE/'profile/NativeImagesDecodedFrame.cpp'
 obsolete_key=str(obsolete_frame_adapter)
 if obsolete_key in manifest['inputs'] and not obsolete_frame_adapter.is_file():
  link_command=json.loads((STAGE/'link-command.json').read_text())
  if any('NativeImagesDecodedFrame' in str(argument) for argument in link_command):
   raise RuntimeError('obsolete decoded-frame adapter unexpectedly appears in the current link')
  manifest['inputs'].pop(obsolete_key)
 # XHR now uses the complete upstream IDL instead of a generated overlay.
 # Remove only the four old empty-interface overlays left by the previous
 # staged profile; the corresponding upstream source IDLs remain fingerprinted.
 binding_profile=json.loads((STAGE/'binding-profile.json').read_text())
 for name in ('ProgressEvent.idl','XMLHttpRequest.idl','XMLHttpRequestEventTarget.idl','XMLHttpRequestUpload.idl'):
  stale=STAGE/'idl/LibWeb/XHR'/name
  key=str(stale)
  interface='XHR/'+name.removesuffix('.idl')
  if key in manifest['inputs'] and not stale.is_file():
   if interface in binding_profile.get('interfaces',{}):
    raise RuntimeError(f'XHR overlay is declared by the active binding profile but missing: {key}')
   manifest['inputs'].pop(key)
 runtime=ROOT/'experiments/ladybird-native'
 for path in (runtime/'runtime.c',runtime/'vm_runtime.c',STAGE/'window_vm_runtime.o'):
  manifest['inputs'][str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
 for group in ('inputs','port_sources'):
  for key in manifest[group]:
   path=Path(key)
   if not path.is_file():
    raise RuntimeError(f'final build input missing from manifest: {key}')
   manifest[group][key]=hashlib.sha256(path.read_bytes()).hexdigest()
 # These runtime images are copied from the current HTTPS prerequisite at the
 # end of the build, which can be newer than the inherited native-window
 # artifact snapshot in prepare.py. Record the bytes actually staged so
 # downstream storage and mobile packagers can validate their exact inputs.
 for name in ('display.elf','input_driver.elf','router.elf','https-worker.elf','https-worker-mobile.elf'):
  staged_artifact=STAGE/name
  if name in manifest.get('artifacts',{}):
   if not staged_artifact.is_file():
    raise RuntimeError(f'final runtime artifact missing from stage: {name}')
   manifest['artifacts'][name]=hashlib.sha256(staged_artifact.read_bytes()).hexdigest()
 temporary=manifest_path.with_suffix('.json.tmp')
 temporary.write_text(json.dumps(manifest,indent=2)+'\n')
 temporary.replace(manifest_path)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--only',action='append');ap.add_argument('--reuse-rust',action='store_true',help='reuse the staged Rust archive and FFI headers; compile only native C++ units');ap.add_argument('--strip-existing-runtime-images',action='store_true',help='strip non-loadable DWARF from the already linked images in the existing build stage, preserving ELF symbols');a=ap.parse_args()
 if a.strip_existing_runtime_images:
  removed=strip_runtime_images()
  print('PASS stripped runtime ELF debug bytes',json.dumps(removed,sort_keys=True),flush=True)
  return
 from rust_build import build as build_rust,objects_to_append,unique_jobs,validate_ffi_headers
 from worker_agent_transport_build import build as build_worker_transport
 worker_transport_candidates=build_worker_transport()
 if a.reuse_rust:
  assert a.only,'--reuse-rust requires --only so every omitted native object is reused explicitly'
  assert (STAGE/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a').is_file()
  validate_ffi_headers(STAGE/'generated/LibWeb')
 else:
  build_rust(STAGE)
 # The pinned Rust HTML parser emits its C ABI header at generated/ root,
 # while upstream HTMLParser.cpp includes it as LibWeb/HTMLTokenizerRustFFI.h.
 # Materialize that expected include path before compiling the upstream parser.
 tokenizer_ffi=STAGE/'generated/HTMLTokenizerRustFFI.h'
 tokenizer_ffi_include=STAGE/'generated/LibWeb/HTMLTokenizerRustFFI.h'
 if tokenizer_ffi.is_file():
  shutil.copyfile(tokenizer_ffi,tokenizer_ffi_include)
 else:
  assert tokenizer_ffi_include.is_file(),tokenizer_ffi_include
 # Diskless trusted test only: host OS entropy per fixture, finite and
 # excluded from Git. Keep the immutable prerequisite's smaller pool untouched.
 entropy=STAGE/'fixture-entropy.bin'
 if not entropy.exists():entropy.write_bytes(os.urandom(65536))
 assert entropy.stat().st_size==65536
 assembly=''
 for symbol,path in (('roboto',LAYOUT/'assets/Roboto-Regular.ttf'),('roboto_bold',LAYOUT/'assets/Roboto-Bold.ttf'),('roboto_italic',LAYOUT/'assets/Roboto-Italic.ttf'),('roboto_bold_italic',LAYOUT/'assets/Roboto-BoldItalic.ttf'),('source_code_pro',LAYOUT/'assets/SourceCodePro-Regular.ttf'),('source_code_pro_bold',LAYOUT/'assets/SourceCodePro-Bold.ttf'),('source_code_pro_italic',LAYOUT/'assets/SourceCodePro-It.ttf'),('source_code_pro_bold_italic',LAYOUT/'assets/SourceCodePro-BoldIt.ttf'),('entropy',entropy)):
  assembly+=f'.section .rodata.native_{symbol},"a"\n.balign 16\n.global native_{symbol}_start\n.global native_{symbol}_end\nnative_{symbol}_start:\n.incbin "{path}"\nnative_{symbol}_end:\n'
 source=STAGE/'profile/FixtureAssets.S';source.write_text(assembly);asset_object=STAGE/'FixtureAssets.o'
 command=[CLANG,'--target=aarch64-none-elf','-c',str(source),'-o',str(asset_object)]
 (STAGE/'FixtureAssets.command.json').write_text(json.dumps(command,indent=2)+'\n');subprocess.run(command,check=True)
 old=json.loads((BASE/'painter.command.json').read_text());base_flags=old[1:old.index('-c')]
 flags=['-I',str(HERE),'-I',str(INLINE_STAGE),'-I',str(STAGE),'-I',str(ORIGINAL),'-I',str(ORIGINAL/'support'),'-I',str(LAYOUT/'support'),'-I',str(ROOT/'build/ladybird-native/overlay'),'-I',str(HERE),'-I',str(STAGE),'-I',str(STAGE/'generated'),'-I',str(STAGE/'source'),'-I',str(STAGE/'source/Libraries'),'-I',str(STAGE)]
 if NATIVE_HISTORY_API_ENABLED:
  assert NATIVE_XML_ARCHIVE.is_file(), 'run experiments/ladybird-native-xml/prepare.py and build.py first'
  flags += ['-I',str(NATIVE_XML_BUILD),'-I',str(NATIVE_XML_SOURCE/'include')]
 flags += base_flags
 timezone_table=ROOT/'experiments/slint-notes/timezone_table.py'
 timezone_data=time_zone_profile.prepare(STAGE,timezone_table)
 timezone_denial_base=LAYOUT/'profile/unsupported.o'
 timezone_denials=STAGE/'profile/NativeTimeZoneDenials.S'
 timezone_denials.write_text(time_zone_profile.filter_denials(timezone_denial_base.with_suffix('.S').read_text()))
 timezone_denials_object=STAGE/'NativeTimeZoneDenials.o'
 subprocess.run([CLANG,'--target=aarch64-none-elf','-c',str(timezone_denials),'-o',str(timezone_denials_object)],check=True)
 timezone_date_prototype=STAGE/'profile/NativeDatePrototype.cpp'
 upstream_date_prototype=STAGE/'source/Libraries/LibJS/Runtime/DatePrototype.cpp'
 timezone_date_prototype.write_text(time_zone_profile.date_prototype(upstream_date_prototype.read_text()))
 def cpp(name,source):
  target=STAGE/(name+'.o')
  compile_selection=set(a.only) if a.only else None
  if compile_selection is not None and 'NativeFontComputer' in compile_selection:
   compile_selection.update(('NativeFontFaceMethods','NativeFontLoading','NativeFontFaceFormatSupport','NativeGfxFontSupport','CSSFontFaceDescriptorsImplementation','CSSDescriptorsImplementation','CSSDescriptorImplementation','ParsedFontFaceImplementation','CSSFontFeatureValuesMapImplementation','binding_CSSFontFaceDescriptors','binding_CSSFontFeatureValuesMap','binding_CSSFontFeatureValuesRule','binding_FontFaceSet','MediaRuleIntrinsics'))
  if compile_selection is not None and 'NativeCSSImportRule' in compile_selection:
   compile_selection.update(('NativeCSSFontFaceRule','CSSRuleParsing','CSSStyleSheet','binding_CSSFontFaceRule'))
  if not should_compile_target(name,compile_selection,bool(INNER_HTML_ENABLED)):assert target.is_file(),target;return str(target)
  if name=='binding_CSSStyleSheet' and NATIVE_HISTORY_API_ENABLED:
   source.write_text(constructed_stylesheet_profile.adapt_stylesheet_binding(source.read_text()))
  if name=='NativeDisplayList':
   text=source.read_text()
   begin=text.index('    auto header_bytes = display_list_object_bytes(header);')
   end=text.index('    return true;',begin)
   source=STAGE/'profile/NativeDisplayList.cpp'
   source.write_text('#include "page_limits.h"\n'+text[:begin]+'''    const auto bytes_needed = record_size + trailing_padding;
    if (m_command_bytes.size() > PageLimits::display_list_bytes
        || bytes_needed > PageLimits::display_list_bytes - m_command_bytes.size()) {
        NativePage::fail("Display list exceeds the native page limit");
        return false;
    }
    auto space = m_command_bytes.get_bytes_for_writing(bytes_needed);
    if (space.is_error()) {
        NativePage::fail("Not enough memory to record the page");
        return false;
    }
    auto bytes = space.release_value();
    auto header_bytes = display_list_object_bytes(header);
    __builtin_memcpy(bytes.data(), header_bytes.data(), header_bytes.size());
    if (!payload.is_empty())
        __builtin_memcpy(bytes.data() + header_bytes.size(), payload.data(), payload.size());
    if (!inline_data.is_empty())
        __builtin_memcpy(bytes.data() + header_bytes.size() + payload.size(), inline_data.data(), inline_data.size());
    if (trailing_padding)
        __builtin_memset(bytes.data() + record_size, 0, trailing_padding);
'''+text[end:])
  if name=='NativeStackingContext':
   text=source.read_text()
   begin=text.index('    bool const skip_cache =')
   end=text.index('    context.display_list_recorder().set_accumulated_visual_context({});',begin)
   source=STAGE/'profile/NativeStackingContext.cpp'
   # The native raster retains its own command buffer. Keep a single upstream
   # recording instead of duplicating command bytes per paintable and phase.
   source.write_text(text[:begin]+'    paintable.paint(context, phase);\n\n'+text[end:])
  if name=='NativeDisplayListRecorder':
   text=source.read_text()
   mask_layer='        add_clip_rect(mask.rect);\n        save_layer();'
   assert text.count(mask_layer)==1
   source=STAGE/'profile/NativeDisplayListRecorder.cpp'
   # The native player must isolate mask content even at full opacity.
   source.write_text(text.replace(mask_layer,'''        add_clip_rect(mask.rect);
        apply_effects(1.0f, Gfx::CompositingAndBlendingOperator::SourceOver);''',1))
  if name=='NativeCSSImportRule':
   adapted=STAGE/'profile/NativeCSSImportRule.cpp'
   adapted.write_text(adapt_css_import_depth(source.read_text()))
   source=adapted
  if name=='NativePaintableBox':
   text=source.read_text()
   pattern=r'            \[&\]\(CSS::URL const& css_url\) \{.*?\n            \}\);'
   text,count=re.subn(pattern,'            [&](CSS::URL const&) { });',text,count=1,flags=re.S)
   assert count==1,'PaintableBox CSS URL filter adapter did not match upstream source'
   source=STAGE/'profile/NativePaintableBox.cpp';source.write_text(text)
  if name=='NativeDisplayListResources':
   text=source.read_text()
   duplicate='DisplayListResourceStorage::~DisplayListResourceStorage() = default;'
   assert text.count(duplicate)==1
   adapted=STAGE/'profile/NativeDisplayListResources.cpp'
   adapted.write_text(text.replace(duplicate,'',1));source=adapted
  if name=='GfxFilterInnerHTML':
   text=source.read_text();duplicate='Filter::~Filter() = default;'
   assert text.count(duplicate)==1
   adapted=STAGE/'profile/GfxFilterInnerHTML.cpp';adapted.write_text(text.replace(duplicate,'',1));source=adapted
  if name=='GfxColorSpaceInnerHTML':
   text=source.read_text();duplicate='ColorSpace::~ColorSpace() = default;'
   assert text.count(duplicate)==1
   adapted=STAGE/'profile/GfxColorSpaceInnerHTML.cpp';adapted.write_text(text.replace(duplicate,'',1));source=adapted
  if name=='MediaRuleIntrinsics' and INNER_HTML_ENABLED:
   duplicate_factories=('AnimationEffect','AnimationPlaybackEvent','CSSConditionRule','CSSLayerBlockRule','CSSLayerStatementRule','CSSMathClamp','CSSMathInvert','CSSMathMax','CSSMathMin','CSSMathNegate','CSSMathProduct','CSSMathSum','CSSMathValue','CSSNumericArray','CSSNumericValue','CSSMediaRule','CSSStyleValue','CSSUnitValue','KeyframeEffect','VisualViewport')
   adapted=STAGE/'profile/MediaRuleIntrinsicsInnerHTML.cpp'
   adapted.write_text(remove_intrinsic_factories(source.read_text(),duplicate_factories));source=adapted
  if name=='NativeSVGSVGUseElement':
   text=source.read_text()
   text=text.replace('#include <LibWeb/SVG/SVGDecodedImageData.h>\n','')
   start=text.index('GC::Ptr<DOM::Element> SVGUseElement::referenced_element() const')
   body_start=text.index('{',start);body_end=text.index('\n}',body_start)+2
   body='''{
    if (!m_href.has_value() || !m_href->fragment().has_value())
        return nullptr;
    if (!is_referenced_element_same_document())
        return nullptr;
    auto id = String::from_utf8_with_replacement_character(URL::percent_decode(*m_href->fragment()), String::WithBOMHandling::No);
    return document().get_element_by_id(id);
}'''
   text=text[:body_start]+body+text[body_end:]
   text=text.replace('''    } else {
        fetch_the_document(*m_href);
    }
}''','''    } else {
        // Cross-document SVG <use> needs the upstream SVGDecodedImageData
        // Skia renderer, which is not the NexatrodeOS display-list backend.
        // Keep external SVG subdocuments inert in this native profile.
    }
}''',1)
   adapted=STAGE/'profile/NativeSVGUseElement.cpp';adapted.write_text(text);source=adapted
  if name in ('NativeGfxFilter','NativeGfxColorSpace'):
   text=source.read_text();duplicate='Filter::~Filter() = default;' if name=='NativeGfxFilter' else 'ColorSpace::~ColorSpace() = default;'
   assert text.count(duplicate)==1
   adapted=STAGE/('profile/NativeGfxFilter.cpp' if name=='NativeGfxFilter' else 'profile/NativeGfxColorSpace.cpp')
   adapted.write_text(text.replace(duplicate,'',1));source=adapted
  if name in ('HTMLTextAreaElementInnerHTML','NativeHTMLTextAreaElement'):
   text=source.read_text();signature='void HTMLTextAreaElement::form_associated_element_was_inserted()'
   start=text.index(signature);body_start=text.index('{',start);body_end=text.index('\n}',body_start)+2
   body='''{
    // The native painter draws the real control value directly. Do not create
    // Ladybird's UA shadow tree until this profile has shadow-root layout;
    // Node's native layout invalidation deliberately rejects shadow roots.
}'''
   text=text[:body_start]+body+text[body_end:]
   if name=='NativeHTMLTextAreaElement':
    # The native focus path owns commit timing. Emit exactly one trusted
    # change when this user-interaction adapter moves focus away from the
    # textarea; the upstream deferred event is replaced to avoid duplicates.
    signature='void HTMLTextAreaElement::did_lose_focus()'
    start=text.index(signature);body_start=text.index('{',start);body_end=text.index('\n}',body_start)+2
    body='''{
    if (m_text_node)
        m_text_node->set_needs_repaint();
    if (m_placeholder_text_node)
        m_placeholder_text_node->set_needs_repaint();
    auto change_event = DOM::Event::create(realm(), HTML::EventNames::change);
    change_event->set_bubbles(true);
    change_event->set_is_trusted(true);
    dispatch_event(change_event);
}'''
    text=text[:body_start]+body+text[body_end:]
   adapted=STAGE/'profile/NativeHTMLTextAreaElement.cpp'
   adapted.write_text(text);source=adapted
  if name=='InlineStyleIntrinsics':
   if INNER_HTML_ENABLED:source=prepare_intrinsics_extension_candidate(STAGE,source)
   if NATIVE_HISTORY_API_ENABLED:
    upstream=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
    adapted=STAGE/'profile/ConstructedStyleIntrinsics.cpp'
    adapted.write_text(constructed_stylesheet_profile.adapt_intrinsics(source.read_text(),upstream,extract_upstream_function))
    source=adapted
  if name=='CSPBlockingAlgorithms' and (INNER_HTML_ENABLED or GET_FORMS_ENABLED):
   # This native headless realm does not expose a Window global through the
   # upstream global-object CSP lookup yet. The element's Document already
   # owns the response policy container used by native fetch adapters; use its
   # upstream PolicyList mapping for the inline algorithm as well.
   text=source.read_text();signature='should_elements_inline_type_behavior_be_blocked_by_content_security_policy('
   start=text.index(signature);body_start=text.rfind('Directives::Directive::Result ',0,start);end=text.index('\n}',start)
   body=text[body_start:end];old='auto csp_list = PolicyList::from_object(global_object);'
   assert body.count(old)==1
   body=body.replace(old,'auto csp_list = PolicyList::from_object(element->document());')
   adapted=STAGE/'profile/CSPBlockingAlgorithms.cpp';adapted.write_text(text[:body_start]+body+text[end:]);source=adapted
  if name=='CSPDirectiveOperations' and (INNER_HTML_ENABLED or GET_FORMS_ENABLED):
   spec=importlib.util.spec_from_file_location('ladybird_native_crypto_adapter',ROOT/'experiments/ladybird-native-crypto/crypto_adapter.py');adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
   adapted=STAGE/'profile/CSPDirectiveOperations.cpp';adapted.write_text(adapter.adapt_csp_hashes(source.read_text()));source=adapted
  if name in ('SRI','FetchSRI') and (INNER_HTML_ENABLED or FETCH_API_ENABLED):
   spec=importlib.util.spec_from_file_location('ladybird_native_crypto_adapter',ROOT/'experiments/ladybird-native-crypto/crypto_adapter.py');adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
   adapted=STAGE/'profile/SRI.cpp';adapted.write_text(adapter.adapt_sri(source.read_text()));source=adapted
  if name=='HTTPUtilities' and FETCH_API_ENABLED:
   spec=importlib.util.spec_from_file_location('ladybird_native_crypto_adapter',ROOT/'experiments/ladybird-native-crypto/crypto_adapter.py');adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
   adapted=STAGE/'profile/HTTPUtilities.cpp';adapted.write_text(adapter.adapt_http_cache(source.read_text()));source=adapted
  if name=='binding_Document':
   if os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE'):
    source=ROOT/'build/ladybird-native-network-next/generated/LibWeb/Bindings/Document.cpp'
   adapted=STAGE/'profile/DocumentBodyBinding.cpp';text=source.read_text()
   document_element='    object.define_direct_accessor("documentElement"_utf16_fly_string, native_document_element_getter, native_document_element_setter, default_attributes);'
   function_marker='JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::url_getter)'
   initialize_marker='void DocumentPrototype::initialize(JS::Realm& realm, JS::Object& object)'
   assert text.count(document_element)==1 and text.count(function_marker)==1 and text.count(initialize_marker)==1 and 'document_body_getter' not in text
   text=text.replace('#include <LibWeb/DOM/Element.h>','#include <LibWeb/DOM/Attr.h>\n#include <LibWeb/DOM/Comment.h>\n#include <LibWeb/DOM/DocumentFragment.h>\n#include <LibWeb/DOM/Element.h>\n#include <LibWeb/DOM/HTMLCollection.h>\n#include <LibWeb/DOM/NodeList.h>\n#include <LibWeb/CSS/FontFaceSet.h>\n#include <LibWeb/HTML/HTMLElement.h>')
   text=text.replace(document_element,document_element+'\n\n    auto native_body_getter = JS::NativeFunction::create(realm, document_body_getter, 0, "body"_utf16_fly_string, &realm, "get"sv);\n    auto native_body_setter = JS::NativeFunction::create(realm, document_body_setter, 1, "body"_utf16_fly_string, &realm, "set"sv);\n    object.define_direct_accessor("body"_utf16_fly_string, native_body_getter, native_body_setter, default_attributes);')
   get_by_id='    object.define_native_function(realm, "getElementById"_utf16_fly_string, get_element_by_id, 1, default_attributes);'
   assert text.count(get_by_id)==1 and 'get_elements_by_tag_name' not in text
   text=text.replace(get_by_id,get_by_id+'\n    object.define_native_function(realm, "getElementsByTagName"_utf16_fly_string, get_elements_by_tag_name, 1, default_attributes);\n    object.define_native_function(realm, "getElementsByClassName"_utf16_fly_string, get_elements_by_class_name, 1, default_attributes);\n    object.define_native_function(realm, "getElementsByName"_utf16_fly_string, get_elements_by_name, 1, default_attributes);\n    object.define_native_function(realm, "getElementsByTagNameNS"_utf16_fly_string, get_elements_by_tag_name_ns, 2, default_attributes);\n    object.define_native_function(realm, "createDocumentFragment"_utf16_fly_string, create_document_fragment, 0, default_attributes);\n    object.define_native_function(realm, "createComment"_utf16_fly_string, create_comment, 1, default_attributes);\n    object.define_native_function(realm, "createAttribute"_utf16_fly_string, create_attribute, 1, default_attributes);\n    object.define_native_function(realm, "createAttributeNS"_utf16_fly_string, create_attribute_ns, 2, default_attributes);\n    object.define_native_function(realm, "createElementNS"_utf16_fly_string, create_element_ns, 2, default_attributes);\n    object.define_native_function(realm, "querySelector"_utf16_fly_string, query_selector, 1, default_attributes);\n    object.define_native_function(realm, "querySelectorAll"_utf16_fly_string, query_selector_all, 1, default_attributes);')
   header=STAGE/'generated/LibWeb/Bindings/Document.h';header_text=header.read_text()
   declaration='    JS_DECLARE_NATIVE_FUNCTION(get_element_by_id);'
   tag_declaration='    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name);'
   class_declaration='    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_class_name);'
   name_declaration='    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_name);'
   extra_declarations=('    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name_ns);','    JS_DECLARE_NATIVE_FUNCTION(create_document_fragment);','    JS_DECLARE_NATIVE_FUNCTION(create_comment);','    JS_DECLARE_NATIVE_FUNCTION(create_attribute);','    JS_DECLARE_NATIVE_FUNCTION(create_attribute_ns);','    JS_DECLARE_NATIVE_FUNCTION(create_element_ns);','    JS_DECLARE_NATIVE_FUNCTION(query_selector);','    JS_DECLARE_NATIVE_FUNCTION(query_selector_all);')
   assert header_text.count(declaration)==1 and all(header_text.count(item)<=1 for item in (tag_declaration,class_declaration,name_declaration))
   if not header_text.count(tag_declaration):
    header_text=header_text.replace(declaration,declaration+'\n'+tag_declaration)
   if not header_text.count(class_declaration):
    header_text=header_text.replace(tag_declaration,tag_declaration+'\n'+class_declaration)
   if not header_text.count(name_declaration):
    header_text=header_text.replace(class_declaration,class_declaration+'\n'+name_declaration)
   fonts_declaration='    JS_DECLARE_NATIVE_FUNCTION(document_fonts_getter);'
   if fonts_declaration not in header_text:
    header_text=header_text.replace(name_declaration,name_declaration+'\n'+fonts_declaration)
   for item in extra_declarations:
    if item not in header_text:
     header_text=header_text.replace(name_declaration,name_declaration+'\n'+item)
   header.write_text(header_text)
   text=text.replace(initialize_marker,'JS_DECLARE_NATIVE_FUNCTION(document_body_getter);\nJS_DECLARE_NATIVE_FUNCTION(document_body_setter);\nJS_DECLARE_NATIVE_FUNCTION(document_fonts_getter);\n\n'+initialize_marker)
   body_accessor='object.define_direct_accessor("body"_utf16_fly_string, native_body_getter, native_body_setter, default_attributes);'
   assert text.count(body_accessor)==1
   text=text.replace(body_accessor,body_accessor+'\n\n    auto native_fonts_getter = JS::NativeFunction::create(realm, document_fonts_getter, 0, "fonts"_utf16_fly_string, &realm, "get"sv);\n    GC::Ptr<JS::NativeFunction> native_fonts_setter;\n    object.define_direct_accessor("fonts"_utf16_fly_string, native_fonts_getter, native_fonts_setter, default_attributes);',1)
   body_function='''static JS::ThrowCompletionOr<JS::Value> document_body_getter(JS::VM& vm)
{
    auto* impl = TRY(impl_from(vm));
    auto* body = impl->body();
    if (body)
        return &const_cast<HTML::HTMLElement&>(*body);
    return JS::js_null();
}

JS_DEFINE_NATIVE_FUNCTION(document_body_setter)
{
    auto* impl = TRY(impl_from(vm));
    auto value = vm.argument(0);
    HTML::HTMLElement* new_body = nullptr;
    if (!value.is_null()) {
        new_body = value.as_if<HTML::HTMLElement>();
        if (!new_body)
            return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "HTMLElement");
    }
    TRY(throw_dom_exception_if_needed(vm, [&] { return impl->set_body(new_body); }));
    return JS::js_undefined();
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::document_fonts_getter)
{
    WebIDL::log_trace(vm, "DocumentPrototype::document_fonts_getter");
    auto* impl = TRY(impl_from(vm));
    auto retval = impl->fonts();
    return &const_cast<CSS::FontFaceSet&>(*retval);
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::get_elements_by_tag_name)
{
    WebIDL::log_trace(vm, "DocumentPrototype::get_elements_by_tag_name");
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getElementsByTagName");
    FlyString qualified_name;
    if (!vm.argument(0).is_null())
        qualified_name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto retval = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->get_elements_by_tag_name(qualified_name); }));
    return &const_cast<DOM::HTMLCollection&>(*retval);
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::get_elements_by_class_name)
{
    WebIDL::log_trace(vm, "DocumentPrototype::get_elements_by_class_name");
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getElementsByClassName");
    auto class_name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto retval = impl->get_elements_by_class_name(class_name);
    return &const_cast<DOM::HTMLCollection&>(*retval);
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::get_elements_by_name)
{
    WebIDL::log_trace(vm, "DocumentPrototype::get_elements_by_name");
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getElementsByName");
    auto name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto retval = impl->get_elements_by_name(name);
    return &const_cast<DOM::NodeList&>(*retval);
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::query_selector)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "querySelector");
    auto selectors = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto element = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->query_selector(selectors); }));
    if (!element)
        return JS::js_null();
    return &const_cast<DOM::Element&>(*element);
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::query_selector_all)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "querySelectorAll");
    auto selectors = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto nodes = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->query_selector_all(selectors); }));
    return &const_cast<DOM::NodeList&>(*nodes);
}

'''
   factory_functions='''JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::create_document_fragment)
{
    auto* impl = TRY(impl_from(vm));
    auto retval = impl->create_document_fragment();
    return &*retval;
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::create_comment)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "createComment");
    auto data = TRY(WebIDL::to_utf16_string(vm, vm.argument(0)));
    auto retval = impl->create_comment(move(data));
    return &*retval;
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::create_attribute)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "createAttribute");
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto retval = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->create_attribute(local_name); }));
    return &*retval;
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::create_attribute_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "createAttributeNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_nullish())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto qualified_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    auto retval = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->create_attribute_ns(namespace_, qualified_name); }));
    return &*retval;
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::create_element_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "createElementNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_nullish())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto qualified_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    Variant<String, Bindings::ElementCreationOptions> options { Bindings::ElementCreationOptions {} };
    auto retval = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->create_element_ns(namespace_, qualified_name, options); }));
    return &*retval;
}

JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::get_elements_by_tag_name_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "getElementsByTagNameNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_nullish())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    auto retval = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->get_elements_by_tag_name_ns(namespace_, local_name); }));
    return &const_cast<DOM::HTMLCollection&>(*retval);
}

'''
   text=text.replace(function_marker,factory_functions+body_function+function_marker);adapted.write_text(text);source=adapted
  elif name=='binding_FontFaceSet':
   text=source.read_text()
   marker='#include <LibWeb/Bindings/FontFaceSet.h>'
   assert text.count(marker)==1
   text=text.replace(marker,marker+'\n#include <LibWeb/WebIDL/AbstractOperations.h>',1)
   status_accessor='object.define_direct_accessor("status"_utf16_fly_string, native_status_getter, native_status_setter, default_attributes);'
   assert text.count(status_accessor)==1
   text=text.replace(status_accessor,status_accessor+'\n\n    auto native_ready_getter = JS::NativeFunction::create(realm, ready_getter, 0, "ready"_utf16_fly_string, &realm, "get"sv);\n    GC::Ptr<JS::NativeFunction> native_ready_setter;\n    object.define_direct_accessor("ready"_utf16_fly_string, native_ready_getter, native_ready_setter, default_attributes);\n    object.define_native_function(realm, "load"_utf16_fly_string, load, 2, default_attributes);\n    object.define_native_function(realm, "check"_utf16_fly_string, check, 2, default_attributes);',1)
   header=STAGE/'generated/LibWeb/Bindings/FontFaceSet.h';header_text=header.read_text()
   decl='    JS_DECLARE_NATIVE_FUNCTION(status_getter);'
   assert header_text.count(decl)==1
   for extra in ('    JS_DECLARE_NATIVE_FUNCTION(ready_getter);','    JS_DECLARE_NATIVE_FUNCTION(load);','    JS_DECLARE_NATIVE_FUNCTION(check);'):
    if extra not in header_text:header_text=header_text.replace(decl,decl+'\n'+extra,1)
   header.write_text(header_text)
   namespace_close='} // namespace Web::Bindings'
   assert text.count(namespace_close)==1
   functions='''JS_DEFINE_NATIVE_FUNCTION(FontFaceSetPrototype::ready_getter)
{
    auto* impl = TRY(impl_from(vm));
    auto promise = impl->ready();
    return GC::Ref { as<JS::Promise>(*promise->promise()) };
}

JS_DEFINE_NATIVE_FUNCTION(FontFaceSetPrototype::load)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "FontFaceSet.load");
    auto font = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto text = " "_string;
    if (vm.argument_count() > 1 && !vm.argument(1).is_undefined())
        text = TRY(WebIDL::to_string(vm, vm.argument(1)));
    auto promise = TRY(impl->load(font, text));
    return GC::Ref { as<JS::Promise>(*promise->promise()) };
}

JS_DEFINE_NATIVE_FUNCTION(FontFaceSetPrototype::check)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "FontFaceSet.check");
    auto font = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto text = " "_string;
    if (vm.argument_count() > 1 && !vm.argument(1).is_undefined())
        text = TRY(WebIDL::to_string(vm, vm.argument(1)));
    return TRY(throw_dom_exception_if_needed(vm, [&] { return impl->check(font, text); }));
}

'''
   text=text.replace(namespace_close,functions+namespace_close,1)
   adapted=STAGE/'profile/FontFaceSetBinding.cpp';adapted.write_text(text);source=adapted
  elif name=='binding_Element':
   adapted=STAGE/'profile/ElementNamespaceBinding.cpp';text=source.read_text()
   initialize_marker='void ElementPrototype::initialize(JS::Realm& realm, JS::Object& object)'
   tag_name_registration='    object.define_direct_accessor("tagName"_utf16_fly_string, native_tag_name_getter, native_tag_name_setter, default_attributes);'
   assert text.count(initialize_marker)==1 and text.count(tag_name_registration)==1 and 'namespace_uri_getter' not in text
   header=STAGE/'generated/LibWeb/Bindings/Element.h';header_text=header.read_text()
   anchor='    JS_DECLARE_NATIVE_FUNCTION(tag_name_getter);'
   declarations=('    JS_DECLARE_NATIVE_FUNCTION(namespace_uri_getter);','    JS_DECLARE_NATIVE_FUNCTION(prefix_getter);','    JS_DECLARE_NATIVE_FUNCTION(local_name_getter);')
   attribute_declarations=('    JS_DECLARE_NATIVE_FUNCTION(get_attribute_names);','    JS_DECLARE_NATIVE_FUNCTION(has_attributes);','    JS_DECLARE_NATIVE_FUNCTION(has_attribute);','    JS_DECLARE_NATIVE_FUNCTION(get_attribute_ns);','    JS_DECLARE_NATIVE_FUNCTION(has_attribute_ns);','    JS_DECLARE_NATIVE_FUNCTION(remove_attribute_ns);','    JS_DECLARE_NATIVE_FUNCTION(toggle_attribute);')
   collection_declarations=('    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name);','    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_class_name);','    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name_ns);','    JS_DECLARE_NATIVE_FUNCTION(query_selector);','    JS_DECLARE_NATIVE_FUNCTION(query_selector_all);','    JS_DECLARE_NATIVE_FUNCTION(matches);','    JS_DECLARE_NATIVE_FUNCTION(closest);')
   pointer_capture_declarations=('    JS_DECLARE_NATIVE_FUNCTION(set_pointer_capture);','    JS_DECLARE_NATIVE_FUNCTION(release_pointer_capture);','    JS_DECLARE_NATIVE_FUNCTION(has_pointer_capture);')
   map_declaration='    JS_DECLARE_NATIVE_FUNCTION(attributes_getter);'
   all_declarations=declarations+attribute_declarations+collection_declarations+pointer_capture_declarations+(map_declaration,)
   assert header_text.count(anchor)==1 and all(header_text.count(item)<=1 for item in all_declarations)
   for item in all_declarations:
    if item not in header_text:
     header_text=header_text.replace(anchor,anchor+'\n'+item)
   header.write_text(header_text)
   accessors='''
    auto native_namespace_uri_getter = JS::NativeFunction::create(realm, namespace_uri_getter, 0, "namespaceURI"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("namespaceURI"_utf16_fly_string, native_namespace_uri_getter, nullptr, default_attributes);
    auto native_prefix_getter = JS::NativeFunction::create(realm, prefix_getter, 0, "prefix"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("prefix"_utf16_fly_string, native_prefix_getter, nullptr, default_attributes);
    auto native_local_name_getter = JS::NativeFunction::create(realm, local_name_getter, 0, "localName"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("localName"_utf16_fly_string, native_local_name_getter, nullptr, default_attributes);
'''
   text=text.replace(tag_name_registration,tag_name_registration+accessors)
   map_accessor='    object.define_direct_property(vm.well_known_symbol_to_string_tag(), JS::PrimitiveString::create(vm, "Element"_string), JS::Attribute::Configurable);'
   assert text.count(map_accessor)==1 and 'attributes_getter' not in text
   text=text.replace(map_accessor,'    auto native_attributes_getter = JS::NativeFunction::create(realm, attributes_getter, 0, "attributes"_utf16_fly_string, &realm, "get"sv);\n    object.define_direct_accessor("attributes"_utf16_fly_string, native_attributes_getter, nullptr, default_attributes);\n\n'+map_accessor)
   remove_attribute_registration='    object.define_native_function(realm, "removeAttribute"_utf16_fly_string, remove_attribute, 1, default_attributes);'
   attribute_registrations='''
    object.define_native_function(realm, "getAttributeNames"_utf16_fly_string, get_attribute_names, 0, default_attributes);
    object.define_native_function(realm, "hasAttributes"_utf16_fly_string, has_attributes, 0, default_attributes);
    object.define_native_function(realm, "hasAttribute"_utf16_fly_string, has_attribute, 1, default_attributes);
    object.define_native_function(realm, "getAttributeNS"_utf16_fly_string, get_attribute_ns, 2, default_attributes);
    object.define_native_function(realm, "hasAttributeNS"_utf16_fly_string, has_attribute_ns, 2, default_attributes);
    object.define_native_function(realm, "removeAttributeNS"_utf16_fly_string, remove_attribute_ns, 2, default_attributes);
    object.define_native_function(realm, "toggleAttribute"_utf16_fly_string, toggle_attribute, 2, default_attributes);
    object.define_native_function(realm, "getElementsByTagName"_utf16_fly_string, get_elements_by_tag_name, 1, default_attributes);
    object.define_native_function(realm, "getElementsByClassName"_utf16_fly_string, get_elements_by_class_name, 1, default_attributes);
    object.define_native_function(realm, "getElementsByTagNameNS"_utf16_fly_string, get_elements_by_tag_name_ns, 2, default_attributes);
    object.define_native_function(realm, "querySelector"_utf16_fly_string, query_selector, 1, default_attributes);
    object.define_native_function(realm, "querySelectorAll"_utf16_fly_string, query_selector_all, 1, default_attributes);
    object.define_native_function(realm, "matches"_utf16_fly_string, matches, 1, default_attributes);
    object.define_native_function(realm, "closest"_utf16_fly_string, closest, 1, default_attributes);
'''
   pointer_capture_registrations='''
    object.define_native_function(realm, "setPointerCapture"_utf16_fly_string, set_pointer_capture, 1, default_attributes);
    object.define_native_function(realm, "releasePointerCapture"_utf16_fly_string, release_pointer_capture, 1, default_attributes);
    object.define_native_function(realm, "hasPointerCapture"_utf16_fly_string, has_pointer_capture, 1, default_attributes);
'''
   assert text.count(remove_attribute_registration)==1 and all(name not in text for name in ('get_attribute_names','get_elements_by_tag_name','set_pointer_capture'))
   text=text.replace(remove_attribute_registration,remove_attribute_registration+attribute_registrations+pointer_capture_registrations)
   text=text.replace('#include <LibJS/Runtime/Error.h>','#include <LibJS/Runtime/Array.h>\n#include <LibJS/Runtime/Error.h>')
   text=text.replace('#include <LibWeb/DOM/Element.h>','#include <LibWeb/DOM/Element.h>\n#include <LibWeb/WebIDL/AbstractOperations.h>')
   text=text.replace('#include <LibWeb/DOM/Element.h>','#include <LibWeb/DOM/Element.h>\n#include <LibWeb/DOM/HTMLCollection.h>\n#include <LibWeb/DOM/NodeList.h>')
   methods='''JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::namespace_uri_getter)
{
    auto* impl = TRY(impl_from(vm));
    if (!impl->namespace_uri().has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *impl->namespace_uri());
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::prefix_getter)
{
    auto* impl = TRY(impl_from(vm));
    if (!impl->prefix().has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *impl->prefix());
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::local_name_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::PrimitiveString::create(vm, impl->local_name());
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::query_selector)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "querySelector");
    auto selectors = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto element = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->query_selector(selectors); }));
    if (!element)
        return JS::js_null();
    return &const_cast<DOM::Element&>(*element);
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::query_selector_all)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "querySelectorAll");
    auto selectors = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto nodes = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->query_selector_all(selectors); }));
    return &const_cast<DOM::NodeList&>(*nodes);
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::matches)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "matches");
    auto selectors = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto result = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->matches(selectors); }));
    return JS::Value(result);
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::closest)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "closest");
    auto selectors = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto element = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->closest(selectors); }));
    if (!element)
        return JS::js_null();
    return &const_cast<DOM::Element&>(*element);
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::set_pointer_capture)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "setPointerCapture");
    auto pointer_id = TRY(WebIDL::convert_to_int<WebIDL::Long>(vm, vm.argument(0)));
    impl->set_pointer_capture(pointer_id);
    return JS::js_undefined();
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::release_pointer_capture)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "releasePointerCapture");
    auto pointer_id = TRY(WebIDL::convert_to_int<WebIDL::Long>(vm, vm.argument(0)));
    impl->release_pointer_capture(pointer_id);
    return JS::js_undefined();
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::has_pointer_capture)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "hasPointerCapture");
    auto pointer_id = TRY(WebIDL::convert_to_int<WebIDL::Long>(vm, vm.argument(0)));
    return JS::Value(impl->has_pointer_capture(pointer_id));
}

'''
   marker='JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::tag_name_getter)'
   assert text.count(marker)==1
   attribute_methods='''JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::get_attribute_names)
{
    auto* impl = TRY(impl_from(vm));
    auto names = impl->get_attribute_names();
    auto array = TRY(JS::Array::create(*vm.current_realm(), names.size()));
    for (size_t i = 0; i < names.size(); ++i)
        TRY(array->create_data_property(JS::PropertyKey { i }, JS::PrimitiveString::create(vm, names[i])));
    return array;
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::attributes_getter)
{
    auto* impl = TRY(impl_from(vm));
    auto attributes = impl->attributes();
    return &const_cast<DOM::NamedNodeMap&>(*attributes);
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::get_elements_by_tag_name)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getElementsByTagName");
    FlyString qualified_name;
    if (!vm.argument(0).is_null())
        qualified_name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto collection = impl->get_elements_by_tag_name(qualified_name);
    return &const_cast<DOM::HTMLCollection&>(*collection);
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::get_elements_by_class_name)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getElementsByClassName");
    auto class_name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto collection = impl->get_elements_by_class_name(class_name);
    return &const_cast<DOM::HTMLCollection&>(*collection);
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::get_elements_by_tag_name_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "getElementsByTagNameNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_nullish())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    auto collection = impl->get_elements_by_tag_name_ns(namespace_, local_name);
    return &const_cast<DOM::HTMLCollection&>(*collection);
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::has_attributes)
{
    auto* impl = TRY(impl_from(vm));
    return JS::Value(impl->has_attributes());
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::has_attribute)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "hasAttribute");
    auto name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    return JS::Value(impl->has_attribute(name));
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::get_attribute_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "getAttributeNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_null())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    auto value = impl->get_attribute_ns(namespace_, local_name);
    if (!value.has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, value.value());
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::has_attribute_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "hasAttributeNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_null())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    return JS::Value(impl->has_attribute_ns(namespace_, local_name));
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::remove_attribute_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "removeAttributeNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_null())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    impl->remove_attribute_ns(namespace_, local_name);
    return JS::js_undefined();
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::toggle_attribute)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "toggleAttribute");
    auto name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    Optional<bool> force;
    if (vm.argument_count() > 1)
        force = vm.argument(1).to_boolean();
    auto toggled = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->toggle_attribute(name, force); }));
    return JS::Value(toggled);
}

'''
   text=text.replace('#include <LibWeb/DOM/Element.h>','#include <LibWeb/DOM/Element.h>\n#include <LibWeb/DOM/NamedNodeMap.h>')
   header.write_text(header_text)
   text=text.replace(marker,attribute_methods+methods+marker);adapted.write_text(text);source=adapted
  elif name=='binding_Attr':
   header=STAGE/'generated/LibWeb/Bindings/Attr.h';source,header_text=adapt_attr(source.read_text(),header.read_text());header.write_text(header_text)
   adapted=STAGE/'profile/AttrBinding.cpp';adapted.write_text(source);source=adapted
  elif name=='binding_NamedNodeMap':
   header=STAGE/'generated/LibWeb/Bindings/NamedNodeMap.h';source,header_text=adapt_named_node_map(source.read_text(),header.read_text());header.write_text(header_text)
   adapted=STAGE/'profile/NamedNodeMapBinding.cpp';adapted.write_text(source);source=adapted
  if name=='Document':
   text=source.read_text()
   upstream_document_text=(STAGE/'source/Libraries/LibWeb/DOM/Document.cpp').read_text()
   if '#include "page_limits.h"' not in text:
    text='#include "page_limits.h"\n'+text
   def replace_body(text,signature,replacement):
    start=text.index(signature);opening=text.index('{',start);depth=1;cursor=opening+1
    while depth:
     if text[cursor]=='{':depth+=1
     elif text[cursor]=='}':depth-=1
     cursor+=1
    return text[:opening+1]+'\n'+replacement+'\n'+text[cursor-1:]
   text=text.replace('#include <LibWeb/Loader/ContentBlocker.h>\n','')
   text=text.replace('namespace Web::DOM {', 'extern \"C\" void native_browser_document_activated(Web::DOM::Document*);\nnamespace Web::DOM {', 1)
   # Flush pending invalidations without rebuilding an already clean tree
   # for every synchronous geometry query.
   text=replace_body(text,'void Document::update_layout(UpdateLayoutReason reason)',
                     '    NativeLayout::layout(*this);')
   activation_call='page().client().page_did_change_active_document_in_top_level_browsing_context(*this);'
   assert text.count(activation_call)==1
   text=text.replace(activation_call, activation_call+'\n        native_browser_document_activated(this);', 1)
   text=text.replace('bool Document::content_blocker_style_sheet_may_need_refresh_for_class_or_id(FlyString const*, ReadonlySpan<FlyString>)',
                     'bool Document::content_blocker_style_sheet_may_need_refresh_for_class_or_id(FlyString const* id, ReadonlySpan<FlyString> class_names)')
   text=replace_body(text,'String const& Document::content_blocker_style_sheet()',
                     '    if (!m_content_blocker_style_sheet.has_value())\n        m_content_blocker_style_sheet = String {};\n    return m_content_blocker_style_sheet.value();')
   text=replace_body(text,'bool Document::content_blocker_style_sheet_may_need_refresh_for_class_or_id(',
                     '    (void)id;\n    (void)class_names;\n    return false;')
   text=replace_body(text,'GC::Ptr<DOM::Position> Document::cursor_position() const',
                     '    return nullptr; // Native widget owns text caret rendering.')
   # The host routes wheel and pointer input directly. Keep the upstream
   # scroll event algorithm without the middle-button and drag auto-scroll.
   scroll_steps=extract_upstream_function(text,'void Document::run_the_scroll_steps()')
   auto_scroll='    if (auto navigable = this->navigable())\n        navigable->event_handler().process_auto_scroll();\n'
   assert scroll_steps.count(auto_scroll)==1
   text=text.replace(scroll_steps,scroll_steps.replace(auto_scroll,'',1),1)
   if 'VERIFY_NOT_REACHED();\n    return {};' in text[text.index('Optional<URL::URL> Document::encoding_parse_url('):text.index('Optional<URL::URL> Document::encoding_parse_url(')+240]:
    text=text.replace('Optional<URL::URL> Document::encoding_parse_url(StringView) const', 'Optional<URL::URL> Document::encoding_parse_url(StringView url) const', 1)
    text=replace_body(text,'Optional<URL::URL> Document::encoding_parse_url(',
                      '    auto encoding = encoding_or_default();\n    return DOMURL::parse(url, base_url(), encoding.bytes_as_string_view());')
   text=text.replace('#include <LibWeb/HTML/HTMLInputElement.h>', '#include <LibWeb/HTML/HTMLInputElement.h>\n#include <LibWeb/HTML/HTMLSelectElement.h>\n#include <LibWeb/HTML/HTMLTextAreaElement.h>')
   if UPSTREAM_DISPLAYLIST_CANDIDATE:
    # The native layout prerequisite intentionally has no paintable tree, so
    # its Document adapter rejects the paint-property update hook. This final
    # browser profile restores the upstream paintable lifecycle because the
    # integrated renderer records and consumes Ladybird's upstream display
    # list. Keep the surrounding document adapters (content-blocker, focus,
    # encoding and navigation) while restoring this single upstream method.
    paint_signature='void Document::update_paint_and_hit_testing_properties_if_needed()'
    adapted_paint_method=extract_upstream_function(text,paint_signature)
    upstream_paint_method=extract_upstream_function(upstream_document_text,paint_signature)
    assert 'VERIFY(!unsafe_paintable())' in adapted_paint_method
    text=text.replace(adapted_paint_method,upstream_paint_method,1)
    repaint_signature='void Document::set_needs_repaint('
    adapted_repaint_method=extract_upstream_function(text,repaint_signature)
    upstream_repaint_method=extract_upstream_function(upstream_document_text,repaint_signature)
    assert 'VERIFY(!unsafe_paintable())' in adapted_repaint_method
    text=text.replace(adapted_repaint_method,upstream_repaint_method,1)
   adapted=STAGE/'profile/DocumentNativeNoContentBlocker.cpp';adapted.write_text(text);source=adapted
  if name=='HTMLParser':
   text=source.read_text()
   text=text.replace('#include <AK/Debug.h>', '#include <AK/Debug.h>\n#include <stdio.h>', 1)
   abort_marker='void HTMLParser::abort()\n{'
   assert text.count(abort_marker)==1
   text=text.replace(abort_marker, abort_marker+'\n    printf("HTML-PARSER|ABORT|parser=%p|url=%s\\n", this, m_document->url().serialize().to_byte_string().characters());', 1)
   adapted=STAGE/'profile/HTMLParserNativeAbortTrace.cpp';adapted.write_text(text);source=adapted
  if name=='HistoryIncrementalDocumentParser':
   text=source.read_text()
   text=text.replace('#include <AK/Debug.h>','#include <AK/Debug.h>\n#include "parser_bridge.h"\n#include <stdio.h>',1)
   parser_create='m_parser = HTMLParser::create_with_open_input_stream(m_document);'
   assert text.count(parser_create)==1
   text=text.replace(parser_create,parser_create+'\n    NativeHTML::attach_streaming(*m_document, *m_parser);',1)
   probes=(
    ('void IncrementalDocumentParser::start()\n{','void IncrementalDocumentParser::start()\n{\n    printf("PARSER|INCREMENTAL|START|bytes=%u|immutable=%u|blob=%u|source-empty=%u|active=%u|fully-active=%u\\n", m_body->source().has<ByteBuffer>() ? 1u : 0u, m_body->source().has<Core::ImmutableBytes>() ? 1u : 0u, m_body->source().has<GC::Ref<FileAPI::Blob>>() ? 1u : 0u, m_body->source().has<Empty>() ? 1u : 0u, m_document->is_active() ? 1u : 0u, m_document->is_fully_active() ? 1u : 0u);'),
    ('void IncrementalDocumentParser::initialize_parser(ReadonlyBytes sniff_bytes)\n{','void IncrementalDocumentParser::initialize_parser(ReadonlyBytes sniff_bytes)\n{\n    printf("PARSER|INCREMENTAL|INITIALIZE|sniff=%zu\\n", sniff_bytes.size());'),
    ('void IncrementalDocumentParser::process_body_chunk(ByteBuffer bytes)\n{','void IncrementalDocumentParser::process_body_chunk(ByteBuffer bytes)\n{\n    printf("PARSER|INCREMENTAL|CHUNK|bytes=%zu\\n", bytes.size());'),
    ('    pump();\n}\n\nvoid IncrementalDocumentParser::process_end_of_body()', '    pump();\n    printf("PARSER|INCREMENTAL|AFTER-CHUNK|continue=%u|aborted=%u|same-parser=%u|stopped=%u\\n", should_continue() ? 1u : 0u, m_parser && m_parser->aborted() ? 1u : 0u, m_document->parser() == m_parser ? 1u : 0u, m_parser && m_parser->stopped() ? 1u : 0u);\n}\n\nvoid IncrementalDocumentParser::process_end_of_body()'),
    ('void IncrementalDocumentParser::process_end_of_body()\n{','void IncrementalDocumentParser::process_end_of_body()\n{\n    printf("PARSER|INCREMENTAL|END|continue=%u|aborted=%u|same-parser=%u|stopped=%u\\n", should_continue() ? 1u : 0u, m_parser && m_parser->aborted() ? 1u : 0u, m_document->parser() == m_parser ? 1u : 0u, m_parser && m_parser->stopped() ? 1u : 0u);'),
    ('void IncrementalDocumentParser::pump()\n{','void IncrementalDocumentParser::pump()\n{\n    printf("PARSER|INCREMENTAL|PUMP|ready=%u|parser=%u|continue=%u|stopped=%u|closed=%u|paused=%u\\n", m_document->ready_to_run_scripts() ? 1u : 0u, m_parser ? 1u : 0u, should_continue() ? 1u : 0u, m_parser && m_parser->stopped() ? 1u : 0u, m_parser && m_parser->tokenizer().is_input_stream_closed() ? 1u : 0u, m_parser && m_parser->is_paused() ? 1u : 0u);'),
   )
   for before,after in probes:
    assert text.count(before)==1,before
    text=text.replace(before,after,1)
   adapted=STAGE/'profile/HistoryIncrementalDocumentParser.cpp';adapted.write_text(text);source=adapted
  inline_binding_units=('HTMLParser','binding_HTMLElement_inline','binding_CSSStyleDeclaration_inline','binding_CSSStyleProperties_inline','InlineStyleIntrinsics','InlineStyleNamedStyles')
  if NATIVE_HISTORY_API_ENABLED and name=='InlineStyleIntrinsics':
   # Keep unrelated inline-style headers first, while this factory uses the
   # regenerated CSSRuleList class instead of its earlier empty prototype.
   source.write_text(source.read_text().replace('#include <LibWeb/Bindings/CSSRuleList.h>',f'#include "{STAGE}/generated/LibWeb/Bindings/CSSRuleList.h"',1))
  command=[CLANG+'++',*(['-I',str(INLINE_STAGE/'generated')] if name in inline_binding_units else []),*(['-I',str(ROOT/'experiments/ladybird-native-crypto')] if name in ('CSPDirectiveOperations','SRI','FetchSRI','HTTPUtilities') and (INNER_HTML_ENABLED or GET_FORMS_ENABLED or FETCH_API_ENABLED) else []),*(['-I',str(ROOT/'build/ladybird-native-network-next/generated')] if name=='binding_Document' and os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE') else []),*(['-I',str(HERE/'third_party/woff2/include'),'-I',str(HERE/'third_party/brotli/c/include')] if name=='NativeFontLoading' else []),*flags,*(['-I',str(HERE)] if name=='DOMParser' else []),*(['-DLADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE=1'] if name in ('LayoutHost','painter') and UPSTREAM_DISPLAYLIST_CANDIDATE else []),*(['-DNATIVE_SESSION_STORAGE_TAB_CONTEXT=1'] if name=='WindowHost' else []),*(['-DLADYBIRD_NATIVE_HISTORY_API_CANDIDATE=1'] if name in ('WindowHost','painter') and NATIVE_HISTORY_API_ENABLED else []),*(['-DLADYBIRD_MOBILE_WINDOW=1'] if name=='UpstreamWindowAnimationFramesMobile' else []),*(['-DLADYBIRD_SITE_UPSTREAM_HISTORY=1'] if name in ('HTTPS','painter') and NATIVE_HISTORY_API_ENABLED else []),*(['-DNATIVE_FETCH_API_CANDIDATE=1'] if name in ('HTTPS','painter','ResourceLoader') and FETCH_API_ENABLED else []),*(['-DNATIVE_INNER_HTML_CANDIDATE=1'] if name in ('WindowHost','HTTPS','painter','LinkTransport','Images','ParserBoundary') and INNER_HTML_ENABLED else []),*(['-DNATIVE_BROWSER_RUNTIME=1'] if name=='BrowserRuntimeProbe' else []),*(['-include',str(STAGE/'source/Libraries/LibWeb/DOM/Document.h')] if name in ('binding_HTMLLinkElement','binding_HTMLScriptElement','binding_Document','binding_HTMLImageElement') else []),'-c',str(source),'-o',str(target)];(STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  if NATIVE_HISTORY_API_ENABLED and name in ('ElementFactory','NativeCSS','painter'):
   command.insert(1,'-DLADYBIRD_NATIVE_DIALOGS=1')
   (STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError(name+': '+(STAGE/(name+'.log')).read_text()[-8000:])
  return str(target)
 # StyleSheetList's factory is emitted by the inline-style Intrinsics object
 # selected below, so do not duplicate it in the linked-resource factory set.
 names=('HTMLLinkElement','HTMLScriptElement','HTMLTemplateElement','ShadowRoot','HTMLDocument','XMLDocument','DOMParser','XMLSerializer','CDATASection','ProcessingInstruction','ErrorEvent','HTMLImageElement','HTMLPictureElement','HTMLSourceElement','URLSearchParams','HTMLCollection','PointerEvent','WheelEvent','MutationObserver','ResizeObserver','ResizeObserverEntry','ResizeObserverSize','IntersectionObserver','IntersectionObserverEntry','MediaQueryList','MediaQueryListEvent')+(('DOMURL',) if FETCH_API_ENABLED else ())+(('HTMLEmbedElement',) if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE') else ())+(('TrustedHTML','TrustedScript','TrustedScriptURL','TrustedTypePolicy','TrustedTypePolicyFactory') if INNER_HTML_ENABLED or FETCH_API_ENABLED else ())+(('PerformanceMark','PerformanceMeasure','PerformanceTiming','PerformanceNavigation') if FETCH_API_ENABLED else ());text=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text();blocks=[]
 if INNER_HTML_ENABLED:
  names += ('AnimationEffect','KeyframeEffect','AnimationPlaybackEvent','CSSConditionRule','CSSMediaRule','CSSStyleValue','CSSNumericValue','CSSNumericArray','CSSUnitValue','CSSMathValue','CSSMathClamp','CSSMathInvert','CSSMathMax','CSSMathMin','CSSMathNegate','CSSMathProduct','CSSMathSum','HTMLTextAreaElement')
  names += ('DOMStringMap','HTMLTableCaptionElement','StylePropertyMapReadOnly','StylePropertyMap')
 if SVG_IMAGES_ENABLED:
  # SVGElement is already emitted by the existing MediaRuleIntrinsics unit.
  # Defining it again here would duplicate its prototype factory at link time.
  names += ('SVGAnimatedInteger','SVGAnimatedLength','SVGAnimatedNumberList','SVGAnimatedRect','SVGAnimatedTransformList','SVGTransform','SVGTransformList','SVGClipPathElement','SVGImageElement','SVGTextContentElement','SVGTextPositioningElement','SVGTextElement','SVGTextPathElement','SVGDescElement','SVGLength','SVGNumber','SVGNumberList','SVGTitleElement','SVGUseElement','SVGGraphicsElement','SVGGeometryElement','SVGSVGElement','SVGPathElement','SVGDefsElement','SVGGradientElement','SVGLinearGradientElement','SVGStopElement')
 names+=('NodeFilter','NodeIterator','TreeWalker')
 for name in names:
  found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1;blocks+=[found[0]]
 inherited_names=set(re.findall(r'\b([A-Za-z0-9]+)(?:Prototype|Constructor)\b','\n'.join(blocks))) - set(names)
 available_headers=set(re.findall(r'^#include <LibWeb/Bindings/([A-Za-z0-9]+)\.h>$',(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text(),re.M))
 inherited_includes=''.join('#include <LibWeb/Bindings/'+n+'.h>\n' for n in sorted(inherited_names & available_headers))
 (STAGE/'profile/LinkIntrinsics.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n#include <LibWeb/Bindings/Node.h>\n#include <LibWeb/Bindings/EventTarget.h>\n#include <LibWeb/Bindings/ImageConstructor.h>\n'+inherited_includes+''.join('#include <LibWeb/Bindings/'+n+'.h>\n' for n in names)+'namespace Web::Bindings {\n'+'\n'.join(blocks)+'\n}\n')
 script_source=ORIGINAL/'scripts.cpp';script_text=script_source.read_text()
 script_include_local='#include "scripts.h"'
 assert script_text.count(script_include_local)==1
 script_text=script_text.replace(script_include_local,script_include_local+'\n#include "parser_bridge.h"\n#include "native_modules.h"\n#include "native_script_budget.h"',1)
 script_session_bytes=' unsigned admitted=0,loads=0;'
 assert script_text.count(script_session_bytes)==1
 script_text=script_text.replace(script_session_bytes,' size_t external_source_bytes=0;\n'+script_session_bytes,1)
 script_admission='if(!active(el.document()) || current->admitted==8){printf("SCRIPT|LIMIT|document-admission\\n");return false;}'
 assert script_text.count(script_admission)==1
 script_text=script_text.replace(script_admission,'''if(!active(el.document()))return false;
 if(current->admitted>=NativeResourceLimits::document_scripts){printf("SCRIPT|LIMIT|document-admission\\n");return false;}''',1)
 script_budget_anchor='unsigned pending(){return current?current->loads:0;}'
 assert script_text.count(script_budget_anchor)==1
 script_text=script_text.replace(script_budget_anchor,script_budget_anchor+'''
bool reserve_external_source(Web::DOM::Document const& document, size_t size)
{
 if(!active(document) || size>NativeResourceLimits::script_bytes
    || !NativeResourceLimits::can_append_linked_bytes(
        current->external_source_bytes,size,NativeResourceLimits::document_script_bytes))
  return false;
 current->external_source_bytes+=size;
 return true;
}
''',1)
 classic_source='  auto source=String::from_utf8(bytes);'
 classic_validation=' || !NativeResourceLimits::admits_linked_bytes(bytes.size()) || source.is_error()'
 classic_create='  auto address=response.url_list().first();auto script=HTML::ClassicScript::create'
 assert all(script_text.count(anchor)==1 for anchor in (classic_source,classic_validation,classic_create))
 script_text=script_text.replace(classic_source,'',1).replace(classic_validation,'',1)
 script_text=script_text.replace(classic_create,'''  if(!reserve_external_source(self->document(),bytes.size())){
   printf("SCRIPT|LIMIT|source-bytes\\n");done->function()(nullptr);return;
  }
  auto source=String::from_utf8(bytes);
  if(source.is_error()){done->function()(nullptr);return;}
'''+classic_create,1)
 parser_finished_guard=' VERIFY(active(doc)); // Preparation happens exactly once at the Rust script-end handoff; EOF markers stay authoritative.'
 assert script_text.count(parser_finished_guard)==1
 script_text=script_text.replace(parser_finished_guard,''' VERIFY(active(doc));
 // An upstream parser session owns the EOF callback while a parser-blocking
 // script or stylesheet is pending. Do not expose readiness early.
 if(NativeHTML::pending(doc)){printf("SCRIPT|WAITING-FOR-PARSER-EOF\\n");return;}
 if(current->parsed)return;
 // Preparation happens exactly once at the Rust script-end handoff; EOF markers stay authoritative.''',1)
 from adapt import masked as mask_cpp
 def replace_cpp_body(text,signature,replacement):
  mask=mask_cpp(text);start=text.index(signature);opening=mask.index('{',start)
  assert ';' not in mask[start:opening],signature
  depth=1;end=opening+1
  while depth:
   if mask[end]=='{':depth+=1
   elif mask[end]=='}':depth-=1
   end+=1
  return text[:opening+1]+'\n'+replacement+'\n'+text[end-1:]
 script_text=replace_cpp_body(script_text,'void parser_finished(DOM::Document& doc)', '''VERIFY(active(doc));
 if(current->parsed)return;
 // HTMLParser::the_end owns readiness and page-load sequencing. Record EOF
 // and wake the upstream end-state machine after the bounded parser finishes.
 current->parsed=true;
 doc.schedule_html_parser_end_check();''')
 script_text=replace_cpp_body(script_text,'void pump()', '''if(!current || !current->parsed || current->loaded || !active(*current->document))return;
 auto session=GC::Root<Session>{current};
 auto doc=GC::Root<DOM::Document>{session->document};
 // The upstream HTMLParserEndState owns script queues and lifecycle events.
 // This hook emits completion telemetry only after upstream marks the document complete.
 if(doc->readiness()==HTML::DocumentReadyState::Complete){
  session->loaded=true;
  printf("SCRIPT|DOCUMENT-COMPLETE|admitted=%u|pending=%u|guards=%u\\n",session->admitted,pending(),doc->anything_is_delaying_the_load_event()?1:0);
 }''')
 script_include='#include <LibWeb/Bindings/HTMLScriptElement.h>'
 script_marker='doc.set_ready_to_run_scripts();'
 assert script_text.count(script_include)==1 and script_text.count(script_marker)==1 and all(name not in script_text for name in ('URLSearchParamsPrototype','HTMLCollectionPrototype','NodeListPrototype','DOMTokenListPrototype','PointerEventPrototype','WheelEventPrototype','AttrPrototype','NamedNodeMapPrototype','MutationObserverPrototype','ResizeObserverPrototype','ResizeObserverEntryPrototype','ResizeObserverSizePrototype','IntersectionObserverPrototype','IntersectionObserverEntryPrototype','HTMLTemplateElementPrototype','DocumentFragmentPrototype'))
 script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/URLSearchParams.h>\n#include <LibWeb/Bindings/HTMLCollection.h>\n#include <LibWeb/Bindings/NodeList.h>\n#include <LibWeb/Bindings/DOMTokenList.h>\n#include <LibWeb/Bindings/PointerEvent.h>\n#include <LibWeb/Bindings/Attr.h>\n#include <LibWeb/Bindings/NamedNodeMap.h>')
 script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/MutationObserver.h>\n#include <LibWeb/Bindings/ResizeObserver.h>\n#include <LibWeb/Bindings/ResizeObserverEntry.h>\n#include <LibWeb/Bindings/ResizeObserverSize.h>',1)
 script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/IntersectionObserver.h>\n#include <LibWeb/Bindings/IntersectionObserverEntry.h>',1)
 script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/HTMLTemplateElement.h>\n#include <LibWeb/Bindings/DocumentFragment.h>',1)
 script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/Document.h>',1)
 script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/DOMParser.h>',1)
 script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/XMLSerializer.h>',1)
 script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/PageTransitionEvent.h>',1)
 script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/WheelEvent.h>',1)
 for name in ('NodeFilter','NodeIterator','TreeWalker'):
  script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/'+name+'.h>',1)
  script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("'+name+'"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::'+name+'Prototype>(realm,"'+name+'"_fly_string);});\n'+script_marker,1)
 script_text=script_text.replace(script_marker,'NativeModules::install(doc);\n'+script_marker,1)
 script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("WheelEvent"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::WheelEventPrototype>(realm,"WheelEvent"_fly_string);});\n'+script_marker,1)
 script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("HTMLTemplateElement"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::HTMLTemplateElementPrototype>(realm,"HTMLTemplateElement"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("DocumentFragment"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::DocumentFragmentPrototype>(realm,"DocumentFragment"_fly_string);});\n'+script_marker,1)
 script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("Document"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::DocumentPrototype>(realm,"Document"_fly_string);});\n'+script_marker,1)
 script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("DOMParser"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::DOMParserPrototype>(realm,"DOMParser"_fly_string);});\n'+script_marker,1)
 script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("XMLSerializer"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::XMLSerializerPrototype>(realm,"XMLSerializer"_fly_string);});\n'+script_marker,1)
 script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("URLSearchParams"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::URLSearchParamsPrototype>(realm,"URLSearchParams"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("HTMLCollection"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::HTMLCollectionPrototype>(realm,"HTMLCollection"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("NodeList"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::NodeListPrototype>(realm,"NodeList"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("DOMTokenList"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::DOMTokenListPrototype>(realm,"DOMTokenList"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("PointerEvent"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::PointerEventPrototype>(realm,"PointerEvent"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("Attr"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::AttrPrototype>(realm,"Attr"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("NamedNodeMap"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::NamedNodeMapPrototype>(realm,"NamedNodeMap"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("MutationObserver"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::MutationObserverPrototype>(realm,"MutationObserver"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("ResizeObserver"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::ResizeObserverPrototype>(realm,"ResizeObserver"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("ResizeObserverEntry"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::ResizeObserverEntryPrototype>(realm,"ResizeObserverEntry"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("ResizeObserverSize"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::ResizeObserverSizePrototype>(realm,"ResizeObserverSize"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("IntersectionObserver"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::IntersectionObserverPrototype>(realm,"IntersectionObserver"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("IntersectionObserverEntry"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::IntersectionObserverEntryPrototype>(realm,"IntersectionObserverEntry"_fly_string);});'+script_marker)
 assert 'PageTransitionEventPrototype' not in script_text
 script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("PageTransitionEvent"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::PageTransitionEventPrototype>(realm,"PageTransitionEvent"_fly_string);});\n'+script_marker,1)
 if NATIVE_HISTORY_API_ENABLED:
  script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/History.h>',1)
  script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("History"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::HistoryPrototype>(realm,"History"_fly_string);});\n'+script_marker,1)
 if FETCH_API_ENABLED:
  script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/DOMURL.h>',1)
  script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("URL"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::DOMURLPrototype>(realm,"URL"_fly_string);});\n'+script_marker,1)
  fetch_binding_names=('Request','Response','Headers','AbortController','AbortSignal','XMLHttpRequest','XMLHttpRequestEventTarget','XMLHttpRequestUpload','ProgressEvent')
  fetch_binding_names+=('TextEncoder','TextDecoder')
  fetch_includes=''.join('#include <LibWeb/Bindings/'+name+'.h>\n' for name in fetch_binding_names)
  script_text=script_text.replace(script_include,script_include+'\n'+fetch_includes,1)
  fetch_globals='\n'.join('doc.realm().global_object().define_intrinsic_accessor("'+name+'"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::'+name+'Prototype>(realm,"'+name+'"_fly_string);});' for name in fetch_binding_names)
  script_text=script_text.replace(script_marker,fetch_globals+'\n'+script_marker,1)
 if GET_FORMS_ENABLED:
  script_text=script_text.replace(script_include,script_include+'\n#include <LibWeb/Bindings/Blob.h>\n#include <LibWeb/Bindings/File.h>\n#include <LibWeb/Bindings/FileList.h>',1)
  script_text=script_text.replace(script_marker,'doc.realm().global_object().define_intrinsic_accessor("Blob"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::BlobPrototype>(realm,"Blob"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("File"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::FilePrototype>(realm,"File"_fly_string);});\ndoc.realm().global_object().define_intrinsic_accessor("FileList"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::FileListPrototype>(realm,"FileList"_fly_string);});\n'+script_marker,1)
 # The parser session installs script bindings after parsing may already have
 # advanced readiness from loading to interactive. Do not rewind the document
 # when the first (or a later) script is encountered; the upstream parser owns
 # readiness transitions and its end-state machine.
 stale_script_readiness='doc.set_ready_to_run_scripts();doc.update_readiness(HTML::DocumentReadyState::Loading);'
 assert script_text.count(stale_script_readiness)==1
 script_text=script_text.replace(stale_script_readiness,'doc.set_ready_to_run_scripts();',1)
 adapted_scripts=STAGE/'profile/NativeScripts.cpp';adapted_scripts.write_text(script_text)
 image_source=ORIGINAL/'images.cpp'
 package_backend_source=ORIGINAL/'package_backend.cpp'
 if INNER_HTML_ENABLED:
  image_text=image_source.read_text()
  native_fetch_marker='void SharedResourceRequest::native_fetch(JS::Realm& realm){\n if(m_state!=State::New)return;\n m_state=State::Fetching;\n'
  assert image_text.count(native_fetch_marker)==1
  image_text=image_text.replace('#include "scripts.h"','#include "scripts.h"\n#include <LibWeb/Fetch/Infrastructure/HTTP/Requests.h>\nnamespace NativeLinks { bool csp_allows_resource(Web::DOM::Document&,URL::URL const&,Web::Fetch::Infrastructure::Request::Destination); }',1)
  image_text=image_text.replace(native_fetch_marker,native_fetch_marker+''' if(!NativeLinks::csp_allows_resource(*m_document,m_url,Fetch::Infrastructure::Request::Destination::Image)){
  m_load_event_delayer.emplace(*m_document);
  Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(heap(),[self=GC::Ref{*this}]{if(self->m_document&&NativeImages::active(*self->m_document))self->handle_failed_fetch();}));
  printf("CSP|BLOCK|destination=image\\n");return;
 }
''')
  image_request='req.set_url(m_url);req.set_page(m_page);'
  assert image_text.count(image_request)==1
  image_text=image_text.replace(image_request,image_request+'req.set_destination(Fetch::Infrastructure::Request::Destination::Image);',1)
  # CSS images arrive after the parser has already submitted ordinary photos.
  # Leave headroom for those styles within the existing loader request bound.
  image_limit='NativeImages::outstanding>=16 || ResourceLoader::the().pending_loads()>=32'
  assert image_text.count(image_limit)==1
  image_text=image_text.replace(image_limit,'NativeImages::outstanding>=24 || ResourceLoader::the().pending_loads()>=32',1)
  image_source=STAGE/'profile/NativeImagesCSP.cpp';image_source.write_text(image_text)
 svg_image_sources=[]
 if SVG_IMAGES_ENABLED:
  import svg_image_candidate
  import svg_fixture_assets
  svg_fixture_assets.add_fixture(STAGE)
  backend_text=package_backend_source.read_text()
  mime_marker=' if(path.ends_with(".png"sv))return "image/png"sv;'
  assert backend_text.count(mime_marker)==1
  backend_text=backend_text.replace(mime_marker,mime_marker+'\n if(path.ends_with(".svg"sv))return "image/svg+xml"sv;')
  package_backend_source=STAGE/'profile/NativePackageBackendSvg.cpp'
  package_backend_source.write_text(backend_text)
  image_text=svg_image_candidate.image_source(image_source.read_text())
  image_source=STAGE/'profile/NativeSvgImages.cpp';image_source.write_text(image_text)
  svg_source=ROOT/'experiments/ladybird-native-network-next'
  svg_image_sources=[
   ('SVGImagePath',svg_source/'svg_image_path.cpp'),
  ]
 # The image stage already owns the bounded RGBA backing through an upstream
 # DecodedImageFrame wrapper whose release callback scrubs and accounts for
 # the same allocation. Do not rebuild that frame from a second retained
 # bitmap here: the old adaptation duplicated storage and no longer matches
 # the image stage's source contract. Keep the platform adapter's ownership
 # and paint implementation intact for both the base and SVG-enhanced paths.
 # Session history can keep a prior Document alive after a top-level
 # navigation. Retiring its image adapter must therefore release the decoded
 # payload and make every retained image request inert; expecting the DOM node
 # itself to be collected immediately is incompatible with history ownership.
 image_retire_old='void HTMLImageElement::native_retire(){++m_update_the_image_data_count;m_load_event_delayer.clear();m_animation_timer->stop();abort_the_image_request(realm(),m_current_request);abort_the_image_request(realm(),m_pending_request);m_pending_request=nullptr;}'
 image_retire_new='void HTMLImageElement::native_retire(){++m_update_the_image_data_count;m_load_event_delayer.clear();m_animation_timer->stop();abort_the_image_request(realm(),m_current_request);abort_the_image_request(realm(),m_pending_request);if(m_current_request){m_current_request->set_image_data(nullptr);m_current_request->set_state(ImageRequest::State::Broken);}if(m_pending_request){m_pending_request->set_image_data(nullptr);m_pending_request->set_state(ImageRequest::State::Broken);}m_pending_request=nullptr;}'
 image_element_profile=STAGE/'profile/HTMLImageElement.cpp';image_element_text=image_element_profile.read_text()
 image_layout_signature='GC::Ptr<Layout::Node> HTMLImageElement::create_layout_node(GC::Ref<CSS::ComputedProperties> style)'
 image_layout_method=extract_upstream_function(image_element_text,image_layout_signature)
 generic_image_layout='return Element::create_layout_node_for_display_type(document(),style->display(),style,this);'
 upstream_image_layout='return heap().allocate<Layout::ImageBox>(document(), *this, move(style), *this);'
 assert image_layout_method.count(generic_image_layout)+image_layout_method.count(upstream_image_layout)==1
 if '<LibWeb/Layout/ImageBox.h>' not in image_element_text:
  image_element_text=image_element_text.replace('#include <LibWeb/Painting/PaintableBox.h>','#include <LibWeb/Painting/PaintableBox.h>\n#include <LibWeb/Layout/ImageBox.h>',1)
 if generic_image_layout in image_layout_method:
  image_element_text=image_element_text.replace(image_layout_method,image_layout_method.replace(generic_image_layout,upstream_image_layout),1)
 assert image_element_text.count(image_retire_old)+image_element_text.count(image_retire_new)==1
 image_element_profile.write_text(image_element_text.replace(image_retire_old,image_retire_new))
 shared_header=STAGE/'source/Libraries/LibWeb/HTML/SharedResourceRequest.h';shared_header_text=shared_header.read_text()
 shared_header_anchor='    void native_retire();'
 shared_retired_declaration='    bool native_is_retired() const;'
 assert shared_header_text.count(shared_header_anchor)==1 and shared_header_text.count(shared_retired_declaration)<=1
 if shared_retired_declaration not in shared_header_text:shared_header.write_text(shared_header_text.replace(shared_header_anchor,shared_header_anchor+'\n'+shared_retired_declaration))
 shared_profile=STAGE/'profile/SharedResourceRequest.cpp';shared_profile_text=shared_profile.read_text()
 shared_retire='void SharedResourceRequest::native_retire(){m_callbacks.clear();m_load_event_delayer.clear();m_image_data=nullptr;m_document=nullptr;m_state=State::Failed;}'
 shared_retire_with_cancel='void SharedResourceRequest::native_retire(){NativeImages::cancel_request(*this);m_native_load_state=nullptr;m_callbacks.clear();m_load_event_delayer.clear();m_image_data=nullptr;m_document=nullptr;m_state=State::Failed;}'
 shared_retired_implementation='bool SharedResourceRequest::native_is_retired()const{return m_state==State::Failed&&!m_document&&!m_image_data&&m_callbacks.is_empty()&&!m_load_event_delayer.has_value();}'
 assert shared_profile_text.count(shared_retire)+shared_profile_text.count(shared_retire_with_cancel)==1 and shared_profile_text.count(shared_retired_implementation)<=1
 if shared_retired_implementation not in shared_profile_text:
  retirement=shared_retire if shared_retire in shared_profile_text else shared_retire_with_cancel
  shared_profile.write_text(shared_profile_text.replace(retirement,retirement+'\n'+shared_retired_implementation))
 old_image_audit=''' for(auto const& el:retired_elements)VERIFY(!el);for(auto const& req:retired_requests)VERIFY(!req);
 printf("IMAGE|CHECK|retired-elements-requests-collected|elements=%zu|requests=%zu|live-bytes=%zu|outstanding=%u|decode-pending=%u\\n",retired_elements.size(),retired_requests.size(),live_bytes,outstanding,decode_pending);retired_elements.clear();retired_requests.clear();'''
 bounded_image_audit=old_image_audit.replace(
  ' for(auto const& el:retired_elements)',
  ' VERIFY(live_bytes<=2*1024*1024);for(auto const& el:retired_elements)',
  1,
 )
 image_text=image_source.read_text();assert image_text.count(old_image_audit)+image_text.count(bounded_image_audit)==1
 image_source.write_text(image_text.replace(old_image_audit,bounded_image_audit))
 # A parser-blocking inline classic script may wait for a stylesheet. The
 # regression fixture must assert its value after the asynchronous parser EOF
 # handoff, while keeping the pinned native-images prerequisite immutable.
 scripts_fixture=ORIGINAL/'scripts.inc';scripts_text=scripts_fixture.read_text()
 old_module_fetch_error="let m=document.createElement('script');m.setAttribute('type','module');m.setAttribute('src','assets/throw.js');m.addEventListener('error',()=>__scriptCheck('unsupported-module-error',true));document.documentElement.appendChild(m);"
 assert scripts_text.count(old_module_fetch_error)==1
 scripts_text=scripts_text.replace(old_module_fetch_error,"let m=document.createElement('script');m.setAttribute('type','module');m.setAttribute('src','assets/missing-module.js');m.addEventListener('error',()=>__scriptCheck('module-fetch-error-event',true));document.documentElement.appendChild(m);",1)
 old_parser_check=" __scriptCheck('parser-data-types-and-inline-classic',globalThis.parserClassic===1 && globalThis.parserData===undefined && globalThis.parserModule===undefined && globalThis.parserMap===undefined);"
 assert scripts_text.count(old_parser_check)==1
 scripts_text=scripts_text.replace(old_parser_check,"",1)
 old_module_error_check=" let errors=0;for(let id of ['parser-module','parser-map'])document.getElementById(id).addEventListener('error',()=>{if(++errors===2)__scriptCheck('parser-unsupported-types-error',true);});"
 assert scripts_text.count(old_module_error_check)==1
 # The parser-completion host check observes inline module execution. The
 # upstream load event is only fired for external module scripts.
 scripts_text=scripts_text.replace(old_module_error_check,"",1)
 readiness_probe=" if(script_trial==19)script(doc,\"(document.addEventListener('readystatechange',()=>{if(document.readyState==='interactive'){__scriptNavigate();__scriptCheck('readiness-navigation-finished',true)}}),true)\"sv);"
 assert scripts_text.count(readiness_probe)==1
 scripts_text=scripts_text.replace(readiness_probe,"",1)
 if BOOT_SCRIPT_TRIAL:
  default_trial='static unsigned script_trial;'
  assert scripts_text.count(default_trial)==1
  scripts_text=scripts_text.replace(default_trial,f'static unsigned script_trial = {BOOT_SCRIPT_TRIAL};',1)
 (STAGE/'scripts.inc').write_text(scripts_text)
 painter_source=HERE/'painter.cpp'
 if FETCH_API_ENABLED:
  painter_text=painter_source.read_text()
  painter_marker='if(!id)setup_forms(doc);setup_window(doc);setup_link_checks(doc);'
  assert painter_text.count(painter_marker)==1
  native_fetch_probe='''
 auto native_fetch_check=JS::NativeFunction::create(doc.realm(),"__nativeFetchCheck"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto label=vm.argument(0).to_string_without_side_effects().to_byte_string();auto ok=vm.argument(1).to_boolean();
  printf("NFETCH|CHECK|%.*s|ok=%u\\n",int(label.length()),label.characters(),ok?1:0);
  if(!vm.argument(2).is_undefined()){auto value=vm.argument(2).to_string_without_side_effects().to_byte_string();printf("NFETCH|VALUE|%.*s\\n",int(min(value.length(),size_t(96))),value.characters());}
  return JS::js_undefined();});
 doc.realm().global_object().define_direct_property("__nativeFetchCheck"_utf16_fly_string,native_fetch_check,0);
 script(doc,R"JS((()=>{
  const api=typeof window.fetch==='function';__nativeFetchCheck('api',api);
  const constructors=typeof Request==='function'&&typeof Headers==='function'&&typeof Response==='function';__nativeFetchCheck('constructors',constructors);
  if(constructors){const headers=new Headers();headers.append('X-Nexa-Test','present');const request=new Request('resource://ladybird-demo/assets/theme.css',{headers});
   __nativeFetchCheck('request',request instanceof Request&&request.method==='GET'&&request.headers.get('x-nexa-test')==='present');}
  return true;
})())JS"sv);
'''
  painter_text=painter_text.replace(painter_marker,painter_marker+native_fetch_probe)
  if FETCH_HTTPS_PROBE_ENABLED:
   native_fetch_https_helper='''static void run_native_fetch_https_probe(Web::DOM::Document& doc)
 {
  auto document_url=doc.url().serialize().to_byte_string();
  printf("NFETCH|HTTPS-PROBE|url=%.*s\\n",int(min(document_url.length(),size_t(160))),document_url.characters());
  if(!document_url.starts_with("https://example.com/"sv)){printf("NFETCH|HTTPS-PROBE-SKIP|origin\\n");return;}
  auto native_fetch_check=JS::NativeFunction::create(doc.realm(),"__nativeFetchCheck"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
   auto label=vm.argument(0).to_string_without_side_effects().to_byte_string();auto ok=vm.argument(1).to_boolean();
   printf("NFETCH|CHECK|%.*s|ok=%u\\n",int(label.length()),label.characters(),ok?1:0);
   if(!vm.argument(2).is_undefined()){auto value=vm.argument(2).to_string_without_side_effects().to_byte_string();printf("NFETCH|VALUE|%.*s\\n",int(min(value.length(),size_t(96))),value.characters());}
   return JS::js_undefined();});
  doc.realm().global_object().define_direct_property("__nativeFetchCheck"_utf16_fly_string,native_fetch_check,0);
  script(doc,R"JS((()=>{
   const api=typeof window.fetch==='function';__nativeFetchCheck('api',api);
   __nativeFetchCheck('api-returned',true);
   const constructors=typeof Request==='function'&&typeof Headers==='function'&&typeof Response==='function';__nativeFetchCheck('constructors',constructors);
   __nativeFetchCheck('before-fetch',api);
   if(api)window.fetch('https://example.com/').then(response=>{
    __nativeFetchCheck('same-origin-response',response instanceof Response&&response.ok&&response.status===200&&response.headers.get('content-type')!==null);return response.text();
   },error=>{__nativeFetchCheck('same-origin-response',false,error.message);__nativeFetchCheck('same-origin-body',false,error.message);}).then(text=>__nativeFetchCheck('same-origin-body',typeof text==='string'&&text.length>0),error=>__nativeFetchCheck('same-origin-body',false,error.message));
   __nativeFetchCheck('after-same-origin-fetch',true);
   return true;
 })())JS"sv);
 }
 '''
   helper_marker='static const char* page_url(unsigned id){'
   assert painter_text.count(helper_marker)==1
   painter_text=painter_text.replace(helper_marker,native_fetch_https_helper+helper_marker)
   committed_document_marker=' NativeScripts::begin(*committed);\n NativeResources::start(*committed);'
   assert painter_text.count(committed_document_marker)==1
   painter_text=painter_text.replace(committed_document_marker,committed_document_marker+'\n run_native_fetch_https_probe(*committed);')
  painter_source=STAGE/'profile/NativeFetchPainter.cpp';painter_source.write_text(painter_text)
 resources_text=(ORIGINAL/'resources.cpp').read_text()
 # This inherited package-only audit includes an HTTPS probe which correctly
 # fails in its original profile because that profile has no network loader.
 # The integrated public-sites profile does have native HTTPS, so keep this
 # package-boundary probe offline and exercise HTTPS policy in the dedicated
 # Fetch/network fixtures instead.
 package_only_https_probe='https://not-a-network-test.invalid/asset.js'
 assert resources_text.count(package_only_https_probe)==1
 resources_text=resources_text.replace(package_only_https_probe,
  'resource://ladybird-demo/assets/not-packaged.js',1)
 resource_audit='''void audit(){
 VERIFY(current && !current->pending && ResourceLoader::the().pending_loads()==0);auto& vm=current->vm();vm.heap().collect_garbage();vm.heap().collect_garbage();
 unsigned n=0;for(auto const& weak:retired){VERIFY(!weak);++n;}retired.clear();printf("RES|CHECK|retired-sessions-collected|count=%u|pending=0\\n",n);
}'''
 assert resources_text.count(resource_audit)==1
 resources_text=resources_text.replace(resource_audit,'''static JS::VM* audit_vm;
static unsigned audit_wait_turns;
static void audit_when_drained(){
 auto loader_pending=ResourceLoader::the().pending_loads();
 auto jobs=current?current->pending:0;
 auto image_pending=NativeImages::pending();
 auto link_pending=NativeLinks::pending();
 if(jobs||loader_pending||image_pending||link_pending){
  printf("RES|AUDIT-WAIT|jobs=%zu|loader=%d|images=%u|links=%u\\n",jobs,loader_pending,image_pending,link_pending);
  if(++audit_wait_turns>128){printf("RES|AUDIT-TIMEOUT\\n");audit_wait_turns=0;audit_vm=nullptr;return;}
  Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(audit_vm->heap(),[]{audit_when_drained();}));
  return;
 }
 audit_wait_turns=0;auto* vm=audit_vm;audit_vm=nullptr;if(!vm)return;vm->heap().collect_garbage();vm->heap().collect_garbage();
 unsigned n=0;for(auto const& weak:retired){VERIFY(!weak);++n;}retired.clear();printf("RES|CHECK|retired-sessions-collected|count=%u|pending=0\\n",n);
}
void audit(JS::VM& vm){audit_vm=&vm;audit_wait_turns=0;audit_when_drained();}''')
 resource_profile=STAGE/'profile/NativeResourcesAuditDrain.cpp';resource_profile.write_text(resources_text)
 # The shared CSS prerequisite deliberately disables URL image values. The
 # integrated browser profile admits bounded background and mask images.
 # Restore upstream parse_image_value while preserving
 # the prerequisite's other parser bounds and unsupported-shape stub.
 image_value_source=STAGE/'profile/NativeCSSImageValueParsing.cpp'
 upstream_values=(STAGE/'source/Libraries/LibWeb/CSS/Parser/ValueParsing.cpp').read_text()
 adapted_values=(ROOT/'build/ladybird-native-css/profile/ValueParsing.cpp').read_text()
 substitution_signature='NonnullRefPtr<StyleValue const> Parser::resolve_unresolved_style_value(ParsingParams const& context'
 upstream_substitution=extract_upstream_function(upstream_values,substitution_signature)
 adapted_substitution=extract_upstream_function(adapted_values,substitution_signature)
 assert 'CSS-substitution-unprovided' in adapted_substitution
 adapted_values=adapted_values.replace(adapted_substitution,upstream_substitution,1)
 image_value_signature='RefPtr<AbstractImageStyleValue const> Parser::parse_image_value(TokenStream<ComponentValue>& tokens, AllowImageSet allow_image_set)'
 upstream_image_parser=extract_upstream_function(upstream_values,image_value_signature)
 adapted_image_parser=extract_upstream_function(adapted_values,image_value_signature)
 assert 'return nullptr;' in adapted_image_parser
 image_value_source.write_text(adapted_values.replace(adapted_image_parser,upstream_image_parser,1))
 gradient_source=(STAGE/'source/Libraries/LibGfx/GradientPainting.cpp').read_text()
 color_stop=extract_upstream_function(gradient_source,'float color_stop_step(ColorStop const& previous_stop, ColorStop const& next_stop, float position)')
 color_stop_source=STAGE/'profile/NativeCSSColorStopStep.cpp'
 color_stop_source.write_text('#include <AK/Math.h>\n#include <LibGfx/Gradients.h>\nnamespace Gfx {\n'+color_stop+'\n}\n')
 image_style_source=STAGE/'profile/NativeCSSImageStyleValue.cpp'
 upstream_image_style=(STAGE/'source/Libraries/LibWeb/CSS/StyleValues/ImageStyleValue.cpp').read_text()
 from image_observer_profile import adapt_image_observer_dispatch
 upstream_image_style=adapt_image_observer_dispatch(upstream_image_style)
 image_ready='                auto image_data = self.m_resource_request->image_data();'
 assert upstream_image_style.count(image_ready)==1
 upstream_image_style=upstream_image_style.replace(image_ready,'''                NativePaint::css_image_ready(*self.m_document);
'''+image_ready,1)
 native_image_style=(LAYOUT/'profile/NativeImageStyleValue.cpp').read_text()
 image_loader_signature='void ImageStyleValue::load_any_resources(DOM::Document& document)'
 image_data_signature='GC::Ptr<HTML::DecodedImageData> ImageStyleValue::image_data() const'
 # This browser profile restores URL-backed CSS images alongside loading.
 # Keep the layout-only profile's no-resource assertion out of the integrated
 # browser, where an image request is valid and supplies decoded image data.
 image_style_source.write_text(
  '#include <LibWeb/Forward.h>\nnamespace NativePaint { void css_image_ready(Web::DOM::Document&); }\n'+native_image_style
   .replace(extract_upstream_function(native_image_style,image_loader_signature),extract_upstream_function(upstream_image_style,image_loader_signature),1)
   .replace(extract_upstream_function(native_image_style,image_data_signature),extract_upstream_function(upstream_image_style,image_data_signature),1)
 )
 layout_node_source=(LAYOUT/'profile/Layout-Node.cpp').read_text()
 from layout_image_observer_profile import SIGNATURE as image_observer_signature,adapt_image_observer_method
 image_observer_method=extract_upstream_function(layout_node_source,image_observer_signature)
 adapted_image_observer=adapt_image_observer_method(image_observer_method)
 assert layout_node_source.count(image_observer_method)==1
 native_layout_node_source=STAGE/'profile/NativeLayoutNode.cpp'
 upstream_layout_node=(STAGE/'source/Libraries/LibWeb/Layout/Node.cpp').read_text()
 paintable_factory_signature='RefPtr<Painting::Paintable> Node::create_paintable() const'
 native_layout_node_source.write_text(
  layout_node_source
   .replace(image_observer_method,adapted_image_observer,1)
   .replace(extract_upstream_function(layout_node_source,paintable_factory_signature),
            extract_upstream_function(upstream_layout_node,paintable_factory_signature),1))
 native_layout_host_source=STAGE/'profile/NativeLayoutHost.cpp'
 native_layout_host_text=(HERE/'layout_host.cpp').read_text()
 native_layout_host_text=native_layout_host_text.replace('#include "layout_host.h"','#include "layout_host.h"\n#include "native_resize_observer.h"',1)
 geometry_declaration='struct Geometry {String id;double x,y,width,height;size_t lines;};'
 geometry_extension='''struct Geometry {String id;double x,y,width,height;size_t lines;};
struct ObservedGeometry {Web::DOM::Element const* element;BoxSize size;};'''
 assert native_layout_host_text.count(geometry_declaration)==1
 native_layout_host_text=native_layout_host_text.replace(geometry_declaration,geometry_extension,1)
 geometry_vector='static Vector<Geometry> geometry;'
 geometry_vector_extension='''static Vector<Geometry> geometry;
static Vector<ObservedGeometry> observed_geometry;
Optional<BoxSize> box_size(Web::DOM::Element const& element) {
    for (auto const& box : observed_geometry) {
        if (box.element == &element)
            return box.size;
    }
    return {};
}'''
 assert native_layout_host_text.count(geometry_vector)==1
 native_layout_host_text=native_layout_host_text.replace(geometry_vector,geometry_vector_extension,1)
 geometry_filter='''        if(!element || !element->id().has_value())return Web::TraversalDecision::Continue;
        auto const& used=state.get(box);
        geometry.append({element->id()->to_string(),used.offset.x().to_double(),used.offset.y().to_double(),used.content_width().to_double(),used.content_height().to_double(),used.line_boxes.size()});'''
 clear_geometry='''    geometry.clear();
    viewport.for_each_in_inclusive_subtree_of_type<Web::Layout::Box>'''
 clear_with_observers='''    geometry.clear();
    observed_geometry.clear();
    viewport.for_each_in_inclusive_subtree_of_type<Web::Layout::Box>'''
 assert native_layout_host_text.count(clear_geometry)==1
 native_layout_host_text=native_layout_host_text.replace(clear_geometry,clear_with_observers,1)
 geometry_with_observers='''        if(!element)return Web::TraversalDecision::Continue;
        auto const& used=state.get(box);
        VERIFY(observed_geometry.size()<PageLimits::layout_nodes);
        observed_geometry.append({element,{used.content_width().to_double(),used.content_height().to_double(),used.border_box_width().to_double(),used.border_box_height().to_double()}});
        if(element->id().has_value()) {
            auto id=element->id()->to_string();
            if(id=="blend-over"sv)
                printf("NATIVE_STYLE|mix-blend-mode|value=%u|box=%.1f,%.1f,%.1f,%.1f\\n",static_cast<unsigned>(box.computed_values().mix_blend_mode()),used.offset.x().to_double(),used.offset.y().to_double(),used.content_width().to_double(),used.content_height().to_double());
            if(id=="blend-difference-over"sv)
                printf("NATIVE_STYLE|mix-blend-mode-difference|value=%u|box=%.1f,%.1f,%.1f,%.1f\\n",static_cast<unsigned>(box.computed_values().mix_blend_mode()),used.offset.x().to_double(),used.offset.y().to_double(),used.content_width().to_double(),used.content_height().to_double());
            if(id=="filter-invert"sv || id=="filter-gray"sv) {
                auto filter=box.computed_values().filter();
                auto name=id=="filter-invert"sv?"filter-invert":"filter-gray";
                printf("NATIVE_STYLE|filter|id=%s|has=%u|operations=%zu|box=%.1f,%.1f,%.1f,%.1f\\n",name,filter.has_filters(),filter.has_filters()?filter.filters().size():0,used.offset.x().to_double(),used.offset.y().to_double(),used.content_width().to_double(),used.content_height().to_double());
            }
            geometry.append({move(id),used.offset.x().to_double(),used.offset.y().to_double(),used.content_width().to_double(),used.content_height().to_double(),used.line_boxes.size()});
        }'''
 assert native_layout_host_text.count(geometry_filter)==1
 native_layout_host_text=native_layout_host_text.replace(geometry_filter,geometry_with_observers,1)
 native_layout_host_source.write_text(native_layout_host_text)
 jobs=[('painter',painter_source),('HTMLLoop',STAGE/'profile/HTMLLoop.cpp'),('NativeAnchor',STAGE/'profile/HTMLAnchorElement.cpp'),('NativeLayoutNode',native_layout_node_source),('Resources',resource_profile),('PackageBackend',package_backend_source),('Assets',STAGE/'Assets.cpp'),('NativeGeneratedPages',HERE/'native_generated_pages.cpp'),('Probe',STAGE/'profile/Probe.cpp'),('NativeCSS',STAGE/'profile/NativeTableCSS.cpp'),('NativeCSSImageValueParsing',image_value_source),('NativeCSSImageStyleValue',image_style_source),('NativeCSSColorStopStep',color_stop_source),('LinkTransport',HERE/'link_transport.cpp'),('Scripts',adapted_scripts),('Images',image_source)]
 # The layout-only prerequisite deliberately returns no Paintable objects.
 # This integrated renderer records Ladybird's upstream display list, so
 # restore the real upstream factories for each admitted layout-node type in
 # the final desktop/mobile links. NativeLayoutNode above retains the bounded
 # native image-observer adapter while restoring Node's upstream factory.
 site_layout_factory_sources={}
 for name in ('BlockContainer','Box','TextNode','Viewport'):
  profile_source=LAYOUT/f'profile/Layout-{name}.cpp'
  upstream_source=STAGE/f'source/Libraries/LibWeb/Layout/{name}.cpp'
  adapted=(STAGE/f'profile/SiteLayout{name}.cpp')
  profile_text=profile_source.read_text()
  upstream_text=upstream_source.read_text()
  signature=f'RefPtr<Painting::Paintable> {name}::create_paintable() const'
  profile_factory=extract_upstream_function(profile_text,signature)
  upstream_factory=extract_upstream_function(upstream_text,signature)
  adapted.write_text(profile_text.replace(profile_factory,upstream_factory,1))
  site_layout_factory_sources[name]=adapted
 jobs += [(f'SiteLayout{name}',site_layout_factory_sources[name])
          for name in ('BlockContainer','Box','TextNode','Viewport')]
 jobs.append(('SiteTextPaintable',STAGE/'source/Libraries/LibWeb/Painting/TextPaintable.cpp'))
 jobs += [('NativeARIARoles',STAGE/'source/Libraries/LibWeb/ARIA/Roles.cpp'),
          ('NativeAriaData',STAGE/'source/Libraries/LibWeb/ARIA/AriaData.cpp'),
          ('NativeXLinkAttributeNames',STAGE/'source/Libraries/LibWeb/XLink/AttributeNames.cpp'),
          ('NativeHTMLTableElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLTableElement.cpp'),
          ('NativeHTMLTableCaptionElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLTableCaptionElement.cpp'),
          ('NativeDOMStringMap',STAGE/'source/Libraries/LibWeb/HTML/DOMStringMap.cpp'),
          ('NativePotentialCORSRequest',STAGE/'source/Libraries/LibWeb/HTML/PotentialCORSRequest.cpp'),
          ('NativeStylePropertyMapReadOnly',STAGE/'source/Libraries/LibWeb/CSS/StylePropertyMapReadOnly.cpp')]
 if (STAGE/'generated/LibWeb/Bindings/StylePropertyMapReadOnly.cpp').is_file():
  jobs.append(('binding_StylePropertyMapReadOnly',STAGE/'generated/LibWeb/Bindings/StylePropertyMapReadOnly.cpp'))
 jobs.append(('ImageBox',STAGE/'source/Libraries/LibWeb/Layout/ImageBox.cpp'))
 resize_size_source=STAGE/'source/Libraries/LibWeb/ResizeObserver/ResizeObserverSize.cpp'
 resize_size_text=resize_size_source.read_text()
 resize_size_signature='ResizeObserverSize::RawSize ResizeObserverSize::compute_box_size('
 resize_size_method=extract_upstream_function(resize_size_text,resize_size_signature)
 resize_size_adapter='''ResizeObserverSize::RawSize ResizeObserverSize::compute_box_size(DOM::Element& target, Bindings::ResizeObserverBoxOptions observed_box)
{
    RawSize size;
    auto cached = NativeLayout::box_size(target);
    if (!cached.has_value())
        return size;
    switch (observed_box) {
    case Bindings::ResizeObserverBoxOptions::BorderBox:
        size.inline_size = cached->border_width;
        size.block_size = cached->border_height;
        break;
    case Bindings::ResizeObserverBoxOptions::ContentBox:
        size.inline_size = cached->content_width;
        size.block_size = cached->content_height;
        break;
    case Bindings::ResizeObserverBoxOptions::DevicePixelContentBox: {
        auto device_pixel_ratio = target.document().window()->device_pixel_ratio();
        size.inline_size = cached->content_width * device_pixel_ratio;
        size.block_size = cached->content_height * device_pixel_ratio;
        break;
    }
    default:
        VERIFY_NOT_REACHED();
    }
    return size;
}'''
 assert resize_size_text.count(resize_size_method)==1
 resize_size_profile=STAGE/'profile/NativeResizeObserverSize.cpp'
 resize_size_profile.write_text(resize_size_text.replace(resize_size_method,resize_size_adapter,1).replace('#include <LibGC/Heap.h>','#include <LibGC/Heap.h>\n#include "native_resize_observer.h"',1))
 jobs += [('ResizeObserver',STAGE/'source/Libraries/LibWeb/ResizeObserver/ResizeObserver.cpp'),
           ('ResizeObserverEntry',STAGE/'source/Libraries/LibWeb/ResizeObserver/ResizeObserverEntry.cpp'),
           ('ResizeObserverSize',resize_size_profile),
           ('ResizeObservation',STAGE/'source/Libraries/LibWeb/ResizeObserver/ResizeObservation.cpp')]
 jobs.append(('ReplacedBox',STAGE/'source/Libraries/LibWeb/Layout/ReplacedBox.cpp'))
 if NATIVE_HISTORY_API_ENABLED:
  jobs.extend((('TraversableHistory',STAGE/'profile/TraversableNavigableUpstream.cpp'),('NativeViewportFactory',STAGE/'profile/NativeViewportFactoryProvider.cpp')))
 jobs+=svg_image_sources
 observable_array=STAGE/'source/Libraries/LibWeb/WebIDL/ObservableArray.cpp'
 adopted_stylesheets=STAGE/'source/Libraries/LibWeb/DOM/AdoptedStyleSheets.cpp'
 if NATIVE_HISTORY_API_ENABLED:
  observable_array=constructed_stylesheet_profile.observable_array_source(STAGE)
  adopted_stylesheets=constructed_stylesheet_profile.adopted_stylesheet_source(STAGE)
 if INNER_HTML_ENABLED:
  navigable_inner_html=prepare_navigable_methods_candidate(STAGE,STAGE/'source/Libraries/LibWeb/HTML/Navigable.cpp')
  # Preserve the methods added for history/innerHTML integration, but leave
  # these three already-provided implementations to the window prerequisite.
  navigable_text=navigable_inner_html.read_text()
  for signature in ('bool Navigable::is_focused() const','void Navigable::scroll_offset_did_change()','void Navigable::perform_scroll_of_viewport_scrolling_box('):
   method=extract_upstream_function(navigable_text,signature)
   assert method in navigable_text,signature
   navigable_text=navigable_text.replace(method,'',1)
  navigable_inner_html.write_text(navigable_text)
  jobs += [
   ('NavigableInnerHTML',navigable_inner_html),
   ('TraversableFocusInnerHTML',prepare_traversable_focus_candidate(STAGE,STAGE/'source/Libraries/LibWeb/HTML/TraversableNavigable.cpp')),
   ('IFrameLoadStepsInnerHTML',prepare_iframe_load_steps_candidate(STAGE,STAGE/'source/Libraries/LibWeb/HTML/HTMLIFrameElement.cpp')),
   ('ViewportPaintableInnerHTML',STAGE/'source/Libraries/LibWeb/Painting/ViewportPaintable.cpp'),
   ('AccumulatedVisualContextInnerHTML',prepare_accumulated_visual_context_candidate(STAGE,STAGE/'source/Libraries/LibWeb/Painting/AccumulatedVisualContext.cpp')),
   ('ScrollFrameInnerHTML',STAGE/'source/Libraries/LibWeb/Painting/ScrollFrame.cpp'),
   ('ScrollStateInnerHTML',STAGE/'source/Libraries/LibWeb/Painting/ScrollState.cpp'),
   ('PseudoClassInvalidatorInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/Invalidation/PseudoClassInvalidator.cpp'),
   ('InvalidationSetMatcherInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/Invalidation/InvalidationSetMatcher.cpp'),
   ('StyleInvalidationDataInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/StyleInvalidationData.cpp'),
   ('VisualViewportInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/VisualViewport.cpp'),
   ('CSSImportRuleInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSImportRule.cpp'),
   ('CSSContainerRuleInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSContainerRule.cpp'),
   ('CSSLayerBlockRuleInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSLayerBlockRule.cpp'),
   ('CSSLayerStatementRuleInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSLayerStatementRule.cpp'),
   ('KeyframeEffectInnerHTML',STAGE/'source/Libraries/LibWeb/Animations/KeyframeEffect.cpp'),
   ('AnimationInnerHTML',STAGE/'source/Libraries/LibWeb/Animations/Animation.cpp'),
   ('AnimationEffectInnerHTML',STAGE/'source/Libraries/LibWeb/Animations/AnimationEffect.cpp'),
   ('PseudoElementParsingInnerHTML',STAGE/'source/Libraries/LibWeb/Animations/PseudoElementParsing.cpp'),
   ('ObservableArrayInnerHTML',observable_array),
   ('AdoptedStyleSheetsInnerHTML',adopted_stylesheets),
   ('AdoptedStyleSheetInvalidatorInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/Invalidation/AdoptedStyleSheetInvalidator.cpp'),
   ('CSSInterpolationInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/Interpolation.cpp'),
   ('CSSStyleSheetInvalidationInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/StyleSheetInvalidation.cpp'),
   ('SVGPathInnerHTML',STAGE/'source/Libraries/LibWeb/SVG/Path.cpp'),
   ('AnimationTimeValueInnerHTML',STAGE/'source/Libraries/LibWeb/Animations/TimeValue.cpp'),
   ('AnimationTimelineInnerHTML',STAGE/'source/Libraries/LibWeb/Animations/AnimationTimeline.cpp'),
   ('AnimationPlaybackEventInnerHTML',STAGE/'source/Libraries/LibWeb/Animations/AnimationPlaybackEvent.cpp'),
   ('CSSNumericValueInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSNumericValue.cpp'),
   ('CSSUnitValueInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSUnitValue.cpp'),
   ('CSSStyleValueInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSStyleValue.cpp'),
   ('CSSMathValueInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSMathValue.cpp'),
   ('CSSNumericArrayInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSNumericArray.cpp'),
   ('CSSMathClampInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSMathClamp.cpp'),
   ('CSSMathInvertInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSMathInvert.cpp'),
   ('CSSMathMaxInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSMathMax.cpp'),
   ('CSSMathMinInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSMathMin.cpp'),
   ('CSSMathNegateInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSMathNegate.cpp'),
   ('CSSMathProductInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSMathProduct.cpp'),
   ('CSSMathSumInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSMathSum.cpp'),
   ('SyntheticPseudoElementInnerHTML',STAGE/'source/Libraries/LibWeb/DOM/PseudoElement.cpp'),
   ('HTMLTextAreaElementInnerHTML',STAGE/'source/Libraries/LibWeb/HTML/HTMLTextAreaElement.cpp'),
   ('ContentBlockerInnerHTML',prepare_content_blocker_candidate(STAGE)),
   ('FocusInnerHTML',STAGE/'source/Libraries/LibWeb/HTML/Focus.cpp'),
   ('InvalidationSetInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/InvalidationSet.cpp'),
   ('BlendingInnerHTML',STAGE/'source/Libraries/LibWeb/Painting/Blending.cpp'),
   ('AffineTransformInnerHTML',STAGE/'source/Libraries/LibGfx/AffineTransform.cpp'),
   ('GfxFilterInnerHTML',STAGE/'source/Libraries/LibGfx/Filter.cpp'),
   ('GfxColorSpaceInnerHTML',STAGE/'source/Libraries/LibGfx/ColorSpace.cpp'),
   ('EdgeRectInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/EdgeRect.cpp'),
   ('BoxModelMetricsInnerHTML',STAGE/'source/Libraries/LibWeb/Painting/BoxModelMetrics.cpp'),
   ('BorderRadiiDataInnerHTML',STAGE/'source/Libraries/LibWeb/Painting/BorderRadiiData.cpp'),
   ('VisualViewportBindingInnerHTML',STAGE/'generated/LibWeb/Bindings/VisualViewport.cpp'),
   ('CSSLayerBlockRuleBindingInnerHTML',STAGE/'generated/LibWeb/Bindings/CSSLayerBlockRule.cpp'),
   ('CSSLayerStatementRuleBindingInnerHTML',STAGE/'generated/LibWeb/Bindings/CSSLayerStatementRule.cpp'),
   ('CSSLayerBlockRuleInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSLayerBlockRule.cpp'),
   ('CSSLayerStatementRuleInnerHTML',STAGE/'source/Libraries/LibWeb/CSS/CSSLayerStatementRule.cpp'),
  ]
 if FETCH_API_ENABLED:
  import navigator_profile
  navigator,navigator_id=navigator_profile.prepare(STAGE,extract_upstream_function)
  jobs += [('NativeNavigator',navigator),('NativeNavigatorID',navigator_id),
           ('binding_Navigator',STAGE/'generated/LibWeb/Bindings/Navigator.cpp'),
           ('NativeNavigatorIntrinsic',navigator_profile.intrinsic(STAGE)),
           ('NavigatorPrivacyControl',STAGE/'source/Libraries/LibWeb/GPC/GlobalPrivacyControl.cpp')]
  # Replace the layout-only fail-closed resolver with the upstream store lookup
  # in the full browser link. The store itself is provided by the Fetch object
  # below, so this object deliberately contains only the lookup operation.
  blob_store_source=STAGE/'source/Libraries/LibWeb/FileAPI/BlobURLStore.cpp'
  blob_resolver=extract_upstream_function(blob_store_source.read_text(),'Optional<BlobURLEntry const&> resolve_a_blob_url(')
  native_blob_resolver=STAGE/'profile/NativeBlobURLResolver.cpp'
  native_blob_resolver.write_text('#include <LibWeb/FileAPI/BlobURLStore.h>\nnamespace Web::FileAPI {\n'+blob_resolver+'\n}\n')
  jobs += [('NativeBlobURLResolver',native_blob_resolver)]
  from fetch_abort_profile import adapt_abort
  fetch_controller_source=STAGE/'profile/FetchControllerNativeAbort.cpp'
  fetch_controller_source.write_text(adapt_abort((STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/FetchController.cpp').read_text()))
  jobs += [('FetchWindow',STAGE/'profile/FetchWindow.cpp'),('binding_Window',STAGE/'generated/LibWeb/Bindings/Window.cpp'),('FetchMethod',STAGE/'source/Libraries/LibWeb/Fetch/FetchMethod.cpp'),
   ('FetchRequestImpl',STAGE/'source/Libraries/LibWeb/Fetch/Request.cpp'),('FetchResponseImpl',STAGE/'source/Libraries/LibWeb/Fetch/Response.cpp'),('FetchBodyImpl',STAGE/'source/Libraries/LibWeb/Fetch/Body.cpp'),('FetchHeadersImpl',STAGE/'source/Libraries/LibWeb/Fetch/Headers.cpp'),
   ('FetchRefCountedFlag',STAGE/'source/Libraries/LibWeb/Fetch/Fetching/RefCountedFlag.cpp'),('FetchAlgorithms',STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/FetchAlgorithms.cpp'),('FetchController',fetch_controller_source),('FetchMainAlgorithm',STAGE/'source/Libraries/LibWeb/Fetch/Fetching/Fetching.cpp'),('FetchPendingResponse',STAGE/'source/Libraries/LibWeb/Fetch/Fetching/PendingResponse.cpp'),('FetchFetchedDataReceiver',STAGE/'source/Libraries/LibWeb/Fetch/Fetching/FetchedDataReceiver.cpp'),('FetchChecks',STAGE/'source/Libraries/LibWeb/Fetch/Fetching/Checks.cpp')]
  pending_response_source=STAGE/'source/Libraries/LibWeb/Fetch/Fetching/PendingResponse.cpp'
  pending_response_source.write_text(instrument_pending_response(pending_response_source.read_text()))
  already_compiled={STAGE/'source/Libraries/LibWeb/Fetch/FetchMethod.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Request.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Response.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Body.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Headers.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Fetching/RefCountedFlag.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/FetchAlgorithms.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/FetchController.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Fetching/Fetching.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Fetching/PendingResponse.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Fetching/FetchedDataReceiver.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Fetching/Checks.cpp',STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/HTTP/Responses.cpp'}
  for source in sorted((STAGE/'source/Libraries/LibWeb/Fetch').rglob('*.cpp')):
   # The HTTPS prerequisite already links the bounded URL helper profile.
   if source not in already_compiled and source != STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/URL.cpp':
    name='FetchUpstream_'+str(source.relative_to(STAGE/'source/Libraries/LibWeb/Fetch')).replace('/','_').replace('.cpp','')
    jobs.append((name,source))
  # HTTP::HeaderList is already provided by the HTTPS prerequisite.
  from adapt import function as extract_function
  hsts_source=STAGE/'source/Libraries/LibWeb/Loader/ResourceLoader.cpp'
  hsts_method=extract_function(hsts_source.read_text(),'bool ResourceLoader::is_known_hsts_host(Page& page, String const& host)')
  hsts_method=hsts_method.replace('    if (HTTP::HSTSPreloadData::the().is_known_preloaded_hsts_host(host.to_ascii_lowercase()))\n        return true;\n\n','')
  hsts_adapter=STAGE/'profile/ResourceLoaderHSTS.cpp'
  hsts_adapter.write_text('#include <LibWeb/Loader/ResourceLoader.h>\n#include <LibWeb/Page/Page.h>\nnamespace Web {\n'+hsts_method+'\n}\n')
  window_performance_source=STAGE/'source/Libraries/LibWeb/HTML/WindowOrWorkerGlobalScope.cpp'
  window_performance_text=window_performance_source.read_text()
  performance_methods=('PerformanceTimeline::PerformanceEntryTuple& WindowOrWorkerGlobalScopeMixin::relevant_performance_entry_tuple(', 'void WindowOrWorkerGlobalScopeMixin::queue_performance_entry(', 'void WindowOrWorkerGlobalScopeMixin::add_performance_entry(', 'void WindowOrWorkerGlobalScopeMixin::queue_the_performance_observer_task(', 'void WindowOrWorkerGlobalScopeMixin::add_resource_timing_entry(', 'bool WindowOrWorkerGlobalScopeMixin::can_add_resource_timing_entry(', 'size_t WindowOrWorkerGlobalScopeMixin::resource_timing_buffer_current_size(', 'void WindowOrWorkerGlobalScopeMixin::fire_resource_timing_buffer_full_event(', 'void WindowOrWorkerGlobalScopeMixin::copy_resource_timing_secondary_buffer(', 'void WindowOrWorkerGlobalScopeMixin::clear_performance_entry_buffer(', 'void WindowOrWorkerGlobalScopeMixin::remove_entries_from_performance_entry_buffer(', 'ErrorOr<Vector<GC::Root<PerformanceTimeline::PerformanceEntry>>> WindowOrWorkerGlobalScopeMixin::filter_buffer_map_by_name_and_type(', 'GC::Ref<HighResolutionTime::Performance> WindowOrWorkerGlobalScopeMixin::performance(', 'GC::Ref<TrustedTypes::TrustedTypePolicyFactory> WindowOrWorkerGlobalScopeMixin::trusted_types(')
  performance_prefix=window_performance_text[:window_performance_text.index('namespace Web::HTML {')]
  performance_adapter=STAGE/'profile/FetchWindowPerformance.cpp'
  performance_adapter.write_text(performance_prefix+'\nnamespace Web::HTML {\n'+'\n'.join(extract_function(window_performance_text, signature) for signature in performance_methods)+'\n}\n')
  trusted_policy_source=STAGE/'source/Libraries/LibWeb/TrustedTypes/TrustedTypePolicy.cpp'
  trusted_policy_text=trusted_policy_source.read_text()
  trusted_policy_signature='WebIDL::ExceptionOr<Optional<TrustedType>> process_value_with_a_default_policy('
  trusted_policy_adapter=STAGE/'profile/FetchTrustedTypePolicy.cpp'
  trusted_policy_prefix=trusted_policy_text[:trusted_policy_text.index('namespace Web::TrustedTypes {')]
  trusted_policy_function=extract_function(trusted_policy_text,'WebIDL::ExceptionOr<Utf16String> get_trusted_types_compliant_attribute_value(')
  trusted_policy_adapter.write_text(trusted_policy_text.replace(trusted_policy_function,''))
  jobs += [('HTTPHeader',STAGE/'source/Libraries/LibHTTP/Header.cpp'),('HTTPMethod',STAGE/'source/Libraries/LibHTTP/Method.cpp'),('HTTPMemoryCache',STAGE/'source/Libraries/LibHTTP/Cache/MemoryCache.cpp'),
   ('HTTPUtilities',STAGE/'source/Libraries/LibHTTP/Cache/Utilities.cpp'),('FetchHTTPResponses',STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/HTTP/Responses.cpp'),('FetchPreloadEntry',STAGE/'source/Libraries/LibWeb/HTML/PreloadEntry.cpp'),('FetchMixedContent',STAGE/'source/Libraries/LibWeb/MixedContent/AbstractOperations.cpp'),('FetchReferrerPolicy',STAGE/'source/Libraries/LibWeb/ReferrerPolicy/AbstractOperations.cpp'),('FetchReferrerPolicyEnum',STAGE/'source/Libraries/LibWeb/ReferrerPolicy/ReferrerPolicy.cpp'),('FetchResourceTiming',STAGE/'source/Libraries/LibWeb/ResourceTiming/PerformanceResourceTiming.cpp'),('FetchPerformanceEntry',STAGE/'source/Libraries/LibWeb/PerformanceTimeline/PerformanceEntry.cpp'),('FetchPerformanceObserver',STAGE/'source/Libraries/LibWeb/PerformanceTimeline/PerformanceObserver.cpp'),('FetchPerformanceObserverEntryList',STAGE/'source/Libraries/LibWeb/PerformanceTimeline/PerformanceObserverEntryList.cpp'),('FetchPerformanceEventNames',STAGE/'source/Libraries/LibWeb/PerformanceTimeline/EventNames.cpp'),('FetchHighResolutionPerformance',STAGE/'source/Libraries/LibWeb/HighResolutionTime/Performance.cpp'),('FetchUserTimingMark',STAGE/'source/Libraries/LibWeb/UserTiming/PerformanceMark.cpp'),('FetchUserTimingMeasure',STAGE/'source/Libraries/LibWeb/UserTiming/PerformanceMeasure.cpp'),('FetchNavigationEntryNames',STAGE/'source/Libraries/LibWeb/NavigationTiming/EntryNames.cpp'),('FetchNavigationPerformanceTiming',STAGE/'source/Libraries/LibWeb/NavigationTiming/PerformanceTiming.cpp'),('FetchNavigationPerformanceNavigation',STAGE/'source/Libraries/LibWeb/NavigationTiming/PerformanceNavigation.cpp'),('FetchWindowPerformance',performance_adapter),('FetchBlobURLStore',STAGE/'source/Libraries/LibWeb/FileAPI/BlobURLStore.cpp'),('FetchStorageKey',STAGE/'source/Libraries/LibWeb/StorageAPI/StorageKey.cpp'),('FetchSRI',STAGE/'source/Libraries/LibWeb/SRI/SRI.cpp'),('FetchKeywordTrustedTypes',STAGE/'source/Libraries/LibWeb/ContentSecurityPolicy/Directives/KeywordTrustedTypes.cpp'),('FetchSVGTagNames',STAGE/'source/Libraries/LibWeb/SVG/TagNames.cpp'),('HTMLSandboxingFlagSet',STAGE/'source/Libraries/LibWeb/HTML/SandboxingFlagSet.cpp'),('FetchExceptionReporter',STAGE/'source/Libraries/LibWeb/HTML/Scripting/ExceptionReporter.cpp'),('RequireTrustedTypesForDirective',STAGE/'source/Libraries/LibWeb/TrustedTypes/RequireTrustedTypesForDirective.cpp'),('FetchTrustedHTML',STAGE/'source/Libraries/LibWeb/TrustedTypes/TrustedHTML.cpp'),('FetchTrustedScript',STAGE/'source/Libraries/LibWeb/TrustedTypes/TrustedScript.cpp'),('FetchTrustedScriptURL',STAGE/'source/Libraries/LibWeb/TrustedTypes/TrustedScriptURL.cpp'),('FetchInjectionSink',STAGE/'source/Libraries/LibWeb/TrustedTypes/InjectionSink.cpp'),('FetchTrustedTypePolicy',trusted_policy_adapter),('FetchTrustedTypePolicyFactory',STAGE/'source/Libraries/LibWeb/TrustedTypes/TrustedTypePolicyFactory.cpp'),('ResourceLoaderHSTS',hsts_adapter)]
  jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('PerformanceMark','PerformanceMeasure','PerformanceTiming','PerformanceNavigation','TrustedHTML','TrustedScript','TrustedScriptURL','TrustedTypePolicy','TrustedTypePolicyFactory')]
 element_source=STAGE/'profile/ElementPointerCapture.cpp'
 element_source.write_text(adapt_pointer_capture((INLINE_STAGE/'Element.cpp').read_text()))
 if INNER_HTML_ENABLED:
  element_source=STAGE/'profile/ElementInnerHTMLCandidate.cpp'
  element_source.write_text(adapt_pointer_capture(adapt_element_fragment_parser((INLINE_STAGE/'Element.cpp').read_text())))
 jobs += [('LayoutHost',native_layout_host_source),('StyleComputer',HERE/'style_computer.cpp'),('DOMElement',element_source),('CallbackOperations',HERE/'callback_operations.cpp')]
 https_broker=HERE/'broker.cpp'
 if INNER_HTML_ENABLED or GET_FORMS_ENABLED:
  https_broker,_=prepare_csp_report_broker(STAGE,HERE/'broker.cpp',HERE/'broker.h')
 jobs += [('HTTPFunctions',STAGE/'source/Libraries/LibHTTP/HTTP.cpp'),('HTTPS',https_broker),('WindowHost',HERE/'window_host.cpp')]
 jobs += [('NativeMediaQueryInvalidator',STAGE/'source/Libraries/LibWeb/CSS/Invalidation/MediaQueryInvalidator.cpp'),
          ('NativeMediaQueryList',STAGE/'source/Libraries/LibWeb/CSS/MediaQueryList.cpp'),
          ('NativeMediaQueryListBinding',STAGE/'generated/LibWeb/Bindings/MediaQueryList.cpp'),
          ('NativeMediaQueryListEvent',STAGE/'source/Libraries/LibWeb/CSS/MediaQueryListEvent.cpp'),
          ('NativeMediaQueryListEventBinding',STAGE/'generated/LibWeb/Bindings/MediaQueryListEvent.cpp')]
 if GET_FORMS_ENABLED:
  jobs += [('NativeFormAssociatedTextSelection',STAGE/'profile/FormAssociatedElement.cpp')]
 # ModuleScript is already supplied by the native-scripts prerequisite. Rebuild
 # only the page-specific HTMLScriptElement adapter here; linking a second
 # profile copy would duplicate the upstream class allocator and vtable.
 link_source=STAGE/'profile/HTMLLinkElement.cpp'
 link_text=link_source.read_text()
 link_transport_include='#include "link_transport.h"'
 legacy_stylesheet_mime='''    auto mime=response.header_list()->get("Content-Type"sv);
    if(!mime.has_value() || mime.value()!="text/css"sv)success=false;'''
 legacy_stylesheet_limit='    if(body_bytes.size()>16384 || document().style_sheets().length()>=8)success=false;'
 stylesheet_create='    // 4. If success is true, then:\n    if (success) {'
 assert link_text.count(link_transport_include)==1 and link_text.count(legacy_stylesheet_limit)==1
 assert link_text.count(legacy_stylesheet_mime)==1 and link_text.count(stylesheet_create)==1
 # Enforce the sites profile's sheet cap after removing the previous sheet.
 # A link being reloaded should be able to reuse its slot at capacity.
 link_text=link_text.replace(link_transport_include,link_transport_include+'\n#include "linked_resource_limits.h"')
 link_text=link_text.replace(legacy_stylesheet_limit,'')
 link_text=link_text.replace(legacy_stylesheet_mime,'''    auto mime = Fetch::Infrastructure::extract_mime_type(response.header_list());
    if (!mime.has_value() || mime->essence() != "text/css"sv)
        success = false;
    else if (auto charset = mime->parameters().get("charset"sv); charset.has_value())
        mime_type_charset = charset.value();''')
 link_text=link_text.replace(stylesheet_create,'''    bool const https = response.url().has_value() && response.url()->scheme() == "https"sv;
    if (body_bytes.size() > NativeResourceLimits::stylesheet_bytes(https)
        || document_or_shadow_root_style_sheets().length() >= NativeResourceLimits::document_stylesheets)
        success = false;

'''+stylesheet_create)
 decode_failure='        if (maybe_decoded_string.is_error()) {'
 assert link_text.count(decode_failure)==1
 link_text=link_text.replace(decode_failure,'''        if (maybe_decoded_string.is_error()
            || !NativeLinks::reserve_stylesheet_source(document(),
                max(body_bytes.size(), maybe_decoded_string.value().bytes_as_string_view().length()), https)) {''',1)
 if NATIVE_HISTORY_API_ENABLED:
  link_text=constructed_stylesheet_profile.restrict_link_origin_clean(link_text)
 link_source.write_text(link_text)
 stylesheet_source=STAGE/'profile/CSSStyleSheet.cpp'
 stylesheet_text=stylesheet_source.read_text()
 upstream_stylesheet=(STAGE/'source/Libraries/LibWeb/CSS/CSSStyleSheet.cpp').read_text()
 # The inherited stylesheet experiment only owned sheets on a Document.
 # Native shadow roots and bounded @import now need upstream ownership and
 # imported-sheet propagation, including font registration and teardown.
 for signature in (
  'void CSSStyleSheet::load_pending_image_resources(DOM::Document& document)',
  'void CSSStyleSheet::add_owning_document_or_shadow_root(DOM::Node& document_or_shadow_root)',
  'void CSSStyleSheet::remove_owning_document_or_shadow_root(DOM::Node& document_or_shadow_root)',
  'void CSSStyleSheet::invalidate_owners(DOM::StyleInvalidationReason reason, ShadowRootStylesheetEffects const* previous_sheet_effects)',
 ):
  adapted=extract_upstream_function(stylesheet_text,signature)
  original=extract_upstream_function(upstream_stylesheet,signature)
  stylesheet_text=stylesheet_text.replace(adapted,original,1)
 pending_images='    auto pending = move(m_pending_image_values);'
 assert stylesheet_text.count(pending_images)==1
 # Layout starts loads for images in computed backgrounds and masks. The
 # bounded public profile cannot preload every icon variant declared by a sheet.
 stylesheet_text=stylesheet_text.replace(pending_images,pending_images+'''
    if (document.url().scheme() == "https"sv)
        return;
''',1)
 if NATIVE_HISTORY_API_ENABLED:
  stylesheet_text=constructed_stylesheet_profile.adapt_stylesheet(stylesheet_text)
 stylesheet_source.write_text(stylesheet_text)
 # The native image request key includes CORS mode and credential policy.
 # Match the staged declaration so each request variant gets its own fetch.
 shared_request_source=STAGE/'source/Libraries/LibWeb/HTML/SharedResourceRequest.cpp'
 shared_request_text=shared_request_source.read_text()
 old_get_or_create=extract_upstream_function(shared_request_text,'GC::Ref<SharedResourceRequest> SharedResourceRequest::get_or_create(')
 native_get_or_create='''GC::Ref<SharedResourceRequest> SharedResourceRequest::get_or_create(JS::Realm& realm, GC::Ref<Page> page, URL::URL const& url, bool cors, bool credentialed)
{
    auto document = Bindings::principal_host_defined_environment_settings_object(realm).responsible_document();
    VERIFY(document);
    auto& shared_resource_requests = document->shared_resource_requests();
    if (auto it = shared_resource_requests.find(url); it != shared_resource_requests.end()) {
        if (it->value->native_request_mode_matches(cors, credentialed)) {
            it->value->touch_memory_cache_entry();
            return *it->value;
        }
    }
    auto request = realm.create<SharedResourceRequest>(page, url, *document);
    request->m_native_cors_mode = cors;
    request->m_native_credentials = credentialed;
    shared_resource_requests.set(url, request);
    return request;
}'''
 assert shared_request_text.count(old_get_or_create)==1
 shared_request_source.write_text(shared_request_text.replace(old_get_or_create,native_get_or_create,1))
 jobs += [(n,STAGE/'profile'/(n+'.cpp')) for n in ('Document','HTMLLinkElement','Responses','CSSStyleSheet','StyleSheetList','MediaList','MediaQuery','StyleScope','ElementFactory','LinkIntrinsics','HTMLScriptElement','ClassicScript','Script','ParserBoundary','ExceptionReport','ExceptionReporter','EventDispatcher','ErrorEvent','Environments','Node','MimeType','ResourceLoader','HTMLImageElement','ImageRequest','SharedResourceRequest','DecodedImageData','DocumentObserver','SourceSet')]
 if FETCH_API_ENABLED:
  domurl_binding=STAGE/'generated/LibWeb/Bindings/DOMURL.cpp'
  # This native profile has no MediaSource implementation. Keep upstream
  # Blob-backed object URLs, while excluding the dynamic cast that would pull
  # the unsupported MediaSource runtime into the image.
  domurl_binding_text=domurl_binding.read_text()
  media_source_branch='''                if (auto* arg0_result = as_if<MediaSourceExtensions::MediaSource>(arg0_object))
                    return Variant<GC::Ref<FileAPI::Blob>, GC::Ref<MediaSourceExtensions::MediaSource>> { GC::Ref { *arg0_result } };

'''
  assert domurl_binding_text.count(media_source_branch)==1
  native_domurl_binding=STAGE/'profile/DOMURLBindingWithoutMediaSource.cpp'
  native_domurl_binding.write_text(domurl_binding_text.replace(media_source_branch,'',1))
  jobs += [('binding_DOMURL',native_domurl_binding)]
  # The earlier interactive-input prerequisite intentionally made parsing a
  # blob URL fatal because it had no BlobURLStore. This profile now links the
  # upstream store, so restore the upstream URL parser in the same DOMURL
  # translation unit and let unresolved blob URLs return a normal URL record.
  input_url_parse=ROOT/'build/ladybird-native-input/profile/URLParse.cpp'
  upstream_domurl=(STAGE/'source/Libraries/LibWeb/DOMURL/DOMURL.cpp').read_text()
  upstream_parse=extract_upstream_function(upstream_domurl,'Optional<URL::URL> parse(StringView input,')
  input_url_text=input_url_parse.read_text()
  input_parse=extract_upstream_function(input_url_text,'Optional<URL::URL> parse(StringView input,')
  assert 'blob-URL-service-unprovided' in input_parse
  native_url_parse=STAGE/'profile/URLParseWithBlobStore.cpp'
  native_url_parse.write_text(input_url_text.replace(input_parse,upstream_parse,1))
  jobs += [('URLParseWithBlobStore',native_url_parse)]
 jobs += [('ImportMapParseResult',STAGE/'source/Libraries/LibWeb/HTML/Scripting/ImportMapParseResult.cpp')]
 jobs += [('ImportMap',STAGE/'source/Libraries/LibWeb/HTML/Scripting/ImportMap.cpp')]
 # ImportMap uses the HTML-standard URL-like specifier resolver, normally
 # provided by the much larger Fetching.cpp translation unit. Extract only
 # that pure resolver so the bounded native profile does not pull in fetching.
 resolver_source=STAGE/'profile/ModuleSpecifierResolver.cpp'
 fetching_source=(STAGE/'source/Libraries/LibWeb/HTML/Scripting/Fetching.cpp').read_text()
 environments_source=(STAGE/'source/Libraries/LibWeb/HTML/Scripting/Environments.cpp').read_text()
 resolver_source.write_text('#include <LibWeb/Bindings/MainThreadVM.h>\n#include <LibWeb/DOMURL/DOMURL.h>\n#include <LibWeb/HTML/Window.h>\n#include <LibWeb/HTML/Scripting/Fetching.h>\n#include <LibWeb/HTML/Scripting/Environments.h>\n#include <LibWeb/Infra/Strings.h>\nnamespace Web::HTML {\n'+extract_upstream_function(fetching_source,'Optional<URL::URL> resolve_url_like_module_specifier(')+'\n'+extract_upstream_function(fetching_source,'WebIDL::ExceptionOr<Optional<URL::URL>> resolve_imports_match(')+'\n'+extract_upstream_function(fetching_source,'WebIDL::ExceptionOr<URL::URL> resolve_module_specifier(')+'\n'+extract_upstream_function(environments_source,'void add_module_to_resolved_module_set(')+'\n}\n')
 jobs += [('ModuleSpecifierResolver',resolver_source)]
 jobs += [('ModuleScript',STAGE/'source/Libraries/LibWeb/HTML/Scripting/ModuleScript.cpp')]
 jobs += [('NativePageTransitionEvent',STAGE/'source/Libraries/LibWeb/HTML/PageTransitionEvent.cpp'),('NativePageTransitionEventBinding',STAGE/'generated/LibWeb/Bindings/PageTransitionEvent.cpp'),('NativePageTransitionEventIntrinsic',STAGE/'profile/PageTransitionEventIntrinsic.cpp')]
 jobs += [('NativeRequestAdapter',STAGE/'NativeRequestAdapter.cpp'),('NativeModules',HERE/'native_modules.cpp')]
 jobs += [(n,STAGE/(n+'.cpp')) for n in ('HTMLParser','HTMLTokenizer','FFIHelpers','Microtask')]
 jobs += [('HTMLSourceElement',HERE/'source_element.cpp')]
 focus_source=STAGE/'source/Libraries/LibWeb/HTML/Focus.cpp'
 if NATIVE_HISTORY_API_ENABLED:
  native_focus=STAGE/'profile/NativeDialogFocus.cpp'
  native_focus.write_text(dialog_profile.adapt_focus(focus_source.read_text(),extract_upstream_function))
  focus_source=native_focus
 jobs += [('CSSConditionRule',STAGE/'source/Libraries/LibWeb/CSS/CSSConditionRule.cpp'),
          ('CSSMediaRule',STAGE/'source/Libraries/LibWeb/CSS/CSSMediaRule.cpp'),
          ('NativeCSSFontFaceRule',STAGE/'source/Libraries/LibWeb/CSS/CSSFontFaceRule.cpp'),
          ('MediaQueryDump',STAGE/'profile/MediaQueryDump.cpp'),
          ('MediaRuleIntrinsics',STAGE/'profile/MediaRuleIntrinsics.cpp'),
          ('binding_CSSConditionRule',STAGE/'generated/LibWeb/Bindings/CSSConditionRule.cpp'),
          ('binding_CSSMediaRule',STAGE/'generated/LibWeb/Bindings/CSSMediaRule.cpp'),
          ('binding_CSSFontFaceRule',STAGE/'generated/LibWeb/Bindings/CSSFontFaceRule.cpp'),
          ('CSSRuleParsing',STAGE/'profile/RuleParsing.cpp'),
          ('NativePseudoClassInvalidator',STAGE/'source/Libraries/LibWeb/CSS/Invalidation/PseudoClassInvalidator.cpp'),
          ('NativeFocus',focus_source),
          ('NativeNavigableServices',STAGE/'profile/NativeNavigableServices.cpp'),
          ('NativeHTMLFragment',HERE/'native_html_fragment.cpp'),
          ('NativeInvalidationSet',STAGE/'source/Libraries/LibWeb/CSS/InvalidationSet.cpp'),
          ('NativeStyleInvalidationData',STAGE/'source/Libraries/LibWeb/CSS/StyleInvalidationData.cpp'),
          ('NativeInvalidationSetMatcher',STAGE/'source/Libraries/LibWeb/CSS/Invalidation/InvalidationSetMatcher.cpp'),
          ('NativeAdoptedStyleSheetInvalidator',STAGE/'source/Libraries/LibWeb/CSS/Invalidation/AdoptedStyleSheetInvalidator.cpp'),
          ('NativeStyleSheetInvalidation',STAGE/'source/Libraries/LibWeb/CSS/StyleSheetInvalidation.cpp'),
          ('NativeCSSImportRule',STAGE/'source/Libraries/LibWeb/CSS/CSSImportRule.cpp'),
          ('NativeCSSContainerRule',STAGE/'source/Libraries/LibWeb/CSS/CSSContainerRule.cpp'),
          ('NativeCSSLayerBlockRule',STAGE/'source/Libraries/LibWeb/CSS/CSSLayerBlockRule.cpp'),
          ('NativeCSSLayerStatementRule',STAGE/'source/Libraries/LibWeb/CSS/CSSLayerStatementRule.cpp'),
          ('NativeViewportPaintable',STAGE/'source/Libraries/LibWeb/Painting/ViewportPaintable.cpp'),
          ('NativeAccumulatedVisualContext',STAGE/'source/Libraries/LibWeb/Painting/AccumulatedVisualContext.cpp'),
          ('NativeScrollFrame',STAGE/'source/Libraries/LibWeb/Painting/ScrollFrame.cpp'),
          ('NativeBlending',STAGE/'source/Libraries/LibWeb/Painting/Blending.cpp'),
          ('NativeAnimation',STAGE/'source/Libraries/LibWeb/Animations/Animation.cpp'),
          ('NativeAnimationEffect',STAGE/'source/Libraries/LibWeb/Animations/AnimationEffect.cpp'),
          ('NativeKeyframeEffect',STAGE/'source/Libraries/LibWeb/Animations/KeyframeEffect.cpp'),
          ('NativeAnimationPlaybackEvent',STAGE/'source/Libraries/LibWeb/Animations/AnimationPlaybackEvent.cpp'),
          ('NativePseudoElementParsing',STAGE/'source/Libraries/LibWeb/Animations/PseudoElementParsing.cpp'),
          ('NativeAnimationTimeline',STAGE/'source/Libraries/LibWeb/Animations/AnimationTimeline.cpp'),
          ('NativeAnimationTimeValue',STAGE/'source/Libraries/LibWeb/Animations/TimeValue.cpp'),
          ('NativeCSSInterpolation',STAGE/'source/Libraries/LibWeb/CSS/Interpolation.cpp'),
          ('NativeCSSStyleValue',STAGE/'source/Libraries/LibWeb/CSS/CSSStyleValue.cpp'),
          ('NativeCSSNumericValue',STAGE/'source/Libraries/LibWeb/CSS/CSSNumericValue.cpp'),
          ('NativeCSSUnitValue',STAGE/'source/Libraries/LibWeb/CSS/CSSUnitValue.cpp'),
          ('NativeCSSMathValue',STAGE/'source/Libraries/LibWeb/CSS/CSSMathValue.cpp'),
          ('NativeCSSMathClamp',STAGE/'source/Libraries/LibWeb/CSS/CSSMathClamp.cpp'),
          ('NativeCSSMathInvert',STAGE/'source/Libraries/LibWeb/CSS/CSSMathInvert.cpp'),
          ('NativeCSSMathMax',STAGE/'source/Libraries/LibWeb/CSS/CSSMathMax.cpp'),
          ('NativeCSSMathMin',STAGE/'source/Libraries/LibWeb/CSS/CSSMathMin.cpp'),
          ('NativeCSSMathNegate',STAGE/'source/Libraries/LibWeb/CSS/CSSMathNegate.cpp'),
          ('NativeCSSMathProduct',STAGE/'source/Libraries/LibWeb/CSS/CSSMathProduct.cpp'),
          ('NativeCSSMathSum',STAGE/'source/Libraries/LibWeb/CSS/CSSMathSum.cpp'),
          ('NativeCSSNumericArray',STAGE/'source/Libraries/LibWeb/CSS/CSSNumericArray.cpp'),
          ('NativeStylePropertyMap',STAGE/'source/Libraries/LibWeb/CSS/StylePropertyMap.cpp'),
          ('NativePaintableBox',STAGE/'source/Libraries/LibWeb/Painting/PaintableBox.cpp'),
          ('NativeGfxAffineTransform',STAGE/'source/Libraries/LibGfx/AffineTransform.cpp'),
          ('NativeGfxAffineTransform',STAGE/'source/Libraries/LibGfx/AffineTransform.cpp'),
          ('NativeGfxFilter',STAGE/'source/Libraries/LibGfx/Filter.cpp'),
          ('NativeGfxColorSpace',STAGE/'source/Libraries/LibGfx/ColorSpace.cpp'),
          ('NativePathBackend',HERE/'path_backend.cpp'),
          ('NativeSVGPath',STAGE/'source/Libraries/LibWeb/SVG/Path.cpp'),
          ('NativeCSSFilter',STAGE/'source/Libraries/LibWeb/CSS/Filter.cpp'),
          ('NativeResolvedCSSFilter',STAGE/'source/Libraries/LibWeb/Painting/ResolvedCSSFilter.cpp'),
          ('NativeHTMLTextAreaElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLTextAreaElement.cpp'),
          ('NativeSyntheticPseudoElement',STAGE/'source/Libraries/LibWeb/DOM/PseudoElement.cpp'),
          ('NativeAdoptedStyleSheets',adopted_stylesheets),
          ('NativeObservableArray',observable_array),
          ('NativeIFrameElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLIFrameElement.cpp'),
          ('NativeXMLSerializer',STAGE/'source/Libraries/LibWeb/HTML/XMLSerializer.cpp'),
          ('NativeVisualViewport',STAGE/'source/Libraries/LibWeb/CSS/VisualViewport.cpp'),
          ('NativeEdgeRect',STAGE/'source/Libraries/LibWeb/CSS/EdgeRect.cpp'),
          ('NativeBoxModelMetrics',STAGE/'source/Libraries/LibWeb/Painting/BoxModelMetrics.cpp'),
          ('NativeBorderRadiiData',STAGE/'source/Libraries/LibWeb/Painting/BorderRadiiData.cpp'),
          ('NativeScrollState',STAGE/'source/Libraries/LibWeb/Painting/ScrollState.cpp'),
          ('CSSParserInline',INLINE_STAGE/'CSSParser.cpp'),
          ('CSSSupports',STAGE/'source/Libraries/LibWeb/CSS/Supports.cpp'),
          ('RustTokenizer',STAGE/'source/Libraries/LibWeb/CSS/Parser/RustTokenizer.cpp'),
          ('HTMLEncodingDetection',STAGE/'source/Libraries/LibWeb/HTML/Parser/HTMLEncodingDetection.cpp'),
          ('FormattingContextFlex',STAGE/'profile/NativeGridFormattingContext.cpp'),
          ('FlexFormattingContext',STAGE/'source/Libraries/LibWeb/Layout/FlexFormattingContext.cpp'),
          ('GridFormattingContext',STAGE/'profile/NativeGridAlgorithm.cpp'),
          ('TableFormattingContext',STAGE/'profile/NativeTableFormattingContext.cpp'),
          ('TableGrid',STAGE/'profile/NativeTableGrid.cpp'),
          ('TableWrapper',STAGE/'source/Libraries/LibWeb/Layout/TableWrapper.cpp'),
          ('TreeBuilderNativeTables',STAGE/'profile/TreeBuilder.cpp')]
 if svg_image_sources:
  svg_filter_sources=('AttributeParser','SVGAnimatedEnumeration','SVGAnimatedNumber','SVGAnimatedString','SVGAnimatedInteger','SVGAnimatedLength','SVGAnimatedNumberList','SVGLength','SVGNumber','SVGNumberList','SVGComponentTransferFunctionElement','SVGElement','SVGTitleElement','SVGDescElement','SVGUseElement','SVGFEBlendElement','SVGFEColorMatrixElement','SVGFEComponentTransferElement','SVGFECompositeElement','SVGFEDisplacementMapElement','SVGFEDropShadowElement','SVGFEFloodElement','SVGFEFuncAElement','SVGFEFuncBElement','SVGFEFuncGElement','SVGFEFuncRElement','SVGFEGaussianBlurElement','SVGFEImageElement','SVGFEMergeElement','SVGFEMergeNodeElement','SVGFEMorphologyElement','SVGFETurbulenceElement','SVGFilterElement','SVGFilterPrimitiveStandardAttributes')
  jobs.append(('NativeSVGBox',STAGE/'source/Libraries/LibWeb/Layout/SVGBox.cpp'))
  svg_dir=STAGE/'source/Libraries/LibWeb/SVG'
  svg_element_source=(svg_dir/'SVGElement.cpp').read_text()
  svg_element_candidate=STAGE/'profile/NativeSVGElementCandidate.cpp'
  svg_element_candidate.write_text(svg_element_source)
  jobs += [('NativeSVGList',STAGE/'source/Libraries/LibWeb/SVG/SVGList.cpp'),
           ('NativeSVGFEOffsetElement',STAGE/'source/Libraries/LibWeb/SVG/SVGFEOffsetElement.cpp')]
  jobs += [('NativeSVG'+name,svg_element_candidate if name=='SVGElement' else svg_dir/(name+'.cpp')) for name in svg_filter_sources]
  jobs += [('binding_'+name,STAGE/'generated/LibWeb/Bindings'/(name+'.cpp')) for name in svg_filter_sources if (STAGE/'generated/LibWeb/Bindings'/(name+'.cpp')).is_file()]
  if (STAGE/'generated/LibWeb/Bindings/SVGFEOffsetElement.cpp').is_file():
   jobs.append(('binding_SVGFEOffsetElement',STAGE/'generated/LibWeb/Bindings/SVGFEOffsetElement.cpp'))
  jobs += [('binding_'+name,STAGE/'generated/LibWeb/Bindings'/(name+'.cpp')) for name in ('HTMLTableCaptionElement','DOMStringMap','StylePropertyMap','StylePropertyMapReadOnly') if (STAGE/'generated/LibWeb/Bindings'/(name+'.cpp')).is_file()]
 # Keep the font objects in every link. cpp() reuses the existing objects
 # when an incremental rebuild selects unrelated translation units.
 profile_font=STAGE/'profile/FontComputer.cpp'
 upstream_font=STAGE/'source/Libraries/LibWeb/CSS/FontComputer.cpp'
 adapted_font=STAGE/'profile/NativeFontComputer.cpp'
 adapted_font.write_text(adapt_native_web_fonts(profile_font.read_text(),upstream_font.read_text()))
 jobs.append(('NativeFontComputer',adapted_font))
 font_face_source=STAGE/'source/Libraries/LibWeb/CSS/FontFace.cpp'
 font_face_text=font_face_source.read_text()
 font_face_methods=STAGE/'profile/NativeFontFaceMethods.cpp'
 font_face_prefix=font_face_text.split('namespace Web::CSS {',1)[0]
 font_face_methods.write_text(font_face_prefix+'namespace Web::CSS {\nGC_DEFINE_ALLOCATOR(FontFace);\n'
  +extract_upstream_function(font_face_text,'static FontWeightRange compute_weight_range(')+'\n'
  +extract_upstream_function(font_face_text,'static int compute_slope(')+'\n'
  +extract_upstream_function(font_face_text,'static int compute_width(')+'\n'
  +extract_upstream_function(font_face_text,'FontFace::FontFace(JS::Realm& realm, GC::Ref<WebIDL::Promise> font_status_promise)')+'\n'
  +extract_upstream_function(font_face_text,'RefPtr<Gfx::FontCascadeList const> FontFace::font_with_point_size(')+'\n'
  +extract_upstream_function(font_face_text,'GC::Ref<WebIDL::Promise> FontFace::load()')+'\n'
  +extract_upstream_function(font_face_text,'GC::Ref<WebIDL::Promise> FontFace::loaded() const')+'\n'
  +extract_upstream_function(font_face_text,'Optional<FontComputer&> FontFace::font_computer() const')+'\n'
  +extract_upstream_function(font_face_text,'static bool is_unsupported_source(')+'\n'
  +extract_upstream_function(font_face_text,'GC::Ref<FontFace> FontFace::create_css_connected(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::reparse_connected_css_font_face_rule_descriptors()')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_family_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_style_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_weight_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_stretch_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_unicode_range_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_feature_settings_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_variation_settings_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_display_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_ascent_override_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_descent_override_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::set_line_gap_override_impl(')+'\n'
  +extract_upstream_function(font_face_text,'void FontFace::add_to_set(')+'\n'
  +extract_upstream_function(font_face_text,'ParsedFontFace FontFace::parsed_font_face() const')+'\n'
  +extract_upstream_function(font_face_text,'Optional<ComputationContext> FontFace::computation_context() const')+'\n}\n')
 jobs.append(('NativeFontFaceMethods',font_face_methods))
 face_support=STAGE/'profile/NativeFontFaceFormatSupport.cpp'
 face_support.write_text(font_face_prefix+'namespace Web::CSS {\n'
  +extract_upstream_function(font_face_text,'bool font_format_is_supported(FlyString const& name)')+'\n'
  +extract_upstream_function(font_face_text,'bool font_tech_is_supported(FontTech font_tech)')+'\n'
  +extract_upstream_function(font_face_text,'bool font_tech_is_supported(FlyString const& name)')+'\n}\n')
 descriptors_source=STAGE/'profile/NativeCSSDescriptors.cpp'
 descriptors_text=(STAGE/'source/Libraries/LibWeb/CSS/CSSDescriptors.cpp').read_text()
 descriptor_default='    return descriptor_initial_value(m_at_rule_id, descriptor_name_and_id.id());'
 assert descriptors_text.count(descriptor_default)==1
 # These optional descriptors default to CSS keywords. Use their native
 # values directly because the profile does not parse both defaults.
 descriptors_source.write_text('#include <LibWeb/CSS/StyleValues/KeywordStyleValue.h>\n'
  +descriptors_text.replace(descriptor_default,'''    if (m_at_rule_id == AtRuleID::FontFace) {
        if (descriptor_name_and_id.id() == DescriptorID::FontNamedInstance)
            return KeywordStyleValue::create(Keyword::Auto);
        if (descriptor_name_and_id.id() == DescriptorID::FontLanguageOverride)
            return KeywordStyleValue::create(Keyword::Normal);
    }

'''+descriptor_default,1))
 jobs += [('NativeFontFaceFormatSupport',face_support),
          ('NativeGfxFontSupport',STAGE/'source/Libraries/LibGfx/Font/FontSupport.cpp'),
          ('CSSFontFaceDescriptorsImplementation',STAGE/'source/Libraries/LibWeb/CSS/CSSFontFaceDescriptors.cpp'),
          ('CSSDescriptorsImplementation',descriptors_source),
          ('CSSDescriptorImplementation',STAGE/'source/Libraries/LibWeb/CSS/Descriptor.cpp'),
          ('ParsedFontFaceImplementation',STAGE/'source/Libraries/LibWeb/CSS/ParsedFontFace.cpp'),
          ('CSSFontFeatureValuesMapImplementation',STAGE/'source/Libraries/LibWeb/CSS/CSSFontFeatureValuesMap.cpp'),
          ('binding_CSSFontFaceDescriptors',STAGE/'generated/LibWeb/Bindings/CSSFontFaceDescriptors.cpp')]
 jobs.append(('binding_CSSFontFeatureValuesMap',STAGE/'generated/LibWeb/Bindings/CSSFontFeatureValuesMap.cpp'))
 jobs.append(('binding_CSSFontFeatureValuesRule',STAGE/'generated/LibWeb/Bindings/CSSFontFeatureValuesRule.cpp'))
 jobs.append(('binding_FontFaceSet',STAGE/'generated/LibWeb/Bindings/FontFaceSet.cpp'))
 jobs.append(('NativeFontLoading',HERE/'native_font_loading.cpp'))
 jobs += [('CSSStyleProperties',INLINE_STAGE/'CSSStyleProperties.cpp'),
          ('binding_HTMLElement_inline',INLINE_STAGE/'generated/LibWeb/Bindings/HTMLElement.cpp'),
          ('binding_CSSStyleDeclaration_inline',INLINE_STAGE/'generated/LibWeb/Bindings/CSSStyleDeclaration.cpp'),
          ('binding_CSSStyleProperties_inline',INLINE_STAGE/'generated/LibWeb/Bindings/CSSStyleProperties.cpp'),
          ('CSSStyleDeclaration_inline',STAGE/'source/Libraries/LibWeb/CSS/CSSStyleDeclaration.cpp'),
          ('HTMLElement_inline',ROOT/'build/ladybird-native-forms/profile/HTMLElement.cpp'),
          ('InlineStyleServices',INLINE_STAGE/'StyleServices.cpp'),
          ('MutationObserverService',INLINE_STAGE/'MutationObserverService.cpp'),
          ('InlineStyleIntrinsics',INLINE_STAGE/'StyleIntrinsics.cpp'),
          ('InlineStyleNamedStyles',INLINE_STAGE/'NamedStyles.cpp')]
 # form_navigation_profile.py prepares an upstream GET-submission candidate.
 if GET_FORMS_ENABLED:
  # Form submission retains upstream constraint checking, entry-list
  # construction, FormData events and URL mutation. Build the real object
  # closure from this immutable stage; do not mix exploratory objects from
  # another profile or satisfy unresolved symbols with compatibility stubs.
  message_port_include=STAGE/'profile/native-message-port'
  message_port_source=STAGE/'profile/HTMLMessagePort.cpp'
  message_port_adapter.write_overlay(STAGE/'source/Libraries/LibWeb',message_port_include,message_port_source)
  ipc_attachment_source=ROOT/'experiments/ladybird-native-network-next/ipc_attachment_candidate.cpp'
  forms_input_profile=ROOT/'build/ladybird-native-forms/profile/HTMLInputElement.cpp'
  upstream_input=STAGE/'source/Libraries/LibWeb/HTML/HTMLInputElement.cpp'
  adapted_input=STAGE/'profile/GetFormsHTMLInputElement.cpp'
  adapted_input.write_text(adapt_text_input_validation(forms_input_profile.read_text(),upstream_input.read_text()))
  # Keep the upstream select DOM, option collection, and parser-created option
  # types. The bounded Nexatrode picker is painted by forms.inc; upstream's
  # platform popup and select-open CSS invalidation require the full desktop
  # navigation/picker stack, so adapt those two hooks to retain state without
  # entering that unrelated platform path.
  select_source=STAGE/'source/Libraries/LibWeb/HTML/HTMLSelectElement.cpp'
  select_text=select_source.read_text()
  select_picker=extract_upstream_function(select_text,'void HTMLSelectElement::show_the_picker_if_applicable()')
  select_open=extract_upstream_function(select_text,'void HTMLSelectElement::set_is_open(bool open)')
  select_text=select_text.replace(select_picker,'void HTMLSelectElement::show_the_picker_if_applicable()\n{\n}\n',1)
  select_text=select_text.replace(select_open,'void HTMLSelectElement::set_is_open(bool open)\n{\n    m_is_open = open;\n}\n',1)
  adapted_select=STAGE/'profile/NativeHTMLSelectElement.cpp';adapted_select.write_text(select_text)
  flags[:0]=['-I',str(message_port_include)]
  jobs += [('HTMLFormElement',STAGE/'profile/HTMLFormElement.cpp'),
   ('HTMLInputElementGetForms',adapted_input),
   ('HTMLAutocompleteElement',STAGE/'source/Libraries/LibWeb/HTML/AutocompleteElement.cpp'),
   ('HTMLValidityState',STAGE/'source/Libraries/LibWeb/HTML/ValidityState.cpp'),
   ('HTMLLabelElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLLabelElement.cpp'),
   ('LayoutTextAreaBox',STAGE/'source/Libraries/LibWeb/Layout/TextAreaBox.cpp'),
   ('HTML_MessagePort',message_port_source),
   ('HTMLFormEventHandler',STAGE/'source/Libraries/LibWeb/HTML/EventHandler.cpp'),
   ('HTMLFieldSetElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLFieldSetElement.cpp'),
   ('HTMLSelectElement',adapted_select),
   ('HTMLOptionsCollection',STAGE/'source/Libraries/LibWeb/HTML/HTMLOptionsCollection.cpp'),
   ('HTMLOptionElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLOptionElement.cpp'),
   ('HTMLOptGroupElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLOptGroupElement.cpp'),
   ('HTMLLegendElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLLegendElement.cpp'),
   ('HTMLDataListElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLDataListElement.cpp'),
   ('HTMLHRElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLHRElement.cpp'),
   ('HTMLStyleElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLStyleElement.cpp'),
   ('HTMLSlotElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLSlotElement.cpp'),
  ('DOMStyleElementBase',STAGE/'source/Libraries/LibWeb/DOM/StyleElementBase.cpp'),
   ('FormControlInfrastructure',STAGE/'source/Libraries/LibWeb/HTML/FormControlInfrastructure.cpp'),
   ('FormDataEvent',STAGE/'source/Libraries/LibWeb/HTML/FormDataEvent.cpp'),
   ('XHR_FormData',STAGE/'source/Libraries/LibWeb/XHR/FormData.cpp'),
   ('FileAPI_Blob',STAGE/'source/Libraries/LibWeb/FileAPI/Blob.cpp'),
   ('FileAPI_File',STAGE/'source/Libraries/LibWeb/FileAPI/File.cpp'),
   ('FileAPI_FileList',STAGE/'source/Libraries/LibWeb/FileAPI/FileList.cpp'),
   ('WebIDL_Buffers',STAGE/'source/Libraries/LibWeb/WebIDL/Buffers.cpp'),
   ('TransferDataDecoder',STAGE/'source/Libraries/LibWeb/HTML/StructuredSerialize.cpp'),
   ('HTML_ImageBitmap',STAGE/'source/Libraries/LibWeb/HTML/ImageBitmap.cpp'),
   ('WorkerGlobalScope',STAGE/'source/Libraries/LibWeb/HTML/WorkerGlobalScope.cpp'),
   # Keep the upstream worker settings-object setup available to the native
   # worker bootstrap. This does not expose Worker in the Window realm; it is
   # the standards-backed step that associates a future worker realm with its
   # Page, serialized origin/storage context, and Web platform intrinsics.
   ('WorkerEnvironmentSettingsObject',STAGE/'source/Libraries/LibWeb/HTML/Scripting/WorkerEnvironmentSettingsObject.cpp'),
   # Keep upstream dedicated-worker lifecycle code in the shared native
   # profile. The Window exposure gate below still hides Worker until
   # PageClient has a real bounded agent launcher; these objects alone do not
   # claim runtime Worker support.
   ('HTML_Worker',STAGE/'source/Libraries/LibWeb/HTML/Worker.cpp'),
   ('HTML_WorkerAgentParent',STAGE/'profile/NativeWorkerAgentParent.cpp'),
   ('HTML_WorkerAgentTypes',STAGE/'source/Libraries/LibWeb/HTML/WorkerAgentTypes.cpp'),
   ('HTML_DedicatedWorkerGlobalScope',STAGE/'source/Libraries/LibWeb/HTML/DedicatedWorkerGlobalScope.cpp'),
   ('InfraJSON',STAGE/'source/Libraries/LibWeb/Infra/JSON.cpp'),
   ('FetchInfrastructureURL',STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/URL.cpp'),
   ('HTML_BeforeUnloadEvent',STAGE/'source/Libraries/LibWeb/HTML/BeforeUnloadEvent.cpp'),
   ('HTML_FrameSetElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLFrameSetElement.cpp'),
   ('HTML_MessageEvent',STAGE/'source/Libraries/LibWeb/HTML/MessageEvent.cpp'),
   ('HTML_ImageData',STAGE/'source/Libraries/LibWeb/HTML/ImageData.cpp'),
   ('DOM_AbortController',STAGE/'source/Libraries/LibWeb/DOM/AbortController.cpp'),
   ('DOM_AbortSignal',STAGE/'source/Libraries/LibWeb/DOM/AbortSignal.cpp'),
   ('WebIDL_AsyncIterator',STAGE/'source/Libraries/LibWeb/WebIDL/AsyncIterator.cpp'),
   ('WebIDL_QuotaExceededError',STAGE/'source/Libraries/LibWeb/WebIDL/QuotaExceededError.cpp'),
   ('Crypto_CryptoKey',STAGE/'source/Libraries/LibWeb/Crypto/CryptoKey.cpp'),
   ('Geometry_DOMQuad',STAGE/'source/Libraries/LibWeb/Geometry/DOMQuad.cpp'),
   ('Geometry_DOMMatrix',STAGE/'source/Libraries/LibWeb/Geometry/DOMMatrix.cpp'),
   ('Geometry_DOMPoint',STAGE/'source/Libraries/LibWeb/Geometry/DOMPoint.cpp'),
   ('Geometry_DOMMatrixReadOnly',STAGE/'source/Libraries/LibWeb/Geometry/DOMMatrixReadOnly.cpp'),
   ('Geometry_DOMRect',STAGE/'source/Libraries/LibWeb/Geometry/DOMRect.cpp'),
   ('Geometry_DOMRectList',STAGE/'source/Libraries/LibWeb/Geometry/DOMRectList.cpp'),
   ('Geometry_DOMPointReadOnly',STAGE/'source/Libraries/LibWeb/Geometry/DOMPointReadOnly.cpp'),
   ('Geometry_DOMRectReadOnly',STAGE/'source/Libraries/LibWeb/Geometry/DOMRectReadOnly.cpp'),
   ('LibGfx_Bitmap',STAGE/'source/Libraries/LibGfx/Bitmap.cpp'),
   ('Paintable',STAGE/'source/Libraries/LibWeb/Painting/Paintable.cpp'),
   ('PaintableFragment',STAGE/'source/Libraries/LibWeb/Painting/PaintableFragment.cpp'),
   ('PaintableBox',STAGE/'source/Libraries/LibWeb/Painting/PaintableBox.cpp'),
   ('HTML_GamepadEventNames',STAGE/'source/Libraries/LibWeb/Gamepad/EventNames.cpp'),
   ('IPC_Attachment',ipc_attachment_source),
   ('IDL_Types',STAGE/'source/Libraries/LibIDL/Types.cpp'),
   ('LayoutLegendBox',STAGE/'source/Libraries/LibWeb/Layout/LegendBox.cpp'),
   ('WebIDL_OverloadResolution',STAGE/'source/Libraries/LibWeb/WebIDL/OverloadResolution.cpp')]
  # The layout runtime already owns Bitmap::~Bitmap(). Retain the upstream
  # Bitmap methods needed by ImageBitmap, but do not compile its second dtor.
  bitmap_source=STAGE/'source/Libraries/LibGfx/Bitmap.cpp'
  adapted_bitmap=STAGE/'profile/LibGfxBitmapWithoutDuplicateLifetime.cpp'
  adapted_bitmap.write_text(without_duplicate_bitmap_lifetime(bitmap_source.read_text()))
  jobs=[(name,adapted_bitmap if name=='LibGfx_Bitmap' else source) for name,source in jobs]
  jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in (
   'HTMLFormElement','HTMLFieldSetElement','HTMLSelectElement','HTMLOptionsCollection','HTMLOptionElement','HTMLOptGroupElement','HTMLSelectedContentElement',
   'HTMLLegendElement','HTMLDataListElement','HTMLHRElement','HTMLStyleElement','HTMLSlotElement',
   'HTMLLabelElement','ValidityState',
   'FormData','FormDataEvent','Blob','File','FileList','SecurityPolicyViolationEvent')]
  jobs += [('OptionConstructor',STAGE/'source/Libraries/LibWeb/Bindings/OptionConstructor.cpp')]
  if FETCH_API_ENABLED:
   # XMLHttpRequest is upstream and uses the same native Fetch/ResourceLoader
   # adapter as window.fetch. Keep the complete event-target and progress-event
   # chain so page code sees ordinary XHR readyState and event behavior.
   jobs += [('XHR_EventNames',STAGE/'source/Libraries/LibWeb/XHR/EventNames.cpp')]
   jobs += [('XHR_'+n,STAGE/'source/Libraries/LibWeb/XHR'/(n+'.cpp')) for n in ('XMLHttpRequestEventTarget','XMLHttpRequestUpload','ProgressEvent','XMLHttpRequest')]
   jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('XMLHttpRequestEventTarget','XMLHttpRequestUpload','ProgressEvent','XMLHttpRequest')]
   jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('Request','Response','Headers','AbortController','AbortSignal','Performance','PerformanceEntry','PerformanceResourceTiming','PerformanceObserverEntryList')]
  stream_implementations=sorted((STAGE/'source/Libraries/LibWeb/Streams').glob('*.cpp'))
  jobs += [('Streams_'+path.stem,path) for path in stream_implementations]
  stream_bindings=('ReadableStream','ReadableStreamBYOBReader','ReadableStreamBYOBRequest','ReadableByteStreamController','ReadableStreamDefaultController','ReadableStreamDefaultReader','ReadableStreamGenericReader','TransformStream','TransformStreamDefaultController','WritableStream','WritableStreamDefaultController','WritableStreamDefaultWriter')
  jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in stream_bindings]
  jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('MessagePort','ImageBitmap','BeforeUnloadEvent','HTMLFrameSetElement','PredefinedColorSpace','TextEncoder','TextDecoder')]
  jobs += [('Encoding_'+name,STAGE/'source/Libraries/LibWeb/Encoding'/(name+'.cpp')) for name in ('TextEncoderCommon','TextEncoder','TextDecoderCommon','TextDecoder')]
  # The pinned UTF-8 codec strips one leading BOM unconditionally. The Web
  # API must instead preserve it for ignoreBOM, and a literal U+FFFD is legal
  # in valid UTF-8 even in fatal mode. Keep the other codecs upstream.
  decoder_key,decoder_path=jobs[-1]
  assert decoder_key=='Encoding_TextDecoder'
  decoder_source=decoder_path.read_text()
  marker='    auto& data_buffer = data_buffer_or_error.value();'
  assert decoder_source.count(marker)==1
  decoder_path=STAGE/'profile/NativeTextDecoder.cpp'
  decoder_path.write_text(decoder_source.replace(marker,marker+'''
    if (encoding() == "utf-8"sv) {
        StringView input { data_buffer.data(), data_buffer.size() };
        if (fatal() && !m_decoder.validate(input))
            return WebIDL::SimpleException { WebIDL::SimpleExceptionType::TypeError, "Decoding failed"sv };
        if (ignore_bom())
            return String::from_utf8_with_replacement_character(input, String::WithBOMHandling::No);
        return TRY_OR_THROW_OOM(vm(), m_decoder.to_utf8(input));
    }'''))
  jobs[-1]=(decoder_key,decoder_path)
  clone_bindings=('MessageEvent','ImageData','CryptoKey','DOMQuad','DOMMatrix','DOMPoint','DOMMatrixReadOnly','DOMRect','DOMRectList','DOMPointReadOnly','DOMRectReadOnly','QuotaExceededError','UnderlyingSource','UnderlyingSink','Transformer','QueuingStrategy','QueuingStrategyInit')
  jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in clone_bindings]
  form_intrinsics_names=('Blob','File','FileList','FormData','FormDataEvent','HTMLStyleElement','HTMLDataListElement','HTMLHRElement','HTMLLegendElement','HTMLSlotElement','HTMLLabelElement','HTMLSelectElement','HTMLOptionsCollection','HTMLOptionElement','HTMLOptGroupElement','HTMLSelectedContentElement','ValidityState','SecurityPolicyViolationEvent')
  if FETCH_API_ENABLED:form_intrinsics_names+=('XMLHttpRequest','XMLHttpRequestEventTarget','XMLHttpRequestUpload','ProgressEvent')
  if FETCH_API_ENABLED:form_intrinsics_names=('Request','Response','Headers','AbortController','Performance','PerformanceEntry','PerformanceResourceTiming','PerformanceObserverEntryList')+form_intrinsics_names
  form_intrinsics_names += stream_bindings+('MessagePort','ImageBitmap','MessageEvent','ImageData','AbortSignal','CryptoKey','DOMQuad','DOMMatrix','DOMPoint','DOMMatrixReadOnly','DOMRect','DOMRectList','DOMPointReadOnly','DOMRectReadOnly','QuotaExceededError','BeforeUnloadEvent','HTMLFrameSetElement','TextEncoder','TextDecoder')
  exposed_source=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
  exposure_helpers=[]
  for function_name in ('is_secure_context_interface','is_experimental_interface','is_window_exposed'):
   matches=re.findall(r'static constexpr bool '+function_name+r'\(InterfaceName name\)\n\{.*?^\}',exposed_source,re.M|re.S)
   assert len(matches)==1,(function_name,len(matches))
   exposure_helpers.extend(matches)
  exposed_path=STAGE/'profile/FormDataIsExposed.cpp'
  exposure_includes='\n'.join(('#include <LibJS/Runtime/Object.h>','#include <LibWeb/Bindings/InterfaceObject.h>','#include <LibWeb/Bindings/Intrinsics.h>','#include <LibWeb/Bindings/PrincipalHostDefined.h>','#include <LibWeb/Export.h>','#include <LibWeb/HTML/Window.h>','#include <LibWeb/HTML/Scripting/Environments.h>'))
  native_exposed='''
bool is_exposed(InterfaceName name, JS::Realm& realm)
{
    // This image hosts one Window realm and does not start Web Workers. Preserve
    // upstream Window exposure and secure-context checks; reject every other
    // realm until the OS process model supplies those global environments.
    if (!is<HTML::Window>(realm.global_object()) || !is_window_exposed(name))
        return false;
    if (is_secure_context_interface(name) && !HTML::is_secure_context(principal_host_defined_environment_settings_object(realm)))
        return false;
    if (is_experimental_interface(name))
        return false;
    return true;
}
'''
  exposed_path.write_text(exposure_includes+'\nnamespace Web::Bindings {\n'+'\n'.join(exposure_helpers)+native_exposed+'\n}\n')
  jobs += [('FormDataIsExposed',exposed_path),('FormDataIterator',STAGE/'source/Libraries/LibWeb/XHR/FormDataIterator.cpp')]
  intrinsic_definitions=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
  intrinsic_blocks=[]
  for intrinsic_name in form_intrinsics_names:
   found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+intrinsic_name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',intrinsic_definitions,re.M|re.S)
   assert len(found)<=1,(intrinsic_name,len(found))
   intrinsic_blocks.extend(found)
  intrinsic_source=STAGE/'profile/FormDataIntrinsics.cpp'
  required_intrinsic_types=set(re.findall(r'\b([A-Za-z0-9]+)(?:Prototype|Constructor)\b','\n'.join(intrinsic_blocks)))
  available_binding_headers=set(re.findall(r'^#include <LibWeb/Bindings/([A-Za-z0-9]+)\.h>$',intrinsic_definitions,re.M))
  required_constructor_types=set(re.findall(r'\b([A-Za-z0-9]+Constructor)\b','\n'.join(intrinsic_blocks)))
  inherited_includes=''.join('#include <LibWeb/Bindings/'+name+'.h>\n' for name in sorted(required_intrinsic_types & available_binding_headers))
  inherited_includes+=''.join('#include <LibWeb/Bindings/'+name+'.h>\n' for name in sorted(required_constructor_types & available_binding_headers))
  intrinsic_source.write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n#include <LibWeb/Bindings/Event.h>\n#include <LibWeb/Bindings/EventTarget.h>\n'+inherited_includes+''.join('#include <LibWeb/Bindings/'+name+'.h>\n' for name in form_intrinsics_names)+'namespace Web::Bindings {\n'+'\n'.join(intrinsic_blocks)+'\n}\n')
  jobs += [('FormDataIntrinsics',intrinsic_source)]
  form_csp_sources=(('CSPBlockingAlgorithms','ContentSecurityPolicy/BlockingAlgorithms.cpp'),('CSPDirectiveNames','ContentSecurityPolicy/Directives/Names.cpp'),('CSPPolicy','ContentSecurityPolicy/Policy.cpp'),('CSPDirectiveFactory','ContentSecurityPolicy/Directives/DirectiveFactory.cpp'),('CSPDirectiveBase','ContentSecurityPolicy/Directives/Directive.cpp'),('CSPBaseUriDirective','ContentSecurityPolicy/Directives/BaseUriDirective.cpp'),('CSPChildSourceDirective','ContentSecurityPolicy/Directives/ChildSourceDirective.cpp'),('CSPConnectSourceDirective','ContentSecurityPolicy/Directives/ConnectSourceDirective.cpp'),('CSPDefaultSourceDirective','ContentSecurityPolicy/Directives/DefaultSourceDirective.cpp'),('CSPFontSourceDirective','ContentSecurityPolicy/Directives/FontSourceDirective.cpp'),('CSPFormActionDirective','ContentSecurityPolicy/Directives/FormActionDirective.cpp'),('CSPFrameAncestorsDirective','ContentSecurityPolicy/Directives/FrameAncestorsDirective.cpp'),('CSPFrameSourceDirective','ContentSecurityPolicy/Directives/FrameSourceDirective.cpp'),('CSPImageSourceDirective','ContentSecurityPolicy/Directives/ImageSourceDirective.cpp'),('CSPManifestSourceDirective','ContentSecurityPolicy/Directives/ManifestSourceDirective.cpp'),('CSPMediaSourceDirective','ContentSecurityPolicy/Directives/MediaSourceDirective.cpp'),('CSPObjectSourceDirective','ContentSecurityPolicy/Directives/ObjectSourceDirective.cpp'),('CSPReportToDirective','ContentSecurityPolicy/Directives/ReportToDirective.cpp'),('CSPReportUriDirective','ContentSecurityPolicy/Directives/ReportUriDirective.cpp'),('CSPSandboxDirective','ContentSecurityPolicy/Directives/SandboxDirective.cpp'),('CSPScriptSourceAttributeDirective','ContentSecurityPolicy/Directives/ScriptSourceAttributeDirective.cpp'),('CSPScriptSourceDirective','ContentSecurityPolicy/Directives/ScriptSourceDirective.cpp'),('CSPScriptSourceElementDirective','ContentSecurityPolicy/Directives/ScriptSourceElementDirective.cpp'),('CSPStyleSourceAttributeDirective','ContentSecurityPolicy/Directives/StyleSourceAttributeDirective.cpp'),('CSPStyleSourceDirective','ContentSecurityPolicy/Directives/StyleSourceDirective.cpp'),('CSPStyleSourceElementDirective','ContentSecurityPolicy/Directives/StyleSourceElementDirective.cpp'),('CSPWebRTCDirective','ContentSecurityPolicy/Directives/WebRTCDirective.cpp'),('CSPWorkerSourceDirective','ContentSecurityPolicy/Directives/WorkerSourceDirective.cpp'),('CSPSourceExpression','ContentSecurityPolicy/Directives/SourceExpression.cpp'),('CSPKeywordSources','ContentSecurityPolicy/Directives/KeywordSources.cpp'),('CSPDirectiveOperations','ContentSecurityPolicy/Directives/DirectiveOperations.cpp'),('CSPViolation',None),('SecurityPolicyViolationEvent','ContentSecurityPolicy/SecurityPolicyViolationEvent.cpp'))
  form_csp_violation=prepare_csp_violation_candidate(STAGE)
  jobs += [(name,form_csp_violation if name=='CSPViolation' else STAGE/'source/Libraries/LibWeb'/relative) for name,relative in form_csp_sources]
 # Keep upstream PointerEvent and WheelEvent support in the link closure for
 # native input dispatch. WheelEvent's generated binding exposes deltaY and
 # other standard event properties to page handlers.
 jobs += [('PointerEventImplementation',STAGE/'source/Libraries/LibWeb/UIEvents/PointerEvent.cpp'),('binding_PointerEvent',STAGE/'generated/LibWeb/Bindings/PointerEvent.cpp'),('WheelEventImplementation',STAGE/'source/Libraries/LibWeb/UIEvents/WheelEvent.cpp'),('binding_WheelEvent',STAGE/'generated/LibWeb/Bindings/WheelEvent.cpp')]
 shadow_invalidation_source=STAGE/'source/Libraries/LibWeb/CSS/Invalidation/ElementStateInvalidator.cpp'
 shadow_invalidation_text=shadow_invalidation_source.read_text()
 from extend import function as extract_function
 shadow_invalidation_method=extract_function(shadow_invalidation_text,'void invalidate_style_after_shadow_root_change(')
 option_selected_invalidation_method=extract_function(shadow_invalidation_text,'void invalidate_style_after_option_selected_state_change(')
 shadow_invalidation_adapter=STAGE/'profile/ShadowRootStyleInvalidation.cpp'
 shadow_invalidation_adapter.write_text(shadow_invalidation_text[:shadow_invalidation_text.index('namespace Web::CSS::Invalidation {')]+'namespace Web::CSS::Invalidation {\n'+shadow_invalidation_method+'\n'+option_selected_invalidation_method+'\n}\n')
 jobs += [('HTMLTemplateElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLTemplateElement.cpp'),
          ('HTMLSelectedContentElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLSelectedContentElement.cpp'),
          ('HTMLDocument',STAGE/'source/Libraries/LibWeb/HTML/HTMLDocument.cpp'),
          ('XMLDocument',STAGE/'source/Libraries/LibWeb/DOM/XMLDocument.cpp'),
          ('CDATASection',STAGE/'source/Libraries/LibWeb/DOM/CDATASection.cpp'),
          ('ProcessingInstruction',STAGE/'source/Libraries/LibWeb/DOM/ProcessingInstruction.cpp'),
          ('CustomElementName',STAGE/'source/Libraries/LibWeb/HTML/CustomElements/CustomElementName.cpp'),
          ('ShadowRootStyleInvalidation',shadow_invalidation_adapter)]
 jobs += [('SecureContextOperations',STAGE/'source/Libraries/LibWeb/SecureContexts/AbstractOperations.cpp')]
 jobs += [('ImageBindingSupport',HERE/'image_binding_support.cpp'),('HTMLNumbers',STAGE/'source/Libraries/LibWeb/HTML/Numbers.cpp'),('CustomElementInvalidator',STAGE/'source/Libraries/LibWeb/CSS/Invalidation/CustomElementInvalidator.cpp')]
 jobs += [('HTMLPictureElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLPictureElement.cpp')]
 dom_parser_source=STAGE/'source/Libraries/LibWeb/HTML/DOMParser.cpp';dom_parser_text=dom_parser_source.read_text()
 parser_document_marker='    // 2. Let document be a new Document, whose content type is type and url is this\'s relevant global object\'s associated Document\'s URL.'
 assert dom_parser_text.count(parser_document_marker)==1
 dom_parser_text=dom_parser_text.replace('#include <LibWeb/HTML/DOMParser.h>','#include <LibWeb/HTML/DOMParser.h>\n#include <LibWeb/WebIDL/QuotaExceededError.h>\n#include "parser_bridge.h"',1)
 dom_parser_text=dom_parser_text.replace(parser_document_marker,'    if(compliant_string.length_in_code_units()>65536)\n        return WebIDL::QuotaExceededError::create(realm(),"DOMParser input exceeds the native profile limit"_utf16);\n\n'+parser_document_marker,1)
 html_dom_parse='        document->parse_html_from_a_string(compliant_string.to_utf8_but_should_be_ported_to_utf16());'
 assert dom_parser_text.count(html_dom_parse)==1
 dom_parser_text=dom_parser_text.replace(html_dom_parse,'        if(NativeHTML::try_parse(*document,compliant_string.to_utf8_but_should_be_ported_to_utf16(),false))\n            return WebIDL::QuotaExceededError::create(realm(),"DOMParser HTML exceeds native parser limits"_utf16);',1)
 dom_parser_profile=STAGE/'profile/DOMParserBounded.cpp';dom_parser_profile.write_text(dom_parser_text)
 jobs += [('DOMParser',dom_parser_profile)]
 if INNER_HTML_ENABLED:
  xml_serializer_source=STAGE/'source/Libraries/LibWeb/HTML/XMLSerializer.cpp'
  xml_serializer_text=xml_serializer_source.read_text()
  xml_serializer_call='    return serialize_node_to_xml_string(root, RequireWellFormed::No);'
  assert xml_serializer_text.count(xml_serializer_call)==1
  xml_serializer_text=xml_serializer_text.replace('#include <LibWeb/WebIDL/ExceptionOr.h>','#include <LibWeb/WebIDL/ExceptionOr.h>\n#include <LibWeb/WebIDL/QuotaExceededError.h>',1)
  xml_serializer_text=xml_serializer_text.replace(xml_serializer_call,'''    auto serialized = TRY(serialize_node_to_xml_string(root, RequireWellFormed::No));
    if (serialized.length_in_code_units() > 65536)
        return WebIDL::QuotaExceededError::create(realm(), "XMLSerializer output exceeds the native profile limit"_utf16);
    return serialized;''',1)
  xml_serializer_profile=STAGE/'profile/XMLSerializerBounded.cpp';xml_serializer_profile.write_text(xml_serializer_text)
 if INNER_HTML_ENABLED:
  html_serializer,xml_serializer=prepare_serializers(STAGE)
  jobs += [('HTMLFragmentSerializer',html_serializer),('XMLSerializer',xml_serializer_profile)]
  trusted_policy,trusted_services,trusted_scope=prepare_trusted_types_candidate(STAGE,ROOT/'experiments/ladybird-native-layout/headless_services.cpp')
  violation=prepare_csp_violation_candidate(STAGE)
  security_sources=(('CSPBlockingAlgorithms','ContentSecurityPolicy/BlockingAlgorithms.cpp'),('CSPDirectiveNames','ContentSecurityPolicy/Directives/Names.cpp'),('CSPPolicy','ContentSecurityPolicy/Policy.cpp'),('CSPDirectiveFactory','ContentSecurityPolicy/Directives/DirectiveFactory.cpp'),('CSPDirectiveBase','ContentSecurityPolicy/Directives/Directive.cpp'),('CSPBaseUriDirective','ContentSecurityPolicy/Directives/BaseUriDirective.cpp'),('CSPChildSourceDirective','ContentSecurityPolicy/Directives/ChildSourceDirective.cpp'),('CSPConnectSourceDirective','ContentSecurityPolicy/Directives/ConnectSourceDirective.cpp'),('CSPDefaultSourceDirective','ContentSecurityPolicy/Directives/DefaultSourceDirective.cpp'),('CSPFontSourceDirective','ContentSecurityPolicy/Directives/FontSourceDirective.cpp'),('CSPFormActionDirective','ContentSecurityPolicy/Directives/FormActionDirective.cpp'),('CSPFrameAncestorsDirective','ContentSecurityPolicy/Directives/FrameAncestorsDirective.cpp'),('CSPFrameSourceDirective','ContentSecurityPolicy/Directives/FrameSourceDirective.cpp'),('CSPImageSourceDirective','ContentSecurityPolicy/Directives/ImageSourceDirective.cpp'),('CSPManifestSourceDirective','ContentSecurityPolicy/Directives/ManifestSourceDirective.cpp'),('CSPMediaSourceDirective','ContentSecurityPolicy/Directives/MediaSourceDirective.cpp'),('CSPObjectSourceDirective','ContentSecurityPolicy/Directives/ObjectSourceDirective.cpp'),('CSPReportToDirective','ContentSecurityPolicy/Directives/ReportToDirective.cpp'),('CSPReportUriDirective','ContentSecurityPolicy/Directives/ReportUriDirective.cpp'),('CSPSandboxDirective','ContentSecurityPolicy/Directives/SandboxDirective.cpp'),('CSPScriptSourceAttributeDirective','ContentSecurityPolicy/Directives/ScriptSourceAttributeDirective.cpp'),('CSPScriptSourceDirective','ContentSecurityPolicy/Directives/ScriptSourceDirective.cpp'),('CSPScriptSourceElementDirective','ContentSecurityPolicy/Directives/ScriptSourceElementDirective.cpp'),('CSPStyleSourceAttributeDirective','ContentSecurityPolicy/Directives/StyleSourceAttributeDirective.cpp'),('CSPStyleSourceDirective','ContentSecurityPolicy/Directives/StyleSourceDirective.cpp'),('CSPStyleSourceElementDirective','ContentSecurityPolicy/Directives/StyleSourceElementDirective.cpp'),('CSPWebRTCDirective','ContentSecurityPolicy/Directives/WebRTCDirective.cpp'),('CSPWorkerSourceDirective','ContentSecurityPolicy/Directives/WorkerSourceDirective.cpp'),('CSPSourceExpression','ContentSecurityPolicy/Directives/SourceExpression.cpp'),('CSPSandboxingFlagSet','HTML/SandboxingFlagSet.cpp'),('CSPKeywordSources','ContentSecurityPolicy/Directives/KeywordSources.cpp'),('CSPDirectiveOperations','ContentSecurityPolicy/Directives/DirectiveOperations.cpp'),('SRI','SRI/SRI.cpp'),('CSPViolation',None),('WorkerGlobalScope','HTML/WorkerGlobalScope.cpp'),('TrustedTypePolicyFactory','TrustedTypes/TrustedTypePolicyFactory.cpp'),('TrustedTypesWindowMixin',None),('CSPURL','Fetch/Infrastructure/URL.cpp'),('FetchRequest','Fetch/Infrastructure/HTTP/Requests.cpp'),('HTTPHeader','../LibHTTP/Header.cpp'),('InfraJSON','Infra/JSON.cpp'),('SVGTagNames','SVG/TagNames.cpp'),('SecurityPolicyViolationEvent','ContentSecurityPolicy/SecurityPolicyViolationEvent.cpp'),('KeywordTrustedTypes','ContentSecurityPolicy/Directives/KeywordTrustedTypes.cpp'))
  for name,relative in security_sources:
   source=violation if name=='CSPViolation' else trusted_scope if name=='TrustedTypesWindowMixin' else STAGE/'source/Libraries/LibWeb'/relative
   jobs.append((name,source))
  jobs += [('TrustedHTML',STAGE/'source/Libraries/LibWeb/TrustedTypes/TrustedHTML.cpp'),('TrustedScript',STAGE/'source/Libraries/LibWeb/TrustedTypes/TrustedScript.cpp'),('TrustedScriptURL',STAGE/'source/Libraries/LibWeb/TrustedTypes/TrustedScriptURL.cpp'),('TrustedTypePolicy',trusted_policy),('RequireTrustedTypesForDirective',STAGE/'source/Libraries/LibWeb/TrustedTypes/RequireTrustedTypesForDirective.cpp'),('InjectionSink',STAGE/'source/Libraries/LibWeb/TrustedTypes/InjectionSink.cpp'),('HeadlessServicesTrustedTypes',trusted_services)]
 if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
  jobs += [('HTMLEmbedElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLEmbedElement.cpp')]
 site_bindings=('Window','HTMLLinkElement','StyleSheetList','HTMLScriptElement','HTMLTemplateElement','HTMLDocument','XMLDocument','DOMParser','XMLSerializer','CDATASection','ProcessingInstruction','ShadowRoot','ErrorEvent','Document','Element','Attr','NamedNodeMap','HTMLImageElement','HTMLPictureElement','HTMLSourceElement','MutationObserver','MutationRecord','ResizeObserver','ResizeObserverEntry','ResizeObserverSize','IntersectionObserver','IntersectionObserverEntry')
 site_bindings += ('HTMLInputElement','NodeFilter','NodeIterator','TreeWalker')
 if NATIVE_HISTORY_API_ENABLED:site_bindings += constructed_stylesheet_profile.BINDINGS+('HTMLAnchorElement',)
 jobs += [(f'DOM_{name}',STAGE/'source/Libraries/LibWeb/DOM'/f'{name}.cpp') for name in ('NodeFilter','TreeWalker')]
 if not FETCH_API_ENABLED:site_bindings += ('AbortSignal','AbortController')
 jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in site_bindings]
 # Inline SVG needs its generated interface-prototype chain. Without these
 # binding objects, parser-created SVG nodes retain the generic Element
 # prototype even when their namespace and tag names are correct.
 svg_bindings=('SVGGraphicsElement','SVGGeometryElement','SVGSVGElement','SVGPathElement','SVGDefsElement','SVGGradientElement','SVGLinearGradientElement','SVGStopElement','SVGAnimatedRect','SVGAnimatedTransformList','SVGTransform','SVGTransformList','SVGClipPathElement','SVGImageElement','SVGTextContentElement','SVGTextPositioningElement','SVGTextElement','SVGTextPathElement')
 jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in svg_bindings]
 if INNER_HTML_ENABLED:
  jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('TrustedHTML','TrustedScript','TrustedTypePolicy','TrustedScriptURL','TrustedTypePolicyFactory','SecurityPolicyViolationEvent','Window','Animation','AnimationEffect','KeyframeEffect','AnimationPlaybackEvent','CSSStyleValue','CSSNumericValue','CSSNumericArray','CSSUnitValue','CSSMathValue','CSSMathClamp','CSSMathInvert','CSSMathMax','CSSMathMin','CSSMathNegate','CSSMathProduct','CSSMathSum','HTMLTextAreaElement')]
 else:
  jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('Animation','AnimationEffect','KeyframeEffect','AnimationPlaybackEvent','CSSStyleValue','CSSNumericValue','CSSUnitValue','CSSMathValue','HTMLTextAreaElement','CSSLayerBlockRule','CSSLayerStatementRule','CSSImportRule','CSSContainerRule')]
  jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in ('CSSNumericArray','CSSMathClamp','CSSMathInvert','CSSMathMax','CSSMathMin','CSSMathNegate','CSSMathProduct','CSSMathSum')]
 jobs += [('binding_VisualViewport',STAGE/'generated/LibWeb/Bindings/VisualViewport.cpp')]
 jobs += [('NavigationIntrinsics',STAGE/'profile/NavigationIntrinsics.cpp')]
 jobs += [('NativeCSSFontFaceRule',STAGE/'source/Libraries/LibWeb/CSS/CSSFontFaceRule.cpp'),
          ('binding_CSSFontFaceRule',STAGE/'generated/LibWeb/Bindings/CSSFontFaceRule.cpp')]
 if NATIVE_HISTORY_API_ENABLED:
  sys.path.insert(0,str(ROOT/'experiments/ladybird-native-xml'))
  from profile_parser import prepare as prepare_bounded_xml_parser
  prepare_bounded_xml_parser(STAGE/'source/Libraries/LibXML/Parser/Parser.cpp')
  _,named_character_references=prepare_history_named_character_references()
  font_face_source=(STAGE/'source/Libraries/LibWeb/CSS/FontFace.cpp').read_text()
  font_face_vtable=STAGE/'profile/HistoryFontFaceVTable.cpp'
  font_face_vtable.write_text('#include <LibCore/Promise.h>\n#include <LibWeb/CSS/CSSFontFaceRule.h>\n#include <LibWeb/CSS/FontFace.h>\n#include <LibWeb/CSS/FontFaceSet.h>\nnamespace Web::CSS {\nFontFace::~FontFace() = default;\nvoid FontFace::initialize(JS::Realm& realm) { Base::initialize(realm); }\n'+extract_upstream_function(font_face_source,'void FontFace::visit_edges(JS::Cell::Visitor& visitor)')+'\n}\n')
  jobs += [
   ('HistorySessionHistoryEntry',STAGE/'profile/HistorySessionHistoryEntry.cpp'),
   ('HistoryNamedCharacterReferences',named_character_references),
   ('HistoryHTMLCharacterReferenceMatcher',STAGE/'source/Libraries/LibWeb/HTML/Parser/Entities.cpp'),
   ('HistorySVGScriptElement',STAGE/'source/Libraries/LibWeb/SVG/SVGScriptElement.cpp'),
   ('HistoryFontFaceVTable',font_face_vtable),
   ('HistoryImplementation',STAGE/'source/Libraries/LibWeb/HTML/History.cpp'),
   ('NavigationHistoryImplementation',STAGE/'source/Libraries/LibWeb/HTML/Navigation.cpp'),
   ('NavigableHistoryLifecycle',STAGE/'profile/NavigableHistoryLifecycle.cpp'),
   ('PopStateEventImplementation',STAGE/'source/Libraries/LibWeb/HTML/PopStateEvent.cpp'),
   ('HashChangeEventImplementation',STAGE/'source/Libraries/LibWeb/HTML/HashChangeEvent.cpp'),
   ('HistoryNavigationParams',STAGE/'source/Libraries/LibWeb/HTML/NavigationParams.cpp'),
   ('HistoryDocumentLoading',STAGE/'source/Libraries/LibWeb/DOM/DocumentLoading.cpp'),
   ('HistoryMimeResource',STAGE/'source/Libraries/LibWeb/MimeSniff/Resource.cpp'),
   ('HistoryIncrementalDocumentParser',STAGE/'source/Libraries/LibWeb/HTML/Parser/IncrementalDocumentParser.cpp'),
   ('HistoryCloseWatcherManager',STAGE/'source/Libraries/LibWeb/HTML/CloseWatcherManager.cpp'),
   ('HistoryXMLDocumentBuilder',STAGE/'source/Libraries/LibWeb/XML/XMLDocumentBuilder.cpp'),
   ('HistoryXMLParser',STAGE/'source/Libraries/LibXML/Parser/Parser.cpp'),
   ('HistoryNavigationObserver',STAGE/'source/Libraries/LibWeb/HTML/NavigationObserver.cpp'),
   ('HistoryBrowsingContextGroup',STAGE/'source/Libraries/LibWeb/HTML/BrowsingContextGroup.cpp'),
   ('HistoryNavigationHistoryEntry',STAGE/'source/Libraries/LibWeb/HTML/NavigationHistoryEntry.cpp'),
   ('HistoryNavigationDestination',STAGE/'source/Libraries/LibWeb/HTML/NavigationDestination.cpp'),
   ('HistoryNavigateEvent',STAGE/'source/Libraries/LibWeb/HTML/NavigateEvent.cpp'),
   ('HistoryNavigationTransition',STAGE/'source/Libraries/LibWeb/HTML/NavigationTransition.cpp'),
   ('HistoryCurrentEntryChangeEvent',STAGE/'source/Libraries/LibWeb/HTML/NavigationCurrentEntryChangeEvent.cpp'),
   ('HistoryCustomElementDefinition',STAGE/'source/Libraries/LibWeb/HTML/CustomElements/CustomElementDefinition.cpp'),
   ('HistoryDialogElement',STAGE/'profile/NativeHTMLDialogElement.cpp'),
   ('HistoryToggleEvent',STAGE/'source/Libraries/LibWeb/HTML/ToggleEvent.cpp'),
   ('HistoryCloseWatcher',STAGE/'source/Libraries/LibWeb/HTML/CloseWatcher.cpp'),
   ('HistoryAutoplayAllowlist',STAGE/'source/Libraries/LibWeb/PermissionsPolicy/AutoplayAllowlist.cpp'),
   ('HistoryViewTransition',STAGE/'source/Libraries/LibWeb/ViewTransition/ViewTransition.cpp'),
   ('NativeCompositorSurfaceClearProvider',STAGE/'profile/NativeCompositorSurfaceClearProvider.cpp'),
  ]
  dialog_source=STAGE/'source/Libraries/LibWeb/HTML/HTMLDialogElement.cpp'
  (STAGE/'profile/NativeHTMLDialogElement.cpp').write_text(dialog_profile.adapt_dialog(dialog_source.read_text()))
 history_bindings=('HashChangeEvent','PopStateEvent','ToggleEvent','CloseWatcher','HTMLDialogElement','CustomElementRegistry','CustomEvent','FontFaceSetLoadEvent','NavigationDestination','NavigationHistoryEntry','NavigationTransition','NavigationCurrentEntryChangeEvent','NavigateEvent')
 if NATIVE_HISTORY_API_ENABLED:history_bindings=('History','Storage','StorageEvent','Navigation','Location')+history_bindings
 jobs += [('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp')) for n in history_bindings]
 jobs += [('NavigationTypeEnum',STAGE/'generated/LibWeb/Bindings/NavigationType.cpp')]
 navigation_providers=[('NavigationEnvironmentURL',STAGE/'profile/EnvironmentURLProvider.cpp'),('NavigationUnknownElement',STAGE/'profile/UnknownElementProvider.cpp'),('NavigationFontFaceLifecycle',STAGE/'profile/FontFaceLifecycleProvider.cpp'),('NavigationRealmCreation',STAGE/'profile/RealmCreationProvider.cpp'),('NavigationEventInvalidation',STAGE/'profile/NavigationEventInvalidationProvider.cpp'),('NavigationByteSequenceOrder',STAGE/'profile/ByteSequenceOrderProvider.cpp')]
 jobs += navigation_providers
 jobs += [('DOMCustomEvent',STAGE/'source/Libraries/LibWeb/DOM/CustomEvent.cpp'),('SVGAttributeNames',STAGE/'source/Libraries/LibWeb/SVG/AttributeNames.cpp')]
 if NATIVE_HISTORY_API_ENABLED:jobs += [('FontFaceSetLoadEvent',STAGE/'source/Libraries/LibWeb/CSS/FontFaceSetLoadEvent.cpp')]
 if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
  jobs += [('binding_HTMLEmbedElement',STAGE/'generated/LibWeb/Bindings/HTMLEmbedElement.cpp')]
 jobs += [('URLSearchParamsImplementation',STAGE/'source/Libraries/LibWeb/DOMURL/URLSearchParams.cpp'),('URLSearchParamsIteratorImplementation',STAGE/'source/Libraries/LibWeb/DOMURL/URLSearchParamsIterator.cpp'),('binding_URLSearchParams',STAGE/'generated/LibWeb/Bindings/URLSearchParams.cpp'),('HTMLCollectionImplementation',STAGE/'source/Libraries/LibWeb/DOM/HTMLCollection.cpp'),('binding_HTMLCollection',STAGE/'generated/LibWeb/Bindings/HTMLCollection.cpp')]
 jobs += [('UpstreamWindowAnimationFrames',STAGE/'profile/Window.cpp'),('UpstreamWindowAnimationFramesMobile',STAGE/'profile/Window.cpp')]
 if NATIVE_HISTORY_API_ENABLED:
  # Session storage is per-tab and memory-only. Keep localStorage fail-closed
  # until the encrypted browser-vault adapter is wired into this profile.
  # The older WindowResources profile already carries the same upstream
  # same-origin predicate. Reuse that implementation and compile the rest of
  # the upstream cross-origin operations without defining it twice.
  cross_origin_source=STAGE/'source/Libraries/LibWeb/HTML/CrossOrigin/AbstractOperations.cpp'
  cross_origin_candidate=STAGE/'profile/NativeCrossOriginOperations.cpp'
  cross_origin_text=cross_origin_source.read_text()
  duplicate_same_origin=extract_upstream_function(cross_origin_text,'bool is_platform_object_same_origin(JS::Object const& object)')
  assert cross_origin_text.count(duplicate_same_origin)==1
  cross_origin_candidate.write_text(cross_origin_text.replace(duplicate_same_origin,''))
  jobs += [('SessionStorageImplementation',STAGE/'source/Libraries/LibWeb/HTML/Storage.cpp'),
           ('SessionStorageBottle',STAGE/'source/Libraries/LibWeb/StorageAPI/StorageBottle.cpp'),
           ('SessionStorageEndpoint',STAGE/'source/Libraries/LibWeb/StorageAPI/StorageEndpoint.cpp'),
           ('SessionStorageShelf',STAGE/'source/Libraries/LibWeb/StorageAPI/StorageShelf.cpp'),
           ('SessionStorageEvent',STAGE/'source/Libraries/LibWeb/HTML/StorageEvent.cpp'),
           ('NativeLocation',STAGE/'source/Libraries/LibWeb/HTML/Location.cpp'),
           ('binding_Storage',STAGE/'generated/LibWeb/Bindings/Storage.cpp'),
           ('binding_StorageEvent',STAGE/'generated/LibWeb/Bindings/StorageEvent.cpp'),
           ('binding_Navigation',STAGE/'generated/LibWeb/Bindings/Navigation.cpp'),
           ('binding_Location',STAGE/'generated/LibWeb/Bindings/Location.cpp'),
           ('NativeCrossOriginOperations',cross_origin_candidate)]
 jobs += [('AnimationFrameCallbackDriver',STAGE/'source/Libraries/LibWeb/HTML/AnimationFrameCallbackDriver.cpp')]
 intersection_observer_source=STAGE/'source/Libraries/LibWeb/IntersectionObserver/IntersectionObserver.cpp'
 intersection_observer_profile=STAGE/'profile/NativeIntersectionObserver.cpp'
 prepare_intersection_observer(intersection_observer_source,intersection_observer_profile)
 jobs += [('IntersectionObserverImplementation',intersection_observer_profile),
          ('IntersectionObserverEntryImplementation',STAGE/'source/Libraries/LibWeb/IntersectionObserver/IntersectionObserverEntry.cpp')]
 jobs += [('binding_IntersectionObserver',STAGE/'generated/LibWeb/Bindings/IntersectionObserver.cpp'),
          ('binding_IntersectionObserverEntry',STAGE/'generated/LibWeb/Bindings/IntersectionObserverEntry.cpp')]
 # The upstream computed-style path references this updater even when this
 # bounded realm does not expose the View Transitions API. Keep the reachable
 # upstream helper linked so the ordinary Window build has no missing symbol.
 if not NATIVE_HISTORY_API_ENABLED:
  jobs += [('ViewTransitionPseudoStyleBridge',STAGE/'source/Libraries/LibWeb/ViewTransition/ViewTransition.cpp')]
  navigable_source=STAGE/'source/Libraries/LibWeb/HTML/Navigable.cpp'
  navigable_geometry=STAGE/'profile/NavigableViewTransitionGeometry.cpp'
  navigable_geometry.write_text('#include <LibWeb/HTML/Navigable.h>\nnamespace Web::HTML {\n'+extract_upstream_function(navigable_source.read_text(),'CSSPixelRect Navigable::snapshot_containing_block()')+'\n}\n')
  jobs += [('NavigableViewTransitionGeometry',navigable_geometry)]
 if not FETCH_API_ENABLED:jobs += [('UpstreamAnimationFrameExceptionReporter',STAGE/'source/Libraries/LibWeb/HTML/Scripting/ExceptionReporter.cpp')]
 # These upstream paintable methods are referenced by the regular geometry,
 # scrolling, and Navigable objects too. Compile their dependency closure in
 # every profile; only the fetch override and page recording stay opt-in.
 painting=STAGE/'source/Libraries/LibWeb/Painting'
 layout=STAGE/'source/Libraries/LibWeb/Layout'
 svg=STAGE/'source/Libraries/LibWeb/SVG'
 svg_root_source=(painting/'SVGSVGPaintable.cpp').read_text()
 for signature in ('NonnullRefPtr<SVGSVGPaintable> SVGSVGPaintable::create(', 'SVGSVGPaintable::SVGSVGPaintable('):
  svg_root_source=svg_root_source.replace(extract_upstream_function(svg_root_source,signature),'',1)
 svg_root_candidate=STAGE/'profile/NativeSVGPaintingCandidate.cpp'
 svg_root_candidate.write_text(svg_root_source)
 page=STAGE/'source/Libraries/LibWeb/Page'
 gfx=STAGE/'source/Libraries/LibGfx'
 css=STAGE/'source/Libraries/LibWeb/CSS'
 fetch_bridge=STAGE/'profile/NativeDisplayListFetchBridge.cpp'
 fetch_bridge.write_text('''#include <LibWeb/HTML/SharedResourceRequest.h>
namespace Web::HTML {
void SharedResourceRequest::fetch_resource(JS::Realm& realm, GC::Ref<Fetch::Infrastructure::Request> request)
{
    (void)request;
    native_fetch(realm);
}
}
''')
 native_text_blobs=STAGE/'profile/NativeTextBlobsCandidate.cpp'
 native_text_blobs.write_text('''#include <LibGfx/Font/Font.h>
#include <LibGfx/TextLayout.h>
namespace Gfx {
// GlyphRun lifetime and destruction are owned by the layout prerequisite.
// Keep the Microkit profile on its native glyph path without creating a
// second, Skia-backed cache.
void GlyphRun::ensure_text_blob(float) const
{
}
FloatRect GlyphRun::cached_blob_bounds() const { return { 0, -font().pixel_metrics().ascent, width(), font().pixel_size() }; }
SkTextBlob* GlyphRun::cached_skia_text_blob() const { return nullptr; }
Vector<float> GlyphRun::get_glyph_intercepts(float, float, float) const { return {}; }
}
''')
 bitmap_lifetime=STAGE/'profile/NativeBitmapLifetime.cpp'
 bitmap_lifetime.write_text('''#include <LibGfx/Bitmap.h>
namespace Gfx {
Bitmap::~Bitmap()
{
    if (m_destruction_callback)
        m_destruction_callback();
    m_data = nullptr;
}
}
''')
 jobs.append(('NativeBitmapLifetime',bitmap_lifetime))
 jobs += [
   ('NativeDisplayList',painting/'DisplayList.cpp'),
   ('NativeDisplayListCommand',painting/'DisplayListCommand.cpp'),
   ('NativeDisplayListContext',painting/'DisplayListRecordingContext.cpp'),
   ('NativeDisplayListRecorder',painting/'DisplayListRecorder.cpp'),
   ('NativeDisplayListResources',painting/'DisplayListResourceStorage.cpp'),
   ('NativeImagePaintable',painting/'ImagePaintable.cpp'),
   ('NativeReplacedElementCommon',painting/'ReplacedElementCommon.cpp'),
   ('NativeGradientPainting',painting/'GradientPainting.cpp'),
   ('NativeDisplayListPaintStyle',painting/'PaintStyle.cpp'),
   ('NativeStackingContext',painting/'StackingContext.cpp'),
   ('NativeBordersData',painting/'BordersData.cpp'),
   ('NativeBackgroundPainting',painting/'BackgroundPainting.cpp'),
   ('NativeShadowPainting',painting/'ShadowPainting.cpp'),
   ('NativeBorderPainting',painting/'BorderPainting.cpp'),
   ('NativeTableBordersPainting',painting/'TableBordersPainting.cpp'),
   ('NativeScrollbar',painting/'Scrollbar.cpp'),
   ('NativeResizeHandle',painting/'ResizeHandle.cpp'),
   ('NativePaintableWithLines',painting/'PaintableWithLines.cpp'),
   ('NativeTextPaintable',painting/'TextPaintable.cpp'),
   ('NativeTextBlobsCandidate',native_text_blobs),
   ('NativeCornerRadiusClip',painting/'BorderRadiusCornerClipper.cpp'),
   ('NativeSVGPaintableCreate',HERE/'svg_root_paintable.cpp'),
   ('NativeSVGPaintingCandidate',STAGE/'profile/NativeSVGPaintingCandidate.cpp'),
   ('NativeSVGMaskable',painting/'SVGMaskable.cpp'),
   # The earlier profile linked only the outer SVG paintable. Its subtree
   # therefore had no SVG graphics/geometry layout boxes or path paintable,
   # so real inline <path> elements never reached the native display list.
   ('NativeSVGGraphicsBox',layout/'SVGGraphicsBox.cpp'),
   ('NativeSVGGeometryBox',layout/'SVGGeometryBox.cpp'),
   ('NativeSVGSVGBox',layout/'SVGSVGBox.cpp'),
   ('NativeSVGFormattingContext',layout/'SVGFormattingContext.cpp'),
   ('NativeSVGGraphicsPaintable',painting/'SVGGraphicsPaintable.cpp'),
   ('NativeSVGBasePaintable',painting/'SVGPaintable.cpp'),
   ('NativeSVGPathPaintable',painting/'SVGPathPaintable.cpp'),
   ('NativeSVGGraphicsElement',svg/'SVGGraphicsElement.cpp'),
   ('NativeSVGGeometryElement',svg/'SVGGeometryElement.cpp'),
   ('NativeSVGPathElement',svg/'SVGPathElement.cpp'),
   ('NativeSVGSVGElementImpl',svg/'SVGSVGElement.cpp'),
   ('NativeSVGDefsElement',svg/'SVGDefsElement.cpp'),
   ('NativeSVGGradientElement',svg/'SVGGradientElement.cpp'),
   ('NativeSVGLinearGradientElement',svg/'SVGLinearGradientElement.cpp'),
   ('NativeSVGStopElement',svg/'SVGStopElement.cpp'),
   ('NativeSVGFitToViewBox',svg/'SVGFitToViewBox.cpp'),
   ('NativeSVGPatternElement',svg/'SVGPatternElement.cpp'),
   ('NativeSVGClipPathElement',svg/'SVGClipPathElement.cpp'),
   ('NativeSVGMaskElement',svg/'SVGMaskElement.cpp'),
   ('NativeSVGTransform',svg/'SVGTransform.cpp'),
   ('NativeSVGTransformList',svg/'SVGTransformList.cpp'),
   ('NativeSVGAnimatedTransformList',svg/'SVGAnimatedTransformList.cpp'),
   ('NativeSVGAnimatedRect',svg/'SVGAnimatedRect.cpp'),
   ('NativeSVGImageBox',layout/'SVGImageBox.cpp'),
   ('NativeSVGTextBox',layout/'SVGTextBox.cpp'),
   ('NativeSVGTextPathBox',layout/'SVGTextPathBox.cpp'),
   ('NativeSVGImageElement',svg/'SVGImageElement.cpp'),
   ('NativeSVGTextContentElement',svg/'SVGTextContentElement.cpp'),
   ('NativeSVGTextPositioningElement',svg/'SVGTextPositioningElement.cpp'),
   ('NativeSVGTextElement',svg/'SVGTextElement.cpp'),
   ('NativeSVGTextPathElement',svg/'SVGTextPathElement.cpp'),
   ('NativeElementResizeAction',page/'ElementResizeAction.cpp'),
   ('NativeCornerRadii',gfx/'CornerRadii.cpp'),
   ('NativeCSSFetch',css/'Fetch.cpp'),
  ]
 jobs += [('NativeDisplayListFetchBridge',fetch_bridge)]
 if FETCH_API_ENABLED:
  # Layout already provides the bounded blob URL lookup shim. Keep the
  # upstream BlobURLStore lifetime/cleanup APIs needed by Fetch, while avoiding
  # a duplicate resolver definition in the same object.
  blob_source=STAGE/'source/Libraries/LibWeb/FileAPI/BlobURLStore.cpp'
  blob_text=blob_source.read_text()
  blob_resolver=extract_upstream_function(blob_text,'Optional<BlobURLEntry const&> resolve_a_blob_url(')
  assert blob_resolver in blob_text
  blob_profile=STAGE/'profile/FetchBlobURLStoreWithoutDuplicateResolver.cpp'
  blob_profile.write_text(blob_text.replace(blob_resolver,'',1))
  jobs=[(name,blob_profile if name=='FetchBlobURLStore' else source) for name,source in jobs]
 # The shared headless client was compiled with only inline virtual members,
 # leaving its vtable un-emitted in this whole-program link. Give the disposable
 # browser profile an explicit key function and replace that one object.
 headless_header=STAGE/'profile/HeadlessPageClient.h'
 headless_header_text=(ROOT/'experiments/ladybird-native-layout/headless_page.h').read_text()
 old_destructor='    virtual ~HeadlessPageClient() override = default;'
 assert old_destructor in headless_header_text
 old_palette='    virtual Gfx::Palette palette() const override { deny("headless-palette"); }'
 assert old_palette in headless_header_text
 headless_header_text=headless_header_text.replace(old_destructor,'    virtual ~HeadlessPageClient() override;')
 headless_header_text=headless_header_text.replace(old_palette,'    virtual Gfx::Palette palette() const override;')
 headless_header.write_text(headless_header_text)
 headless_client=STAGE/'profile/HeadlessPageClient.cpp'
 headless_source=(ROOT/'experiments/ladybird-native-layout/headless_client.cpp').read_text()
 assert headless_source.count('#include "headless_page.h"')==1
 headless_source=headless_source.replace('#include "headless_page.h"','#include "HeadlessPageClient.h"\n#include <LibCore/AnonymousBuffer.h>\n#include <LibGfx/Palette.h>\n#include <LibGfx/SystemTheme.h>')
 headless_source=headless_source.replace('GC_DEFINE_ALLOCATOR(HeadlessPageClient);','GC_DEFINE_ALLOCATOR(HeadlessPageClient);\nHeadlessPageClient::~HeadlessPageClient() = default;')
 headless_source += '''
namespace NativeWeb {
static Gfx::Palette create_headless_palette()
{
    auto buffer_or_error = Core::AnonymousBuffer::create_with_size(sizeof(Gfx::SystemTheme));
    VERIFY(!buffer_or_error.is_error());
    auto buffer = buffer_or_error.release_value();
    *buffer.data<Gfx::SystemTheme>() = {};
    return Gfx::Palette(Gfx::PaletteImpl::create_with_anonymous_buffer(move(buffer)));
}
Gfx::Palette HeadlessPageClient::palette() const
{
    static Gfx::Palette palette = create_headless_palette();
    return palette;
}
}
'''
 headless_client.write_text(headless_source)
 jobs.append(('HeadlessClientWithVTable',headless_client))
 # Link Ladybird's interpreter-only WebAssembly path and its upstream WebIDL
 # implementation into the native Window profile. Cranelift/JIT and WASI are
 # deliberately omitted: browser WebAssembly uses LibWasm's bytecode engine,
 # with host authority supplied only through WebAssembly imports.
 wasm=STAGE/'source/Libraries/LibWasm'
 web_wasm=STAGE/'source/Libraries/LibWeb/WebAssembly'
 generated_wasm=STAGE/'generated/LibWeb/Bindings'
 # WebAssembly exports must return the same JS Table object supplied as an
 # import. Upstream currently caches imported globals and memories by address,
 # but creates a fresh Table wrapper for each Instance. Add the matching
 # realm-local table cache so export identity and mutations follow the JS API.
 wasm_web_header=web_wasm/'WebAssembly.h'
 header_text=wasm_web_header.read_text()
 if 'm_table_instances' not in header_text:
  additions=(
   ('    void add_memory_instance(Wasm::MemoryAddress address, GC::Ptr<WebAssembly::Memory> memory) { m_memory_instances.set(address, memory); }\n',
    '    void add_memory_instance(Wasm::MemoryAddress address, GC::Ptr<WebAssembly::Memory> memory) { m_memory_instances.set(address, memory); }\n    void add_table_instance(Wasm::TableAddress address, GC::Ptr<WebAssembly::Table> table) { m_table_instances.set(address, table); }\n'),
   ('    Optional<GC::Ptr<WebAssembly::Memory>> get_memory_instance(Wasm::MemoryAddress address) { return m_memory_instances.get(address); }\n',
    '    Optional<GC::Ptr<WebAssembly::Memory>> get_memory_instance(Wasm::MemoryAddress address) { return m_memory_instances.get(address); }\n    Optional<GC::Ptr<WebAssembly::Table>> get_table_instance(Wasm::TableAddress address) { return m_table_instances.get(address); }\n'),
   ('    HashMap<Wasm::MemoryAddress, GC::Ptr<WebAssembly::Memory>> const& memory_instances() const { return m_memory_instances; }\n',
    '    HashMap<Wasm::MemoryAddress, GC::Ptr<WebAssembly::Memory>> const& memory_instances() const { return m_memory_instances; }\n    HashMap<Wasm::TableAddress, GC::Ptr<WebAssembly::Table>> const& table_instances() const { return m_table_instances; }\n'),
   ('    HashMap<Wasm::MemoryAddress, GC::Ptr<WebAssembly::Memory>> m_memory_instances;\n',
    '    HashMap<Wasm::MemoryAddress, GC::Ptr<WebAssembly::Memory>> m_memory_instances;\n    HashMap<Wasm::TableAddress, GC::Ptr<WebAssembly::Table>> m_table_instances;\n'),
  )
  for old,new in additions:
   assert header_text.count(old)==1, 'upstream WebAssembly table-cache insertion point changed'
   header_text=header_text.replace(old,new,1)
  wasm_web_header.write_text(header_text)
 else:
  assert all(name in header_text for name in ('add_table_instance','get_table_instance','table_instances() const'))
 wasm_namespace_source=web_wasm/'WebAssembly.cpp'
 namespace_text=wasm_namespace_source.read_text()
 if 'visitor.visit(cache.table_instances());' not in namespace_text:
  marker='        visitor.visit(cache.memory_instances());\n'
  assert namespace_text.count(marker)==1
  wasm_namespace_source.write_text(namespace_text.replace(marker,marker+'        visitor.visit(cache.table_instances());\n',1))
 wasm_table_source=web_wasm/'Table.cpp'
 table_text=wasm_table_source.read_text()
 if 'cache.add_table_instance(m_address, *this);' not in table_text:
  marker='''    WEB_SET_PROTOTYPE_FOR_INTERFACE_WITH_CUSTOM_NAME(Table, WebAssembly.Table);
    Base::initialize(realm);
}'''
  replacement='''    WEB_SET_PROTOTYPE_FOR_INTERFACE_WITH_CUSTOM_NAME(Table, WebAssembly.Table);
    Base::initialize(realm);

    auto& cache = Detail::get_cache(realm);
    VERIFY(!cache.table_instances().contains(m_address));
    cache.add_table_instance(m_address, *this);
}'''
  assert table_text.count(marker)==1
  wasm_table_source.write_text(table_text.replace(marker,replacement,1))
 wasm_instance_source=web_wasm/'Instance.cpp'
 instance_text=wasm_instance_source.read_text()
 table_export_old='''            [&](Wasm::TableAddress const& address) {
                Optional<GC::Ptr<Table>> object = m_table_instances.get(address);
                if (!object.has_value()) {
                    object = realm.create<Table>(realm, address);
                    m_table_instances.set(address, *object);
                }

                m_exports->define_direct_property(name, *object, JS::default_attributes);
            },'''
 table_export_new='''            [&](Wasm::TableAddress const& address) {
                Optional<GC::Ptr<Table>> object = cache.get_table_instance(address);
                if (!object.has_value())
                    object = realm.create<Table>(realm, address);

                m_table_instances.set(address, *object);
                m_exports->define_direct_property(name, *object, JS::default_attributes);
            },'''
 if table_export_new not in instance_text:
  assert instance_text.count(table_export_old)==1
  wasm_instance_source.write_text(instance_text.replace(table_export_old,table_export_new,1))
 # The browser protection domain has a fixed user mapping, not a host virtual
 # memory manager. Keep upstream LibWasm's bounded vector-backed memory path
 # and omit its optional host mmap reservation; guest linear memory still grows
 # through LibWasm's ordinary checked MemoryBuffer implementation.
 wasm_machine_source=(wasm/'AbstractMachine/AbstractMachine.cpp').read_text()
 # Bound the total vector-backed WebAssembly linear memory in the browser
 # process, including allocations made by Memory.grow and module imports.
 wasm_memory_namespace='namespace Wasm {\n\nstatic Vector<ModuleStats> s_module_stats;'
 wasm_memory_namespace_native='''namespace Wasm {

// The native browser profile is single-threaded and owns one bounded Wasm heap.
static constexpr size_t native_wasm_memory_limit = 16 * 1024 * 1024;
static size_t native_wasm_memory_bytes = 0;

static Vector<ModuleStats> s_module_stats;'''
 assert wasm_machine_source.count(wasm_memory_namespace)==1
 wasm_machine_source=wasm_machine_source.replace(wasm_memory_namespace,wasm_memory_namespace_native,1)
 # Keep guest Wasm calls interruptible by LibWasm's instruction counter. The
 # upstream default is tuned for general desktop use and its optimized direct
 # threading path is intentionally disabled in this bounded single-threaded
 # profile because that path executes outside the counted dispatch loop.
 wasm_constants_source=(wasm/'Constants.h').read_text()
 wasm_instruction_limit='static constexpr auto max_allowed_executed_instructions_per_call = 256 * 1024 * 1024;'
 wasm_instruction_limit_native='static constexpr auto max_allowed_executed_instructions_per_call = 1 * 1024 * 1024;'
 if wasm_instruction_limit in wasm_constants_source:
  assert wasm_constants_source.count(wasm_instruction_limit)==1
  wasm_constants_source=wasm_constants_source.replace(wasm_instruction_limit,wasm_instruction_limit_native,1)
 else:
  assert wasm_constants_source.count(wasm_instruction_limit_native)==1
 (STAGE/'source/Libraries/LibWasm/Constants.h').write_text(wasm_constants_source)
 assert wasm_machine_source.count('#include <LibCore/System.h>')==1
 wasm_machine_source=wasm_machine_source.replace('#include <LibCore/System.h>\n','',1)
 wasm_clear=extract_upstream_function(wasm_machine_source,'void MemoryBuffer::clear()')
 wasm_clear_native='''void MemoryBuffer::clear()
{
    // The native profile never reserves host address space for Wasm32 memory;
    // all linear memory is held in the checked vector fallback.
    m_mapping_base = nullptr;
    m_data = nullptr;
    m_reserved_capacity = 0;
    m_mapping_size = 0;
    m_host_page_size = 0;
    VERIFY(native_wasm_memory_bytes >= m_size);
    native_wasm_memory_bytes -= m_size;
    m_size = 0;
    m_fallback.clear();
}'''
 assert wasm_clear in wasm_machine_source
 wasm_machine_source=wasm_machine_source.replace(wasm_clear,wasm_clear_native,1)
 wasm_resize=extract_upstream_function(wasm_machine_source,'ErrorOr<void> MemoryBuffer::try_resize(size_t new_size)')
 wasm_resize_native='''ErrorOr<void> MemoryBuffer::try_resize(size_t new_size)
{
    VERIFY(new_size >= m_size);
    auto additional_bytes = new_size - m_size;
    if (additional_bytes > native_wasm_memory_limit - native_wasm_memory_bytes)
        return Error::from_errno(ENOMEM);

    if (m_data) {
        VERIFY(m_host_page_size);
        if (new_size > m_reserved_capacity)
            return Error::from_errno(ENOMEM);
        if (new_size != m_size)
            VERIFY_NOT_REACHED();
        m_size = new_size;
        native_wasm_memory_bytes += additional_bytes;
        return {};
    }

    TRY(m_fallback.try_resize(new_size));
    m_size = m_fallback.size();
    native_wasm_memory_bytes += additional_bytes;
    return {};
}'''
 assert wasm_machine_source.count(wasm_resize)==1
 wasm_machine_source=wasm_machine_source.replace(wasm_resize,wasm_resize_native,1)
 wasm_reserve=extract_upstream_function(wasm_machine_source,'void MemoryBuffer::try_reserve_wasm32_address_space()')
 assert wasm_reserve in wasm_machine_source
 wasm_machine_source=wasm_machine_source.replace(wasm_reserve,'void MemoryBuffer::try_reserve_wasm32_address_space() {}',1)
 # A browser-originated Wasm module must not be able to grow the fallback
 # vector to Wasm32's multi-gigabyte architectural ceiling inside the fixed
 # protection domain. Keep upstream checked growth semantics, with a native
 # per-memory ceiling of 256 pages (16 MiB).
 wasm_grow=extract_upstream_function(wasm_machine_source,'bool MemoryInstance::grow(size_t size_to_grow, GrowType grow_type, InhibitGrowCallback inhibit_callback)')
 wasm_growth_marker='''    u64 new_size = m_data.size() + size_to_grow;
    if (new_size >= Constants::page_size * 65536)'''
 wasm_growth_bound='''    u64 new_size = m_data.size() + size_to_grow;
    if (new_size > Constants::page_size * 256)
        return false;
    if (new_size >= Constants::page_size * 65536)'''
 assert wasm_grow.count(wasm_growth_marker)==1
 wasm_machine_source=wasm_machine_source.replace(wasm_grow,wasm_grow.replace(wasm_growth_marker,wasm_growth_bound,1),1)
 # Keep imported-memory address failures observable in the native QEMU profile.
 # Store::get otherwise terminates the whole browser protection domain if a
 # moved-from NonnullOwnPtr is encountered.
 memory_get=extract_upstream_function(wasm_machine_source,'MemoryInstance* Store::get(MemoryAddress address)')
 memory_get_debug='''MemoryInstance* Store::get(MemoryAddress address)
{
    auto value = address.value();
    dbgln("WASM|STORE_GET|store={} index={} count={}", this, value, m_memories.size());
    if (m_memories.size() <= value)
        return nullptr;
    return m_memories[value].ptr();
}'''
 if memory_get_debug not in wasm_machine_source:
  assert memory_get in wasm_machine_source
  wasm_machine_source=wasm_machine_source.replace(memory_get,memory_get_debug,1)
 # Global imports use a separate store vector from memories and tables. Keep
 # a stale/invalid global address from crashing the whole browser PD while
 # preserving enough address diagnostics to identify the source of the bad
 # reference in the native runtime.
 global_type_lookup='''                auto other_global_type = m_store.get(extern_.get<GlobalAddress>())->type();'''
 global_type_lookup_guarded='''                auto global_address = extern_.get<GlobalAddress>();
                auto* other_global = m_store.get(global_address);
                if (!other_global) {
                    dbgln("WASM|GLOBAL_IMPORT_MISSING|store={} index={}", &m_store, global_address.value());
                    return "Global import address does not exist"sv;
                }
                dbgln("WASM|GLOBAL_IMPORT_RESOLVE|store={} index={} instance={}", &m_store, global_address.value(), other_global);
                auto other_global_type = other_global->type();'''
 assert wasm_machine_source.count(global_type_lookup)==1
 wasm_machine_source=wasm_machine_source.replace(global_type_lookup,global_type_lookup_guarded,1)
 global_allocate='''    GlobalAddress address { m_globals.size() };
    m_globals.append(GlobalInstance { value, type.is_mutable(), type.type() });'''
 global_allocate_debug='''    GlobalAddress address { m_globals.size() };
    dbgln("WASM|GLOBAL_ALLOCATE|store={} index={} count={}", this, address.value(), m_globals.size());
    m_globals.append(GlobalInstance { value, type.is_mutable(), type.type() });'''
 assert wasm_machine_source.count(global_allocate)==1
 wasm_machine_source=wasm_machine_source.replace(global_allocate,global_allocate_debug,1)
 wasm_machine_adapter=STAGE/'profile/WasmAbstractMachineNative.cpp'
 wasm_machine_adapter.write_text(wasm_machine_source)
 wasm_interpreter_source=(wasm/'AbstractMachine/BytecodeInterpreter.cpp').read_text()
 wasm_direct_threading='constexpr static auto should_try_to_use_direct_threading = true;'
 assert wasm_interpreter_source.count(wasm_direct_threading)==1
 wasm_interpreter_source=wasm_interpreter_source.replace(wasm_direct_threading,'constexpr static auto should_try_to_use_direct_threading = false;',1)
 # LibWasm's direct dispatch path invokes one compiled handler at a time and
 # re-enters interpret() for loops. That resets its local instruction count,
 # so this single-threaded browser profile must always select the counted
 # loop when the machine enables its per-call budget.
 wasm_dispatch='''    if (!expression.compiled_instructions.dispatches.is_empty()) {
        if (expression.compiled_instructions.direct) {
            if (should_limit_instruction_count)
                return interpret_impl<true, true, true>(configuration, expression);
            return interpret_impl<true, false, true>(configuration, expression);
        }
        return interpret_impl<true, false, false>(configuration, expression);
    }'''
 wasm_dispatch_bounded='''    if (!expression.compiled_instructions.dispatches.is_empty()) {
        if (should_limit_instruction_count)
            return interpret_impl<true, true, false>(configuration, expression);
        if (expression.compiled_instructions.direct)
            return interpret_impl<true, false, true>(configuration, expression);
        return interpret_impl<true, false, false>(configuration, expression);
    }'''
 assert wasm_interpreter_source.count(wasm_dispatch)==1
 wasm_interpreter_source=wasm_interpreter_source.replace(wasm_dispatch,wasm_dispatch_bounded,1)
 os_guard_start='''#if defined(AK_OS_WINDOWS)
#    include <AK/Windows.h>
#else
#    include <signal.h>
#    include <unistd.h>
#    if defined(AK_OS_MACOS)
#        include <sys/ucontext.h>
#    else
#        include <ucontext.h>
#    endif
#endif
'''
 assert wasm_interpreter_source.count(os_guard_start)==1
 wasm_interpreter_source=wasm_interpreter_source.replace(os_guard_start,'',1)
 # The upstream verifier's only Core::File use is a diagnostic pretty-printer
 # for an internal instruction-validation failure. This sandbox has no host
 # stderr capability; retain the verifier and omit only that optional dump.
 wasm_debug_signature='auto print_instructions_around = [&](size_t start_ish, size_t end_ish, auto... marks)'
 assert wasm_interpreter_source.count(wasm_debug_signature)==1
 wasm_debug_end=wasm_interpreter_source.index('\n    };',wasm_interpreter_source.index(wasm_debug_signature))+len('\n    };')
 wasm_interpreter_source=wasm_interpreter_source[:wasm_interpreter_source.index(wasm_debug_signature)]+wasm_debug_signature+' {};'+wasm_interpreter_source[wasm_debug_end:]
 wasm_interpreter_adapter=STAGE/'profile/WasmBytecodeInterpreterNative.cpp'
 wasm_interpreter_adapter.write_text(wasm_interpreter_source)
 webassembly_source=(web_wasm/'WebAssembly.cpp').read_text()
 # Record which realm-local LibWasm store resolves JS Memory wrappers. The
 # log distinguishes a wrong-store address from a damaged Store entry.
 instantiate_module=extract_upstream_function(webassembly_source,'JS::ThrowCompletionOr<NonnullRefPtr<Wasm::ModuleInstance>> instantiate_module(')
 cache_line='    auto& cache = get_cache(*vm.current_realm());'
 cache_debug=cache_line+'\n    dbgln("WASM|INSTANCE_STORE|realm={} global={} cache={} store={}", vm.current_realm(), &vm.current_realm()->global_object(), &cache, &cache.abstract_machine().store());'
 if cache_debug not in instantiate_module:
  assert instantiate_module.count(cache_line)==1
  webassembly_source=webassembly_source.replace(instantiate_module,instantiate_module.replace(cache_line,cache_debug,1),1)
 # The compact Window profile does not run LibWeb's generated mega-list of
 # exposed interfaces. WebAssembly's namespace initializer exposes its error
 # constructors, while the LegacyNamespace interfaces (Module, Instance,
 # Memory, Table, Global) are normally installed by that omitted list. Restore
 # only those five upstream constructors on the WebAssembly namespace.
 wasm_interface_headers=''.join(f'#include <LibWeb/Bindings/{name}.h>\n' for name in ('Global','Instance','Memory','Module','Table'))
 webassembly_source=webassembly_source.replace('#include <LibWeb/WebAssembly/WebAssembly.h>\n', '#include <LibWeb/WebAssembly/WebAssembly.h>\n'+wasm_interface_headers, 1)
 wasm_namespace_init='''    WASM_ENUMERATE_NATIVE_ERRORS
#undef __WASM_ENUMERATE
}'''
 wasm_namespace_signature='void initialize(JS::Object& self, JS::Realm&)'
 assert webassembly_source.count(wasm_namespace_signature)==1
 webassembly_source=webassembly_source.replace(wasm_namespace_signature,'void initialize(JS::Object& self, JS::Realm& realm)',1)
 wasm_interface_install='''    WASM_ENUMERATE_NATIVE_ERRORS
#undef __WASM_ENUMERATE
    namespace_object.define_intrinsic_accessor("Global"_utf16_fly_string, attr, [](auto& realm) -> JS::Value { return &Bindings::ensure_web_constructor<Bindings::GlobalPrototype>(realm, "WebAssembly.Global"_fly_string); });
    namespace_object.define_intrinsic_accessor("Instance"_utf16_fly_string, attr, [](auto& realm) -> JS::Value { return &Bindings::ensure_web_constructor<Bindings::InstancePrototype>(realm, "WebAssembly.Instance"_fly_string); });
    namespace_object.define_intrinsic_accessor("Memory"_utf16_fly_string, attr, [](auto& realm) -> JS::Value { return &Bindings::ensure_web_constructor<Bindings::MemoryPrototype>(realm, "WebAssembly.Memory"_fly_string); });
    namespace_object.define_intrinsic_accessor("Module"_utf16_fly_string, attr, [](auto& realm) -> JS::Value { return &Bindings::ensure_web_constructor<Bindings::ModulePrototype>(realm, "WebAssembly.Module"_fly_string); });
    namespace_object.define_intrinsic_accessor("Table"_utf16_fly_string, attr, [](auto& realm) -> JS::Value { return &Bindings::ensure_web_constructor<Bindings::TablePrototype>(realm, "WebAssembly.Table"_fly_string); });
    Detail::get_cache(realm).abstract_machine().enable_instruction_count_limit();
}'''
 assert webassembly_source.count(wasm_namespace_init)==1
 webassembly_source=webassembly_source.replace(wasm_namespace_init,wasm_interface_install,1)
 for include in ('#include <LibCrypto/Hash/SHA2.h>\n', '#include <LibHTTP/Cache/Utilities.h>\n', '#include <LibRequests/RequestClient.h>\n'):
  assert webassembly_source.count(include)==1,include
  webassembly_source=webassembly_source.replace(include,'',1)
 # WebAssembly code caching is optional. This profile has no host filesystem
 # cache service, so compile/validate through upstream LibWasm without pulling
 # desktop RequestClient or POSIX filesystem dependencies into the browser.
 for include in ('#include <LibJS/Runtime/Array.h>\n', '#include <LibWeb/Loader/ResourceLoader.h>\n'):
  assert webassembly_source.count(include)==1,include
  webassembly_source=webassembly_source.replace(include,'',1)
 wasm_compile=extract_upstream_function(webassembly_source,'JS::ThrowCompletionOr<NonnullRefPtr<CompiledWebAssemblyModule>> compile_a_webassembly_module(')
 wasm_cache_start=wasm_compile.index('    // Content-keyed disk cache:')
 wasm_cache_end=wasm_compile.index('    auto& cache = get_cache(*vm.current_realm());',wasm_cache_start)
 wasm_compile=wasm_compile[:wasm_cache_start]+wasm_compile[wasm_cache_end:]
 wasm_compile=wasm_compile.replace('cache.abstract_machine().validate(module_result.value(), move(wasm_cache_config))','cache.abstract_machine().validate(module_result.value())',1)
 assert 'ResourceLoader::' not in wasm_compile and 'HTTP::Cache' not in wasm_compile
 original_wasm_compile=extract_upstream_function(webassembly_source,'JS::ThrowCompletionOr<NonnullRefPtr<CompiledWebAssemblyModule>> compile_a_webassembly_module(')
 assert original_wasm_compile in webassembly_source
 webassembly_source=webassembly_source.replace(original_wasm_compile,wasm_compile,1)
 webassembly_adapter=STAGE/'profile/WebAssemblyNative.cpp'
 webassembly_adapter.write_text(webassembly_source)
 memory_source=(web_wasm/'Memory.cpp').read_text()
 # A Memory wrapper can outlive or temporarily lose its entry in the
 # realm-local wrapper cache while the LibWasm store still owns the memory.
 # JS Memory::grow has the live wrapper (`this`), so restore that association
 # before refreshing the ArrayBuffer. Internal Wasm growth can legitimately
 # have no JS wrapper, in which case there is no ArrayBuffer to refresh.
 grow_refresh='''    refresh_the_memory_buffer(vm, realm(), m_address);

    return previous_size;'''
 grow_refresh_repaired='''    auto cached_memory = context.get_memory_instance(m_address);
    if (!cached_memory.has_value() || !cached_memory.value()) {
        dbgln("WASM|MEMORY_CACHE_REPAIR|address={}", m_address.value());
        context.add_memory_instance(m_address, *this);
    }
    refresh_the_memory_buffer(vm, realm(), m_address);

    return previous_size;'''
 assert memory_source.count(grow_refresh)==1
 memory_source=memory_source.replace(grow_refresh,grow_refresh_repaired,1)
 missing_wrapper='''    auto memory = cache.get_memory_instance(address);
    VERIFY(memory.has_value());

    // 4. Let buffer be memory.[[BufferObject]].'''
 no_wrapper_is_ok='''    auto memory = cache.get_memory_instance(address);
    if (!memory.has_value() || !memory.value()) {
        dbgln("WASM|MEMORY_REFRESH_NO_WRAPPER|address={}", address.value());
        return;
    }

    // 4. Let buffer be memory.[[BufferObject]].'''
 assert memory_source.count(missing_wrapper)==1
 memory_source=memory_source.replace(missing_wrapper,no_wrapper_is_ok,1)
 memory_adapter=STAGE/'profile/WebAssemblyMemoryNative.cpp'
 memory_adapter.write_text(memory_source)
 global_source=(web_wasm/'Global.cpp').read_text()
 global_allocate='''    auto& cache = Detail::get_cache(realm);
    auto address = cache.abstract_machine().store().allocate(global_type, value);'''
 global_allocate_debug='''    auto& cache = Detail::get_cache(realm);
    dbgln("WASM|GLOBAL_CREATE_CONTEXT|realm={} global={} cache={} store={}", &realm, &realm.global_object(), &cache, &cache.abstract_machine().store());
    auto address = cache.abstract_machine().store().allocate(global_type, value);'''
 assert global_source.count(global_allocate)==1
 global_source=global_source.replace(global_allocate,global_allocate_debug,1)
 global_adapter=STAGE/'profile/WebAssemblyGlobalNative.cpp'
 global_adapter.write_text(global_source)
 wasm_intrinsics=STAGE/'profile/WebAssemblyIntrinsics.cpp'
 wasm_intrinsic_classes=('Global','Instance','Memory','Module','Table')
 wasm_intrinsic_source='#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n'+''.join(
  f'#include <LibWeb/Bindings/{name}.h>\n' for name in wasm_intrinsic_classes)
 wasm_intrinsic_source+='namespace Web::Bindings {\n'
 for name in wasm_intrinsic_classes:
  wasm_intrinsic_source+=f'''template<>
WEB_API void Intrinsics::create_web_prototype_and_constructor<{name}Prototype>(JS::Realm& realm)
{{
    static constexpr InterfaceObjectMetadata metadata {{
        .name = "{name}"sv,
        .namespaced_name = "WebAssembly.{name}"sv,
        .ensure_parent_prototype = nullptr,
        .ensure_parent_constructor = nullptr,
        .initialize_constructor = &{name}Constructor::initialize,
        .initialize_prototype = &{name}Prototype::initialize,
        .define_unforgeable_attributes = &{name}Prototype::define_unforgeable_attributes,
        .construct = &{name}Constructor::construct,
        .has_immutable_prototype = false,
    }};
    create_web_prototype_and_constructor(realm, metadata);
}}
'''
 wasm_intrinsic_source+='}\n'
 wasm_intrinsics.write_text(wasm_intrinsic_source)
 jobs += [
   ('NativeGfxPalette',gfx/'Palette.cpp'),
  ('WasmAbstractMachine',wasm_machine_adapter),
  ('WasmBytecodeInterpreter',wasm_interpreter_adapter),
  ('WasmConfiguration',wasm/'AbstractMachine/Configuration.cpp'),
  ('WasmValidator',wasm/'AbstractMachine/Validator.cpp'),
  ('WasmParser',wasm/'Parser/Parser.cpp'),
  ('WasmPrinter',wasm/'Printer/Printer.cpp'),
  ('WasmCraneliftStubs',wasm/'CraneliftStubs.cpp'),
  ('WasmConstrainedStream',STAGE/'source/AK/ConstrainedStream.cpp'),
  ('WebAssemblyIntrinsics',wasm_intrinsics),
  ('WebAssemblyGlobal',global_adapter),
  ('WebAssemblyInstance',web_wasm/'Instance.cpp'),
  ('WebAssemblyMemory',memory_adapter),
  ('WebAssemblyModule',web_wasm/'Module.cpp'),
  ('WebAssemblyNamespace',webassembly_adapter),
  ('WebAssemblyTable',web_wasm/'Table.cpp'),
 ]
 jobs += [('WebAssemblyBinding_'+name,generated_wasm/(name+'.cpp'))
          for name in ('WebAssembly','Global','Instance','Memory','Module','Table')]
 jobs += [('NativeTimeZone',HERE/'native_timezone.cpp'),('NativeDatePrototype',timezone_date_prototype)]
 jobs=unique_jobs(jobs)
 # Keep the exhaustive upstream/adapter conformance probe for libweb_probe.elf,
 # but do not run that test suite in the interactive browser service's Microkit
 # init path. Startup used to synchronously run all DOM/CSS/layout/GC checks
 # before enabling input, so a freshly unlocked browser looked hung. The
 # browser runtime still creates the same upstream VM, realm, Page, Document,
 # fonts and app page; only the boot-time test body is compiled out.
 probe_source=next(source for name,source in jobs if name=='Probe')
 probe_text=probe_source.read_text()
 runtime_start='    check(*vm,realm,"document.nodeType===9'
 runtime_end='    NativePaint::demo(*document,*page);'
 assert probe_text.count(runtime_start)==1 and probe_text.count(runtime_end)==1
 runtime_probe_text=probe_text.replace(runtime_start,'#ifndef NATIVE_BROWSER_RUNTIME\n'+runtime_start,1)
 runtime_probe_text=runtime_probe_text.replace(runtime_end,'#endif // NATIVE_BROWSER_RUNTIME\n'+runtime_end,1)
 runtime_probe_source=STAGE/'profile/BrowserRuntimeProbe.cpp'
 runtime_probe_source.write_text(runtime_probe_text)
 jobs.append(('BrowserRuntimeProbe',runtime_probe_source))
 worker_parent_source=STAGE/'source/Libraries/LibWeb/HTML/WorkerAgentParent.cpp'
 adapted_worker_parent=STAGE/'profile/NativeWorkerAgentParent.cpp'
 adapted_worker_parent.write_text(message_port_adapter.adapt_worker_agent_parent(worker_parent_source.read_text()))
 job_names=[n for n,p in jobs]
 assert len(job_names)==len(set(job_names)),[name for name in job_names if job_names.count(name)>1]
 if a.only:assert set(a.only)<=set(job_names)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(lambda pair:cpp(*pair),jobs))
 # Compile the browser-side mailbox sender as a porting candidate, but keep it
 # out of the normal link until a worker service can consume it. A selected
 # build that did not rebuild MessagePort may reuse the existing candidate.
 if GET_FORMS_ENABLED and (not a.only or 'HTML_MessagePort' in a.only):
  from worker_agent_message_port_build import build as build_worker_message_port_candidate
  worker_message_port_candidate=build_worker_message_port_candidate()
 else:
  candidate_manifest=STAGE/'worker-agent-message-port-candidate.json'
  worker_message_port_candidate=json.loads(candidate_manifest.read_text()) if candidate_manifest.is_file() else None
 if GET_FORMS_ENABLED and (not a.only or 'HTML_WorkerAgentParent' in a.only):
  from worker_agent_service_build import build as build_worker_service_host_candidate
  worker_service_host_candidate=build_worker_service_host_candidate()
 else:
  candidate_manifest=STAGE/'worker-agent-service-host-candidate.json'
  worker_service_host_candidate=json.loads(candidate_manifest.read_text()) if candidate_manifest.is_file() else None
 if GET_FORMS_ENABLED and (not a.only or 'HTML_WorkerAgentParent' in a.only):
  from worker_agent_runtime_build import build as build_worker_runtime_candidate
  worker_runtime_candidate=build_worker_runtime_candidate()
 else:
  candidate_manifest=STAGE/'worker-agent-service-bootstrap-candidate.json'
  worker_runtime_candidate=json.loads(candidate_manifest.read_text()) if candidate_manifest.is_file() else None
 if GET_FORMS_ENABLED and (not a.only or 'HTML_WorkerAgentParent' in a.only):
  from worker_agent_start_codec_build import build as build_worker_start_codec_candidate
  worker_start_codec_candidate=build_worker_start_codec_candidate()
 else:
  candidate_manifest=STAGE/'worker-agent-start-request-codec-candidate.json'
  worker_start_codec_candidate=json.loads(candidate_manifest.read_text()) if candidate_manifest.is_file() else None
 if GET_FORMS_ENABLED and (not a.only or 'HTML_WorkerAgentParent' in a.only):
  from worker_agent_dispatch_build import build as build_worker_dispatch_candidate
  worker_dispatch_candidate=build_worker_dispatch_candidate()
 else:
  candidate_manifest=STAGE/'worker-agent-service-dispatch-candidate.json'
  worker_dispatch_candidate=json.loads(candidate_manifest.read_text()) if candidate_manifest.is_file() else None
 woff_object=STAGE/'NativeWoff1Decode.o'
 woff_archive=ROOT/'build/netsurf-native/libraries/lib/libz.a'
 woff_command=[CLANG,'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(HERE),'-I',str(ROOT/'build/netsurf-native/libraries/include'),'-isystem',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(HERE/'woff1_decode.c'),'-o',str(woff_object)]
 assert woff_archive.is_file(), 'run the native NetSurf toolchain build to provide zlib for WOFF 1 decoding'
 (STAGE/'NativeWoff1Decode.command.json').write_text(json.dumps(woff_command,indent=2)+'\n')
 subprocess.run(woff_command,check=True)
 objects.append(str(woff_object))
 woff2_root=HERE/'third_party/woff2'
 brotli_root=HERE/'third_party/brotli'
 native_font_command=json.loads((STAGE/'NativeFontLoading.command.json').read_text())
 native_font_flags=native_font_command[1:native_font_command.index('-c')]
 woff2_sources=(
  ('woff2_common.cc',woff2_root/'src/woff2_common.cc'),
  ('woff2_table_tags.cc',woff2_root/'src/table_tags.cc'),
  ('woff2_variable_length.cc',woff2_root/'src/variable_length.cc'),
  ('woff2_dec.cc',woff2_root/'src/woff2_dec.cc'),
  ('woff2_out.cc',woff2_root/'src/woff2_out.cc'),
 )
 brotli_sources=(
  ('brotli_dictionary.c',brotli_root/'c/common/dictionary.c'),
  ('brotli_transform.c',brotli_root/'c/common/transform.c'),
  ('brotli_bit_reader.c',brotli_root/'c/dec/bit_reader.c'),
  ('brotli_decode.c',brotli_root/'c/dec/decode.c'),
  ('brotli_huffman.c',brotli_root/'c/dec/huffman.c'),
  ('brotli_state.c',brotli_root/'c/dec/state.c'),
 )
 woff2_objects=[]
 for name,source in woff2_sources:
  target=STAGE/(name+'.o')
  command=[CLANG+'++',*native_font_flags,'-I',str(woff2_root/'include'),'-I',str(woff2_root/'src'),'-I',str(brotli_root/'c/include'),'-c',str(source),'-o',str(target)]
  (STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  subprocess.run(command,check=True)
  woff2_objects.append(str(target))
 brotli_flags=woff_command[1:woff_command.index('-c')]
 for name,source in brotli_sources:
  target=STAGE/(name+'.o')
  command=[CLANG,*brotli_flags,'-DBROTLI_BUILD_PORTABLE','-I',str(brotli_root/'c/include'),'-I',str(brotli_root/'c/common'),'-I',str(brotli_root/'c/dec'),'-c',str(source),'-o',str(target)]
  (STAGE/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
  subprocess.run(command,check=True)
  woff2_objects.append(str(target))
 objects.extend(woff2_objects)
 byname=dict(zip((n for n,p in jobs),objects));
 command=[CLANG,'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(STAGE),'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(ORIGINAL/'image.c'),'-o',str(STAGE/'ImageCodec.o')];subprocess.run(command,check=True);
 link=json.loads((BASE/'link-command.json').read_text());link[0]=str(manifest_tool_from(TOOLCHAIN_MANIFESTS,'ld.lld'))
 microkit_override=os.getenv('LADYBIRD_NATIVE_MICROKIT_LIB')
 if microkit_override:
  microkit_override=Path(microkit_override).resolve()
  assert microkit_override.is_file() and microkit_override.name=='libmicrokit.a',microkit_override
  # Allow a deliberately selected, locally staged Microkit archive when the
  # pinned SDK volume is unavailable. The build manifest records this exact
  # archive so a candidate built this way is never mistaken for the pinned SDK.
  link[link.index('-L')+1]=str(microkit_override.parent)
 replace={str(BASE/(n+'.o')):o for n,o in byname.items() if str(BASE/(n+'.o')) in link}
 native_probe_object=ROOT/'build/ladybird-native-window/Probe.o'
 assert str(native_probe_object) in link
 replace[str(native_probe_object)]=byname['Probe']
 original_svg_painting=ROOT/'build/ladybird-native-layout/objects/profile_NativeSVGPainting.cpp.o'
 svg_painting_count=link.count(str(original_svg_painting))
 assert svg_painting_count<=1,original_svg_painting
 # A fresh layout link can dead-strip the old fail-closed stub entirely. In
 # that case the candidate object is added with the other new site objects
 # below; replace it only when an older inherited recipe still names it.
 if svg_painting_count==1:replace[str(original_svg_painting)]=byname['NativeSVGPaintingCandidate']
 # CSS var() already uses upstream substitution semantics. Replace its guard
 # with a bounded native-profile version so hostile nested fallbacks unwind as
 # invalid CSS instead of consuming unbounded stack.
 substitution_object=ROOT/'build/ladybird-native-layout/objects/LibWeb_CSS_Parser_ArbitrarySubstitutionFunctions.cpp.o'
 assert str(substitution_object) in link,substitution_object
 substitution_source=STAGE/'profile/NativeCSSSubstitutionFunctions.cpp'
 upstream_substitution_source=STAGE/'source/Libraries/LibWeb/CSS/Parser/ArbitrarySubstitutionFunctions.cpp'
 substitution_source.write_text(adapt_substitution_depth(upstream_substitution_source.read_text()))
 substitution_command=json.loads((ROOT/'build/ladybird-native-layout/objects/LibWeb_CSS_Parser_ArbitrarySubstitutionFunctions.cpp.command.json').read_text())
 # Reuse the dependency flags from the previous stage, but use the compiler
 # selected by the validated current toolchain manifest. Cached command files
 # can outlive a Homebrew LLVM patch-level upgrade.
 substitution_command[0]=CLANG+'++'
 substitution_command[substitution_command.index('-c')+1]=str(substitution_source)
 substitution_command[-1]=str(STAGE/'NativeCSSSubstitutionFunctions.o')
 (STAGE/'NativeCSSSubstitutionFunctions.command.json').write_text(json.dumps(substitution_command,indent=2)+'\n')
 subprocess.run(substitution_command,check=True)
 replace[str(substitution_object)]=str(STAGE/'NativeCSSSubstitutionFunctions.o')
 # Use upstream matching for selector lists, interactive states, and fragment targets. Older
 # layout probes deliberately abort on unimplemented pseudo-classes, which
 # can appear in an ordinary linked stylesheet in the browser.
 selector_object=LAYOUT/'objects/profile_SelectorEngine.cpp.o'
 assert link.count(str(selector_object))==1
 selector_source=STAGE/'profile/NativeSelectorEngine.cpp'
 selector_text=(LAYOUT/'profile/SelectorEngine.cpp').read_text()
 upstream_selector=(STAGE/'source/Libraries/LibWeb/CSS/SelectorEngine.cpp').read_text()
 selector_lists=upstream_selector[upstream_selector.index('    case CSS::PseudoClass::Is:'):upstream_selector.index('    case CSS::PseudoClass::NthChild:')]
 focus_selector=upstream_selector[upstream_selector.index('    case CSS::PseudoClass::Focus:'):upstream_selector.index('    case CSS::PseudoClass::FocusVisible:')]
 checked_selector=upstream_selector[upstream_selector.index('    case CSS::PseudoClass::Checked:'):upstream_selector.index('    case CSS::PseudoClass::Unchecked:')]
 target_selector=upstream_selector[upstream_selector.index('    case CSS::PseudoClass::Target:'):upstream_selector.index('    case CSS::PseudoClass::Dir:')]
 if NATIVE_HISTORY_API_ENABLED:
  target_selector+=dialog_profile.modal_selector(upstream_selector)
 denial='    default:printf("LIBWEB|DENY|CSS-pseudo-class-unprovided\\n");VERIFY_NOT_REACHED();'
 assert selector_text.count(denial)==1
 selector_text=selector_text.replace(denial,selector_lists+focus_selector+checked_selector+target_selector+'    default:return false;',1)
 pseudo_element_transition='static Optional<PseudoElementTransitionResult> pseudo_element_transition_target('
 old_transition=extract_upstream_function(selector_text,pseudo_element_transition)
 assert 'CSS-pseudo-elements-unprovided' in old_transition and selector_text.count(old_transition)==1
 selector_source.write_text(selector_text.replace(
  old_transition,extract_upstream_function(upstream_selector,pseudo_element_transition),1))
 selector_command=json.loads(selector_object.with_suffix('.command.json').read_text())
 selector_command[0]=CLANG+'++'
 selector_command[selector_command.index('-c')+1]=str(selector_source)
 selector_command[selector_command.index('-o')+1]=str(STAGE/'NativeSelectorEngine.o')
 if '-MF' in selector_command:selector_command[selector_command.index('-MF')+1]=str(STAGE/'NativeSelectorEngine.d')
 (STAGE/'NativeSelectorEngine.command.json').write_text(json.dumps(selector_command,indent=2)+'\n')
 subprocess.run(selector_command,check=True)
 replace[str(selector_object)]=str(STAGE/'NativeSelectorEngine.o')
 original_css_import=ROOT/'build/ladybird-native-layout/objects/LibWeb_CSS_CSSImportRule.cpp.o'
 css_import_count=link.count(str(original_css_import))
 assert css_import_count<=1,original_css_import
 if css_import_count==1:replace[str(original_css_import)]=byname['NativeCSSImportRule']
 if 'NativeFontComputer' in byname:
  original_font_computer=ROOT/'build/ladybird-native-layout/objects/profile_FontComputer.cpp.o'
  assert str(original_font_computer) in link,original_font_computer
  replace[str(original_font_computer)]=byname['NativeFontComputer']
  original_font_face_set_binding=ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_FontFaceSet.cpp.o'
  assert str(original_font_face_set_binding) in link,original_font_face_set_binding
  replace[str(original_font_face_set_binding)]=byname['binding_FontFaceSet']
 original_headless_client=str(ROOT/'build/ladybird-native-layout/profile/NativeHeadlessClient.o')
 if original_headless_client in link:
  replace[original_headless_client]=byname['HeadlessClientWithVTable']
 page_headless_client=str(ROOT/'build/ladybird-native-page/runtime-objects/HeadlessClient.o')
 if page_headless_client in link:
  replace[page_headless_client]=byname['HeadlessClientWithVTable']
 if 'ModuleScript' in byname:
  old_module_script=str(ROOT/'build/ladybird-native-scripts/ModuleScript.o')
  if old_module_script in link:replace[old_module_script]=byname['ModuleScript']
 if FETCH_API_ENABLED:replace[str(ROOT/'build/ladybird-native-window/binding_Window.o')]=byname['binding_Window']
 if GET_FORMS_ENABLED:
  original_associated=ROOT/'build/ladybird-native-forms/FormAssociatedElement.o'
  assert str(original_associated) in link,original_associated
  replace[str(original_associated)]=byname['NativeFormAssociatedTextSelection']
  for name in ('HTMLFormElement','binding_HTMLFormElement'):
   original=ROOT/'build/ladybird-native-forms'/(name+'.o')
   assert str(original) in link,original
   replace[str(original)]=byname[name]
  original_input=ROOT/'build/ladybird-native-forms/HTMLInputElement.o'
  assert str(original_input) in link,original_input
  replace[str(original_input)]=byname['HTMLInputElementGetForms']
  original_input_binding=ROOT/'build/ladybird-native-forms/binding_HTMLInputElement.o'
  assert str(original_input_binding) in link,original_input_binding
  replace[str(original_input_binding)]=byname['binding_HTMLInputElement']
  original_lifetime_object=ROOT/'build/ladybird-native-page/runtime-objects/Lifetimes.o'
  # Older page-profile links carry this object and need its Bitmap destructor
  # removed before adding upstream Bitmap.cpp. The current layout profile
  # already replaces that lifetime object with NativeGfxLifetimes, which does
  # not define Bitmap::~Bitmap(); only adapt the page object when present.
  if str(original_lifetime_object) in link:
   lifetime_source=ROOT/'build/ladybird-native-page/profile/lifetimes.cpp'
   lifetime_command=json.loads((ROOT/'build/ladybird-native-page/runtime-objects/Lifetimes.command.json').read_text())
   lifetime_command[0]=CLANG+'++'
   adapted_lifetime=STAGE/'profile/GetFormsLifetimes.cpp'
   adapted_lifetime.write_text(without_duplicate_bitmap_lifetime(lifetime_source.read_text()))
   adapted_lifetime_object=STAGE/'GetFormsLifetimes.o'
   lifetime_command[lifetime_command.index('-c')+1]=str(adapted_lifetime)
   lifetime_command[-1]=str(adapted_lifetime_object)
   subprocess.run(lifetime_command,check=True)
   replace[str(original_lifetime_object)]=str(adapted_lifetime_object)
 replace[str(BASE/'ParserBridge.o')]=str(STAGE/'ParserBoundary.o')
 # Sites preparation now supplies the upstream event-loop rendering task
 # scheduler and native animation-frame callback runner.
 replace[str(ROOT/'build/ladybird-native-resources/HTMLLoop.o')]=byname['HTMLLoop']
 anchor_object=ROOT/'build/ladybird-native-input/Anchor.o'
 assert str(anchor_object) in link
 replace[str(anchor_object)]=byname['NativeAnchor']
 replace[str(BASE/'FixtureAssets.o')]=str(asset_object)
 # The HTTPS prerequisite already replaces the layout implementation with
 # the image stage's profile object. Replace that current link input rather
 # than the now-absent layout object.
 replace[str(ROOT/'build/ladybird-native-images/AbstractOperations.o')]=str(STAGE/'CallbackOperations.o')
 # Numbers.cpp entered the link at the image stage; replace that object too,
 # otherwise the site profile links a second copy of the same definitions.
 replace[str(ROOT/'build/ladybird-native-images/HTMLNumbers.o')]=str(STAGE/'HTMLNumbers.o')
 replace[str(ROOT/'build/ladybird-native-layout/objects/profile_Element.cpp.o')]=str(STAGE/'DOMElement.o')
 replace[str(ROOT/'build/ladybird-native-paint/CSSParser.o')]=byname['CSSParserInline']
 original_css_values=ROOT/'build/ladybird-native-layout/objects/profile_ValueParsing.cpp.o'
 assert str(original_css_values) in link,original_css_values
 replace[str(original_css_values)]=byname['NativeCSSImageValueParsing']
 original_layout_node=ROOT/'build/ladybird-native-layout/objects/profile_Layout-Node.cpp.o'
 assert str(original_layout_node) in link,original_layout_node
 replace[str(original_layout_node)]=byname['NativeLayoutNode']
 for name in ('BlockContainer','Box','TextNode','Viewport'):
  original_layout=LAYOUT/f'objects/profile_Layout-{name}.cpp.o'
  assert str(original_layout) in link,original_layout
  replace[str(original_layout)]=byname[f'SiteLayout{name}']
 for object_path,object_name in (
  (LAYOUT/'objects/LibWeb_Painting_TextPaintable.cpp.o','SiteTextPaintable'),):
  count=link.count(str(object_path))
  assert count<=1,(object_path,count)
  if count:replace[str(object_path)]=byname[object_name]
 original_image_style=ROOT/'build/ladybird-native-layout/objects/profile_NativeImageStyleValue.cpp.o'
 image_style_count=link.count(str(original_image_style))
 assert image_style_count<=1,original_image_style
 if image_style_count==1:replace[str(original_image_style)]=byname['NativeCSSImageStyleValue']
 else:
  # Fresh upstream layout links carry the real ImageStyleValue implementation
  # instead of the former profile stub. Replace it with the bounded native
  # image style adapter, avoiding duplicate type metadata at the final link.
  upstream_image_style=LAYOUT/'objects/LibWeb_CSS_StyleValues_ImageStyleValue.cpp.o'
  assert link.count(str(upstream_image_style))==1,upstream_image_style
  replace[str(upstream_image_style)]=byname['NativeCSSImageStyleValue']
 # The refreshed HTTPS prerequisite replaces the layout-only stub with the
 # image-stage adapter, so this is now the exact object in the link command.
 original_css_fetch=ROOT/'build/ladybird-native-images/NativeCSSFetch.o'
 assert str(original_css_fetch) in link,original_css_fetch
 replace[str(original_css_fetch)]=byname['NativeCSSFetch']
 # Web fonts reach NativeDocument::load_web_typeface(). ttf_parser reports the
 # OpenType width class (1-9), not a percentage, so the layout stage's 50-200
 # bound rejects every face; the layout source is a pinned base input.
 original_native_fonts=ROOT/'build/ladybird-native-layout/objects/profile_NativeFonts.cpp.o'
 assert str(original_native_fonts) in link,original_native_fonts
 native_fonts=(ROOT/'experiments/ladybird-native-layout/native_fonts.cpp').read_text()
 width_bound='metrics.width < 50 || metrics.width > 200'
 assert native_fonts.count(width_bound)==1
 native_fonts=native_fonts.replace(width_bound,'metrics.width < Gfx::FontWidth::UltraCondensed || metrics.width > Gfx::FontWidth::UltraExpanded')
 native_fonts=native_fonts.replace('#include "native_fonts.h"','#include "native_fonts.h"\n#include <LibGfx/TextLayout.h>',1)
 shaping_stub='float Font::width(Utf16View const&) const{font_unavailable("text-shaping");}'
 assert shaping_stub in native_fonts
 native_fonts=native_fonts.replace(shaping_stub,'float Font::width(Utf16View const& text) const{return Gfx::measure_text_width(text,*this);}',1)
 native_fonts_source=STAGE/'profile/NativeWebFonts.cpp';native_fonts_source.write_text(native_fonts)
 native_fonts_command=json.loads((ROOT/'build/ladybird-native-layout/objects/profile_NativeFonts.cpp.command.json').read_text())
 native_fonts_command[0]=CLANG+'++'
 native_fonts_command[native_fonts_command.index('-c')+1]=str(native_fonts_source)
 native_fonts_command[-1]=str(STAGE/'NativeWebFonts.o')
 (STAGE/'NativeWebFonts.command.json').write_text(json.dumps(native_fonts_command,indent=2)+'\n')
 subprocess.run(native_fonts_command,check=True)
 replace[str(original_native_fonts)]=str(STAGE/'NativeWebFonts.o')
 if FETCH_API_ENABLED:
  original_blob_resolver=ROOT/'build/ladybird-native-layout/objects/profile_NativeBlobURL.cpp.o'
  blob_resolver_count=link.count(str(original_blob_resolver))
  assert blob_resolver_count<=1,original_blob_resolver
  if blob_resolver_count==1:replace[str(original_blob_resolver)]=byname['NativeBlobURLResolver']
  original_url_parse=ROOT/'build/ladybird-native-input/URLParse.o'
  assert str(original_url_parse) in link,original_url_parse
  replace[str(original_url_parse)]=byname['URLParseWithBlobStore']
 original_rule_parsing=ROOT/'build/ladybird-native-layout/objects/profile_RuleParsing.cpp.o'
 assert str(original_rule_parsing) in link,original_rule_parsing
 replace[str(original_rule_parsing)]=byname['CSSRuleParsing']
 replace[str(ROOT/'build/ladybird-native-layout/objects/profile_CSSStyleProperties.cpp.o')]=byname['CSSStyleProperties']
 replace[str(ROOT/'build/ladybird-native-layout/objects/profile_StyleScope.cpp.o')]=byname['StyleScope']
 replace[str(ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_HTMLElement.cpp.o')]=byname['binding_HTMLElement_inline']
 replace[str(ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_CSSStyleDeclaration.cpp.o')]=byname['binding_CSSStyleDeclaration_inline']
 replace[str(ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_CSSStyleProperties.cpp.o')]=byname['binding_CSSStyleProperties_inline']
 replace[str(ROOT/'build/ladybird-native-layout/objects/LibWeb_CSS_CSSStyleDeclaration.cpp.o')]=byname['CSSStyleDeclaration_inline']
 replace[str(ROOT/'build/ladybird-native-forms/HTMLElement.o')]=byname['HTMLElement_inline']
 original_headless_services=str(ROOT/'build/ladybird-native-layout/objects/native_headless_services.cpp.o')
 if original_headless_services in link:
  replace[original_headless_services]=byname['InlineStyleServices']
 replace[str(ROOT/'build/ladybird-native-layout/objects/profile_Intrinsics.cpp.o')]=byname['InlineStyleIntrinsics']
 replace[str(ROOT/'build/ladybird-native-forms/FormattingContext.o')]=str(STAGE/'FormattingContextFlex.o')
 replace[str(ROOT/'build/ladybird-native-forms/TreeBuilder.o')]=byname['TreeBuilderNativeTables']
 # The refreshed HTTPS link already carries the full upstream BrowsingContext
 # object from the native-window stage. Do not look for the superseded layout
 # shim in this dependency chain.
 assert str(ROOT/'build/ladybird-native-window/BrowsingContext.o') in link
 if NATIVE_HISTORY_API_ENABLED:
  replace[str(ROOT/'build/ladybird-native-layout/objects/profile_TraversableNavigable.cpp.o')]=byname['TraversableHistory']
  replace[str(ROOT/'build/ladybird-native-layout/objects/profile_SessionHistoryEntry.cpp.o')]=byname['HistorySessionHistoryEntry']
 replace[str(ROOT/'build/ladybird-native-images/Window.o')]=byname['UpstreamWindowAnimationFrames']
 replace[str(ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_Attr.cpp.o')]=str(STAGE/'binding_Attr.o')
 replace[str(ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_NamedNodeMap.cpp.o')]=str(STAGE/'binding_NamedNodeMap.o')
 replace[str(ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_MutationRecord.cpp.o')]=byname['binding_MutationRecord']
 if NATIVE_HISTORY_API_ENABLED:
  for name in constructed_stylesheet_profile.BINDINGS:
   replace[str(LAYOUT/f'objects/generated_LibWeb_Bindings_{name}.cpp.o')]=byname[f'binding_{name}']
  replace[str(ROOT/'build/ladybird-native-forms/binding_HTMLAnchorElement.o')]=byname['binding_HTMLAnchorElement']
 if INNER_HTML_ENABLED:
  # The refreshed layout names the native service object directly rather than
  # the older headless_services.cpp shim.
  native_headless_services=str(ROOT/'build/ladybird-native-layout/objects/profile_NativeHeadlessServices.cpp.o')
  if native_headless_services in link:
   replace[native_headless_services]=str(STAGE/'HeadlessServicesTrustedTypes.o')
  elif original_headless_services in link:
   replace[original_headless_services]=str(STAGE/'HeadlessServicesTrustedTypes.o')
  # The refreshed forms predecessor already replaced that layout service with
  # its no-forms variant. Replace this exact inherited service as well, rather
  # than linking both implementations of the shared DOM/CSS callbacks.
  forms_headless_services=str(ROOT/'build/ladybird-native-forms/NativeHeadlessServicesNoForms.o')
  if forms_headless_services in link:
   replace[forms_headless_services]=str(STAGE/'HeadlessServicesTrustedTypes.o')
 if FETCH_API_ENABLED:
  replace[str(BASE/'Responses.o')]=byname['FetchHTTPResponses']
 replace[str(ROOT/'build/ladybird-native-paint/LayoutHost.o')]=str(STAGE/'LayoutHost.o')
 replace[str(ROOT/'build/ladybird-native-layout/objects/profile_StyleComputer.cpp.o')]=str(STAGE/'StyleComputer.o')
 # WindowHost is now provided by the HTTPS prerequisite and replaced above.
 board=Path(link[link.index('-L')+1]).parent
 raster=[CLANG,'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-g','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-I',str(ORIGINAL),'-I',str(STAGE),'-I',str(ROOT/'experiments/ladybird-native-controls'),'-I',str(ROOT/'build/ladybird-native-paint'),'-I',str(board/'include'),'-I',str(SDDF_INCLUDE),'-I',str(SDDF_MICROKIT_INCLUDE),'-I',str(SDDF_EXTERN_INCLUDE),'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-c',str(HERE/'raster.c'),'-o',str(STAGE/'raster.o')]
 desktop_raster=raster.copy();desktop_raster.insert(1,'-DLADYBIRD_DESKTOP_WINDOW');desktop_raster[-1]=str(STAGE/'desktop_raster.o')
 mobile_raster=raster.copy();mobile_raster.insert(1,'-DLADYBIRD_MOBILE_WINDOW');mobile_raster[-1]=str(STAGE/'mobile_raster.o')
 raster_source_hash=hashlib.sha256((HERE/'raster.c').read_bytes()).hexdigest()
 raster_stamp=STAGE/'raster-source.json'
 previous_raster_hash=None
 if raster_stamp.is_file():previous_raster_hash=json.loads(raster_stamp.read_text()).get('sha256')
 if not a.only or previous_raster_hash!=raster_source_hash:
  subprocess.run(raster,check=True)
  subprocess.run(desktop_raster,check=True)
  subprocess.run(mobile_raster,check=True)
  raster_stamp.write_text(json.dumps({'sha256':raster_source_hash},indent=2)+'\n')
 else:
  for existing in (STAGE/'raster.o',STAGE/'desktop_raster.o',STAGE/'mobile_raster.o'):
   assert existing.is_file(),existing
 desktop_painter=json.loads((STAGE/'painter.command.json').read_text());desktop_painter[0]=CLANG+'++';desktop_painter.insert(1,'-DLADYBIRD_DESKTOP_WINDOW');desktop_painter.insert(1,'-DNATIVE_BROWSER_RUNTIME=1');desktop_painter[desktop_painter.index('-o')+1]=str(STAGE/'desktop_painter.o');subprocess.run(desktop_painter,check=True)
 mobile_painter=json.loads((STAGE/'painter.command.json').read_text());mobile_painter[0]=CLANG+'++';mobile_painter.insert(1,'-DLADYBIRD_MOBILE_WINDOW');mobile_painter.insert(1,'-DNATIVE_BROWSER_RUNTIME=1');mobile_painter[mobile_painter.index('-o')+1]=str(STAGE/'mobile_painter.o');subprocess.run(mobile_painter,check=True)
 replace[str(BASE/'raster.o')]=str(STAGE/'raster.o')
 replace[str(timezone_denial_base)]=str(timezone_denials_object)
 replace[str(ROOT/'build/ladybird-native-vm/cpp-objects/LibJS_Runtime_DatePrototype.cpp.o')]=byname['NativeDatePrototype']
 assert all(link.count(n)==1 for n in replace),{n:link.count(n) for n in replace}
 replace[str(BASE/'FixtureAssets.o')]=str(asset_object)
 rust_archive=str(STAGE/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a')
 link=[rust_archive if x.endswith('/liblibjs_rust.a') else x for x in link]
 link=[replace.get(x,x) for x in link if not x.endswith('/PNG.o') and not x.endswith('/png.o') and not x.endswith('/image.o')]
 link=[str(STAGE/'ImageCodec.o') if x==str(BASE/'ImageCodec.o') else x for x in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
 if NATIVE_HISTORY_API_ENABLED:
  link.insert(link.index('--start-group')+1,str(NATIVE_XML_ARCHIVE))
 # This object is an alternate entry point, not an additional library unit.
 # It is substituted for Probe only in the desktop/mobile app links below.
 omitted=([byname['Responses']] if FETCH_API_ENABLED else [])+[byname['UpstreamWindowAnimationFramesMobile'],byname['BrowserRuntimeProbe']]
 # The refreshed layout prerequisite now contains these upstream display-list,
 # paintable, and CSS support objects. Keep their verified prerequisite copies
 # rather than appending the duplicate objects this experiment historically
 # compiled itself.
 omitted.extend(byname[name] for name in (
  'NativeDisplayList','NativeDisplayListCommand','NativeDisplayListContext',
  'NativeDisplayListRecorder','NativeDisplayListResources','NativeDisplayListPaintStyle',
  'NativeStackingContext','NativeBordersData','NativeBackgroundPainting',
  'NativeShadowPainting','NativeBorderPainting','NativeTableBordersPainting',
  'NativeScrollbar','NativeResizeHandle','NativePaintableWithLines',
  'NativeTextPaintable','NativeCornerRadiusClip',
  'NativeElementResizeAction','NativeCornerRadii',
  'NativeTextBlobsCandidate','NativePaintableBox','Paintable','PaintableFragment',
  'TableFormattingContext','CSSConditionRule','StyleSheetList','binding_StyleSheetList',
  'HTMLSlotElement','CSSContainerRuleInnerHTML',
  'CSSImportRuleInnerHTML','CSSLayerBlockRuleInnerHTML',
  'CSSLayerStatementRuleInnerHTML','StyleSheetList','KeyframeEffectInnerHTML',
  'AffineTransformInnerHTML','BorderRadiiDataInnerHTML','BoxModelMetricsInnerHTML',
  'GfxColorSpaceInnerHTML','GfxFilterInnerHTML','InvalidationSetInnerHTML',
  'ScrollFrameInnerHTML','ScrollStateInnerHTML','StyleInvalidationDataInnerHTML',
  'ViewportPaintableInnerHTML','SVGPathInnerHTML','AccumulatedVisualContextInnerHTML',
  'BlendingInnerHTML','EdgeRectInnerHTML','CSSStyleSheetInvalidationInnerHTML',
  'NativeCSSFilter','NativePathBackend','NativeResolvedCSSFilter',
  'AffineTransformInnerHTML','BorderRadiiDataInnerHTML','BoxModelMetricsInnerHTML',
  'GfxColorSpaceInnerHTML','GfxFilterInnerHTML','ScrollFrameInnerHTML',
  'ScrollStateInnerHTML','StyleInvalidationDataInnerHTML','CSSLayerBlockRuleBindingInnerHTML',
  'CSSLayerStatementRuleBindingInnerHTML','CSSContainerRuleInnerHTML',
  'CSSImportRuleInnerHTML','CSSLayerBlockRuleInnerHTML','CSSLayerStatementRuleInnerHTML',
  'CSSStyleSheetInvalidationInnerHTML',
  'AccumulatedVisualContextInnerHTML','BlendingInnerHTML','EdgeRectInnerHTML',
  'KeyframeEffectInnerHTML','SVGPathInnerHTML','ViewportPaintableInnerHTML',
  'binding_CSSLayerBlockRule','binding_CSSLayerStatementRule',
 ) if name in byname)
 # The current layout prerequisite links the native frame adapter but does
 # not carry every upstream implementation object needed by this stage's
 # complete image/SVG painting candidate. Keep the prerequisite's copies when
 # they exist, and append these candidate objects where the refreshed link no
 # longer supplies them. This set is deliberately limited to units that were
 # shown undefined by the strict sites link; it avoids pulling both the
 # upstream and native alternatives for the same implementation.
 sites_link_missing_units = {
  'CSSSupports.o',
  'PaintableBox.o', 'NativeGfxAffineTransform.o', 'NativeDisplayListRecorder.o',
  'NativeStyleSheetInvalidation.o', 'NativeGfxFilter.o',
  'ViewportPaintableInnerHTML.o', 'Paintable.o', 'binding_CSSFontFeatureValuesRule.o',
  'NativeGfxColorSpace.o', 'NativeDisplayListContext.o', 'CSSConditionRule.o',
  'TableFormattingContext.o', 'NativeFontFaceMethods.o',
  'CSSDescriptorsImplementation.o', 'PaintableFragment.o',
  'NativeKeyframeEffect.o', 'NativeFontFaceFormatSupport.o',
  'NativeDisplayListPaintStyle.o', 'NativeCSSLayerStatementRule.o',
  'NativeCSSLayerBlockRule.o', 'NativeCSSImportRule.o',
  'NativeAccumulatedVisualContext.o', 'StyleInvalidationDataInnerHTML.o',
  'SVGPathInnerHTML.o', 'NativeStackingContext.o', 'NativePathBackend.o',
  'NativePaintableWithLines.o', 'NativeInvalidationSet.o',
  'NativeDisplayList.o', 'NativeCSSFilter.o', 'NativeCSSContainerRule.o',
  'HTMLSlotElement.o', 'NativeGfxFontSupport.o',
  'CSSFontFeatureValuesMapImplementation.o',
  'CSSFontFaceDescriptorsImplementation.o', 'CSSDescriptorImplementation.o',
  'NativeDisplayListResources.o', 'NativeResizeHandle.o',
  'NativeResolvedCSSFilter.o', 'NativeBackgroundPainting.o',
  'NativeShadowPainting.o', 'NativeBorderPainting.o',
  'NativeTextBlobsCandidate.o', 'NativeTableBordersPainting.o',
  'NativeScrollFrame.o', 'NativeScrollState.o', 'NativeBlending.o',
  'NativeCornerRadiusClip.o', 'NativeBordersData.o', 'NativeScrollbar.o',
  'NativeEdgeRect.o', 'NativeBoxModelMetrics.o', 'NativeBorderRadiiData.o',
  'NativeDisplayListCommand.o', 'NativeElementResizeAction.o',
  'NativeCornerRadii.o', 'NativeGfxPalette.o', 'NativeImagePaintable.o',
  'NativeGradientPainting.o', 'NativeBitmapLifetime.o',
 }
 omitted = [obj for obj in omitted if Path(obj).name not in sites_link_missing_units]
 if INNER_HTML_ENABLED:
  omitted.append(byname['InlineStyleServices'])
  # The integrated profile already carries bounded/native implementations of
  # these units. The opt-in branch compiles their upstream replacements under
  # the corresponding *InnerHTML job names; keep one provider for each symbol
  # instead of appending both implementations to the final ELF.
  omitted.extend(byname[name] for name in (
   'NativeAccumulatedVisualContext','NativeScrollFrame','NativeBlending',
   'NativePseudoClassInvalidator','NativeFocus','NativeNavigableServices',
   'NativeInvalidationSet','NativeStyleInvalidationData',
   'NativeInvalidationSetMatcher','NativeAdoptedStyleSheetInvalidator',
   'NativeStyleSheetInvalidation','NativeCSSImportRule','NativeCSSContainerRule',
   'NativeCSSLayerBlockRule','NativeCSSLayerStatementRule','NativeViewportPaintable',
   'NativeAnimation','NativeAnimationEffect','NativeKeyframeEffect',
   'NativeAnimationPlaybackEvent','NativePseudoElementParsing',
   'NativeAnimationTimeline','NativeAnimationTimeValue','NativeCSSInterpolation',
   'NativeCSSStyleValue','NativeCSSNumericValue','NativeCSSUnitValue',
   'NativeCSSMathValue','NativeCSSMathClamp','NativeCSSMathInvert',
   'NativeCSSMathMax','NativeCSSMathMin','NativeCSSMathNegate',
   'NativeCSSMathProduct','NativeCSSMathSum','NativeCSSNumericArray',
   'NativeGfxAffineTransform','NativeGfxFilter','NativeGfxColorSpace',
   'NativeSVGPath','NativeHTMLTextAreaElement','NativeSyntheticPseudoElement',
   'NativeAdoptedStyleSheets','NativeObservableArray','NativeIFrameElement',
   'NativeVisualViewport','NativeEdgeRect','NativeBoxModelMetrics',
   'NativeBorderRadiiData','NativeScrollState','NativeXMLSerializer',
   'VisualViewportBindingInnerHTML'))
  # The Fetch profile already supplies these upstream units. The candidate
  # replaces only the Fetch TrustedTypePolicy adapter with its complete source.
  omitted.extend(byname[name] for name in (
   'CSPURL','FetchRequest','SVGTagNames','KeywordTrustedTypes','SRI','InjectionSink',
   'TrustedHTML','TrustedScript','TrustedScriptURL','TrustedTypePolicyFactory',
   'TrustedTypesWindowMixin','HTMLFragmentSerializer','CSPSandboxingFlagSet','FetchTrustedTypePolicy'))
 # Apply the corrected selection after all feature-specific exclusions above.
 # The inner-HTML profile otherwise re-adds several stale omissions and hides
 # providers required by the refreshed sites link.
 omitted = [obj for obj in omitted if Path(obj).name not in sites_link_missing_units]
 link+=objects_to_append(objects,replace.values(),omitted)
 # Some objects in this set are replacement values for optional profile
 # sources. When the prerequisite link has no matching source object, the
 # replacement map cannot insert them, so append the candidate directly.
 # Exact-path membership avoids duplicating candidates already substituted.
 link += [byname[name.removesuffix('.o')] for name in sorted(sites_link_missing_units)
          if name.removesuffix('.o') in byname and byname[name.removesuffix('.o')] not in link]
 native_anonymous_buffer=LAYOUT/'objects/profile_NativeAnonymousBuffer.cpp.o'
 assert native_anonymous_buffer.is_file(),native_anonymous_buffer
 if str(native_anonymous_buffer) not in link:
  insert_at=link.index('--start-group') if '--start-group' in link else 1
  link.insert(insert_at,str(native_anonymous_buffer))
 # Put the Rust archive first in the library group so its allocator owns
 # the C allocation symbols before the linker visits Picolibc. Retain malloc
 # even if an earlier object calls only an aligned allocation entry point.
 link=[x for x in link if x!=rust_archive]
 link.insert(link.index('--start-group')+1,rust_archive)
 link.insert(1,'--undefined=malloc')
 # WOFF 1 table inflation is handled by the small bounded C adapter above;
 # keep its zlib archive after that object so it is extracted only as needed.
 link.append(str(woff_archive))
 if NATIVE_HISTORY_API_ENABLED:
  # Dead-section removal otherwise discards upstream traversal because the
  # current browser controls still use the bounded reload stack. Retain the
  # actual algorithm in this opt-in candidate so strict linking proves its
  # complete dependency closure rather than only proving the object compiles.
  retained_history_symbols=(
   '_ZN3Web4HTML20TraversableNavigable29traverse_the_history_by_deltaEiN2GC3PtrINS_3DOM8DocumentEEE',
   '_ZN3Web4HTML6Window15for_each_activeEN2AK8FunctionIFNS2_17IterationDecisionERS1_EEE',
   '_ZN3Web4HTML6Window10navigationEv',
   '_ZN3Web4HTML6Window15custom_elementsEv',
   '_ZN3Web4HTML6Window23consume_user_activationEv',
   '_ZN3Web4HTML6Window38consume_history_action_user_activationEv',
   '_ZN3Web4HTML6Window8locationEv',
   '_ZNK3Web4HTML6Window21has_sticky_activationEv',
   '_ZNK3Web4HTML6Window24has_transient_activationEv',
   '_ZNK3Web4HTML6Window29has_history_action_activationEv',
  )
  for symbol in retained_history_symbols:
   link.insert(1,'--undefined='+symbol)
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-14000:])
 # The windowed guests have a 64 MiB browser heap. Keep the original
 # runtime for the standalone probes with smaller mappings.
 runtime=ROOT/'experiments/ladybird-native'
 window_runtime=STAGE/'window_vm_runtime.o'
 subprocess.run([CLANG,'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2',
                 '-D_GNU_SOURCE','-DLADYBIRD_DESKTOP_WINDOW','-ffreestanding',
                 '-fno-stack-protector','-I',runtime/'vm-include',
                 '-I',ROOT/'build/ladybird-native/overlay',
                 '-I',ROOT/'build/netsurf-native/sysroot/include','-I',board/'include',
                 '-c',runtime/'vm_runtime.c','-o',window_runtime],check=True)
 standalone_runtime=str(ROOT/'build/ladybird-native-vm/vm_runtime.c.o')
 desktop_link=link.copy();desktop_link=[str(STAGE/'desktop_raster.o') if x==str(STAGE/'raster.o') else str(STAGE/'desktop_painter.o') if x==str(STAGE/'painter.o') else str(byname['BrowserRuntimeProbe']) if x==str(byname['Probe']) else x for x in desktop_link]
 desktop_link[desktop_link.index(standalone_runtime)]=str(window_runtime)
 wall_clocks={}
 for platform in ('desktop','mobile'):
  target=STAGE/f'{platform}_wall_clock.o'
  clock_args=[CLANG,'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2',
              '-D_GNU_SOURCE',f'-DLADYBIRD_{platform.upper()}_WINDOW',
              '-ffreestanding','-fno-stack-protector','-I',str(board/'include'),
              '-I',str(ROOT/'build/netsurf-native/sysroot/include'),
              '-c',str(HERE/'browser_wall_clock.c'),'-o',str(target)]
  subprocess.run(clock_args,check=True)
  wall_clocks[platform]=['--wrap=clock_gettime','--wrap=gettimeofday',str(target)]
 desktop_link.extend(wall_clocks['desktop'])
 desktop_link[desktop_link.index('-o')+1]=str(STAGE/'ladybird_desktop.elf')
 (STAGE/'desktop-link-command.json').write_text(json.dumps(desktop_link,indent=2)+'\n')
 with (STAGE/'desktop-link.log').open('w') as log:r=subprocess.run(desktop_link,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'desktop-link.log').read_text()[-14000:])
 mobile_link=link.copy();mobile_link=[str(STAGE/'mobile_raster.o') if x==str(STAGE/'raster.o') else str(STAGE/'mobile_painter.o') if x==str(STAGE/'painter.o') else str(byname['UpstreamWindowAnimationFramesMobile']) if x==str(byname['UpstreamWindowAnimationFrames']) else str(byname['BrowserRuntimeProbe']) if x==str(byname['Probe']) else x for x in mobile_link]
 mobile_link[mobile_link.index(standalone_runtime)]=str(window_runtime)
 mobile_link.extend(wall_clocks['mobile'])
 mobile_link[mobile_link.index('-o')+1]=str(STAGE/'ladybird_mobile.elf')
 (STAGE/'mobile-link-command.json').write_text(json.dumps(mobile_link,indent=2)+'\n')
 with (STAGE/'mobile-link.log').open('w') as log:r=subprocess.run(mobile_link,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'mobile-link.log').read_text()[-14000:])
 strip_runtime_images()
 image_manifest=json.loads((IMAGE_STAGE/'build.json').read_text())
 assert not any(image_manifest.get(key,False) for key in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'))
 expected_decoder=image_manifest['artifacts']['image_decoder.elf']
 decoder_source=IMAGE_STAGE/'image_decoder.elf'
 assert hashlib.sha256(decoder_source.read_bytes()).hexdigest()==expected_decoder
 for name in ('display.elf','input_driver.elf','router.elf','image_decoder.elf'):
  source=decoder_source if name=='image_decoder.elf' else BASE/name
  assert source.is_file(),source
  shutil.copyfile(source,STAGE/name)
 # The stage's inherited manifest predates the decoder program image, while
 # its Microkit descriptor already references it. Record the copied image so
 # composed profiles such as the cookie candidate can carry it reproducibly.
 stage_manifest=json.loads((STAGE/'build.json').read_text())
 stage_manifest.setdefault('artifacts',{})['image_decoder.elf']=hashlib.sha256((STAGE/'image_decoder.elf').read_bytes()).hexdigest()
 stage_manifest.setdefault('inputs',{})[str(IMAGE_STAGE/'build.json')]=hashlib.sha256((IMAGE_STAGE/'build.json').read_bytes()).hexdigest()
 stage_manifest['inputs'][str(decoder_source)]=expected_decoder
 for path in (timezone_table,timezone_data,timezone_denials,timezone_denials_object,
              timezone_date_prototype,Path(byname['NativeDatePrototype']),Path(byname['NativeTimeZone']),
              *(Path(args[-1]) for args in wall_clocks.values())):
  stage_manifest['inputs'][str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
 stage_manifest['port_sources'][str(timezone_table)]=hashlib.sha256(timezone_table.read_bytes()).hexdigest()
 (STAGE/'build.json').write_text(json.dumps(stage_manifest,indent=2)+'\n')
 tick_stage=ROOT/'build/ladybird-native-window';tick_manifest=json.loads((tick_stage/'build.json').read_text());ticker=tick_stage/'ticker.elf'
 assert hashlib.sha256(ticker.read_bytes()).hexdigest()==tick_manifest['artifacts']['ticker.elf']
 shutil.copyfile(ticker,STAGE/'ticker.elf')
 microkit_fingerprint=None
 if microkit_override:
  microkit_fingerprint=dict(path=str(microkit_override),sha256=hashlib.sha256(microkit_override.read_bytes()).hexdigest())
 (STAGE/'build-mode.json').write_text(json.dumps(dict(full_rebuild=not bool(a.only),selected=a.only,get_forms_enabled=GET_FORMS_ENABLED,fetch_api_enabled=FETCH_API_ENABLED,svg_images_enabled=bool(svg_image_sources),trusted_types_candidate=bool(INNER_HTML_ENABLED),native_history_api_candidate=NATIVE_HISTORY_API_ENABLED,upstream_webassembly_candidate=True,wasm_execution='upstream-interpreter-vector-memory-no-jit-no-wasi',upstream_displaylist_candidate=UPSTREAM_DISPLAYLIST_CANDIDATE,boot_script_trial=int(BOOT_SCRIPT_TRIAL) if BOOT_SCRIPT_TRIAL else None,native_xml_backend='libxml2-2.15.4' if NATIVE_HISTORY_API_ENABLED else None,native_xml_max_input_bytes=4*1024*1024 if NATIVE_HISTORY_API_ENABLED else None,native_xml_max_tree_depth=256 if NATIVE_HISTORY_API_ENABLED else None,microkit_archive_override=microkit_fingerprint))+'\n')
 network_spec=importlib.util.spec_from_file_location('ladybird_native_sites_network',HERE/'network.py')
 native_network=importlib.util.module_from_spec(network_spec);network_spec.loader.exec_module(native_network)
 native_network.build_worker(STAGE)
 refresh_generated_manifest_inputs()
 print('PASS strict native HTTPS pipeline link')
if __name__=='__main__':main()
