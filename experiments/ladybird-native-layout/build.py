#!/usr/bin/env python3
"""Strict native Document link: no undefined imports or fabricated object data."""
import argparse,concurrent.futures,json,os,re,subprocess,shutil
from pathlib import Path
from prepare import ROOT,HERE,STAGE
from compile import compile_one,flags
from toolchain import manifest_tool
TOOLCHAIN_MANIFEST=ROOT/'build/ladybird-native-css/build.json'
INTERFACES=('Document','Node','EventTarget','FontFaceSet','Selection','CSSStyleSheet','StyleSheet','CSSRuleList','MediaList','Element','Text','CharacterData','Comment','DocumentType','Attr','NamedNodeMap','DocumentFragment','NodeList','DOMException','MutationRecord','DOMTokenList','CSSRule','CSSStyleRule','CSSGroupingRule','CSSNestedDeclarations','CSSStyleDeclaration','CSSStyleProperties','HTMLElement','HTMLHtmlElement','HTMLHeadElement','HTMLBodyElement','HTMLDivElement','HTMLParagraphElement','HTMLSpanElement','HTMLHeadingElement','StyleSheetList','CSSLayerBlockRule','CSSLayerStatementRule')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--deny-css-state',action='store_true');ap.add_argument('--deny-layout-display',action='store_true');ap.add_argument('--paintable-tree-candidate',action='store_true');args=ap.parse_args()
    profile=STAGE/'profile';profile.mkdir(exist_ok=True)
    (profile/'Probe.cpp').write_text(('#define NATIVE_LAYOUT_PAINTABLE_CANDIDATE 1\n' if args.paintable_tree_candidate else '')+('#define NATIVE_CSS_DENY_STATE 1\n' if args.deny_css_state else '')+(HERE/'probe.cpp').read_text())
    (profile/'LayoutHost.cpp').write_text(('#define NATIVE_LAYOUT_DENY_DISPLAY 1\n' if args.deny_layout_display else '')+('#define NATIVE_LAYOUT_PAINTABLE_CANDIDATE 1\n' if args.paintable_tree_candidate else '')+(HERE/'layout_host.cpp').read_text())
    # This stage verifies DOM/layout geometry but has no Paintable tree or
    # painting/compositor services. Keep upstream Document lifecycle intact,
    # while explicitly rejecting the post-layout visual-context pass here.
    from adapt import function
    document_path=profile/'Document.cpp'
    document_text=document_path.read_text()
    paint_properties_method = function(document_text,'void Document::update_paint_and_hit_testing_properties_if_needed()')
    if args.paintable_tree_candidate:
        upstream_document = (STAGE/'source/Libraries/LibWeb/DOM/Document.cpp').read_text()
        paint_properties_method = function(upstream_document,'void Document::update_paint_and_hit_testing_properties_if_needed()')
    else:
        paint_properties_method = 'void Document::update_paint_and_hit_testing_properties_if_needed()\n{\n    VERIFY(!unsafe_paintable()); // The layout-only stage has no paintable tree.\n}'
    document_text=document_text.replace(function(document_text,'void Document::update_paint_and_hit_testing_properties_if_needed()'),paint_properties_method,1)
    if args.paintable_tree_candidate:
        document_text = document_text.replace(
            function(document_text, 'void Document::set_needs_repaint('),
            'void Document::set_needs_repaint(InvalidateDisplayList)\n{\n    tear_down_layout_tree();\n}',
            1,
        )
        document_text = document_text.replace(
            function(document_text, 'String const& Document::content_blocker_style_sheet()'),
            'String const& Document::content_blocker_style_sheet()\n{\n    if (!m_content_blocker_style_sheet.has_value()) m_content_blocker_style_sheet = String {};\n    return m_content_blocker_style_sheet.value();\n}',
            1,
        )
        document_text = document_text.replace(
            function(document_text, 'bool Document::content_blocker_style_sheet_may_need_refresh_for_class_or_id('),
            'bool Document::content_blocker_style_sheet_may_need_refresh_for_class_or_id(FlyString const*, ReadonlySpan<FlyString>)\n{\n    return false;\n}',
            1,
        )
    document_path.write_text(document_text)
    if args.paintable_tree_candidate:
        glyph_path = profile / 'GlyphRun.cpp'
        glyph_text = glyph_path.read_text()
        glyph_text = glyph_text.replace('GlyphRun::~GlyphRun() { VERIFY(!m_cached_text_blob); (void)m_cached_text_blob.leak_ptr(); }', '')
        glyph_path.write_text(glyph_text)

        # Reuse upstream Skia glyph-blob cache methods while retaining the
        # native Rust shaper and constructor already used by this profile.
        upstream_text_layout = (STAGE / 'source/Libraries/LibGfx/TextLayout.cpp').read_text()
        blob_methods = [
            'FloatRect GlyphRun::cached_blob_bounds() const',
            'SkTextBlob* GlyphRun::cached_skia_text_blob() const',
            'Vector<float> GlyphRun::get_glyph_intercepts(float scale, float y_top, float y_bottom) const',
        ]
        text_blob = '''#include <AK/Utf16String.h>\n#include <AK/Utf16View.h>\n#include <LibGfx/Font/Font.h>\n#include <LibGfx/Point.h>\n#include <LibGfx/TextLayout.h>\n#include <core/SkFont.h>\n#include <core/SkTextBlob.h>\nnamespace Gfx {\nstruct GlyphRun::CachedTextBlob { sk_sp<SkTextBlob> blob; FloatRect bounds; float scale { 0 }; };\nGlyphRun::~GlyphRun() = default;\n'''
        text_blob += '''void GlyphRun::ensure_text_blob(float scale) const
{
    // Recording the upstream DisplayList needs shaped glyph data, not a
    // Skia blob. Blob creation belongs to a later renderer-backed profile.
    if (!m_cached_text_blob) {
        m_cached_text_blob = make<CachedTextBlob>();
        m_cached_text_blob->scale = scale;
    }
}
'''
        text_blob += '\n'.join(function(upstream_text_layout, signature) for signature in blob_methods) + '\n}\n'
        (profile / 'NativeTextBlobs.cpp').write_text(text_blob)
        native_fonts = (HERE/'native_fonts.cpp').read_text()
        native_fonts = native_fonts.replace('#include "native_fonts.h"', '#include "native_fonts.h"\n#include <LibGfx/TextLayout.h>')
        native_fonts = native_fonts.replace('float Font::width(Utf16View const&) const{font_unavailable("text-shaping");}', 'float Font::width(Utf16View const& text) const{return Gfx::measure_text_width(text,*this);}')
        (profile/'NativeFonts.cpp').write_text(native_fonts)

        color_space = (STAGE / 'source/Libraries/LibGfx/ColorSpace.cpp').read_text()
        color_space = color_space.replace('ColorSpace::~ColorSpace() = default;\n', '')
        (profile / 'NativeColorSpace.cpp').write_text(color_space)
        gfx_filter = (STAGE / 'source/Libraries/LibGfx/Filter.cpp').read_text()
        gfx_filter = gfx_filter.replace('Filter::~Filter() = default;\n', '')
        (profile / 'NativeFilter.cpp').write_text(gfx_filter)

        # Preserve upstream paintables and CSS filter chains in the bounded
        # native profile. The native-sites raster accepts finite color-matrix
        # chains and falls back for other filter primitives. Keep SVG URL
        # resolution out of this profile because it crosses its resource
        # boundary and is not needed for the CSS color-filter path.
        paintable_box = (STAGE / 'source/Libraries/LibWeb/Painting/PaintableBox.cpp').read_text()
        paintable_filter_pattern = r'            \[&\]\(CSS::URL const& css_url\) \{.*?\n            \}\);'
        paintable_box, filter_adapter_count = re.subn(
            paintable_filter_pattern,
            '            [&](CSS::URL const&) { });',
            paintable_box,
            count=1,
            flags=re.S,
        )
        assert filter_adapter_count == 1, 'PaintableBox CSS URL filter adapter did not match upstream source'
        (profile / 'Painting-PaintableBox.cpp').write_text(paintable_box)

        # Re-enable the upstream factories for supported boxes/text while
        # keeping the rest of the layout host's verified adaptations intact.
        for class_name in ('BlockContainer', 'Box', 'Node', 'TextNode'):
            profile_path = profile / f'Layout-{class_name}.cpp'
            upstream_path = STAGE / f'source/Libraries/LibWeb/Layout/{class_name}.cpp'
            profile_text = profile_path.read_text()
            upstream_text = upstream_path.read_text()
            signature = f'RefPtr<Painting::Paintable> {class_name}::create_paintable() const'
            profile_method = function(profile_text, signature)
            upstream_method = function(upstream_text, signature)
            profile_path.write_text(profile_text.replace(profile_method, upstream_method, 1))

        # This geometry-only browser profile does not implement <slot> or URL
        # navigation; guard those Document hooks while retaining normal parsing.
        document_text = document_path.read_text()
        document_text = document_text.replace(
            function(document_text, 'void Document::respond_to_base_url_changes('),
            'void Document::respond_to_base_url_changes(URL::URL const&, URL::URL const&)\n{\n    VERIFY(!navigable());\n}',
            1,
        )
        document_text = document_text.replace(
            function(document_text, 'Optional<URL::URL> Document::encoding_parse_url('),
            'Optional<URL::URL> Document::encoding_parse_url(StringView) const\n{\n    VERIFY_NOT_REACHED();\n    return {};\n}',
            1,
        )
        document_path.write_text(document_text)

        # This layout probe uses the already-tested bounded CPU path backend;
        # the Skia archive used by Slint does not export Ladybird's full path API.
        shutil.copyfile(ROOT / 'experiments/ladybird-native-sites/path_backend.cpp', profile / 'NativePathBackend.cpp')

        # The layout fixture admits no external CSS image URLs. Keep the
        # upstream hook explicit and fail closed if a future fixture reaches it.
        css_fetch_source = (STAGE / 'source/Libraries/LibWeb/CSS/Fetch.cpp').read_text()
        css_fetch_method = function(css_fetch_source, 'GC::Ptr<HTML::SharedResourceRequest> fetch_an_external_image_for_a_stylesheet(')
        css_fetch_stub = css_fetch_method[:css_fetch_method.index('{')] + '{\n    VERIFY_NOT_REACHED();\n    return {};\n}'
        css_fetch = '''#include <LibWeb/CSS/Fetch.h>\n#include <LibWeb/HTML/SharedResourceRequest.h>\nnamespace Web::CSS {\n''' + css_fetch_stub + '''
}
namespace Web::HTML {
GC::Ptr<DecodedImageData> SharedResourceRequest::image_data() const
{
    VERIFY_NOT_REACHED(); // This no-network layout profile never creates image requests.
    return {};
}
}
'''
        (profile / 'NativeCSSFetch.cpp').write_text(css_fetch)

        # This fixture does not fetch image resources. Preserve upstream image
        # style behavior for parsing/serialization while making resource
        # acquisition explicitly unavailable in this native profile.
        image_style_source = (STAGE / 'source/Libraries/LibWeb/CSS/StyleValues/ImageStyleValue.cpp').read_text()
        image_load = function(image_style_source, 'void ImageStyleValue::load_any_resources(')
        image_data = function(image_style_source, 'GC::Ptr<HTML::DecodedImageData> ImageStyleValue::image_data() const')
        image_style = image_style_source.replace(image_load, image_load[:image_load.index('{')] + '{\n    VERIFY_NOT_REACHED();\n}')
        image_style = image_style.replace(image_data, image_data[:image_data.index('{')] + '{\n    VERIFY(!m_resource_request);\n    return {};\n}')
        (profile / 'NativeImageStyleValue.cpp').write_text(image_style)

        blob_stub = '''#include <LibWeb/FileAPI/BlobURLStore.h>\nnamespace Web::FileAPI { Optional<BlobURLEntry const&> resolve_a_blob_url(URL::URL const&) { return {}; } }\n'''
        (profile / 'NativeBlobURL.cpp').write_text(blob_stub)

        svg_paint_stub = '''#include <LibWeb/Painting/SVGSVGPaintable.h>\nnamespace Web::Painting {\nvoid SVGSVGPaintable::paint_svg_box(DisplayListRecordingContext&, PaintableBox const&, PaintPhase) { VERIFY_NOT_REACHED(); }\nvoid SVGSVGPaintable::paint_descendants(DisplayListRecordingContext&, PaintableBox const&, PaintPhase) { VERIFY_NOT_REACHED(); }\n}\n'''
        (profile / 'NativeSVGPainting.cpp').write_text(svg_paint_stub)

        resources_path = profile / 'NativeViewportResources.cpp'
        resources_text = resources_path.read_text()
        resources_text = resources_text.replace('DisplayListResourceStorage::~DisplayListResourceStorage() = default;\n', '')
        resources_path.write_text(resources_text)

        # The first recording profile has no pinch-zoom/visual viewport
        # service. Keep the upstream accumulated-context builder, using its
        # identity transform while retaining scroll and stacking data.
        accumulated_source = (STAGE / 'source/Libraries/LibWeb/Painting/AccumulatedVisualContext.cpp').read_text()
        accumulated_source = accumulated_source.replace(
            'auto transform = document.visual_viewport()->transform();',
            'Gfx::AffineTransform transform; // This profile has no visual viewport zoom service.',
        )
        (profile / 'NativeAccumulatedVisualContext.cpp').write_text(accumulated_source)

        shutil.copyfile(HERE / 'native_anonymous_buffer.cpp', profile / 'NativeAnonymousBuffer.cpp')
        native_services = '#define NATIVE_LAYOUT_PAINTABLE_CANDIDATE 1\n' + (HERE / 'headless_services.cpp').read_text()
        native_services += '''\n#ifdef NATIVE_LAYOUT_PAINTABLE_CANDIDATE\n#include "headless_page.h"\n#include <LibCore/AnonymousBuffer.h>\n#include <LibGfx/Palette.h>\n#include <LibGfx/SystemTheme.h>\nnamespace NativeWeb {\nstatic Gfx::Palette make_native_candidate_palette() { auto result = Core::AnonymousBuffer::create_with_size(sizeof(Gfx::SystemTheme)); VERIFY(!result.is_error()); auto buffer = result.release_value(); *buffer.data<Gfx::SystemTheme>() = {}; return Gfx::Palette(Gfx::PaletteImpl::create_with_anonymous_buffer(move(buffer))); }\nGfx::Palette HeadlessPageClient::palette() const { static Gfx::Palette value = make_native_candidate_palette(); return value; }\n}\n#endif\n'''
        (profile / 'NativeHeadlessServices.cpp').write_text(native_services)
    all_metadata=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
    blocks=[]
    for name in INTERFACES:
        found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',all_metadata,re.M|re.S);assert len(found)==1,name;blocks+=found
    text='#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n'+''.join(f'#include <LibWeb/Bindings/{n}.h>\n' for n in INTERFACES)
    (profile/'Intrinsics.cpp').write_text(text+'namespace Web::Bindings {\n'+'\n'.join(blocks)+'\n}\n')
    assets=STAGE/'assets';entropy=assets/'fixture-entropy.bin'
    if not entropy.exists():entropy.write_bytes(os.urandom(4096))
    assembly=''
    for symbol,p in [('roboto',assets/'Roboto-Regular.ttf'),('roboto_bold',assets/'Roboto-Bold.ttf'),('roboto_italic',assets/'Roboto-Italic.ttf'),('roboto_bold_italic',assets/'Roboto-BoldItalic.ttf'),('source_code_pro',assets/'SourceCodePro-Regular.ttf'),('source_code_pro_bold',assets/'SourceCodePro-Bold.ttf'),('source_code_pro_italic',assets/'SourceCodePro-It.ttf'),('source_code_pro_bold_italic',assets/'SourceCodePro-BoldIt.ttf'),('entropy',entropy)]:
        assembly+=f'.section .rodata.native_{symbol},"a"\n.balign 16\n.global native_{symbol}_start\n.global native_{symbol}_end\nnative_{symbol}_start:\n.incbin "{p}"\nnative_{symbol}_end:\n'
    (profile/'assets.S').write_text(assembly)
    subprocess.run([str(manifest_tool(TOOLCHAIN_MANIFEST,'clang')),'--target=aarch64-none-elf','-c',str(profile/'assets.S'),'-o',str(profile/'assets.o')],check=True)
    # Replace exactly the two inherited fail-closed helpers implemented by the
    # upstream Segmenter module here. Never create imports from linker errors.
    denials=(ROOT/'build/ladybird-native-vm/unsupported.S').read_text()
    for symbol in ('_ZN7Unicode31segmenter_granularity_to_stringENS_20SegmenterGranularityE','_ZN7Unicode33segmenter_granularity_from_stringEN2AK10StringViewE'):
        a=denials.index('.global '+symbol+'\n');b=denials.index('b native_vm_unsupported\n',a)+len('b native_vm_unsupported\n')
        denials=denials[:a]+denials[b:]
    (profile/'unsupported.S').write_text(denials)
    subprocess.run([str(manifest_tool(TOOLCHAIN_MANIFEST,'clang')),'--target=aarch64-none-elf','-c',str(profile/'unsupported.S'),'-o',str(profile/'unsupported.o')],check=True)
    # Include generated bindings as whole generated implementations.
    # Generate the no-network CSS image provider for both variants. The
    # upstream ImageStyleValue object references SharedResourceRequest's image
    # accessor even when this fixture never starts an image request.
    css_fetch_source = (STAGE / 'source/Libraries/LibWeb/CSS/Fetch.cpp').read_text()
    css_fetch_method = function(css_fetch_source, 'GC::Ptr<HTML::SharedResourceRequest> fetch_an_external_image_for_a_stylesheet(')
    css_fetch_stub = css_fetch_method[:css_fetch_method.index('{')] + '{\n    VERIFY_NOT_REACHED();\n    return {};\n}'
    css_fetch = '''#include <LibWeb/CSS/Fetch.h>\n#include <LibWeb/HTML/SharedResourceRequest.h>\nnamespace Web::CSS {\n''' + css_fetch_stub + '''
}
namespace Web::HTML {
GC::Ptr<DecodedImageData> SharedResourceRequest::image_data() const
{
    VERIFY_NOT_REACHED(); // This no-network layout profile never creates image requests.
    return {};
}
}
'''
    (profile / 'NativeCSSFetch.cpp').write_text(css_fetch)

    names=['profile/Probe.cpp','profile/Intrinsics.cpp']+[f'generated/LibWeb/Bindings/{n}.cpp' for n in INTERFACES]
    names += json.loads((HERE/'sources.json').read_text())
    # The upstream image style unit references this accessor even when the
    # no-network profile replaces CSS image fetching. Link the explicit
    # fail-closed provider in both layout variants.
    names += ['profile/NativeCSSFetch.cpp']
    if args.paintable_tree_candidate:
        # Paintable classes use virtual paint, hit-test, stacking-context and
        # visual-context methods. Their vtables make the upstream painter a
        # linked dependency even when this probe only asks for tree creation.
        painting_dir = STAGE / 'source/Libraries/LibWeb/Painting'
        names = [name for name in names if not name.endswith('LibWeb/CSS/StyleValues/ImageStyleValue.cpp')]
        names = [name for name in names if name != 'profile/Layout-Viewport.cpp']
        names = [name for name in names if name != 'LibWeb/Painting/AccumulatedVisualContext.cpp']
        names = [name for name in names if name != 'native/headless_services.cpp']
        names += [str(path.relative_to(STAGE / 'source/Libraries')) for path in sorted(painting_dir.glob('*.cpp')) if not path.name.startswith('SVG') and path.name not in {'PaintableBox.cpp', 'AccumulatedVisualContext.cpp'}]
        names += ['profile/Painting-PaintableBox.cpp','profile/NativeImageStyleValue.cpp','profile/NativePathBackend.cpp','profile/NativeSVGPainting.cpp']
        names += [
            'LibWeb/CSS/CSSConditionRule.cpp',
            'LibWeb/CSS/CSSContainerRule.cpp',
            'LibWeb/CSS/CSSImportRule.cpp',
            'LibWeb/CSS/CSSLayerBlockRule.cpp',
            'LibWeb/CSS/CSSLayerStatementRule.cpp',
            'LibWeb/HTML/HTMLSlotElement.cpp',
            'LibWeb/CSS/StyleInvalidationData.cpp',
            'LibWeb/CSS/StyleSheetInvalidation.cpp',
            'LibWeb/CSS/InvalidationSet.cpp',
            'LibWeb/CSS/Sizing.cpp',
            'LibWeb/CSS/Filter.cpp',
            'LibWeb/Animations/KeyframeEffect.cpp',
            'LibWeb/Page/ElementResizeAction.cpp',
            'LibWeb/Layout/TableFormattingContext.cpp',
            'LibWeb/Layout/Viewport.cpp',
            'LibWeb/CSS/EdgeRect.cpp',
            'LibWeb/SVG/Path.cpp',
            'profile/NativeAccumulatedVisualContext.cpp',
            'profile/NativeAnonymousBuffer.cpp',
            'profile/NativeHeadlessServices.cpp',
            'LibGfx/Palette.cpp',
            'profile/NativeColorSpace.cpp',
            'LibGfx/AffineTransform.cpp',
            'profile/NativeFilter.cpp',
            'profile/NativeTextBlobs.cpp',
            'LibGfx/CornerRadii.cpp',
            'LibWeb/DOMURL/DOMURL.cpp',
            'LibURL/RustIntegration.cpp',
            'LibUnicode/IDNA.cpp',
            'profile/NativeBlobURL.cpp',
        ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(compile_one,names))
    link=json.loads((ROOT/'build/ladybird-native-page/link-command.json').read_text())
    link[0]=str(manifest_tool(TOOLCHAIN_MANIFEST,'ld.lld'))
    out=link.index('-o')+1;link[out]=str(STAGE/'libweb_probe.elf')
    if args.paintable_tree_candidate:
        # The page-stage client has an inline deny implementation of palette().
        # Rebuild just this fixture client against the candidate header, then
        # replace its object so the candidate's bounded palette is the sole vtable.
        client_command=json.loads((ROOT/'build/ladybird-native-page/runtime-objects/HeadlessClient.command.json').read_text())
        client_command[client_command.index('-c')+1]=str(HERE/'headless_client.cpp')
        client_command.insert(client_command.index('-c'),'-DNATIVE_LAYOUT_PAINTABLE_CANDIDATE=1')
        client_output=profile/'NativeHeadlessClient.o'
        client_command[-1]=str(client_output)
        with client_output.with_suffix('.log').open('w') as log:
            if subprocess.run(client_command,stdout=log,stderr=subprocess.STDOUT).returncode:
                raise RuntimeError(client_output.with_suffix('.log').read_text()[-4000:])
        link=[str(client_output) if p.endswith('/runtime-objects/HeadlessClient.o') else p for p in link]
        lifetimes_source=profile/'NativeLifetimes.cpp'
        lifetimes_text=(ROOT/'build/ladybird-native-page/profile/lifetimes.cpp').read_text()
        old_destructor=function(lifetimes_text,'AnonymousBufferImpl::~AnonymousBufferImpl()')
        new_destructor='''static void native_anonymous_buffer_wipe(void* data, size_t size)
{
    auto* bytes = static_cast<volatile unsigned char*>(data);
    while (bytes && size > 0) {
        *bytes++ = 0;
        --size;
    }
}

AnonymousBufferImpl::~AnonymousBufferImpl()
{
    if (m_fd == -2) { native_anonymous_buffer_wipe(m_data, m_size); free(m_data); return; }
    if (m_fd != -1) { auto rc = close(m_fd); VERIFY(rc == 0); }
    if (m_data) { auto rc = munmap(m_data, round_up_to_power_of_two(m_size, PAGE_SIZE)); VERIFY(rc == 0); }
}'''
        lifetimes_text=lifetimes_text.replace(old_destructor,new_destructor,1).replace('#include <sys/mman.h>','#include <sys/mman.h>\n#include <stdlib.h>',1)
        lifetimes_source.write_text(lifetimes_text)
        life_command=json.loads((ROOT/'build/ladybird-native-page/runtime-objects/Lifetimes.command.json').read_text())
        life_command[life_command.index('-c')+1]=str(lifetimes_source)
        life_output=profile/'NativeLifetimes.o';life_command[-1]=str(life_output)
        with life_output.with_suffix('.log').open('w') as log:
            if subprocess.run(life_command,stdout=log,stderr=subprocess.STDOUT).returncode:
                raise RuntimeError(life_output.with_suffix('.log').read_text()[-4000:])
        link=[str(life_output) if p.endswith('/runtime-objects/Lifetimes.o') else p for p in link]
    excluded={'probe.o','PlatformObject.o','IntrinsicProfile.o','DOM_NodeList.o','generated_NodeList.o','WebIDL_AbstractOperations.o'}
    # Skia's libc++ supplies bad_cast and bad_typeid. Keep one provider for
    # those symbols in every layout profile and supply only the missing
    # type_info base destructor below.
    excluded.add('stdlib_typeinfo.cpp.o')
    link=[p for p in link if not (Path(p).parent.name in {'runtime-objects', 'support-objects'} and Path(p).name in excluded) and not p.endswith('/random-native.cpp.o')]
    # Previous JS staticlib is replaced by the same VM + genuine URL/font Rust.
    link=[str(STAGE/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a') if p.endswith('/liblibjs_rust.a') else p for p in link]
    link=[str(profile/'unsupported.o') if p.endswith('/ladybird-native-vm/unsupported.S.o') else p for p in link]
    skia_archive = ROOT / '.cache/skia/out/guest/libskia.a'
    skia_wrapper = ROOT / 'experiments/slint-notes/skia/bin/clang++-aarch64.sh'
    libcxx_src = ROOT / '.cache/llvm-project/libcxx/src'
    libcxx_objects = []
    skia_libcxx_units = ('string.cpp','memory.cpp','locale.cpp','ios.cpp','iostream.cpp','ostream.cpp','verbose_abort.cpp','new.cpp','stdexcept.cpp','system_error.cpp','ios.instantiations.cpp','new_handler.cpp','error_category.cpp','exception.cpp','hash.cpp','call_once.cpp','functional.cpp')
    for unit in skia_libcxx_units:
        output = profile / 'skia' / (unit.replace('.cpp','.o'))
        output.parent.mkdir(exist_ok=True)
        subprocess.run([str(skia_wrapper),'-std=c++23','-fno-exceptions','-fno-rtti','-O2','-D_LIBCPP_BUILDING_LIBRARY','-I',str(libcxx_src),'-c',str(libcxx_src/unit),'-o',str(output)],check=True,stdout=subprocess.DEVNULL)
        libcxx_objects.append(str(output))
    runtime_support = '''#include <errno.h>\n#include <semaphore.h>\n#include <pthread.h>\nextern "C" {\nstatic int native_errno;\nint* __errno_location(void) { return &native_errno; }\nint sem_init(sem_t* sem, int, unsigned value) { if (!sem) return -1; sem->value = value; return 0; }\nint sem_destroy(sem_t*) { return 0; }\nint sem_post(sem_t* sem) { if (!sem) return -1; ++sem->value; return 0; }\nint sem_wait(sem_t* sem) { if (!sem) return -1; if (sem->value) --sem->value; return 0; }\nint sem_trywait(sem_t* sem) { if (!sem || !sem->value) { errno = EAGAIN; return -1; } --sem->value; return 0; }\n/* This probe uses a single-threaded native UI event loop. */\nint pthread_mutex_lock(pthread_mutex_t*) { return 0; }\nint pthread_mutex_unlock(pthread_mutex_t*) { return 0; }\nint pthread_cond_wait(pthread_cond_t*, pthread_mutex_t*) { return 0; }\nint pthread_cond_broadcast(pthread_cond_t*) { return 0; }\n/* No message catalogs are installed; keep callers' fallback strings. */\nint catopen(const char*, int) { return -1; }\nchar* catgets(int, int, int, char* fallback) { return fallback; }\nint catclose(int) { return 0; }\n}\nnamespace std { [[noreturn]] void __throw_bad_alloc() { __builtin_trap(); } }\n'''
    support_path = profile / 'NativeSkiaSupport.cpp'
    support_path.write_text(runtime_support)
    support_object = profile / 'skia' / 'support.o'
    subprocess.run([str(skia_wrapper),'-std=c++20','-fno-exceptions','-fno-rtti','-O2','-c',str(support_path),'-o',str(support_object)],check=True,stdout=subprocess.DEVNULL)
    link += ['--error-limit=0',str(profile/'assets.o'),*objects,'--start-group',*libcxx_objects,str(support_object),str(skia_archive),'--end-group']
    typeinfo_path = profile / 'NativeTypeInfo.cpp'
    typeinfo_path.write_text('#include <typeinfo>\nnamespace std { type_info::~type_info() {} }\n')
    typeinfo_object = profile / 'skia' / 'typeinfo.o'
    subprocess.run([str(skia_wrapper),'-std=c++20','-fno-exceptions','-O2','-c',str(typeinfo_path),'-o',str(typeinfo_object)],check=True,stdout=subprocess.DEVNULL)
    link.insert(link.index('--start-group')+1,str(typeinfo_object))
    (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
    (STAGE/'libweb_probe.elf').unlink(missing_ok=True)
    with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
    missing=re.findall(r'undefined symbol: (.+)',(STAGE/'link.log').read_text());(STAGE/'missing.json').write_text(json.dumps(missing,indent=2)+'\n')
    print('Strict link:',r.returncode,'missing',len(missing))
    if r.returncode:raise SystemExit(1)
    (STAGE/'profile.json').write_text(json.dumps(dict(denial_test=args.deny_css_state or args.deny_layout_display,denial_kind='layout-display' if args.deny_layout_display else 'css-state',paintable_tree_candidate=args.paintable_tree_candidate),indent=2)+'\n')
if __name__=='__main__':main()
