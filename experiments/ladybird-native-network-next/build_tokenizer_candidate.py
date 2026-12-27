#!/usr/bin/env python3
"""Compose an isolated 1 MiB tokenizer experiment, retaining the 32 MiB heap."""
import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
import gc_heap_profile
from system_compose import browser_system
from native_link_profile import replace_native_event_handler
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'build/ladybird-native-network-next'
EXPERIMENT=ROOT/'experiments/ladybird-native-network-next'
STAGE=ROOT/'build/ladybird-tokenizer-candidate'
sys.path.insert(0,str(ROOT/'experiments/ladybird-native-crypto'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def widen_page_limit_source(name, source):
    if name in ('HTTPS', 'painter'):
        assert source.count('262144') == 1, (name, source.count('262144'))
        return source.replace('262144', '1048576')
    if name == 'ParserBoundary':
        assert 'PageLimits::bytes' in source, 'parser must use the candidate page_limits.h'
        return source
    raise ValueError(name)

def node_limit_target(enable_2048=None):
    if enable_2048 is None:
        enable_2048 = bool(os.getenv('LADYBIRD_NODES_2048_CANDIDATE'))
    return 2048 if enable_2048 else 1024

def link_hit_limit_target(enabled=None):
    if enabled is None:
        enabled = bool(os.getenv('LADYBIRD_LINK_HITS_512_CANDIDATE'))
    return 512 if enabled else 128

def css_rule_target(enabled=None, large=None):
    if enabled is None:enabled=bool(os.getenv('LADYBIRD_CSS_RULE_CANDIDATE'))
    if large is None:large=bool(os.getenv('LADYBIRD_CSS_RULES_1024_CANDIDATE'))
    return 1024 if enabled and large else 256 if enabled else 64

def display_failure_diagnostic(source):
    marker='printf("LIBWEB|DENY|layout-display-unprovided\\n");VERIFY_NOT_REACHED();'
    assert source.count(marker)==1
    return source.replace(marker,'auto unsupported_display=display.to_string();printf("LIBWEB|DENY|layout-display-unprovided|%s\\n",unsupported_display.bytes_as_string_view().characters_without_null_termination());fflush(stdout);VERIFY_NOT_REACHED();')

def add_element_selector_candidate(source, enabled):
    if not enabled:
        return source
    footer='} // namespace Web::Bindings'
    assert source.count(footer)==1
    selector_methods='''JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::matches)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "matches");
    auto selectors = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto matched = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->matches(selectors); }));
    return JS::Value(matched);
}

JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::closest)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "closest");
    auto selectors = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto* matched = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->closest(selectors); }));
    if (!matched)
        return JS::js_null();
    return &const_cast<DOM::Element&>(*matched);
}

'''
    return source.replace(footer, selector_methods+footer)

def flex_as_block_fallback(source):
    marker='if(display.is_flow_inside() || display.is_flow_root_inside() || display.is_contents())return document.heap().allocate<Layout::BlockContainer>(document,element,move(style));'
    assert source.count(marker)==1
    return source.replace(marker,marker+'\nif(display.is_flex_inside())return document.heap().allocate<Layout::BlockContainer>(document,element,move(style));')

def widen_link_hit_source(source, enabled=None):
    target = link_hit_limit_target(enabled)
    marker = 'if(hits.size()>=128){NativePage::fail("Too many links for this browser profile");'
    assert source.count(marker) == 1, source.count(marker)
    if target == 128:
        return source
    return source.replace(marker, marker.replace('>=128', f'>={target}'))

def extract_upstream_method(source_text, namespace, signature):
    namespace_marker=f'namespace {namespace} {{'
    assert source_text.count(namespace_marker)==1,namespace
    marker=signature
    assert source_text.count(marker)==1,signature
    method_start=source_text.index(marker)
    open_brace=source_text.index('{',method_start)
    depth=0
    for method_end in range(open_brace,len(source_text)):
        if source_text[method_end]=='{':depth+=1
        elif source_text[method_end]=='}':
            depth-=1
            if depth==0:
                method_end+=1
                break
    assert depth==0,signature
    preamble=source_text[:source_text.index(namespace_marker)]
    return preamble+'\n'+namespace_marker+'\n'+source_text[method_start:method_end]+'\n}\n'

def main():
    if os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'):
        assert os.getenv('LADYBIRD_CSS_RULE_CANDIDATE'), 'node-limit candidate requires the matching style budget'
    if os.getenv('LADYBIRD_HEAP_64M_CANDIDATE'):
        assert os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE') and os.getenv('LADYBIRD_NODES_2048_CANDIDATE'), '64 MiB heap candidate requires bounded 2048-node diagnostics'
    if os.getenv('LADYBIRD_SELECTOR_RECOVERY_CANDIDATE'):
        assert os.getenv('LADYBIRD_HEAP_64M_CANDIDATE'), 'selector recovery candidate requires the bounded large-page profile'
    if os.getenv('LADYBIRD_FONT_FALLBACK_CANDIDATE'):
        assert os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'), 'font fallback candidate requires an isolated browser profile'
    if os.getenv('LADYBIRD_LINK_HITS_512_CANDIDATE'):
        assert os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'), 'larger link-hit budget requires an isolated bounded page profile'
    if os.getenv('LADYBIRD_DOM_CLASSLIST_CANDIDATE'):
        assert os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'), 'DOM classList candidate requires an isolated browser profile'
    if os.getenv('LADYBIRD_ELEMENT_SELECTOR_CANDIDATE'):
        assert os.getenv('LADYBIRD_DOM_CLASSLIST_CANDIDATE'), 'Element selector methods require the isolated DOM binding candidate'
    if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
        assert os.getenv('LADYBIRD_DOM_CLASSLIST_CANDIDATE'), 'class collection methods require the isolated DOM binding candidate'
    if os.getenv('LADYBIRD_CSS_RULES_1024_CANDIDATE'):
        assert os.getenv('LADYBIRD_CSS_RULE_CANDIDATE') and os.getenv('LADYBIRD_HEAP_64M_CANDIDATE'), '1024-rule profile requires the bounded 64 MiB candidate'
    if os.getenv('LADYBIRD_LARGE_SCRIPT_CANDIDATE'):
        assert os.getenv('LADYBIRD_LARGE_CSS_CANDIDATE') and os.getenv('LADYBIRD_HEAP_64M_CANDIDATE'), 'larger script responses require the isolated bounded-resource candidate'
    if os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE'):
        assert os.getenv('LADYBIRD_LARGE_SCRIPT_CANDIDATE'), 'URLSearchParams requires the isolated classic-script candidate'
    if os.getenv('LADYBIRD_MUTATION_OBSERVER_CANDIDATE'):
        assert os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'MutationObserver requires the isolated native DOM binding candidate'
    if os.getenv('LADYBIRD_INNER_HTML_CANDIDATE'):
        assert os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE'), 'innerHTML requires the complete upstream DOM and Trusted Types dependency profile'
    if os.getenv('LADYBIRD_OUTER_HTML_CANDIDATE'):
        assert os.getenv('LADYBIRD_INNER_HTML_CANDIDATE'), 'outerHTML requires the upstream fragment parser and innerHTML dependency profile'
    if os.getenv('LADYBIRD_INNER_HTML_CANDIDATE') and not os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE'):
        assert os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'Element.innerHTML requires the isolated native DOM binding candidate'
    if os.getenv('LADYBIRD_FLEX_BLOCK_FALLBACK_CANDIDATE'):
        assert os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'), 'flex fallback candidate requires an isolated browser profile'
    if os.getenv('LADYBIRD_SVG_IMAGE_CANDIDATE'):
        assert os.getenv('LADYBIRD_HEAP_64M_CANDIDATE') and os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'), 'SVG image candidate requires the isolated 64 MiB bounded profile'
        assert os.getenv('LADYBIRD_SVG_PATH_CANDIDATE') and os.getenv('LADYBIRD_SVG_RASTER_CANDIDATE') and os.getenv('LADYBIRD_SVG_ARC_CANDIDATE'), 'SVG path images require the upstream path parser, bounded rasterizer, and arc converter'
    archive=STAGE/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a'
    if os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE') or os.getenv('LADYBIRD_SVG_IMAGE_CANDIDATE'):
        # Build from an isolated copy of the upstream Rust static library.
        # The native digest bridge shares Ladybird's panic/runtime setup rather
        # than linking a second no_std static library into the guest.
        port=STAGE/'port'
        if port.exists():shutil.rmtree(port)
        shutil.copytree(ROOT/'build/ladybird-native-selection/port',port,ignore=shutil.ignore_patterns('target','.git'))
        shutil.copyfile(ROOT/'build/ladybird-native-selection/aarch64-nexatrode.json',STAGE/'aarch64-nexatrode.json')
        rust_package=port/'Libraries/LibJS/Rust/Cargo.toml'
        if os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE'):
            package_text=rust_package.read_text()
            marker='foldhash = { version="0.1", default-features=false }'
            assert package_text.count(marker)==1
            package_text=package_text.replace(marker,marker+'\nsha1 = { version = "=0.10.7", default-features = false }\nsha2 = { version = "=0.10.9", default-features = false }')
            rust_package.write_text(package_text)
            rust_source=port/'Libraries/LibJS/Rust/src/lib.rs'
            source_text=rust_source.read_text()
            marker='pub mod fast_hash;'
            assert source_text.count(marker)==1
            rust_source.write_text(source_text.replace(marker,'mod nexatrode_native_crypto;\n'+marker))
            shutil.copyfile(ROOT/'experiments/ladybird-native-crypto/native_crypto.rs',port/'Libraries/LibJS/Rust/src/nexatrode_native_crypto.rs')
            # Resolve the added, already pinned no_std digests offline in this
            # disposable copy; the upstream checkout and lockfile stay intact.
            lock_command=['cargo','+nightly-2026-09-25','generate-lockfile','--offline','--manifest-path',str(port/'Cargo.toml')]
            with (STAGE/'native-crypto-lock.log').open('w') as out:subprocess.run(lock_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        prepare_env=dict(os.environ)
        if os.getenv('LADYBIRD_SVG_IMAGE_CANDIDATE'):
            prepare_env['LADYBIRD_SVG_ARC_CANDIDATE']='1'
            subprocess.run(['python3',str(EXPERIMENT/'prepare_svg_raster.py')],check=True,env=prepare_env)
        rust_command=json.loads((ROOT/'build/ladybird-native-selection/rust-command.json').read_text())
        rust_command=[arg.replace(str(ROOT/'build/ladybird-native-selection/port'),str(port)).replace(str(ROOT/'build/ladybird-native-selection/aarch64-nexatrode.json'),str(STAGE/'aarch64-nexatrode.json')) for arg in rust_command]
        rust_log=STAGE/'native-rust-candidate-build.log'
        with rust_log.open('w') as out:subprocess.run(rust_command,check=True,env=dict(prepare_env,CARGO_TARGET_DIR=str(STAGE/'rust-target')),stdout=out,stderr=subprocess.STDOUT)
    assert archive.is_file(), 'build the isolated Rust candidate first'
    for name in ('cors_policy.h', 'policy.h', 'fixture_config.h', 'broker.h', 'link_transport.h'): shutil.copyfile(BASE/name, STAGE/name)
    page=(BASE/'page_limits.h').read_text();assert page.count('262144')==1
    page=page.replace('262144','1048576')
    if os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'):
        assert page.count('nodes=512')==1;page=page.replace('nodes=512',f'nodes={node_limit_target()}')
    (STAGE/'page_limits.h').write_text(page)
    for name in ('HTTPS','painter','ParserBoundary'):
        src=widen_page_limit_source(name,(BASE/(name+'.cpp')).read_text())
        if name=='painter' and os.getenv('LADYBIRD_LINK_HITS_512_CANDIDATE'):
            src=widen_link_hit_source(src)
        if name=='painter' and os.getenv('LADYBIRD_CHECKBOX_CANDIDATE'):
            import checkbox_painter_profile as checkbox_painter
            (STAGE/'forms.inc').write_text(checkbox_painter.forms((ROOT/'experiments/ladybird-native-selection/forms.inc').read_text()))
            src=checkbox_painter.painter(src)
        elif name=='painter' and (STAGE/'forms.inc').exists():
            (STAGE/'forms.inc').unlink()
        if name=='painter' and os.getenv('LADYBIRD_SVG_PATH_CANDIDATE'):
            old='extern "C" {uintptr_t https_request,https_response;void https_notify();}'
            # The painter need not depend on parser headers: the probe links separately.
            src='extern "C" bool native_svg_path_probe();\n'+src
            point='  if(!vm.argument(2).is_undefined()){auto value=vm.argument(2).to_string_without_side_effects().to_byte_string();'
            assert src.count(point)==1
            src=src.replace(point,'  if(label=="svg-path-fixture"sv)native_svg_path_probe();\n'+point)
            if os.getenv('LADYBIRD_SVG_GEOMETRY_CANDIDATE'):
                src='extern "C" bool native_svg_geometry_probe();\n'+src
                src=src.replace('if(label=="svg-path-fixture"sv)native_svg_path_probe();','if(label=="svg-path-fixture"sv){native_svg_path_probe();native_svg_geometry_probe();}')
        if name=='painter' and os.getenv('LADYBIRD_DISPLAY_LIST_CANDIDATE'):
            assert os.getenv('LADYBIRD_SVG_PATH_CANDIDATE')
            src='extern "C" bool native_display_list_probe();\n'+src
            needle='if(label=="svg-path-fixture"sv){native_svg_path_probe();native_svg_geometry_probe();}'
            assert src.count(needle)==1
            src=src.replace(needle,'if(label=="svg-path-fixture"sv){native_svg_path_probe();native_svg_geometry_probe();native_display_list_probe();}')
        if name=='painter' and os.getenv('LADYBIRD_CSS_RULE_CANDIDATE'):
            old='  if(!vm.argument(2).is_undefined()){auto value=vm.argument(2).to_string_without_side_effects().to_byte_string();'
            new='''  if(label=="rules-128"sv){auto& d=*active_document;NativeCSS::flush(d);auto e=d.get_element_by_id("rule-target"_fly_string);if(e&&e->computed_properties()){auto actual=e->computed_properties()->property(Web::CSS::PropertyID::Color).to_string(Web::CSS::SerializationMode::Normal);printf("STYLE|RULE-TEST|color=%s\\n",actual.to_byte_string().characters());}}
  if(!vm.argument(2).is_undefined()){auto value=vm.argument(2).to_string_without_side_effects().to_byte_string();'''
            assert src.count(old)==1
            src=src.replace(old,new)
        if name=='painter' and os.getenv('LADYBIRD_SVG_DISPLAY_CANDIDATE'):
            assert os.getenv('LADYBIRD_SVG_RASTER_CANDIDATE') and os.getenv('LADYBIRD_SVG_GEOMETRY_CANDIDATE')
            src='extern "C" unsigned const* native_svg_raster_pixels();\nextern "C" void paint_rgba(float,float,float,float,unsigned const*,unsigned,unsigned);\n'+src
            marker=' paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);paint_rect(wx+1,wy+416,window_width-2,39,0xffe8eef6);'
            assert src.count(marker)==1
            draw=' auto fixture=MUST(String::formatted("https://10.0.2.2:{}/svg-path-probe.html",HTTPS_GOOD_PORT));\n if(StringView{committed_url,__builtin_strlen(committed_url)}==fixture.bytes_as_string_view())if(auto pixels=native_svg_raster_pixels())paint_rgba(ox+240,oy+100-scroll,128,128,pixels,64,64);\n'
            src=src.replace(marker,draw+marker)
        if name=='painter' and os.getenv('LADYBIRD_DISPLAY_LIST_REPLAY_CANDIDATE'):
            assert os.getenv('LADYBIRD_DISPLAY_LIST_CANDIDATE') and os.getenv('LADYBIRD_SVG_DISPLAY_CANDIDATE')
            src='extern "C" bool native_display_list_replay(float,float);\n'+src
            marker=' if(StringView{committed_url,__builtin_strlen(committed_url)}==fixture.bytes_as_string_view())if(auto pixels=native_svg_raster_pixels())paint_rgba(ox+240,oy+100-scroll,128,128,pixels,64,64);'
            assert src.count(marker)==1
            src=src.replace(marker,marker+'\n if(StringView{committed_url,__builtin_strlen(committed_url)}==fixture.bytes_as_string_view())native_display_list_replay(ox+430,oy+100-scroll);')
        if name=='painter' and os.getenv('LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE'):
            assert os.getenv('LADYBIRD_DISPLAY_LIST_REPLAY_CANDIDATE') and os.getenv('LADYBIRD_SVG_RASTER_CANDIDATE')
            src='extern "C" bool native_display_list_replay_path(float,float);\n'+src
            marker=' if(StringView{committed_url,__builtin_strlen(committed_url)}==fixture.bytes_as_string_view())native_display_list_replay(ox+430,oy+100-scroll);'
            assert src.count(marker)==1
            src=src.replace(marker,marker+'\n if(StringView{committed_url,__builtin_strlen(committed_url)}==fixture.bytes_as_string_view())native_display_list_replay_path(ox+500,oy+220-scroll);')
        if name=='painter' and os.getenv('LADYBIRD_SVG_DOM_PATH_CANDIDATE'):
            assert os.getenv('LADYBIRD_SVG_DISPLAY_CANDIDATE')
            src='extern "C" bool native_svg_dom_path(char const*,unsigned long);\nextern "C" unsigned const* native_svg_dom_pixels();\n'+src
            marker='  if(!vm.argument(2).is_undefined()){auto value=vm.argument(2).to_string_without_side_effects().to_byte_string();'
            assert src.count(marker)==1
            hook='''  if(label=="svg-dom-fixture"sv){auto& d=*active_document;auto fixture=MUST(String::formatted("https://10.0.2.2:{}/svg-dom-fixture.html",HTTPS_GOOD_PORT));if(d.url().serialize()==fixture){auto load=[&](auto const& id){auto e=d.get_element_by_id(id);return e?e->attribute("data-path"_fly_string).value_or(String {}):String {};};auto bad=load("svg-arc"_fly_string);auto huge=load("svg-huge"_fly_string);auto good=load("svg-good"_fly_string);auto many=load("svg-many"_fly_string);auto range=load("svg-range"_fly_string);auto bytes=[](String const& x){return x.bytes_as_string_view();};auto b=bytes(bad),h=bytes(huge),g=bytes(good),m=bytes(many),r=bytes(range);bool arc=!native_svg_dom_path(b.characters_without_null_termination(),b.length())&&!native_svg_dom_pixels();bool oversize=!native_svg_dom_path(h.characters_without_null_termination(),h.length())&&!native_svg_dom_pixels();bool count=!native_svg_dom_path(m.characters_without_null_termination(),m.length())&&!native_svg_dom_pixels();bool bounds=!native_svg_dom_path(r.characters_without_null_termination(),r.length())&&!native_svg_dom_pixels();bool valid=native_svg_dom_path(g.characters_without_null_termination(),g.length())&&native_svg_dom_pixels();printf("SVG-DOM-PATH|CHECK|ok=%u|valid=%u|arc-denied=%u|oversize-denied=%u|count-denied=%u|range-denied=%u\\n",arc&&oversize&&count&&bounds&&valid,valid,arc,oversize,count,bounds);}}
'''
            if os.getenv('LADYBIRD_SVG_ARC_DOM_CANDIDATE'):
                assert os.getenv('LADYBIRD_SVG_ARC_CANDIDATE') and os.getenv('LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE')
                hook='''  if(label=="svg-dom-fixture"sv){auto& d=*active_document;auto fixture=MUST(String::formatted("https://10.0.2.2:{}/svg-dom-fixture.html",HTTPS_GOOD_PORT));if(d.url().serialize()==fixture){auto load=[&](auto const& id){auto e=d.get_element_by_id(id);return e?e->attribute("data-path"_fly_string).value_or(String {}):String {};};auto test=[&](auto const& id){auto s=load(id);auto b=s.bytes_as_string_view();return native_svg_dom_path(b.characters_without_null_termination(),b.length());};bool oversize=!test("svg-huge"_fly_string)&&!native_svg_dom_pixels();bool count=!test("svg-many"_fly_string)&&!native_svg_dom_pixels();bool bounds=!test("svg-range"_fly_string)&&!native_svg_dom_pixels();bool valid=test("svg-good"_fly_string)&&native_svg_dom_pixels();bool overflow=!test("svg-arc-overflow"_fly_string)&&!native_svg_dom_pixels();bool arc=test("svg-circle"_fly_string)&&native_svg_dom_pixels();printf("SVG-DOM-ARC|CHECK|ok=%u|valid=%u|arc=%u|oversize=%u|count=%u|bounds=%u|overflow=%u\\n",valid&&arc&&oversize&&count&&bounds&&overflow,valid,arc,oversize,count,bounds,overflow);}}
'''
            src=src.replace(marker,hook+marker)
            marker2=' if(StringView{committed_url,__builtin_strlen(committed_url)}==fixture.bytes_as_string_view())if(auto pixels=native_svg_raster_pixels())paint_rgba(ox+240,oy+100-scroll,128,128,pixels,64,64);'
            assert src.count(marker2)==1
            src=src.replace(marker2,marker2+'\n auto dom_fixture=MUST(String::formatted("https://10.0.2.2:{}/svg-dom-fixture.html",HTTPS_GOOD_PORT));if(StringView{committed_url,__builtin_strlen(committed_url)}==dom_fixture.bytes_as_string_view())if(auto pixels=native_svg_dom_pixels())paint_rgba(ox+240,oy+100-scroll,128,128,pixels,64,64);')
        if name=='ParserBoundary':
            if os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'):
                assert src.count('state().nodes<512')==1;src=src.replace('state().nodes<512',f'state().nodes<{node_limit_target()}')
            needle=' if(!NativePage::failure&&!PageLimits::admit(state().nodes,state().bytes,depth,formatting,unsupported,attrs))'
            assert src.count(needle)==1
            src=src.replace(needle,' if(unsupported)printf("PARSER|UNSUPPORTED|kind=%u\\n",unsupported);\n'+needle)
            old='NativePage::fail(unsupported?\"This HTML feature is not supported yet\":\"HTML exceeds the native page limit\")'
            new='NativePage::fail(unsupported==1?\"Inline SVG or MathML is not supported yet\":unsupported==2?\"HTML templates are not supported yet\":unsupported==3?\"Custom elements are not supported yet\":unsupported?\"This HTML feature is not supported yet\":\"HTML exceeds the native page limit\")'
            assert src.count(old)==1
            src=src.replace(old,new)
        (STAGE/(name+'.cpp')).write_text(src)
        cmd=json.loads((BASE/(name+'.command.json')).read_text())
        cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'))
        cmd[cmd.index('-c')+1]=str(STAGE/(name+'.cpp'))
        cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
        with (STAGE/(name+'.log')).open('w') as out: subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
    extra_names=()
    if os.getenv('LADYBIRD_LARGE_CSS_CANDIDATE'):
        # Raise only stylesheet limits; scripts and images retain their caps.
        extra_names=('ResourceLoader','LinkTransport','HTMLLinkElement')
        for name in extra_names:
            src=(BASE/(name+'.cpp')).read_text()
            if name=='ResourceLoader':
                if os.getenv('LADYBIRD_UA_CANDIDATE'):
                    old='m_user_agent("NetSurf-NexatrodeOS/0.1"_string)';new='m_user_agent("Ladybird-NexatrodeOS/0.1"_string)';assert src.count(old)+src.count(new)==1;src=src.replace(old,new)
                before='  if(cors)NativeHTTPS::fetch_cors(*request.url(),65536,callback,origin);else NativeHTTPS::fetch(*request.url(),65536,callback);return nullptr;'
                after='  size_t cap=request.destination().has_value()&&*request.destination()==Fetch::Infrastructure::Request::Destination::Style?524288:65536; if(cors)NativeHTTPS::fetch_cors(*request.url(),cap,callback,origin);else NativeHTTPS::fetch(*request.url(),cap,callback);return nullptr;'
            elif name=='LinkTransport':
                before='[state](Requests::ResponseData data){if(state->body.size()+data.bytes().size()>16384)'
                script_cap=65536 if os.getenv('LADYBIRD_LARGE_SCRIPT_CANDIDATE') else 16384
                after=f'[state,script_request](Requests::ResponseData data){{if(state->body.size()+data.bytes().size()>(script_request?{script_cap}:524288))'
            else:
                before='if(body_bytes.size()>16384 || document().style_sheets().length()>=8)'
                after='if(body_bytes.size()>524288 || document().style_sheets().length()>=8)'
            assert src.count(before)==1,name
            (STAGE/(name+'.cpp')).write_text(src.replace(before,after))
            cmd=json.loads((BASE/(name+'.command.json')).read_text())
            if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'))
            cmd[cmd.index('-c')+1]=str(STAGE/(name+'.cpp'));cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
            with (STAGE/(name+'.log')).open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        https=(STAGE/'HTTPS.cpp').read_text();before='cap>(navigation?1048576:65536)';assert https.count(before)==1
        https=https.replace(before,'cap>(navigation?1048576:524288)')
        if os.getenv('LADYBIRD_SCRIPT_EXEC_TRACE_CANDIDATE'):
            poll_marker=' auto state=__atomic_load_n(&r->state,__ATOMIC_ACQUIRE);\n if(!state||r->seq!=job->seq)return;'
            assert https.count(poll_marker)==1 and 'NHTTPS|POLL-DIAG' not in https
            https=https.replace(poll_marker,' auto state=__atomic_load_n(&r->state,__ATOMIC_ACQUIRE);\n static unsigned poll_diagnostics; if(++poll_diagnostics%60==0)printf("NHTTPS|POLL-DIAG|state=%u|reply_seq=%u|job_seq=%u|bytes=%zu|length=%u\\n",state,r->seq,job->seq,job->body.size(),job->length);\n if(!state||r->seq!=job->seq)return;')
        (STAGE/'HTTPS.cpp').write_text(https)
        cmd=json.loads((BASE/'HTTPS.command.json').read_text())
        cmd[cmd.index('-MF')+1]=str(STAGE/'HTTPS.d');cmd[cmd.index('-c')+1]=str(STAGE/'HTTPS.cpp');cmd[cmd.index('-o')+1]=str(STAGE/'HTTPS.o')
        with (STAGE/'HTTPS.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
    if os.getenv('LADYBIRD_CSS_RULE_CANDIDATE'):
        selection=ROOT/'build/ladybird-native-selection'
        src=(selection/'NativeCSS.cpp').read_text()
        rule_limit=css_rule_target()
        for before,after in (('sheet->rules().length()>64',f'sheet->rules().length()>{rule_limit}'),('selected.rules().length()>64',f'selected.rules().length()>{rule_limit}')):
            assert src.count(before)==1
            src=src.replace(before,after)
        if os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'):
            assert src.count('if(++count>512)')==1;src=src.replace('if(++count>512)',f'if(++count>{node_limit_target()})')
        if os.getenv('LADYBIRD_CHECKBOX_CANDIDATE'):
            import checkbox_painter_profile as checkbox_painter
            src=checkbox_painter.css(src)
        (STAGE/'NativeCSS.cpp').write_text(src)
        cmd=json.loads((selection/'NativeCSS.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'NativeCSS.d')
        cmd[cmd.index('-c')+1]=str(STAGE/'NativeCSS.cpp');cmd[cmd.index('-o')+1]=str(STAGE/'NativeCSS.o')
        with (STAGE/'NativeCSS.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
    path_objects=[]
    candidate_replacements={}
    if os.getenv('LADYBIRD_MUTATION_OBSERVER_CANDIDATE'):
        intrinsic_upstream=BASE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp'
        intrinsic_text=intrinsic_upstream.read_text()
        namespace_marker='namespace Web::Bindings {'
        intrinsic_methods=[]
        for prototype in ('MutationObserverPrototype',):
            signature=f'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<{prototype}>(JS::Realm& realm)'
            extracted=extract_upstream_method(intrinsic_text,'Web::Bindings',signature)
            intrinsic_methods.append(extracted[extracted.index(namespace_marker)+len(namespace_marker):].rsplit('\n}',1)[0].strip())
        intrinsic_source=STAGE/'MutationObserverIntrinsic.cpp'
        intrinsic_source.write_text('''#include <LibJS/Runtime/Realm.h>
#include <LibWeb/Bindings/InterfaceObject.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/Bindings/MutationObserver.h>
namespace Web::Bindings {
'''+ '\n'.join(intrinsic_methods)+'\n}\n')
        intrinsic_command=json.loads((BASE/'tag_binding_Element.command.json').read_text())
        if '-MF' in intrinsic_command:intrinsic_command[intrinsic_command.index('-MF')+1]=str(STAGE/'MutationObserverIntrinsic.d')
        intrinsic_command[intrinsic_command.index('-c')+1]=str(intrinsic_source)
        intrinsic_command[intrinsic_command.index('-o')+1]=str(STAGE/'MutationObserverIntrinsic.o')
        with (STAGE/'MutationObserverIntrinsic.log').open('w') as out:subprocess.run(intrinsic_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        path_objects.append(str(STAGE/'MutationObserverIntrinsic.o'))
        binding_template=json.loads((BASE/'tag_binding_Element.command.json').read_text())
        for binding in ('MutationObserver',):
            binding_source=BASE/'generated/LibWeb/Bindings'/(binding+'.cpp')
            assert binding_source.is_file(),binding_source
            binding_command=binding_template.copy()
            if '-MF' in binding_command:binding_command[binding_command.index('-MF')+1]=str(STAGE/(binding+'Binding.d'))
            binding_command[binding_command.index('-c')+1]=str(binding_source)
            binding_command[binding_command.index('-o')+1]=str(STAGE/(binding+'Binding.o'))
            with (STAGE/(binding+'Binding.log')).open('w') as out:subprocess.run(binding_command,check=True,stdout=out,stderr=subprocess.STDOUT)
            path_objects.append(str(STAGE/(binding+'Binding.o')))
        record_source=BASE/'generated/LibWeb/Bindings/MutationRecord.cpp'
        record_text=record_source.read_text()
        record_include='#include <LibJS/Runtime/ValueInlines.h>'
        assert record_text.count(record_include)==1
        record_text=record_text.replace(record_include,record_include+'\n#include <AK/TypeCasts.h>\n#include <LibJS/Runtime/Error.h>\n#include <LibJS/Runtime/VM.h>\n#include <LibWeb/DOM/Node.h>\n#include <LibWeb/DOM/NodeList.h>')
        record_namespace='namespace Web::Bindings {'
        assert record_text.count(record_namespace)==1
        record_helpers='''
static JS::ThrowCompletionOr<DOM::MutationRecord*> mutation_record_impl_from(JS::VM& vm)
{
    if (auto impl = vm.this_value().as_if<DOM::MutationRecord>())
        return impl.ptr();
    return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "MutationRecord");
}

static JS::ThrowCompletionOr<JS::Value> mutation_record_type_getter(JS::VM& vm)
{
    auto* impl = TRY(mutation_record_impl_from(vm));
    return JS::PrimitiveString::create(vm, impl->type().to_string());
}

static JS::ThrowCompletionOr<JS::Value> mutation_record_target_getter(JS::VM& vm)
{
    auto* impl = TRY(mutation_record_impl_from(vm));
    return JS::Value(static_cast<JS::Object const*>(&const_cast<DOM::Node&>(*impl->target())));
}

static JS::ThrowCompletionOr<JS::Value> mutation_record_added_nodes_getter(JS::VM& vm)
{
    auto* impl = TRY(mutation_record_impl_from(vm));
    return JS::Value(static_cast<JS::Object const*>(&const_cast<DOM::NodeList&>(*impl->added_nodes())));
}

static JS::ThrowCompletionOr<JS::Value> mutation_record_removed_nodes_getter(JS::VM& vm)
{
    auto* impl = TRY(mutation_record_impl_from(vm));
    return JS::Value(static_cast<JS::Object const*>(&const_cast<DOM::NodeList&>(*impl->removed_nodes())));
}

static JS::ThrowCompletionOr<JS::Value> mutation_record_previous_sibling_getter(JS::VM& vm)
{
    auto* impl = TRY(mutation_record_impl_from(vm));
    if (!impl->previous_sibling())
        return JS::js_null();
    return JS::Value(static_cast<JS::Object const*>(&const_cast<DOM::Node&>(*impl->previous_sibling())));
}

static JS::ThrowCompletionOr<JS::Value> mutation_record_next_sibling_getter(JS::VM& vm)
{
    auto* impl = TRY(mutation_record_impl_from(vm));
    if (!impl->next_sibling())
        return JS::js_null();
    return JS::Value(static_cast<JS::Object const*>(&const_cast<DOM::Node&>(*impl->next_sibling())));
}

static JS::ThrowCompletionOr<JS::Value> mutation_record_attribute_name_getter(JS::VM& vm)
{
    auto* impl = TRY(mutation_record_impl_from(vm));
    if (!impl->attribute_name().has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *impl->attribute_name());
}

static JS::ThrowCompletionOr<JS::Value> mutation_record_attribute_namespace_getter(JS::VM& vm)
{
    auto* impl = TRY(mutation_record_impl_from(vm));
    if (!impl->attribute_namespace().has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *impl->attribute_namespace());
}

static JS::ThrowCompletionOr<JS::Value> mutation_record_old_value_getter(JS::VM& vm)
{
    auto* impl = TRY(mutation_record_impl_from(vm));
    if (!impl->old_value().has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *impl->old_value());
}
'''
        record_text=record_text.replace(record_namespace,record_namespace+record_helpers)
        prototype_init='''    object.set_prototype(realm.intrinsics().object_prototype());'''
        record_accessors='''
    object.define_native_accessor(realm, "type"_utf16_fly_string, mutation_record_type_getter, nullptr, default_attributes);
    object.define_native_accessor(realm, "target"_utf16_fly_string, mutation_record_target_getter, nullptr, default_attributes);
    object.define_native_accessor(realm, "addedNodes"_utf16_fly_string, mutation_record_added_nodes_getter, nullptr, default_attributes);
    object.define_native_accessor(realm, "removedNodes"_utf16_fly_string, mutation_record_removed_nodes_getter, nullptr, default_attributes);
    object.define_native_accessor(realm, "previousSibling"_utf16_fly_string, mutation_record_previous_sibling_getter, nullptr, default_attributes);
    object.define_native_accessor(realm, "nextSibling"_utf16_fly_string, mutation_record_next_sibling_getter, nullptr, default_attributes);
    object.define_native_accessor(realm, "attributeName"_utf16_fly_string, mutation_record_attribute_name_getter, nullptr, default_attributes);
    object.define_native_accessor(realm, "attributeNamespace"_utf16_fly_string, mutation_record_attribute_namespace_getter, nullptr, default_attributes);
    object.define_native_accessor(realm, "oldValue"_utf16_fly_string, mutation_record_old_value_getter, nullptr, default_attributes);
'''
        assert record_text.count(prototype_init)==1
        record_text=record_text.replace(prototype_init,prototype_init+record_accessors)
        record_adapted=STAGE/'MutationRecordBinding.cpp'
        record_adapted.write_text(record_text)
        record_command=json.loads((ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_MutationRecord.cpp.command.json').read_text())
        if '-MF' in record_command:record_command[record_command.index('-MF')+1]=str(STAGE/'MutationRecordBinding.d')
        record_object=record_command[record_command.index('-o')+1]
        record_command[record_command.index('-c')+1]=str(record_adapted)
        record_command[record_command.index('-o')+1]=str(STAGE/'MutationRecordBinding.o')
        with (STAGE/'MutationRecordBinding.log').open('w') as out:subprocess.run(record_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        candidate_replacements[record_object]=str(STAGE/'MutationRecordBinding.o')
    if os.getenv('LADYBIRD_INNER_HTML_CANDIDATE') and not os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE'):
        inner_html_dependency_dir=STAGE/'inner-html-upstream-objects'
        inner_html_dependency_dir.mkdir(exist_ok=True)
        inner_html_template=json.loads((BASE/'HTMLLinkElement.command.json').read_text())
        libxml_cache=(ROOT/'build/ladybird-libxml-native-probe/CMakeCache.txt').read_text()
        libxml_source_line=next(line for line in libxml_cache.splitlines() if line.startswith('libxml2_SOURCE_DIR:STATIC='))
        libxml_source=Path(libxml_source_line.split('=',1)[1])
        assert (libxml_source/'include/libxml/encoding.h').is_file(),libxml_source
        inner_html_dependencies=(
            ('TrustedHTML','TrustedTypes/TrustedHTML.cpp'),
            ('TrustedScript','TrustedTypes/TrustedScript.cpp'),
            ('TrustedScriptURL','TrustedTypes/TrustedScriptURL.cpp'),
            ('TrustedTypePolicy','TrustedTypes/TrustedTypePolicy.cpp'),
            ('TrustedTypePolicyFactory','TrustedTypes/TrustedTypePolicyFactory.cpp'),
            ('RequireTrustedTypesForDirective','TrustedTypes/RequireTrustedTypesForDirective.cpp'),
            ('InjectionSink','TrustedTypes/InjectionSink.cpp'),
            ('XMLFragmentParser','XML/XMLFragmentParser.cpp'),
            ('XMLSerializer','HTML/XMLSerializer.cpp'),
            ('XMLDocumentBuilder','XML/XMLDocumentBuilder.cpp'),
            ('LibXMLParser','../LibXML/Parser/Parser.cpp'),
        )
        for object_name,source_relative in inner_html_dependencies:
            dependency_source=BASE/'source/Libraries/LibWeb'/source_relative
            assert dependency_source.is_file(),dependency_source
            command=inner_html_template.copy()
            if object_name=='LibXMLParser':
                command[1:1]=['-I',str(libxml_source/'include'),'-I',str(ROOT/'build/ladybird-libxml-native-probe')]
            if object_name in ('XMLDocumentBuilder','XMLParser'):
                command[1:1]=['-I',str(ROOT/'build/ladybird-cookie-js/adjacent-generated')]
            if '-MF' in command:command[command.index('-MF')+1]=str(inner_html_dependency_dir/(object_name+'.d'))
            compile_source=dependency_source
            if object_name=='TrustedTypePolicy':
                # The inert DOM candidate already provides a deliberate
                # fail-closed implementation for attribute sink checks. Keep
                # that adapter while linking Ladybird's upstream HTML sink
                # compliance algorithm from this translation unit.
                trusted_types_source=dependency_source.read_text()
                duplicate_signature='WebIDL::ExceptionOr<Utf16String> get_trusted_types_compliant_attribute_value('
                assert trusted_types_source.count(duplicate_signature)==1
                duplicate_start=trusted_types_source.index(duplicate_signature)
                duplicate_open=trusted_types_source.index('{',duplicate_start)
                depth=0
                for duplicate_end in range(duplicate_open,len(trusted_types_source)):
                    if trusted_types_source[duplicate_end]=='{':depth+=1
                    elif trusted_types_source[duplicate_end]=='}':
                        depth-=1
                        if depth==0:
                            duplicate_end+=1
                            break
                assert depth==0
                trusted_types_source=trusted_types_source[:duplicate_start]+trusted_types_source[duplicate_end:]
                compile_source=inner_html_dependency_dir/'TrustedTypePolicy.cpp'
                compile_source.write_text(trusted_types_source)
            command[command.index('-c')+1]=str(compile_source)
            command[command.index('-o')+1]=str(inner_html_dependency_dir/(object_name+'.o'))
            with (inner_html_dependency_dir/(object_name+'.log')).open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
            path_objects.append(str(inner_html_dependency_dir/(object_name+'.o')))
        # Element::set_inner_html() asks the Window global for its Trusted Types
        # policy factory. Compile only this upstream method rather than pulling in
        # the rest of WindowOrWorkerGlobalScope.cpp and its unrelated services.
        window_source=BASE/'source/Libraries/LibWeb/HTML/WindowOrWorkerGlobalScope.cpp'
        window_method=extract_upstream_method(
            window_source.read_text(),
            'Web::HTML',
            'GC::Ref<TrustedTypes::TrustedTypePolicyFactory> WindowOrWorkerGlobalScopeMixin::trusted_types()',
        )
        window_adapter=inner_html_dependency_dir/'WindowTrustedTypes.cpp'
        window_adapter.write_text(window_method)
        window_command=inner_html_template.copy()
        if '-MF' in window_command:window_command[window_command.index('-MF')+1]=str(inner_html_dependency_dir/'WindowTrustedTypes.d')
        window_command[window_command.index('-c')+1]=str(window_adapter)
        window_command[window_command.index('-o')+1]=str(inner_html_dependency_dir/'WindowTrustedTypes.o')
        with (inner_html_dependency_dir/'WindowTrustedTypes.log').open('w') as out:subprocess.run(window_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        path_objects.append(str(inner_html_dependency_dir/'WindowTrustedTypes.o'))
    if os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE'):
        assert os.getenv('LADYBIRD_NODE_STRUCTURAL_CANDIDATE') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'Node.cloneNode requires the upstream structural DOM binding profile'
        import fetch_cancel_adapter
        import message_port_adapter
        adapter_include=STAGE/'native-fetch-adapter-include'
        fetch_cancel_adapter.write_overlay(BASE/'source/Libraries/LibWeb',adapter_include)
        clone_sources=(
            ('CustomElementName','HTML/CustomElements/CustomElementName.cpp'),
            ('HTMLDocument','HTML/HTMLDocument.cpp'),
            ('XMLDocument','DOM/XMLDocument.cpp'),
            ('CDATASection','DOM/CDATASection.cpp'),
            ('ProcessingInstruction','DOM/ProcessingInstruction.cpp'),
            ('SVGTagNames','SVG/TagNames.cpp'),
            ('WorkerGlobalScope','HTML/WorkerGlobalScope.cpp'),
        )
        dependency_dir=STAGE/'node-clone-upstream-objects';dependency_dir.mkdir(exist_ok=True)
        clone_replacements={}
        template=json.loads((BASE/'HTMLLinkElement.command.json').read_text())
        for object_name,source_relative in clone_sources:
            source=BASE/'source/Libraries/LibWeb'/source_relative
            assert source.is_file(),source
            command=template.copy()
            if '-MF' in command:command[command.index('-MF')+1]=str(dependency_dir/(object_name+'.d'))
            command[command.index('-c')+1]=str(source)
            command[command.index('-o')+1]=str(dependency_dir/(object_name+'.o'))
            with (dependency_dir/(object_name+'.log')).open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
            if object_name=='FetchResponses':
                clone_replacements[str(ROOT/'build/ladybird-native-sites/Responses.o')]=str(dependency_dir/'FetchResponses.o')
            else:
                path_objects.append(str(dependency_dir/(object_name+'.o')))
        binding_template=json.loads((BASE/'tag_binding_Element.command.json').read_text())
        for object_name in ('ShadowRoot','HTMLDocument','ProcessingInstruction','CDATASection','XMLDocument','AnimationEffect','AnimationPlaybackEvent','TrustedHTML','TrustedScript','TrustedScriptURL','TrustedTypePolicy','TrustedTypePolicyFactory','KeyframeEffect','BeforeUnloadEvent','HTMLFrameSetElement','SecurityPolicyViolationEvent','WindowOrWorkerGlobalScope','HTMLSlotElement','SVGElement','SVGAnimatedString','CSSStyleValue','CSSUnitValue','CSSNumericValue','CSSNumericArray','CSSMathValue','CSSMathSum','CSSMathNegate','CSSMathProduct','CSSMathInvert','CSSMathMin','CSSMathMax','CSSImportRule','HTMLLegendElement','Blob','MessagePort','PerformanceResourceTiming','ReadableStream','ReadableStreamBYOBReader','ReadableStreamBYOBRequest','ReadableStreamDefaultReader','ReadableStreamDefaultController','ReadableByteStreamController','TransformStream','TransformStreamDefaultController'):
            source=BASE/'generated/LibWeb/Bindings'/(object_name+'.cpp')
            assert source.is_file(),source
            command=binding_template.copy()
            if '-MF' in command:command[command.index('-MF')+1]=str(dependency_dir/('GeneratedBinding'+object_name+'.d'))
            command[command.index('-c')+1]=str(source)
            command[command.index('-o')+1]=str(dependency_dir/('GeneratedBinding'+object_name+'.o'))
            with (dependency_dir/('GeneratedBinding'+object_name+'.log')).open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
            path_objects.append(str(dependency_dir/('GeneratedBinding'+object_name+'.o')))
        intrinsic_upstream=BASE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp'
        intrinsic_text=intrinsic_upstream.read_text()
        namespace_marker='namespace Web::Bindings {'
        assert intrinsic_text.count(namespace_marker)==1
        intrinsic_start=intrinsic_text.index(namespace_marker)+len(namespace_marker)
        intrinsic_blocks=[]
        for prototype in ('CDATASectionPrototype','ProcessingInstructionPrototype','ShadowRootPrototype','XMLDocumentPrototype','HTMLDocumentPrototype','AnimationEffectPrototype','AnimationPlaybackEventPrototype','TrustedHTMLPrototype','TrustedScriptPrototype','TrustedScriptURLPrototype','TrustedTypePolicyPrototype','TrustedTypePolicyFactoryPrototype','KeyframeEffectPrototype','BeforeUnloadEventPrototype','HTMLFrameSetElementPrototype','SecurityPolicyViolationEventPrototype','CSSStyleValuePrototype','CSSUnitValuePrototype','CSSNumericValuePrototype','CSSNumericArrayPrototype','CSSMathValuePrototype','CSSMathSumPrototype','CSSMathNegatePrototype','CSSMathProductPrototype','CSSMathInvertPrototype','CSSMathMinPrototype','CSSMathMaxPrototype','SVGAnimatedStringPrototype','HTMLLegendElementPrototype','BlobPrototype','MessagePortPrototype','PerformanceResourceTimingPrototype','ReadableStreamPrototype','ReadableStreamBYOBReaderPrototype','ReadableStreamBYOBRequestPrototype','ReadableStreamDefaultReaderPrototype','ReadableStreamDefaultControllerPrototype','ReadableByteStreamControllerPrototype','TransformStreamPrototype','TransformStreamDefaultControllerPrototype','PerformanceEntryPrototype','PerformanceObserverEntryListPrototype','PerformancePrototype','PerformanceTimingPrototype','PerformanceNavigationPrototype','PerformanceMarkPrototype','PerformanceMeasurePrototype','AbortSignalPrototype','WritableStreamPrototype','WritableStreamDefaultControllerPrototype','WritableStreamDefaultWriterPrototype','MessageEventPrototype','DOMQuadPrototype','DOMMatrixPrototype','DOMMatrixReadOnlyPrototype','DOMPointPrototype','DOMPointReadOnlyPrototype','DOMRectPrototype','DOMRectReadOnlyPrototype','ImageDataPrototype','ImageBitmapPrototype','FilePrototype','FileListPrototype','CryptoKeyPrototype','QuotaExceededErrorPrototype'):
            marker=f'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<{prototype}>(JS::Realm& realm)'
            assert intrinsic_text.count(marker)==1,prototype
            block_start=intrinsic_text.index(marker)
            open_brace=intrinsic_text.index('{',block_start)
            depth=0
            for block_end in range(open_brace,len(intrinsic_text)):
                if intrinsic_text[block_end]=='{':depth+=1
                elif intrinsic_text[block_end]=='}':
                    depth-=1
                    if depth==0:
                        block_end+=1
                        break
            assert depth==0,prototype
            intrinsic_blocks.append(intrinsic_text[block_start:block_end])
        for signature in ('static constexpr bool is_secure_context_interface(InterfaceName name)','static constexpr bool is_experimental_interface(InterfaceName name)','static constexpr bool is_window_exposed(InterfaceName name)'):
            assert intrinsic_text.count(signature)==1,signature
            block_start=intrinsic_text.index(signature)
            open_brace=intrinsic_text.index('{',block_start)
            depth=0
            for block_end in range(open_brace,len(intrinsic_text)):
                if intrinsic_text[block_end]=='{':depth+=1
                elif intrinsic_text[block_end]=='}':
                    depth-=1
                    if depth==0:
                        block_end+=1
                        break
            assert depth==0,signature
            intrinsic_blocks.append(intrinsic_text[block_start:block_end])
        # This candidate has one native Window realm and no worker agent
        # implementation. Reuse upstream exposure tables and secure-context
        # checks for Window, but deny interfaces in unsupported worker realms
        # instead of pulling desktop worker-agent/IPC services into the image.
        intrinsic_blocks.append('''bool is_exposed(InterfaceName name, JS::Realm& realm)
{
    auto const& global_object = realm.global_object();
    if (!is<HTML::Window>(global_object))
        return false;
    if (!is_window_exposed(name))
        return false;
    if (is_secure_context_interface(name) && HTML::is_non_secure_context(principal_host_defined_environment_settings_object(realm)))
        return false;
    if (!HTML::UniversalGlobalScopeMixin::expose_experimental_interfaces() && is_experimental_interface(name))
        return false;
    return true;
}''')
        intrinsic_source=dependency_dir/'IntrinsicDefinitionsSelected.cpp'
        intrinsic_source.write_text(intrinsic_text[:intrinsic_start]+'\n'+'\n'.join(intrinsic_blocks)+'\n}\n')
        intrinsic_command=binding_template.copy()
        if '-MF' in intrinsic_command:intrinsic_command[intrinsic_command.index('-MF')+1]=str(dependency_dir/'IntrinsicDefinitionsSelected.d')
        intrinsic_command[intrinsic_command.index('-c')+1]=str(intrinsic_source)
        intrinsic_command[intrinsic_command.index('-o')+1]=str(dependency_dir/'IntrinsicDefinitionsSelected.o')
        with (dependency_dir/'IntrinsicDefinitionsSelected.log').open('w') as out:subprocess.run(intrinsic_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        path_objects.append(str(dependency_dir/'IntrinsicDefinitionsSelected.o'))
        # clone_node() is implemented upstream, but the normal browser profile
        # intentionally omits several class and subsystem objects that its
        # cloning switch references. These are already-built upstream units
        # from the current LibWeb profile; link them as units instead of
        # replacing the clone algorithm with a NexatrodeOS approximation.
        clone_dependency_sources=(
            ('AdoptedStyleSheets','DOM/AdoptedStyleSheets.cpp'),
            ('AdoptedStyleSheetInvalidator','CSS/Invalidation/AdoptedStyleSheetInvalidator.cpp'),
            ('Animation','Animations/Animation.cpp'),
            ('AnimationEffect','Animations/AnimationEffect.cpp'),
            ('AnimationPlaybackEvent','Animations/AnimationPlaybackEvent.cpp'),
            ('AnimationTimeline','Animations/AnimationTimeline.cpp'),
            ('BlockingAlgorithms','ContentSecurityPolicy/BlockingAlgorithms.cpp'),
            ('BeforeUnloadEvent','HTML/BeforeUnloadEvent.cpp'),
            ('CSSNumericValue','CSS/CSSNumericValue.cpp'),
            ('CSSMathValue','CSS/CSSMathValue.cpp'),
            ('CSSMathSum','CSS/CSSMathSum.cpp'),
            ('CSSMathNegate','CSS/CSSMathNegate.cpp'),
            ('CSSMathProduct','CSS/CSSMathProduct.cpp'),
            ('CSSMathInvert','CSS/CSSMathInvert.cpp'),
            ('CSSMathMin','CSS/CSSMathMin.cpp'),
            ('CSSMathMax','CSS/CSSMathMax.cpp'),
            ('CSSNumericArray','CSS/CSSNumericArray.cpp'),
            ('LegendBox','Layout/LegendBox.cpp'),
            ('HTMLOptionElement','HTML/HTMLOptionElement.cpp'),
            ('HTMLFieldSetElement','HTML/HTMLFieldSetElement.cpp'),
            ('HTMLTextAreaElement','HTML/HTMLTextAreaElement.cpp'),
            ('HTMLLegendElement','HTML/HTMLLegendElement.cpp'),
            ('CSPDirectiveNames','ContentSecurityPolicy/Directives/Names.cpp'),
            ('CSPDirectiveFactory','ContentSecurityPolicy/Directives/DirectiveFactory.cpp'),
            ('CSPDirectiveBase','ContentSecurityPolicy/Directives/Directive.cpp'),
            ('CSPBaseUriDirective','ContentSecurityPolicy/Directives/BaseUriDirective.cpp'),
            ('CSPChildSourceDirective','ContentSecurityPolicy/Directives/ChildSourceDirective.cpp'),
            ('CSPConnectSourceDirective','ContentSecurityPolicy/Directives/ConnectSourceDirective.cpp'),
            ('CSPDefaultSourceDirective','ContentSecurityPolicy/Directives/DefaultSourceDirective.cpp'),
            ('CSPFontSourceDirective','ContentSecurityPolicy/Directives/FontSourceDirective.cpp'),
            ('CSPFormActionDirective','ContentSecurityPolicy/Directives/FormActionDirective.cpp'),
            ('CSPFrameAncestorsDirective','ContentSecurityPolicy/Directives/FrameAncestorsDirective.cpp'),
            ('CSPFrameSourceDirective','ContentSecurityPolicy/Directives/FrameSourceDirective.cpp'),
            ('CSPImageSourceDirective','ContentSecurityPolicy/Directives/ImageSourceDirective.cpp'),
            ('CSPManifestSourceDirective','ContentSecurityPolicy/Directives/ManifestSourceDirective.cpp'),
            ('CSPMediaSourceDirective','ContentSecurityPolicy/Directives/MediaSourceDirective.cpp'),
            ('CSPObjectSourceDirective','ContentSecurityPolicy/Directives/ObjectSourceDirective.cpp'),
            ('CSPReportToDirective','ContentSecurityPolicy/Directives/ReportToDirective.cpp'),
            ('CSPReportUriDirective','ContentSecurityPolicy/Directives/ReportUriDirective.cpp'),
            ('CSPSandboxDirective','ContentSecurityPolicy/Directives/SandboxDirective.cpp'),
            ('CSPScriptSourceAttributeDirective','ContentSecurityPolicy/Directives/ScriptSourceAttributeDirective.cpp'),
            ('CSPScriptSourceDirective','ContentSecurityPolicy/Directives/ScriptSourceDirective.cpp'),
            ('CSPScriptSourceElementDirective','ContentSecurityPolicy/Directives/ScriptSourceElementDirective.cpp'),
            ('CSPStyleSourceAttributeDirective','ContentSecurityPolicy/Directives/StyleSourceAttributeDirective.cpp'),
            ('CSPStyleSourceDirective','ContentSecurityPolicy/Directives/StyleSourceDirective.cpp'),
            ('CSPStyleSourceElementDirective','ContentSecurityPolicy/Directives/StyleSourceElementDirective.cpp'),
            ('CSPWebRTCDirective','ContentSecurityPolicy/Directives/WebRTCDirective.cpp'),
            ('CSPWorkerSourceDirective','ContentSecurityPolicy/Directives/WorkerSourceDirective.cpp'),
            ('CSPSandboxingFlagSet','HTML/SandboxingFlagSet.cpp'),
            ('CSPSourceExpression','ContentSecurityPolicy/Directives/SourceExpression.cpp'),
            ('CSPDirectiveOperations','ContentSecurityPolicy/Directives/DirectiveOperations.cpp'),
            ('CSPKeywordSources','ContentSecurityPolicy/Directives/KeywordSources.cpp'),
            ('ContentSecurityPolicyPolicy','ContentSecurityPolicy/Policy.cpp'),
            ('ContentSecurityPolicyViolation','ContentSecurityPolicy/Violation.cpp'),
            ('SecurityPolicyViolationEvent','ContentSecurityPolicy/SecurityPolicyViolationEvent.cpp'),
            ('ElementStateInvalidator','CSS/Invalidation/ElementStateInvalidator.cpp'),
            ('EventNamesGamepad','Gamepad/EventNames.cpp'),
            ('HTMLFrameSetElement','HTML/HTMLFrameSetElement.cpp'),
            ('HTMLHandler','HTML/EventHandler.cpp'),
            ('HTMLNamedCharacterEntities','HTML/Parser/Entities.cpp'),
            ('KeyframeEffect','Animations/KeyframeEffect.cpp'),
            ('ObservableArray','WebIDL/ObservableArray.cpp'),
            ('PseudoElementParsing','Animations/PseudoElementParsing.cpp'),
            ('RequireTrustedTypesForDirective','TrustedTypes/RequireTrustedTypesForDirective.cpp'),
            ('InjectionSink','TrustedTypes/InjectionSink.cpp'),
            ('StyleSheetInvalidation','CSS/StyleSheetInvalidation.cpp'),
            ('SVGScriptElement','SVG/SVGScriptElement.cpp'),
            ('TimeValue','Animations/TimeValue.cpp'),
            ('TrustedHTML','TrustedTypes/TrustedHTML.cpp'),
            ('TrustedScript','TrustedTypes/TrustedScript.cpp'),
            ('TrustedScriptURL','TrustedTypes/TrustedScriptURL.cpp'),
            ('TrustedTypePolicy','TrustedTypes/TrustedTypePolicy.cpp'),
            ('TrustedTypePolicyFactory','TrustedTypes/TrustedTypePolicyFactory.cpp'),
            ('XMLDocumentBuilder','XML/XMLDocumentBuilder.cpp'),
            ('XMLFragmentParser','XML/XMLFragmentParser.cpp'),
            ('XMLSerializer','HTML/XMLSerializer.cpp'),
            ('CSSInterpolation','CSS/Interpolation.cpp'),
            ('CSSStyleValue','CSS/CSSStyleValue.cpp'),
            ('CSSUnitValue','CSS/CSSUnitValue.cpp'),
            ('CSSImportRule','CSS/CSSImportRule.cpp'),
            ('InvalidationSet','CSS/InvalidationSet.cpp'),
            ('StyleInvalidationData','CSS/StyleInvalidationData.cpp'),
            ('InvalidationSetMatcher','CSS/Invalidation/InvalidationSetMatcher.cpp'),
            ('HTMLSlotElement','HTML/HTMLSlotElement.cpp'),
            ('SVGAnimatedString','SVG/SVGAnimatedString.cpp'),
            ('SVGElement','SVG/SVGElement.cpp'),
            ('SVGAttributeNames','SVG/AttributeNames.cpp'),
            ('SVGPath','SVG/Path.cpp'),
            ('FetchURL','Fetch/Infrastructure/URL.cpp'),
            ('FetchBodyInit','Fetch/BodyInit.cpp'),
            ('FetchTimingInfo','Fetch/Infrastructure/FetchTimingInfo.cpp'),
            ('FetchParams','Fetch/Infrastructure/FetchParams.cpp'),
            ('FetchRecord','Fetch/Infrastructure/FetchRecord.cpp'),
            ('FetchController','Fetch/Infrastructure/FetchController.cpp'),
            ('FetchBodies','Fetch/Infrastructure/HTTP/Bodies.cpp'),
            ('FetchResponses','Fetch/Infrastructure/HTTP/Responses.cpp'),
            ('FetchStatuses','Fetch/Infrastructure/HTTP/Statuses.cpp'),
            ('FetchCORS','Fetch/Infrastructure/HTTP/CORS.cpp'),
            ('FetchPortBlocking','Fetch/Infrastructure/PortBlocking.cpp'),
            ('FetchMimeTypeBlocking','Fetch/Infrastructure/MimeTypeBlocking.cpp'),
            ('FetchNoSniffBlocking','Fetch/Infrastructure/NoSniffBlocking.cpp'),
            ('FetchPendingResponse','Fetch/Fetching/PendingResponse.cpp'),
            ('FetchDataReceiver','Fetch/Fetching/FetchedDataReceiver.cpp'),
            ('FetchTask','Fetch/Infrastructure/Task.cpp'),
            ('StreamsReadableStream','Streams/ReadableStream.cpp'),
            ('StreamsTransformStream','Streams/TransformStream.cpp'),
            ('StreamsReadableStreamOperations','Streams/ReadableStreamOperations.cpp'),
            ('StreamsReadableByteStreamController','Streams/ReadableByteStreamController.cpp'),
            ('StreamsReadableStreamDefaultController','Streams/ReadableStreamDefaultController.cpp'),
            ('StreamsTransformStreamOperations','Streams/TransformStreamOperations.cpp'),
            ('ResourceTiming','ResourceTiming/PerformanceResourceTiming.cpp'),
            ('HTMLPreloadEntry','HTML/PreloadEntry.cpp'),
            ('MixedContentOperations','MixedContent/AbstractOperations.cpp'),
            ('SecureContextOperations','SecureContexts/AbstractOperations.cpp'),
            ('ReferrerPolicyOperations','ReferrerPolicy/AbstractOperations.cpp'),
            ('FileBlob','FileAPI/Blob.cpp'),
            ('BlobURLStore','FileAPI/BlobURLStore.cpp'),
            ('HTTPMethod','../LibHTTP/Method.cpp'),
            ('HTTPMemoryCache','../LibHTTP/Cache/MemoryCache.cpp'),
            ('FetchRequests','Fetch/Infrastructure/HTTP/Requests.cpp'),
            ('FetchHTTP','Fetch/Infrastructure/HTTP.cpp'),
            ('FetchNetworkPartitionKey','Fetch/Infrastructure/NetworkPartitionKey.cpp'),
            ('FetchAlgorithms','Fetch/Infrastructure/FetchAlgorithms.cpp'),
            ('FetchFetching','Fetch/Fetching/Fetching.cpp'),
            ('FetchChecks','Fetch/Fetching/Checks.cpp'),
            ('FetchReferrerPolicy','ReferrerPolicy/ReferrerPolicy.cpp'),
            ('DOMAbortSignal','DOM/AbortSignal.cpp'),
            ('HTMLMessagePort','HTML/MessagePort.cpp'),
            ('HTMLStructuredSerialize','HTML/StructuredSerialize.cpp'),
            ('PerformanceEntry','PerformanceTimeline/PerformanceEntry.cpp'),
            ('PerformanceObserver','PerformanceTimeline/PerformanceObserver.cpp'),
            ('PerformanceObserverEntryList','PerformanceTimeline/PerformanceObserverEntryList.cpp'),
            ('PerformanceEventNames','PerformanceTimeline/EventNames.cpp'),
            ('HighResolutionPerformance','HighResolutionTime/Performance.cpp'),
            ('HTMLExceptionReporter','HTML/Scripting/ExceptionReporter.cpp'),
            ('NavigationPerformanceTiming','NavigationTiming/PerformanceTiming.cpp'),
            ('NavigationPerformanceNavigation','NavigationTiming/PerformanceNavigation.cpp'),
            ('NavigationEntryNames','NavigationTiming/EntryNames.cpp'),
            ('UserTimingPerformanceMark','UserTiming/PerformanceMark.cpp'),
            ('UserTimingPerformanceMeasure','UserTiming/PerformanceMeasure.cpp'),
            ('WebIDLBuffers','WebIDL/Buffers.cpp'),
            ('XHRFormData','XHR/FormData.cpp'),
            ('StreamsAbstractOperations','Streams/AbstractOperations.cpp'),
            ('StreamsWritableStream','Streams/WritableStream.cpp'),
            ('StreamsWritableStreamOperations','Streams/WritableStreamOperations.cpp'),
            ('StreamsWritableStreamDefaultController','Streams/WritableStreamDefaultController.cpp'),
            ('StreamsWritableStreamDefaultWriter','Streams/WritableStreamDefaultWriter.cpp'),
            ('StreamsReadableStreamBYOBReader','Streams/ReadableStreamBYOBReader.cpp'),
            ('StreamsReadableStreamBYOBRequest','Streams/ReadableStreamBYOBRequest.cpp'),
            ('StreamsReadableStreamDefaultReader','Streams/ReadableStreamDefaultReader.cpp'),
            ('StreamsReadableStreamGenericReader','Streams/ReadableStreamGenericReader.cpp'),
            ('StreamsTransformStreamDefaultController','Streams/TransformStreamDefaultController.cpp'),
            ('StreamsReadableStreamPipeTo','Streams/ReadableStreamPipeTo.cpp'),
            ('StreamsReadableStreamTee','Streams/ReadableStreamTee.cpp'),
            ('HTTPUtilities','../LibHTTP/Cache/Utilities.cpp'),
            ('InfraJSON','Infra/JSON.cpp'),
            ('KeywordTrustedTypes','ContentSecurityPolicy/Directives/KeywordTrustedTypes.cpp'),
            ('SyntheticPseudoElement','DOM/PseudoElement.cpp'),
            ('DOMURLSearchParams','../LibWeb/DOMURL/URLSearchParams.cpp'),
            ('StorageKey','StorageAPI/StorageKey.cpp'),
            ('WebIDLOverloadResolution','WebIDL/OverloadResolution.cpp'),
            ('HTMLFormControlInfrastructure','HTML/FormControlInfrastructure.cpp'),
            ('HTMLMessageEvent','HTML/MessageEvent.cpp'),
            ('HTMLImageBitmap','HTML/ImageBitmap.cpp'),
            ('HTMLImageData','HTML/ImageData.cpp'),
            ('GeometryDOMQuad','Geometry/DOMQuad.cpp'),
            ('GeometryDOMMatrix','Geometry/DOMMatrix.cpp'),
            ('GeometryDOMMatrixReadOnly','Geometry/DOMMatrixReadOnly.cpp'),
            ('GeometryDOMPoint','Geometry/DOMPoint.cpp'),
            ('GeometryDOMPointReadOnly','Geometry/DOMPointReadOnly.cpp'),
            ('GeometryDOMRect','Geometry/DOMRect.cpp'),
            ('GeometryDOMRectReadOnly','Geometry/DOMRectReadOnly.cpp'),
            ('FileAPIFile','FileAPI/File.cpp'),
            ('FileAPIFileList','FileAPI/FileList.cpp'),
            ('CryptoKey','Crypto/CryptoKey.cpp'),
            ('StreamsReadableStreamAsyncIterator','Streams/ReadableStreamAsyncIterator.cpp'),
            ('WebIDLAsyncIterator','WebIDL/AsyncIterator.cpp'),
            ('IDLTypes','../LibIDL/Types.cpp'),
            ('WebIDLQuotaExceededError','WebIDL/QuotaExceededError.cpp'),
        )
        for object_name,source_relative in clone_dependency_sources:
            source=BASE/'source/Libraries/LibWeb'/source_relative
            assert source.is_file(),source
            if object_name=='FetchController':
                adapted=dependency_dir/'FetchController.cpp'
                adapted.write_text(fetch_cancel_adapter.adapt_controller_source(source.read_text()))
                source=adapted
            elif object_name=='FetchFetching':
                adapted=dependency_dir/'FetchFetching.cpp'
                adapted.write_text(fetch_cancel_adapter.adapt_fetching(source.read_text()))
                source=adapted
            if object_name=='HTMLMessagePort':
                # Keep upstream structured serialization and posted-message
                # task semantics, while using same-agent local delivery. A
                # transferred entangled port is explicitly rejected until
                # NexatrodeOS supplies cross-agent IPC.
                adapted=dependency_dir/'HTMLMessagePort.cpp'
                message_port_adapter.write_overlay(BASE/'source/Libraries/LibWeb',adapter_include,adapted)
                source=adapted
            elif object_name=='CSPDirectiveOperations':
                import crypto_adapter
                adapted=dependency_dir/'CSPDirectiveOperations.cpp'
                adapted.write_text(crypto_adapter.adapt_csp_hashes(source.read_text()))
                source=adapted
            elif object_name=='HTTPUtilities':
                import crypto_adapter
                adapted=dependency_dir/'HTTPUtilities.cpp'
                adapted.write_text(crypto_adapter.adapt_http_cache(source.read_text()))
                source=adapted
            command=template.copy()
            command[1:1]=['-I',str(adapter_include)]
            if object_name=='CSPDirectiveOperations':command[1:1]=['-I',str(ROOT/'experiments/ladybird-native-crypto')]
            if object_name=='HTTPUtilities':command[1:1]=['-I',str(ROOT/'experiments/ladybird-native-crypto')]
            if object_name=='XMLDocumentBuilder':command[1:1]=['-I',str(ROOT/'build/ladybird-cookie-js/adjacent-generated')]
            if object_name=='HTMLNamedCharacterEntities':command[1:1]=['-I',str(ROOT/'build/ladybird-cookie-js/adjacent-generated')]
            if '-MF' in command:command[command.index('-MF')+1]=str(dependency_dir/(object_name+'.d'))
            command[command.index('-c')+1]=str(source)
            command[command.index('-o')+1]=str(dependency_dir/(object_name+'.o'))
            with (dependency_dir/(object_name+'.log')).open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
            if object_name=='FetchResponses':
                clone_replacements[str(ROOT/'build/ladybird-native-sites/Responses.o')]=str(dependency_dir/'FetchResponses.o')
            else:
                path_objects.append(str(dependency_dir/(object_name+'.o')))
        # Structured serialization contains an IPC attachment vector even in
        # the same-agent candidate. Keep the record type linkable while making
        # accidental OS-fd use fail loudly; this is not cross-agent IPC.
        attachment_source=EXPERIMENT/'ipc_attachment_candidate.cpp'
        attachment_command=template.copy()
        if '-MF' in attachment_command:attachment_command[attachment_command.index('-MF')+1]=str(dependency_dir/'IPCAttachmentCandidate.d')
        attachment_command[attachment_command.index('-c')+1]=str(attachment_source)
        attachment_command[attachment_command.index('-o')+1]=str(dependency_dir/'IPCAttachmentCandidate.o')
        with (dependency_dir/'IPCAttachmentCandidate.log').open('w') as out:subprocess.run(attachment_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        path_objects.append(str(dependency_dir/'IPCAttachmentCandidate.o'))
        named_character_references=ROOT/'build/ladybird-cookie-js/adjacent-generated/LibWeb/HTML/Parser/NamedCharacterReferences.cpp'
        command=template.copy()
        command[1:1]=['-I',str(ROOT/'build/ladybird-cookie-js/adjacent-generated')]
        if '-MF' in command:command[command.index('-MF')+1]=str(dependency_dir/'NamedCharacterReferences.d')
        command[command.index('-c')+1]=str(named_character_references)
        command[command.index('-o')+1]=str(dependency_dir/'NamedCharacterReferences.o')
        with (dependency_dir/'NamedCharacterReferences.log').open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
        path_objects.append(str(dependency_dir/'NamedCharacterReferences.o'))
        # Generated WebIDL units are tracked separately from hand-written
        # LibWeb sources in the upstream source tree. Add only the generated
        # implementations named by the linker's missing-symbol report rather
        # than the desktop profile's entire generated binding set.
        generated_binding_sources=(
            'AbortSignal', 'QueuingStrategy', 'UnderlyingSource', 'UnderlyingSink', 'Transformer',
            'WritableStream', 'WritableStreamDefaultController', 'WritableStreamDefaultWriter',
            'PerformanceEntry', 'PerformanceObserver', 'PerformanceObserverEntryList', 'Performance', 'PerformanceTiming', 'PerformanceNavigation', 'PerformanceMark', 'PerformanceMeasure', 'MessageEvent', 'ImageBitmap', 'ImageData',
            'QuotaExceededError', 'CryptoKey', 'DOMQuad', 'DOMMatrix', 'DOMMatrixReadOnly',
            'DOMPoint', 'DOMPointReadOnly', 'DOMRect', 'DOMRectReadOnly', 'File', 'FileList',
            'PredefinedColorSpace', 'WindowOrWorkerGlobalScope',
        )
        generated_bindings=BASE/'generated/LibWeb/Bindings'
        for binding_name in generated_binding_sources:
            binding_source=generated_bindings/(binding_name+'.cpp')
            assert binding_source.is_file(),binding_source
            command=template.copy()
            command[1:1]=['-I',str(generated_bindings.parent.parent)]
            if '-MF' in command:command[command.index('-MF')+1]=str(dependency_dir/('binding_'+binding_name+'.d'))
            command[command.index('-c')+1]=str(binding_source)
            command[command.index('-o')+1]=str(dependency_dir/('binding_'+binding_name+'.o'))
            with (dependency_dir/('binding_'+binding_name+'.log')).open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
            path_objects.append(str(dependency_dir/('binding_'+binding_name+'.o')))
        selected_methods=(
            ('SRIParseMetadata','SRI/SRI.cpp','Web::SRI','ErrorOr<Vector<Metadata>> parse_metadata(StringView metadata)'),
            ('SRIApplyNativeDigest','SRI/SRI.cpp','Web::SRI','ErrorOr<String> apply_algorithm_to_bytes(StringView algorithm, ByteBuffer const& bytes)'),
            ('SRIBytesMatchNativeDigest','SRI/SRI.cpp','Web::SRI','ErrorOr<bool> do_bytes_match_metadata_list(ByteBuffer const& bytes, StringView metadata_list)'),
            ('SRIGetStrongestMetadata','SRI/SRI.cpp','Web::SRI','ErrorOr<Vector<Metadata>> get_strongest_metadata_from_set(Vector<Metadata> const& set)'),
            ('HTMLIsSecureContext','HTML/Scripting/Environments.cpp','Web::HTML','bool is_secure_context(Environment const& environment)'),
            ('HTMLIsNonSecureContext','HTML/Scripting/Environments.cpp','Web::HTML','bool is_non_secure_context(Environment const& environment)'),
            ('HTMLExposeExperimentalInterfaces','HTML/UniversalGlobalScope.cpp','Web::HTML','bool UniversalGlobalScopeMixin::expose_experimental_interfaces()'),
            ('ResourceLoaderKnownHSTS','Loader/ResourceLoader.cpp','Web','bool ResourceLoader::is_known_hsts_host(Page& page, String const& host)'),
            ('NavigableVisibility','HTML/Navigable.cpp','Web::HTML','bool Navigable::has_inclusive_ancestor_with_visibility_hidden() const'),
            ('PaintableComputedValues','Painting/Paintable.cpp','Web::Painting','CSS::ImmutableComputedValues const& Paintable::computed_values() const'),
            ('PaintableAbsoluteRect','Painting/PaintableBox.cpp','Web::Painting','CSSPixelRect PaintableBox::absolute_rect() const'),
            ('PaintableAbsolutePaddingBoxRect','Painting/PaintableBox.cpp','Web::Painting','CSSPixelRect PaintableBox::absolute_padding_box_rect() const'),
            ('PaintableAbsoluteBorderBoxRect','Painting/PaintableBox.cpp','Web::Painting','CSSPixelRect PaintableBox::absolute_border_box_rect() const'),
            ('PaintableTransformReferenceBox','Painting/PaintableBox.cpp','Web::Painting','CSSPixelRect PaintableBox::transform_reference_box() const'),
            ('WindowTrustedTypes','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','GC::Ref<TrustedTypes::TrustedTypePolicyFactory> WindowOrWorkerGlobalScopeMixin::trusted_types()'),
            ('WindowQueuePerformanceEntry','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','void WindowOrWorkerGlobalScopeMixin::queue_performance_entry(GC::Ref<PerformanceTimeline::PerformanceEntry> new_entry)'),
            ('WindowAddResourceTimingEntry','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','void WindowOrWorkerGlobalScopeMixin::add_resource_timing_entry(Badge<ResourceTiming::PerformanceResourceTiming>, GC::Ref<ResourceTiming::PerformanceResourceTiming> entry)'),
            ('WindowAddPerformanceEntry','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','void WindowOrWorkerGlobalScopeMixin::add_performance_entry(GC::Ref<PerformanceTimeline::PerformanceEntry> new_entry, CheckIfPerformanceBufferIsFull check_if_performance_buffer_is_full)'),
            ('WindowCanAddResourceTimingEntry','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','bool WindowOrWorkerGlobalScopeMixin::can_add_resource_timing_entry()'),
            ('WindowFireResourceTimingBufferFullEvent','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','void WindowOrWorkerGlobalScopeMixin::fire_resource_timing_buffer_full_event()'),
            ('WindowRelevantPerformanceEntryTuple','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','PerformanceTimeline::PerformanceEntryTuple& WindowOrWorkerGlobalScopeMixin::relevant_performance_entry_tuple(FlyString const& entry_type)'),
            ('WindowResourceTimingBufferCurrentSize','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','size_t WindowOrWorkerGlobalScopeMixin::resource_timing_buffer_current_size()'),
            ('WindowCopyResourceTimingSecondaryBuffer','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','void WindowOrWorkerGlobalScopeMixin::copy_resource_timing_secondary_buffer()'),
            ('WindowPerformance','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','GC::Ref<HighResolutionTime::Performance> WindowOrWorkerGlobalScopeMixin::performance()'),
            ('WindowFilterPerformanceEntryBuffer','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','ErrorOr<Vector<GC::Root<PerformanceTimeline::PerformanceEntry>>> WindowOrWorkerGlobalScopeMixin::filter_buffer_map_by_name_and_type(Optional<String> name, Optional<String> type) const'),
            ('WindowClearPerformanceEntryBuffer','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','void WindowOrWorkerGlobalScopeMixin::clear_performance_entry_buffer(Badge<HighResolutionTime::Performance>, FlyString const& entry_type)'),
            ('WindowRemovePerformanceEntryBuffer','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','void WindowOrWorkerGlobalScopeMixin::remove_entries_from_performance_entry_buffer(Badge<HighResolutionTime::Performance>, FlyString const& entry_type, String entry_name)'),
            ('WindowQueuePerformanceObserverTask','HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML','void WindowOrWorkerGlobalScopeMixin::queue_the_performance_observer_task()'),
            ('GfxBitmapCreateWrapper','../LibGfx/Bitmap.cpp','Gfx','ErrorOr<NonnullRefPtr<Bitmap>> Bitmap::create_wrapper(BitmapFormat format, AlphaType alpha_type, IntSize size, size_t pitch, void* data, Function<void()>&& destruction_callback)'),
            ('GfxBitmapMinimumPitch','../LibGfx/Bitmap.cpp','Gfx','size_t Bitmap::minimum_pitch(size_t width, BitmapFormat format)'),
            ('GfxBitmapWrappedConstructor','../LibGfx/Bitmap.cpp','Gfx','Bitmap::Bitmap(BitmapFormat format, AlphaType alpha_type, IntSize size, size_t pitch, void* data, Function<void()>&& destruction_callback)'),
            ('RequestsRequestStop','../LibRequests/Request.cpp','Requests','bool Request::stop()'),
        )
        for object_name,source_relative,namespace,signature in selected_methods:
            source=BASE/'source/Libraries/LibWeb'/source_relative
            adapted=dependency_dir/(object_name+'.cpp')
            source_text=source.read_text()
            if object_name in ('SRIApplyNativeDigest','SRIBytesMatchNativeDigest'):
                import crypto_adapter
                source_text=crypto_adapter.adapt_sri(source_text)
            adapted_text=extract_upstream_method(source_text,namespace,signature)
            if object_name in ('SRIApplyNativeDigest','SRIBytesMatchNativeDigest'):
                adapted_text='#include <AK/Base64.h>\n#include <AK/Vector.h>\n#include <LibWeb/SRI/SRI.h>\n#include "native_hash.h"\n'+adapted_text
            if object_name=='HTMLExposeExperimentalInterfaces':
                marker='namespace Web::HTML {'
                assert adapted_text.count(marker)==1
                adapted_text=adapted_text.replace(marker,marker+'\nstatic bool s_experimental_interfaces_exposed = false;',1)
            if object_name.startswith('GfxBitmap'):
                helper=extract_upstream_method(source.read_text(),'Gfx','static bool size_would_overflow(BitmapFormat format, IntSize size)')
                namespace_marker='namespace Gfx {'
                helper_body=helper.split(namespace_marker,1)[1].rsplit('\n}\n',1)[0]
                method_body=adapted_text.split(namespace_marker,1)[1].rsplit('\n}\n',1)[0]
                adapted_text=helper.split(namespace_marker,1)[0]+namespace_marker+helper_body+'\n'+method_body+'\n}\n'
            if object_name=='SRIParseMetadata':
                marker='namespace Web::SRI {'
                support='\nconstexpr Array supported_hash_functions { "sha256"sv, "sha384"sv, "sha512"sv };\n'
                assert adapted_text.count(marker)==1
                adapted_text=adapted_text.replace(marker,marker+support)
            if object_name=='SRIGetStrongestMetadata':
                support=extract_upstream_method(source_text,'Web::SRI','static StringView get_prioritized_hash_function(StringView a, StringView b)')
                marker='namespace Web::SRI {'
                assert adapted_text.count(marker)==1 and support.count(marker)==1
                helper=support.split(marker,1)[1].rsplit('\n}\n',1)[0]
                body=adapted_text.split(marker,1)[1].rsplit('\n}\n',1)[0]
                adapted_text='#include <LibWeb/SRI/SRI.h>\n#include <AK/Array.h>\n#include <AK/Vector.h>\nnamespace Web::SRI {\nconstexpr Array supported_hash_functions { "sha256"sv, "sha384"sv, "sha512"sv };\n'+helper+'\n'+body+'\n}\n'
            if object_name=='ResourceLoaderKnownHSTS':
                # The desktop port's HSTS preload table is generated from a
                # separately downloaded Chromium dataset and is not part of
                # this freestanding source snapshot. Keep the upstream Page
                # client hook for persisted/learned HSTS policies instead of
                # inventing an empty preload table or silently disabling the
                # native policy store.
                adapted_text='''#include <LibWeb/Loader/ResourceLoader.h>
#include <LibWeb/Page/Page.h>

namespace Web {
bool ResourceLoader::is_known_hsts_host(Page& page, String const& host)
{
    return page.client().page_did_is_known_hsts_host(host);
}
}
'''
            if object_name=='RequestsRequestStop':
                # Native ResourceLoader requests are broker-owned and carry
                # their own cancel callback. No native RequestClient object is
                # constructed, so the desktop IPC-backed Request::stop body is
                # not part of this platform's link closure.
                adapted_text='#include <LibRequests/Request.h>\nnamespace Requests { bool Request::stop() { return false; } }\n'
            adapted.write_text(adapted_text)
            command=template.copy()
            if object_name in ('SRIApplyNativeDigest','SRIBytesMatchNativeDigest'):
                command[1:1]=['-I',str(ROOT/'experiments/ladybird-native-crypto')]
            if '-MF' in command:command[command.index('-MF')+1]=str(dependency_dir/(object_name+'.d'))
            command[command.index('-c')+1]=str(adapted)
            command[command.index('-o')+1]=str(dependency_dir/(object_name+'.o'))
            with (dependency_dir/(object_name+'.log')).open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
            path_objects.append(str(dependency_dir/(object_name+'.o')))
        # Rebuild the platform ResourceLoader against the overlay LoadRequest
        # and preserve the broker ticket in the request for FetchController.
        native_loader=dependency_dir/'NativeResourceLoader.cpp'
        native_loader.write_text(fetch_cancel_adapter.adapt_resource_loader((BASE/'ResourceLoader.cpp').read_text()))
        native_loader_command=json.loads((BASE/'ResourceLoader.command.json').read_text())
        native_loader_command[1:1]=['-I',str(adapter_include),'-I',str(BASE)]
        if '-MF' in native_loader_command:native_loader_command[native_loader_command.index('-MF')+1]=str(dependency_dir/'NativeResourceLoader.d')
        native_loader_command[native_loader_command.index('-c')+1]=str(native_loader)
        native_loader_command[native_loader_command.index('-o')+1]=str(dependency_dir/'NativeResourceLoader.o')
        with (dependency_dir/'NativeResourceLoader.log').open('w') as out:subprocess.run(native_loader_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        clone_replacements[str(BASE/'ResourceLoader.o')]=str(dependency_dir/'NativeResourceLoader.o')
        # These C ABI entries are deliberately deny-by-default in the native
        # VM. Include only the small policy object, not the VM's unrelated
        # allocator, clock, or syscall implementations.
        file_denials=ROOT/'experiments/ladybird-native/vm_file_denials.c'
        file_denials_object=dependency_dir/'VMFileDenials.o'
        command=template.copy()
        command[0]=command[0].replace('clang++','clang')
        command=[arg for arg in command if arg not in ('-std=c++23','-fno-exceptions','-fno-rtti')]
        if '-MF' in command:command[command.index('-MF')+1]=str(dependency_dir/'VMFileDenials.d')
        command[command.index('-c')+1]=str(file_denials)
        command[command.index('-o')+1]=str(file_denials_object)
        with (dependency_dir/'VMFileDenials.log').open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
        path_objects.append(str(file_denials_object))
        if not os.getenv('LADYBIRD_NODE_CLONE_SKIP_XML_PARSER_CANDIDATE'):
            xml_parser=BASE/'source/Libraries/LibXML/Parser/Parser.cpp'
            from libxml_build_probe import SOURCE as xml_source, STAGE as xml_build
            command=template.copy()
            command[1:1]=['-I',str(xml_build),'-I',str(xml_source/'include'),'-I',str(ROOT/'build/ladybird-cookie-js/adjacent-generated')]
            if '-MF' in command:command[command.index('-MF')+1]=str(dependency_dir/'XMLParser.d')
            command[command.index('-c')+1]=str(xml_parser)
            command[command.index('-o')+1]=str(dependency_dir/'XMLParser.o')
            with (dependency_dir/'XMLParser.log').open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
            path_objects.append(str(dependency_dir/'XMLParser.o'))
    if os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE'):
        path_objects += [str(ROOT/'build/ladybird-native-sites'/(name+'.o')) for name in ('URLSearchParamsImplementation','URLSearchParamsIteratorImplementation','binding_URLSearchParams')]
    if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
        path_objects += [str(ROOT/'build/ladybird-native-sites'/(name+'.o')) for name in ('HTMLEmbedElement','binding_HTMLEmbedElement')]
    svg_image_replacements={}
    if os.getenv('LADYBIRD_SVG_IMAGE_CANDIDATE'):
        import svg_image_candidate
        source=BASE/'Images.cpp';adapted=STAGE/'SVGImages.cpp';adapted.write_text(svg_image_candidate.image_source(source.read_text()))
        cmd=json.loads((BASE/'Images.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'SVGImages.d')
        cmd[cmd.index('-c')+1]=str(adapted);cmd[cmd.index('-o')+1]=str(STAGE/'SVGImages.o')
        with (STAGE/'SVGImages.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        svg_image_replacements[str(BASE/'Images.o')]=str(STAGE/'SVGImages.o')
        source=EXPERIMENT/'svg_image_path.cpp';cmd=json.loads((ROOT/'build/ladybird-native-fragments/HTMLParser.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'SVGImagePath.d')
        cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(STAGE/'SVGImagePath.o')
        cmd[1:1]=['-I',str(BASE)]
        with (STAGE/'SVGImagePath.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        path_objects.append(str(STAGE/'SVGImagePath.o'))
    if os.getenv('LADYBIRD_SVG_PATH_CANDIDATE'):
        source=ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/SVG'
        for name,path in (('SVGAttributeParser',source/'AttributeParser.cpp'),('SVGPathProbe',ROOT/'experiments/ladybird-native-network-next/svg_path_probe.cpp')):
            cmd=json.loads((ROOT/'build/ladybird-native-fragments/HTMLParser.command.json').read_text())
            if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'))
            cmd[cmd.index('-c')+1]=str(path);cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
            with (STAGE/(name+'.log')).open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
            path_objects.append(str(STAGE/(name+'.o')))
    if os.getenv('LADYBIRD_SVG_GEOMETRY_CANDIDATE'):
        assert os.getenv('LADYBIRD_SVG_PATH_CANDIDATE')
        source=ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/SVG/Path.cpp'
        for name,path in (('SVGPathGeometry',source),('SVGGeometryProbe',ROOT/'experiments/ladybird-native-network-next/svg_geometry_probe.cpp')):
            cmd=json.loads((ROOT/'build/ladybird-native-fragments/HTMLParser.command.json').read_text())
            if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'))
            cmd[cmd.index('-c')+1]=str(path);cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
            if name=='SVGGeometryProbe' and os.getenv('LADYBIRD_SVG_RASTER_CANDIDATE'):cmd.insert(1,'-DLADYBIRD_SVG_RASTER_CANDIDATE=1')
            if name=='SVGGeometryProbe' and os.getenv('LADYBIRD_SVG_DOM_PATH_CANDIDATE'):cmd.insert(1,'-DLADYBIRD_SVG_DOM_PATH_CANDIDATE=1')
            if name=='SVGGeometryProbe' and os.getenv('LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE'):cmd.insert(1,'-DLADYBIRD_DISPLAY_LIST_PATH_CANDIDATE=1')
            if name=='SVGGeometryProbe' and os.getenv('LADYBIRD_SVG_ARC_CANDIDATE'):cmd.insert(1,'-DLADYBIRD_SVG_ARC_CANDIDATE=1')
            with (STAGE/(name+'.log')).open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
            path_objects.append(str(STAGE/(name+'.o')))
    if os.getenv('LADYBIRD_DISPLAY_LIST_CANDIDATE'):
        source=ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/Painting'
        for name,path in [('DLProbe',ROOT/'experiments/ladybird-native-network-next/display_list_probe.cpp'),('GfxFilter',ROOT/'build/ladybird-native-sites/source/Libraries/LibGfx/Filter.cpp')]+([('GfxColorSpace',ROOT/'build/ladybird-native-sites/source/Libraries/LibGfx/ColorSpace.cpp')] if os.getenv('LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE') else [])+[(n,source/(n+'.cpp')) for n in ('AccumulatedVisualContext','DisplayList','DisplayListRecorder','DisplayListResourceStorage','PaintStyle')]:
            cmd=json.loads((ROOT/'build/ladybird-native-fragments/HTMLParser.command.json').read_text())
            if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'))
            cmd[cmd.index('-c')+1]=str(path);cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
            if name=='DLProbe' and os.getenv('LADYBIRD_DISPLAY_LIST_REPLAY_CANDIDATE'):cmd.insert(1,'-DLADYBIRD_DISPLAY_LIST_REPLAY_CANDIDATE=1')
            if name=='DLProbe' and os.getenv('LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE'):cmd.insert(1,'-DLADYBIRD_DISPLAY_LIST_PATH_CANDIDATE=1')
            if name=='DLProbe' and os.getenv('LADYBIRD_DISPLAY_LIST_STYLE_CANDIDATE'):cmd.insert(1,'-DLADYBIRD_DISPLAY_LIST_STYLE_CANDIDATE=1')
            if name=='DLProbe' and os.getenv('LADYBIRD_PATH_CLONE_CANDIDATE'):cmd.insert(1,'-DLADYBIRD_PATH_CLONE_CANDIDATE=1')
            if name=='DLProbe' and os.getenv('LADYBIRD_PATH_TRANSFORM_CANDIDATE'):cmd.insert(1,'-DLADYBIRD_PATH_TRANSFORM_CANDIDATE=1')
            if name=='DLProbe' and os.getenv('LADYBIRD_SVG_ARC_CANDIDATE'):cmd.insert(1,'-DLADYBIRD_SVG_ARC_CANDIDATE=1')
            if name=='GfxColorSpace':cmd[1:1]=['-I','/Volumes/untitled/github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic/include/skia']
            with (STAGE/(name+'.log')).open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
            path_objects.append(str(STAGE/(name+'.o')))
    if os.getenv('LADYBIRD_DISPLAY_LIST_CANDIDATE'):
        layout=ROOT/'build/ladybird-native-layout'
        oldsrc=(layout/'profile/NativeViewportResources.cpp').read_text();stub='DisplayListResourceStorage::~DisplayListResourceStorage() = default;'
        assert oldsrc.count(stub)==1
        (STAGE/'NativeViewportResources.cpp').write_text(oldsrc.replace(stub,''))
        cmd=json.loads((layout/'objects/profile_NativeViewportResources.cpp.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'NativeViewportResources.d')
        cmd[cmd.index('-c')+1]=str(STAGE/'NativeViewportResources.cpp');cmd[cmd.index('-o')+1]=str(STAGE/'NativeViewportResources.o')
        with (STAGE/'NativeViewportResources.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
    if os.getenv('LADYBIRD_DISPLAY_LIST_CANDIDATE'):
        layout=ROOT/'build/ladybird-native-layout'
        oldsrc=(layout/'profile/NativeGfxLifetimes.cpp').read_text();stub='namespace Gfx { Filter::~Filter() = default; }'
        assert oldsrc.count(stub)==1
        oldsrc=oldsrc.replace(stub,'')
        if os.getenv('LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE'):
            color_stub='ColorSpace::~ColorSpace() {\nVERIFY(!m_color_space->color_space);\n(void)m_color_space->color_space.release();\n}'
            assert oldsrc.count(color_stub)==1
            oldsrc=oldsrc.replace(color_stub,'')
        (STAGE/'NativeGfxLifetimes.cpp').write_text(oldsrc)
        cmd=json.loads((layout/'objects/profile_NativeGfxLifetimes.cpp.command.json').read_text())
        cmd[1:1]=['-I','/Volumes/untitled/github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic/include/skia']
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'NativeGfxLifetimes.d')
        cmd[cmd.index('-c')+1]=str(STAGE/'NativeGfxLifetimes.cpp');cmd[cmd.index('-o')+1]=str(STAGE/'NativeGfxLifetimes.o')
        with (STAGE/'NativeGfxLifetimes.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
    parser_replacements={}
    if os.getenv('LADYBIRD_OUTER_HTML_CANDIDATE'):
        # The upstream fragment parser owns the inert-script semantics. Its
        # temporary Document has no Window, so keep Window-only link metadata
        # guarded without returning before scripts receive already-started.
        from fragment_script_inert_profile import adapt
        source=adapt((ROOT/'build/ladybird-native-fragments/HTMLParser.cpp').read_text())
        adapted=STAGE/'HTMLParserFragmentScripts.cpp';adapted.write_text(source)
        cmd=json.loads((ROOT/'build/ladybird-native-fragments/HTMLParser.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'HTMLParserFragmentScripts.d')
        cmd[cmd.index('-c')+1]=str(adapted);cmd[cmd.index('-o')+1]=str(STAGE/'HTMLParserFragmentScripts.o')
        with (STAGE/'HTMLParserFragmentScripts.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        parser_replacements[str(ROOT/'build/ladybird-native-fragments/HTMLParser.o')]=str(STAGE/'HTMLParserFragmentScripts.o')
    link=replace_native_event_handler(json.loads((BASE/'link-command.json').read_text()),ROOT)
    replacements={str(BASE/(n+'.o')):str(STAGE/(n+'.o')) for n in ('HTTPS','painter','ParserBoundary',*extra_names)}
    replacements.update(parser_replacements)
    replacements.update(candidate_replacements)
    if os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE'):replacements.update(clone_replacements)
    if os.getenv('LADYBIRD_CHARACTER_DATA_METHODS_CANDIDATE'):
        layout=ROOT/'build/ladybird-native-layout/objects'
        source=(BASE/'generated/LibWeb/Bindings/CharacterData.cpp').read_text()
        header=(BASE/'generated/LibWeb/Bindings/CharacterData.h').read_text()
        anchor='    JS_DECLARE_NATIVE_FUNCTION(length_getter);'
        names=('substring_data','append_data','insert_data','delete_data','replace_data')
        assert header.count(anchor)==1
        for name in names:assert f'JS_DECLARE_NATIVE_FUNCTION({name});' not in header
        header=header.replace(anchor,anchor+''.join(f'\n    JS_DECLARE_NATIVE_FUNCTION({name});' for name in names))
        (STAGE/'LibWeb/Bindings').mkdir(parents=True,exist_ok=True)
        (STAGE/'LibWeb/Bindings/CharacterData.h').write_text(header)
        init='    object.define_direct_accessor("data"_utf16_fly_string, native_data_getter, native_data_setter, default_attributes);'
        assert source.count(init)==1
        registrations='\n'.join(f'    object.define_native_function(realm, "{js}"_utf16_fly_string, {cpp}, {arity}, default_attributes);' for js,cpp,arity in (('substringData','substring_data',2),('appendData','append_data',1),('insertData','insert_data',2),('deleteData','delete_data',2),('replaceData','replace_data',3)))
        source=source.replace(init,init+'\n'+registrations)
        footer='} // namespace Web::Bindings'
        assert source.count(footer)==1
        source=source.replace(footer,'''JS_DEFINE_NATIVE_FUNCTION(CharacterDataPrototype::substring_data)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "substringData", "2");
    auto offset = TRY(WebIDL::convert_to_int<WebIDL::UnsignedLong>(vm, vm.argument(0), WebIDL::EnforceRange::No, WebIDL::Clamp::No));
    auto count = TRY(WebIDL::convert_to_int<WebIDL::UnsignedLong>(vm, vm.argument(1), WebIDL::EnforceRange::No, WebIDL::Clamp::No));
    auto value = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->substring_data(offset, count); }));
    return JS::PrimitiveString::create(vm, value);
}

JS_DEFINE_NATIVE_FUNCTION(CharacterDataPrototype::append_data)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "appendData");
    auto value = TRY(WebIDL::to_utf16_string(vm, vm.argument(0)));
    TRY(throw_dom_exception_if_needed(vm, [&] { return impl->append_data(value); }));
    return JS::js_undefined();
}

JS_DEFINE_NATIVE_FUNCTION(CharacterDataPrototype::insert_data)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "insertData", "2");
    auto offset = TRY(WebIDL::convert_to_int<WebIDL::UnsignedLong>(vm, vm.argument(0), WebIDL::EnforceRange::No, WebIDL::Clamp::No));
    auto value = TRY(WebIDL::to_utf16_string(vm, vm.argument(1)));
    TRY(throw_dom_exception_if_needed(vm, [&] { return impl->insert_data(offset, value); }));
    return JS::js_undefined();
}

JS_DEFINE_NATIVE_FUNCTION(CharacterDataPrototype::delete_data)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "deleteData", "2");
    auto offset = TRY(WebIDL::convert_to_int<WebIDL::UnsignedLong>(vm, vm.argument(0), WebIDL::EnforceRange::No, WebIDL::Clamp::No));
    auto count = TRY(WebIDL::convert_to_int<WebIDL::UnsignedLong>(vm, vm.argument(1), WebIDL::EnforceRange::No, WebIDL::Clamp::No));
    TRY(throw_dom_exception_if_needed(vm, [&] { return impl->delete_data(offset, count); }));
    return JS::js_undefined();
}

JS_DEFINE_NATIVE_FUNCTION(CharacterDataPrototype::replace_data)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 3)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "replaceData", "3");
    auto offset = TRY(WebIDL::convert_to_int<WebIDL::UnsignedLong>(vm, vm.argument(0), WebIDL::EnforceRange::No, WebIDL::Clamp::No));
    auto count = TRY(WebIDL::convert_to_int<WebIDL::UnsignedLong>(vm, vm.argument(1), WebIDL::EnforceRange::No, WebIDL::Clamp::No));
    auto value = TRY(WebIDL::to_utf16_string(vm, vm.argument(2)));
    TRY(throw_dom_exception_if_needed(vm, [&] { return impl->replace_data(offset, count, value); }));
    return JS::js_undefined();
}

'''+footer)
        adapted=STAGE/'CharacterDataMutationBinding.cpp';adapted.write_text(source)
        command=json.loads((layout/'generated_LibWeb_Bindings_CharacterData.cpp.command.json').read_text())
        command[1:1]=['-I',str(STAGE)]
        if '-MF' in command:command[command.index('-MF')+1]=str(STAGE/'CharacterDataMutationBinding.d')
        original=command[command.index('-o')+1]
        command[command.index('-c')+1]=str(adapted);command[command.index('-o')+1]=str(STAGE/'CharacterDataMutationBinding.o')
        with (STAGE/'CharacterDataMutationBinding.log').open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[original]=str(STAGE/'CharacterDataMutationBinding.o')
    if os.getenv('LADYBIRD_TEXT_METHODS_CANDIDATE'):
        assert os.getenv('LADYBIRD_CHARACTER_DATA_METHODS_CANDIDATE'), 'Text bindings require the candidate CharacterData profile'
        layout=ROOT/'build/ladybird-native-layout/objects'
        header=(BASE/'generated/LibWeb/Bindings/Text.h').read_text()
        anchor='struct TextPrototype {'
        assert header.count(anchor)==1 and 'JS_DECLARE_NATIVE_FUNCTION(split_text);' not in header
        header=header.replace(anchor,anchor+'\n    JS_DECLARE_NATIVE_FUNCTION(split_text);\n    JS_DECLARE_NATIVE_FUNCTION(whole_text_getter);',1)
        (STAGE/'LibWeb/Bindings').mkdir(parents=True,exist_ok=True)
        (STAGE/'LibWeb/Bindings/Text.h').write_text(header)
        source=(BASE/'generated/LibWeb/Bindings/Text.cpp').read_text()
        trace_include='#include <LibWeb/WebIDL/Tracing.h>'
        assert source.count(trace_include)==1
        source=source.replace(trace_include,trace_include+'\n#include <LibWeb/WebIDL/AbstractOperations.h>')
        proto='    object.set_prototype(&ensure_web_prototype<CharacterDataPrototype>(realm, "CharacterData"_fly_string));'
        assert source.count(proto)==1
        accessors='''
    object.define_native_function(realm, "splitText"_utf16_fly_string, split_text, 1, default_attributes);
    auto native_whole_text_getter = JS::NativeFunction::create(realm, whole_text_getter, 0, "wholeText"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("wholeText"_utf16_fly_string, native_whole_text_getter, nullptr, default_attributes);'''
        source=source.replace(proto,proto+accessors)
        footer='} // namespace Web::Bindings'
        assert source.count(footer)==1
        source=source.replace(footer,'''[[maybe_unused]] static JS::ThrowCompletionOr<DOM::Text*> text_impl_from(JS::VM& vm)
{
    auto this_value = vm.this_value();
    if (this_value.is_nullish())
        this_value = &vm.current_realm()->global_object();
    if (auto impl = this_value.as_if<DOM::Text>())
        return impl.ptr();
    return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "Text");
}

JS_DEFINE_NATIVE_FUNCTION(TextPrototype::split_text)
{
    auto* impl = TRY(text_impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "splitText");
    auto offset = TRY(WebIDL::convert_to_int<WebIDL::UnsignedLong>(vm, vm.argument(0), WebIDL::EnforceRange::No, WebIDL::Clamp::No));
    auto result = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->split_text(offset); }));
    return &*result;
}

JS_DEFINE_NATIVE_FUNCTION(TextPrototype::whole_text_getter)
{
    auto* impl = TRY(text_impl_from(vm));
    return JS::PrimitiveString::create(vm, impl->whole_text());
}

'''+footer)
        adapted=STAGE/'TextMutationBinding.cpp';adapted.write_text(source)
        command=json.loads((layout/'generated_LibWeb_Bindings_Text.cpp.command.json').read_text())
        command[1:1]=['-I',str(STAGE)]
        if '-MF' in command:command[command.index('-MF')+1]=str(STAGE/'TextMutationBinding.d')
        original=command[command.index('-o')+1]
        command[command.index('-c')+1]=str(adapted);command[command.index('-o')+1]=str(STAGE/'TextMutationBinding.o')
        with (STAGE/'TextMutationBinding.log').open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[original]=str(STAGE/'TextMutationBinding.o')
    if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
        # The composed browser links the inline-style derived service object,
        # not the older layout-stage object. Regenerate that source from the
        # shared headless service and compile it with the candidate toolchain.
        service_source=STAGE/'StyleServices.cpp'
        service_text=(ROOT/'experiments/ladybird-native-layout/headless_services.cpp').read_text()
        if os.getenv('LADYBIRD_MUTATION_OBSERVER_CANDIDATE'):
            upstream=(BASE/'source/Libraries/LibWeb/Bindings/MainThreadVM.cpp').read_text()
            extracted=extract_upstream_method(upstream,'Web::Bindings','void queue_mutation_observer_microtask()')
            namespace_marker='namespace Web::Bindings {'
            upstream_method=extracted[extracted.index(namespace_marker)+len(namespace_marker):].rsplit('\n}',1)[0].strip()
            denial='void queue_mutation_observer_microtask(){printf("LIBWEB|DENY|mutation-observers-unprovided\\n");VERIFY_NOT_REACHED();}'
            assert service_text.count(denial)==1
            service_text=service_text.replace(denial,upstream_method)
            observer_includes='''
#include <AK/TypeCasts.h>
#include <LibGC/Heap.h>
#include <LibJS/Runtime/Array.h>
#include <LibWeb/Bindings/Event.h>
#include <LibWeb/Bindings/MainThreadVM.h>
#include <LibWeb/DOM/Event.h>
#include <LibWeb/DOM/MutationObserver.h>
#include <LibWeb/DOM/MutationRecord.h>
#include <LibWeb/HTML/EventNames.h>
#include <LibWeb/HTML/HTMLSlotElement.h>
#include <LibWeb/HTML/Scripting/SimilarOriginWindowAgent.h>
#include <LibWeb/WebIDL/AbstractOperations.h>
#include <LibWeb/WebIDL/CallbackType.h>
'''
            include_marker='#include <stdio.h>'
            assert service_text.count(include_marker)==1
            service_text=service_text.replace(include_marker,include_marker+observer_includes)
        if os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE') or os.getenv('LADYBIRD_INNER_HTML_CANDIDATE'):
            # Use Ladybird's actual Trusted Types conversion in the clone
            # dependency closure rather than the selector fixture's narrow
            # attribute-value stand-in.
            marker='namespace Web::TrustedTypes {'
            assert service_text.count(marker)==1
            service_text=service_text[:service_text.index(marker)].rstrip()+'\n'
            active_stub='void invalidate_style_after_active_state_change(DOM::Element& element){dirty(element);}'
            assert service_text.count(active_stub)==1
            service_text=service_text.replace(active_stub,'')
        else:
            marker='name=="style"sv || '
            assert service_text.count(marker)==1
            service_text=service_text.replace(marker,'',1)
        service_source.write_text(service_text)
        service_command=json.loads((ROOT/'build/ladybird-native-selection/StyleServices.command.json').read_text())
        service_command[service_command.index('-MF')+1]=str(STAGE/'StyleServices.d')
        service_command[service_command.index('-c')+1]=str(service_source)
        service_command[service_command.index('-o')+1]=str(STAGE/'StyleServices.o')
        with (STAGE/'StyleServices.log').open('w') as out:subprocess.run(service_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(ROOT/'build/ladybird-native-selection/StyleServices.o')]=str(STAGE/'StyleServices.o')
    if os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE'):
        replacements[str(BASE/'tag_binding_Document.o')]=str(ROOT/'build/ladybird-native-sites/binding_Document.o')
        replacements[str(BASE/'tag_binding_HTMLCollection.o')]=str(ROOT/'build/ladybird-native-sites/binding_HTMLCollection.o')
        replacements[str(BASE/'tag_HTMLCollection.o')]=str(ROOT/'build/ladybird-native-sites/HTMLCollectionImplementation.o')
    if os.getenv('LADYBIRD_SCRIPT_EXEC_TRACE_CANDIDATE'):
        # Instrument the exact upstream-derived script element object used by
        # this link. Keep the instrumentation inside the disposable candidate.
        source=ROOT/'build/ladybird-native-completion/HTMLScriptElement.cpp'
        text=source.read_text()
        run_call='        (void)as<ClassicScript>(*m_result.get<GC::Ref<Script>>()).run();'
        assert text.count(run_call)==1 and 'SCRIPT|EXEC-START' not in text
        text=text.replace(run_call,'        printf("SCRIPT|EXEC-START|external=%u\\n", m_from_an_external_file);\n'+run_call+'\n        printf("SCRIPT|EXEC-END|external=%u\\n", m_from_an_external_file);')
        load_event='''    if (m_from_an_external_file)
        dispatch_event(DOM::Event::create(realm(), HTML::EventNames::load));'''
        assert text.count(load_event)==1
        text=text.replace(load_event,'''    if (m_from_an_external_file) {
        printf("SCRIPT|EXEC-LOAD-START|external=1\\n");
        dispatch_event(DOM::Event::create(realm(), HTML::EventNames::load));
        printf("SCRIPT|EXEC-LOAD-END|external=1\\n");
    }
    printf("SCRIPT|EXEC-METHOD-END|external=%u\\n", m_from_an_external_file);''')
        adapted=STAGE/'HTMLScriptElementExecutionTrace.cpp';adapted.write_text(text)
        command=json.loads((ROOT/'build/ladybird-native-completion/HTMLScriptElement.command.json').read_text())
        if '-MF' in command:command[command.index('-MF')+1]=str(STAGE/'HTMLScriptElementExecutionTrace.d')
        command[command.index('-c')+1]=str(adapted);command[command.index('-o')+1]=str(STAGE/'HTMLScriptElementExecutionTrace.o')
        with (STAGE/'HTMLScriptElementExecutionTrace.log').open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(ROOT/'build/ladybird-native-completion/HTMLScriptElement.o')]=str(STAGE/'HTMLScriptElementExecutionTrace.o')
    replacements.update(svg_image_replacements)
    if os.getenv('LADYBIRD_LARGE_SCRIPT_CANDIDATE') or os.getenv('LADYBIRD_MUTATION_OBSERVER_CANDIDATE'):
        source=BASE/'Scripts.cpp'
        text=source.read_text()
        if os.getenv('LADYBIRD_LARGE_SCRIPT_CANDIDATE'):
            assert text.count('bytes.size()>16384')==1
            text=text.replace('bytes.size()>16384','bytes.size()>65536')
        if os.getenv('LADYBIRD_SCRIPT_EXEC_TRACE_CANDIDATE'):
            # Candidate-only markers distinguish HTTP delivery from the
            # upstream script readiness callback and parser scheduling.
            ready_call='retired_scripts.append(GC::Weak<HTML::Script>(*script));done->function()(script);'
            assert text.count(ready_call)==1 and 'SCRIPT|FETCH-READY' not in text
            text=text.replace(ready_call,'retired_scripts.append(GC::Weak<HTML::Script>(*script));printf("SCRIPT|FETCH-READY|external=1\\n");done->function()(script);printf("SCRIPT|FETCH-READY-END|external=1\\n");')
            reject='  if(!ok || !mime.has_value() || !mime->is_javascript() || bytes.size()>65536 || source.is_error()){'
            assert text.count(reject)==1 and 'SCRIPT|RESOURCE-REJECT' not in text
            text=text.replace(reject,reject+'\n   printf("SCRIPT|RESOURCE-REJECT|ok=%u|mime=%u|javascript=%u|bytes=%zu|decode_error=%u\\n",ok,mime.has_value(),mime.has_value()&&mime->is_javascript(),bytes.size(),source.is_error());')
        extra_includes=''
        accessors=''
        if os.getenv('LADYBIRD_LARGE_SCRIPT_CANDIDATE'):
            extra_includes+='\n#include <LibWeb/Bindings/EventTarget.h>\n#include <LibWeb/Bindings/Node.h>\n#include <LibWeb/Bindings/Element.h>'
            accessors=''' doc.realm().global_object().define_intrinsic_accessor("EventTarget"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::EventTargetPrototype>(realm,"EventTarget"_fly_string);});
 doc.realm().global_object().define_intrinsic_accessor("Node"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::NodePrototype>(realm,"Node"_fly_string);});
 doc.realm().global_object().define_intrinsic_accessor("Element"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::ElementPrototype>(realm,"Element"_fly_string);});
'''
        if os.getenv('LADYBIRD_MUTATION_OBSERVER_CANDIDATE'):
            extra_includes+='\n#include <LibWeb/Bindings/MutationObserver.h>'
            accessors+=' doc.realm().global_object().define_intrinsic_accessor("MutationObserver"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::MutationObserverPrototype>(realm,"MutationObserver"_fly_string);});\n'
        if os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE'):
            extra_includes+='\n#include <LibWeb/Bindings/URLSearchParams.h>'
        text=text.replace('#include <LibWeb/Bindings/HTMLScriptElement.h>', '#include <LibWeb/Bindings/HTMLScriptElement.h>'+extra_includes)
        marker=' doc.realm().global_object().define_intrinsic_accessor("HashChangeEvent"_utf16_fly_string'
        if os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE'):
            accessors+=' doc.realm().global_object().define_intrinsic_accessor("URLSearchParams"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::URLSearchParamsPrototype>(realm,"URLSearchParams"_fly_string);});\n'
        assert text.count(marker)==1
        text=text.replace(marker,accessors+marker)
        adapted=STAGE/'LargeScriptPolicy.cpp';adapted.write_text(text)
        cmd=json.loads((BASE/'Scripts.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'LargeScriptPolicy.d')
        cmd[cmd.index('-c')+1]=str(adapted);cmd[cmd.index('-o')+1]=str(STAGE/'LargeScriptPolicy.o')
        with (STAGE/'LargeScriptPolicy.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(BASE/'Scripts.o')]=str(STAGE/'LargeScriptPolicy.o')
    if os.getenv('LADYBIRD_SELECTOR_RECOVERY_CANDIDATE'):
        import selector_recover_profile
        source=ROOT/'build/ladybird-native-fragments/SelectorEngine.cpp'
        cmd=json.loads((ROOT/'build/ladybird-native-fragments/SelectorEngine.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'SelectorEngine.d')
        adapted=STAGE/'SelectorEngine.cpp';adapted.write_text(selector_recover_profile.adapt(source.read_text()))
        cmd[cmd.index('-c')+1]=str(adapted);cmd[cmd.index('-o')+1]=str(STAGE/'SelectorEngine.o')
        with (STAGE/'SelectorEngine.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(ROOT/'build/ladybird-native-fragments/SelectorEngine.o')]=str(STAGE/'SelectorEngine.o')
    if os.getenv('LADYBIRD_FONT_FALLBACK_CANDIDATE'):
        import font_fallback_profile
        source=ROOT/'build/ladybird-native-css/profile/FontComputer.cpp'
        adapted=font_fallback_profile.adapt(source.read_text())
        candidate_source=STAGE/'FontComputer.cpp';candidate_source.write_text(adapted)
        assert 'list->add(*fallback_font);' in adapted and 'list->set_last_resort_font(*fallback_font);' in adapted
        cmd=json.loads((ROOT/'build/ladybird-native-layout/objects/profile_FontComputer.cpp.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'FontComputer.d')
        cmd[cmd.index('-c')+1]=str(candidate_source);cmd[cmd.index('-o')+1]=str(STAGE/'FontComputer.o')
        with (STAGE/'FontComputer.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(ROOT/'build/ladybird-native-layout/objects/profile_FontComputer.cpp.o')]=str(STAGE/'FontComputer.o')
    if os.getenv('LADYBIRD_DOM_CLASSLIST_CANDIDATE'):
        generated=BASE/'generated/LibWeb/Bindings/Element.cpp'
        source=generated.read_text()
        assert 'class_list_getter' in source and '"classList"_utf16_fly_string' in source
        cmd=json.loads((BASE/'tag_binding_Element.command.json').read_text())
        if os.getenv('LADYBIRD_ELEMENT_SELECTOR_CANDIDATE') or os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
            header=BASE/'generated/LibWeb/Bindings/Element.h';header_text=header.read_text()
            declaration='    JS_DECLARE_NATIVE_FUNCTION(class_name_setter);'
            assert header_text.count(declaration)==1
            declarations=''
            if os.getenv('LADYBIRD_ELEMENT_SELECTOR_CANDIDATE'):
                assert 'JS_DECLARE_NATIVE_FUNCTION(matches);' not in header_text and 'JS_DECLARE_NATIVE_FUNCTION(closest);' not in header_text
                declarations+='\n    JS_DECLARE_NATIVE_FUNCTION(matches);\n    JS_DECLARE_NATIVE_FUNCTION(closest);'
            if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
                assert 'JS_DECLARE_NATIVE_FUNCTION(get_elements_by_class_name);' not in header_text
                assert 'JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name);' not in header_text
                assert 'JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name_ns);' not in header_text
                assert 'JS_DECLARE_NATIVE_FUNCTION(get_attribute_names);' not in header_text
                assert 'JS_DECLARE_NATIVE_FUNCTION(attributes_getter);' not in header_text
                for name in ('has_attributes','has_attribute','get_attribute_ns','has_attribute_ns','remove_attribute_ns','toggle_attribute'):
                    assert f'JS_DECLARE_NATIVE_FUNCTION({name});' not in header_text
                for name in ('namespace_uri','prefix','local_name'):
                    assert f'JS_DECLARE_NATIVE_FUNCTION({name}_getter);' not in header_text
                declarations+='\n    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_class_name);\n    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name);\n    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name_ns);\n    JS_DECLARE_NATIVE_FUNCTION(get_attribute_names);\n    JS_DECLARE_NATIVE_FUNCTION(attributes_getter);\n    JS_DECLARE_NATIVE_FUNCTION(has_attributes);\n    JS_DECLARE_NATIVE_FUNCTION(has_attribute);\n    JS_DECLARE_NATIVE_FUNCTION(get_attribute_ns);\n    JS_DECLARE_NATIVE_FUNCTION(has_attribute_ns);\n    JS_DECLARE_NATIVE_FUNCTION(remove_attribute_ns);\n    JS_DECLARE_NATIVE_FUNCTION(toggle_attribute);'
                declarations+='\n    JS_DECLARE_NATIVE_FUNCTION(namespace_uri_getter);\n    JS_DECLARE_NATIVE_FUNCTION(prefix_getter);\n    JS_DECLARE_NATIVE_FUNCTION(local_name_getter);'
            if os.getenv('LADYBIRD_INNER_HTML_CANDIDATE'):
                for name in ('inner_html_getter','inner_html_setter'):
                    assert f'JS_DECLARE_NATIVE_FUNCTION({name});' not in header_text
                    declarations+=f'\n    JS_DECLARE_NATIVE_FUNCTION({name});'
            if os.getenv('LADYBIRD_OUTER_HTML_CANDIDATE'):
                for name in ('outer_html_getter','outer_html_setter'):
                    assert f'JS_DECLARE_NATIVE_FUNCTION({name});' not in header_text
                    declarations+=f'\n    JS_DECLARE_NATIVE_FUNCTION({name});'
            header_text=header_text.replace(declaration,declaration+declarations)
            (STAGE/'LibWeb/Bindings').mkdir(parents=True,exist_ok=True)
            (STAGE/'LibWeb/Bindings/Element.h').write_text(header_text)
            init='    object.define_native_function(realm, "removeAttribute"_utf16_fly_string, remove_attribute, 1, default_attributes);'
            assert source.count(init)==1
            registrations=''
            if os.getenv('LADYBIRD_ELEMENT_SELECTOR_CANDIDATE'):
                assert '"matches"_utf16_fly_string' not in source
                registrations+='\n    object.define_native_function(realm, "matches"_utf16_fly_string, matches, 1, default_attributes);\n    object.define_native_function(realm, "closest"_utf16_fly_string, closest, 1, default_attributes);'
            if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
                assert '"getElementsByClassName"_utf16_fly_string' not in source
                assert '"getElementsByTagName"_utf16_fly_string' not in source
                assert '"getElementsByTagNameNS"_utf16_fly_string' not in source
                assert '"getAttributeNames"_utf16_fly_string' not in source
                for name in ('hasAttributes','hasAttribute','getAttributeNS','hasAttributeNS'):
                    assert f'"{name}"_utf16_fly_string' not in source
                assert 'attributes_getter' not in source
                registrations+='\n    object.define_native_function(realm, "getElementsByClassName"_utf16_fly_string, get_elements_by_class_name, 1, default_attributes);\n    object.define_native_function(realm, "getElementsByTagName"_utf16_fly_string, get_elements_by_tag_name, 1, default_attributes);\n    object.define_native_function(realm, "getElementsByTagNameNS"_utf16_fly_string, get_elements_by_tag_name_ns, 2, default_attributes);\n    object.define_native_function(realm, "getAttributeNames"_utf16_fly_string, get_attribute_names, 0, default_attributes);\n    auto native_attributes_getter = JS::NativeFunction::create(realm, attributes_getter, 0, "attributes"_utf16_fly_string, &realm, "get"sv);\n    object.define_direct_accessor("attributes"_utf16_fly_string, native_attributes_getter, nullptr, default_attributes);\n    object.define_native_function(realm, "hasAttributes"_utf16_fly_string, has_attributes, 0, default_attributes);\n    object.define_native_function(realm, "hasAttribute"_utf16_fly_string, has_attribute, 1, default_attributes);\n    object.define_native_function(realm, "getAttributeNS"_utf16_fly_string, get_attribute_ns, 2, default_attributes);\n    object.define_native_function(realm, "hasAttributeNS"_utf16_fly_string, has_attribute_ns, 2, default_attributes);\n    object.define_native_function(realm, "removeAttributeNS"_utf16_fly_string, remove_attribute_ns, 2, default_attributes);\n    object.define_native_function(realm, "toggleAttribute"_utf16_fly_string, toggle_attribute, 2, default_attributes);'
                registrations+='\n    auto native_namespace_uri_getter = JS::NativeFunction::create(realm, namespace_uri_getter, 0, "namespaceURI"_utf16_fly_string, &realm, "get"sv);\n    object.define_direct_accessor("namespaceURI"_utf16_fly_string, native_namespace_uri_getter, nullptr, default_attributes);\n    auto native_prefix_getter = JS::NativeFunction::create(realm, prefix_getter, 0, "prefix"_utf16_fly_string, &realm, "get"sv);\n    object.define_direct_accessor("prefix"_utf16_fly_string, native_prefix_getter, nullptr, default_attributes);\n    auto native_local_name_getter = JS::NativeFunction::create(realm, local_name_getter, 0, "localName"_utf16_fly_string, &realm, "get"sv);\n    object.define_direct_accessor("localName"_utf16_fly_string, native_local_name_getter, nullptr, default_attributes);'
            if os.getenv('LADYBIRD_INNER_HTML_CANDIDATE'):
                assert '"innerHTML"_utf16_fly_string' not in source
                registrations+='\n    auto native_inner_html_getter = JS::NativeFunction::create(realm, inner_html_getter, 0, "innerHTML"_utf16_fly_string, &realm, "get"sv);\n    auto native_inner_html_setter = JS::NativeFunction::create(realm, inner_html_setter, 1, "innerHTML"_utf16_fly_string, &realm, "set"sv);\n    object.define_direct_accessor("innerHTML"_utf16_fly_string, native_inner_html_getter, native_inner_html_setter, default_attributes);'
                source=source.replace('#include <LibJS/Runtime/Error.h>','#include <LibJS/Runtime/Array.h>\n#include <LibJS/Runtime/Error.h>')
                source=source.replace('#include <LibWeb/DOM/NodeList.h>','#include <LibWeb/DOM/NodeList.h>\n#include <LibWeb/DOM/HTMLCollection.h>')
                source=source.replace('#include <LibWeb/DOM/Element.h>','#include <LibWeb/DOM/Element.h>\n#include <LibWeb/DOM/NamedNodeMap.h>')
            if os.getenv('LADYBIRD_OUTER_HTML_CANDIDATE'):
                assert '"outerHTML"_utf16_fly_string' not in source
                registrations+='\n    auto native_outer_html_getter = JS::NativeFunction::create(realm, outer_html_getter, 0, "outerHTML"_utf16_fly_string, &realm, "get"sv);\n    auto native_outer_html_setter = JS::NativeFunction::create(realm, outer_html_setter, 1, "outerHTML"_utf16_fly_string, &realm, "set"sv);\n    object.define_direct_accessor("outerHTML"_utf16_fly_string, native_outer_html_getter, native_outer_html_setter, default_attributes);'
            source=source.replace(init,init+registrations)
            footer='} // namespace Web::Bindings'
            assert source.count(footer)==1
            source=add_element_selector_candidate(source, bool(os.getenv('LADYBIRD_ELEMENT_SELECTOR_CANDIDATE')))
            if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
                class_collection='''JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::get_elements_by_class_name)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getElementsByClassName");
    auto class_name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto retval = impl->get_elements_by_class_name(class_name);
    return &const_cast<DOM::HTMLCollection&>(*retval);
}

'''
                source=source.replace(footer,class_collection+footer)
                tag_collection='''JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::get_elements_by_tag_name)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getElementsByTagName");
    FlyString qualified_name;
    if (!vm.argument(0).is_null())
        qualified_name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto retval = impl->get_elements_by_tag_name(qualified_name);
    return &const_cast<DOM::HTMLCollection&>(*retval);
}

'''
                source=source.replace(footer,tag_collection+footer)
                tag_namespace_collection='''JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::get_elements_by_tag_name_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "getElementsByTagNameNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_nullish())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    auto retval = impl->get_elements_by_tag_name_ns(namespace_, local_name);
    return &const_cast<DOM::HTMLCollection&>(*retval);
}

'''
                source=source.replace(footer,tag_namespace_collection+footer)
                attribute_names='''JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::get_attribute_names)
{
    auto* impl = TRY(impl_from(vm));
    auto names = impl->get_attribute_names();
    auto array = TRY(JS::Array::create(*vm.current_realm(), names.size()));
    for (size_t i = 0; i < names.size(); ++i)
        TRY(array->create_data_property(JS::PropertyKey { i }, JS::PrimitiveString::create(vm, names[i])));
    return array;
}

'''
                source=source.replace(footer,attribute_names+footer)
                attribute_methods='''JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::has_attributes)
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
    auto result = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->toggle_attribute(name, force); }));
    return JS::Value(result);
}

'''
                source=source.replace(footer,attribute_methods+footer)
                attributes_getter='''JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::attributes_getter)
{
    auto* impl = TRY(impl_from(vm));
    auto retval = impl->attributes();
    return &const_cast<DOM::NamedNodeMap&>(*retval);
}

'''
                source=source.replace(footer,attributes_getter+footer)
                element_namespace_getters='''JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::namespace_uri_getter)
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

'''
                source=source.replace(footer,element_namespace_getters+footer)
            if os.getenv('LADYBIRD_INNER_HTML_CANDIDATE') or os.getenv('LADYBIRD_OUTER_HTML_CANDIDATE'):
                upstream_binding=(Path('/Volumes/untitled/github/ladybird/Build/release/Libraries/LibWeb/Bindings/Element.cpp')).read_text()
                markup_methods=[]
                namespace_marker='namespace Web::Bindings {'
                names=[]
                if os.getenv('LADYBIRD_INNER_HTML_CANDIDATE'):
                    names.extend(('inner_html_getter','inner_html_setter'))
                if os.getenv('LADYBIRD_OUTER_HTML_CANDIDATE'):
                    names.extend(('outer_html_getter','outer_html_setter'))
                for name in names:
                    signature=f'JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::{name})'
                    extracted=extract_upstream_method(upstream_binding,'Web::Bindings',signature)
                    markup_methods.append(extracted[extracted.index(namespace_marker)+len(namespace_marker):].rsplit('\n}',1)[0].strip())
                markup_includes='''
#include <LibGC/Heap.h>
#include <LibIDL/Types.h>
#include <LibJS/Runtime/FunctionObject.h>
#include <LibWeb/Bindings/MainThreadVM.h>
#include <LibWeb/Bindings/PlatformObject.h>
#include <LibWeb/HTML/CustomElements/CustomElementReactionsStack.h>
#include <LibWeb/HTML/Scripting/SimilarOriginWindowAgent.h>
#include <LibWeb/TrustedTypes/TrustedHTML.h>
'''
                element_include='#include <LibWeb/DOM/Element.h>'
                assert source.count(element_include)==1
                source=source.replace(element_include,element_include+markup_includes)
                source=source.replace(footer,'\n'.join(markup_methods)+'\n\n'+footer)
            cmd[1:1]=['-I',str(STAGE)]
            adapted=STAGE/'ElementSelectorBinding.cpp';adapted.write_text(source)
        else:
            adapted=STAGE/'DOMElementBinding.cpp';adapted.write_text(source)
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'DOMElementBinding.d')
        cmd[cmd.index('-c')+1]=str(adapted);cmd[cmd.index('-o')+1]=str(STAGE/'DOMElementBinding.o')
        with (STAGE/'DOMElementBinding.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(BASE/'tag_binding_Element.o')]=str(STAGE/'DOMElementBinding.o')
    if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
        attr_header=BASE/'generated/LibWeb/Bindings/Attr.h'
        attr_header_text=attr_header.read_text()
        attr_getters=('namespace_uri','prefix','local_name','name','value','owner_element','specified')
        assert all(f'JS_DECLARE_NATIVE_FUNCTION({name}_getter);' not in attr_header_text for name in attr_getters)
        assert 'JS_DECLARE_NATIVE_FUNCTION(value_setter);' not in attr_header_text
        attr_declarations=''.join(f'    JS_DECLARE_NATIVE_FUNCTION({name}_getter);\n' for name in attr_getters)+'    JS_DECLARE_NATIVE_FUNCTION(value_setter);\n'
        attr_header_text=attr_header_text.replace('private:\n\n\n};','private:\n\n'+attr_declarations+'\n};')
        (STAGE/'LibWeb/Bindings/Attr.h').write_text(attr_header_text)
        attr_source_text=(BASE/'generated/LibWeb/Bindings/Attr.cpp').read_text()
        attr_source_text=attr_source_text.replace('#include <LibWeb/DOM/Attr.h>','#include <LibWeb/DOM/Attr.h>\n#include <LibWeb/DOM/Element.h>\n#include <LibWeb/WebIDL/AbstractOperations.h>')
        attr_tag='    object.define_direct_property(vm.well_known_symbol_to_string_tag(), JS::PrimitiveString::create(vm, "Attr"_string), JS::Attribute::Configurable);'
        assert attr_source_text.count(attr_tag)==1
        attr_source_text=attr_source_text.replace(attr_tag,'''    auto native_namespace_uri_getter = JS::NativeFunction::create(realm, namespace_uri_getter, 0, "namespaceURI"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("namespaceURI"_utf16_fly_string, native_namespace_uri_getter, nullptr, default_attributes);
    auto native_prefix_getter = JS::NativeFunction::create(realm, prefix_getter, 0, "prefix"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("prefix"_utf16_fly_string, native_prefix_getter, nullptr, default_attributes);
    auto native_local_name_getter = JS::NativeFunction::create(realm, local_name_getter, 0, "localName"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("localName"_utf16_fly_string, native_local_name_getter, nullptr, default_attributes);
    auto native_name_getter = JS::NativeFunction::create(realm, name_getter, 0, "name"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("name"_utf16_fly_string, native_name_getter, nullptr, default_attributes);
    auto native_value_getter = JS::NativeFunction::create(realm, value_getter, 0, "value"_utf16_fly_string, &realm, "get"sv);
    auto native_value_setter = JS::NativeFunction::create(realm, value_setter, 1, "value"_utf16_fly_string, &realm, "set"sv);
    object.define_direct_accessor("value"_utf16_fly_string, native_value_getter, native_value_setter, default_attributes);
    auto native_owner_element_getter = JS::NativeFunction::create(realm, owner_element_getter, 0, "ownerElement"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("ownerElement"_utf16_fly_string, native_owner_element_getter, nullptr, default_attributes);
    auto native_specified_getter = JS::NativeFunction::create(realm, specified_getter, 0, "specified"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("specified"_utf16_fly_string, native_specified_getter, nullptr, default_attributes);
'''+attr_tag)
        attr_footer='} // namespace Web::Bindings'
        assert attr_source_text.count(attr_footer)==1
        attr_source_text=attr_source_text.replace(attr_footer,'''[[maybe_unused]] static JS::ThrowCompletionOr<DOM::Attr*> impl_from(JS::VM& vm)
{
    auto value = vm.this_value();
    if (value.is_nullish())
        value = &vm.current_realm()->global_object();
    auto impl = value.as_if<DOM::Attr>();
    if (impl)
        return impl.ptr();
    return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "Attr");
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::namespace_uri_getter)
{
    auto* impl = TRY(impl_from(vm));
    if (!impl->namespace_uri().has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *impl->namespace_uri());
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::prefix_getter)
{
    auto* impl = TRY(impl_from(vm));
    if (!impl->prefix().has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *impl->prefix());
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::local_name_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::PrimitiveString::create(vm, impl->local_name());
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::name_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::PrimitiveString::create(vm, impl->name());
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::value_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::PrimitiveString::create(vm, impl->value());
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::value_setter)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "value");
    auto value = TRY(WebIDL::to_string(vm, vm.argument(0)));
    TRY(throw_dom_exception_if_needed(vm, [&] { return impl->set_value(value); }));
    return JS::js_undefined();
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::owner_element_getter)
{
    auto* impl = TRY(impl_from(vm));
    auto* owner = impl->owner_element();
    if (!owner)
        return JS::js_null();
    return owner;
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::specified_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::Value(impl->specified());
}

'''+attr_footer)
        attr_adapted=STAGE/'AttrBinding.cpp'
        attr_adapted.write_text(attr_source_text)
        attr_command=json.loads((ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_Attr.cpp.command.json').read_text())
        attr_command[1:1]=['-I',str(STAGE)]
        if '-MF' in attr_command:attr_command[attr_command.index('-MF')+1]=str(STAGE/'AttrBinding.d')
        original_attr_object=attr_command[attr_command.index('-o')+1]
        attr_command[attr_command.index('-c')+1]=str(attr_adapted)
        attr_command[attr_command.index('-o')+1]=str(STAGE/'AttrBinding.o')
        with (STAGE/'AttrBinding.log').open('w') as out:subprocess.run(attr_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[original_attr_object]=str(STAGE/'AttrBinding.o')

    if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
        named_map_header=BASE/'generated/LibWeb/Bindings/NamedNodeMap.h'
        named_map_header_text=named_map_header.read_text()
        assert named_map_header_text.count('private:\n\n\n};')==1
        assert 'JS_DECLARE_NATIVE_FUNCTION(length_getter);' not in named_map_header_text
        for name in ('item','get_named_item','get_named_item_ns','remove_named_item','remove_named_item_ns','set_named_item','set_named_item_ns'):
            assert f'JS_DECLARE_NATIVE_FUNCTION({name});' not in named_map_header_text
        named_map_header_text=named_map_header_text.replace('private:\n\n\n};','private:\n\n    JS_DECLARE_NATIVE_FUNCTION(length_getter);\n    JS_DECLARE_NATIVE_FUNCTION(item);\n    JS_DECLARE_NATIVE_FUNCTION(get_named_item);\n    JS_DECLARE_NATIVE_FUNCTION(get_named_item_ns);\n    JS_DECLARE_NATIVE_FUNCTION(remove_named_item);\n    JS_DECLARE_NATIVE_FUNCTION(remove_named_item_ns);\n    JS_DECLARE_NATIVE_FUNCTION(set_named_item);\n    JS_DECLARE_NATIVE_FUNCTION(set_named_item_ns);\n\n};')
        (STAGE/'LibWeb/Bindings').mkdir(parents=True,exist_ok=True)
        (STAGE/'LibWeb/Bindings/NamedNodeMap.h').write_text(named_map_header_text)
        named_map_source_text=(BASE/'generated/LibWeb/Bindings/NamedNodeMap.cpp').read_text()
        assert 'length_getter' not in named_map_source_text and '"item"_utf16_fly_string' not in named_map_source_text
        named_map_source_text=named_map_source_text.replace('#include <LibWeb/DOM/NamedNodeMap.h>','#include <LibWeb/DOM/NamedNodeMap.h>\n#include <LibWeb/DOM/Attr.h>\n#include <LibWeb/WebIDL/AbstractOperations.h>')
        initialize_footer='    object.define_direct_property(vm.well_known_symbol_to_string_tag(), JS::PrimitiveString::create(vm, "NamedNodeMap"_string), JS::Attribute::Configurable);'
        assert named_map_source_text.count(initialize_footer)==1
        named_map_source_text=named_map_source_text.replace(initialize_footer,'''    auto native_length_getter = JS::NativeFunction::create(realm, length_getter, 0, "length"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("length"_utf16_fly_string, native_length_getter, nullptr, default_attributes);
    object.define_native_function(realm, "item"_utf16_fly_string, item, 1, default_attributes);
    object.define_native_function(realm, "getNamedItem"_utf16_fly_string, get_named_item, 1, default_attributes);
    object.define_native_function(realm, "getNamedItemNS"_utf16_fly_string, get_named_item_ns, 2, default_attributes);
    object.define_native_function(realm, "removeNamedItem"_utf16_fly_string, remove_named_item, 1, default_attributes);
    object.define_native_function(realm, "removeNamedItemNS"_utf16_fly_string, remove_named_item_ns, 2, default_attributes);
    object.define_native_function(realm, "setNamedItem"_utf16_fly_string, set_named_item, 1, default_attributes);
    object.define_native_function(realm, "setNamedItemNS"_utf16_fly_string, set_named_item_ns, 1, default_attributes);

'''+initialize_footer)
        named_map_footer='} // namespace Web::Bindings'
        assert named_map_source_text.count(named_map_footer)==1
        named_map_source_text=named_map_source_text.replace(named_map_footer,'''[[maybe_unused]] static JS::ThrowCompletionOr<DOM::NamedNodeMap*> impl_from(JS::VM& vm)
{
    auto value = vm.this_value();
    if (value.is_nullish())
        value = &vm.current_realm()->global_object();
    if (auto impl = value.as_if<DOM::NamedNodeMap>())
        return impl.ptr();
    return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "NamedNodeMap");
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::length_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::Value(static_cast<WebIDL::UnsignedLong>(impl->length()));
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::item)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "item");
    auto index = TRY(WebIDL::convert_to_int<WebIDL::UnsignedLong>(vm, vm.argument(0), WebIDL::EnforceRange::No, WebIDL::Clamp::No));
    auto* attribute = impl->item(index);
    if (!attribute)
        return JS::js_null();
    return &const_cast<DOM::Attr&>(*attribute);
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::get_named_item)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getNamedItem");
    auto name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto* attribute = impl->get_named_item(name);
    if (!attribute)
        return JS::js_null();
    return &const_cast<DOM::Attr&>(*attribute);
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::get_named_item_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "getNamedItemNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_null())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    auto* attribute = impl->get_named_item_ns(namespace_, local_name);
    if (!attribute)
        return JS::js_null();
    return &const_cast<DOM::Attr&>(*attribute);
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::remove_named_item)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "removeNamedItem");
    auto name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto* attribute = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->remove_named_item(name); }));
    return &const_cast<DOM::Attr&>(*attribute);
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::remove_named_item_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "removeNamedItemNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_null())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    auto* attribute = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->remove_named_item_ns(namespace_, local_name); }));
    return &const_cast<DOM::Attr&>(*attribute);
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::set_named_item)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "setNamedItem");
    auto attribute = vm.argument(0).as_if<DOM::Attr>();
    if (!attribute)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "Attr");
    auto replaced = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->set_named_item(*attribute); }));
    if (!replaced)
        return JS::js_null();
    return &*replaced;
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::set_named_item_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "setNamedItemNS");
    auto attribute = vm.argument(0).as_if<DOM::Attr>();
    if (!attribute)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "Attr");
    auto replaced = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->set_named_item_ns(*attribute); }));
    if (!replaced)
        return JS::js_null();
    return &*replaced;
}

'''+named_map_footer)
        named_map_adapted=STAGE/'NamedNodeMapBinding.cpp'
        named_map_adapted.write_text(named_map_source_text)
        named_map_command=json.loads((ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_NamedNodeMap.cpp.command.json').read_text())
        named_map_command[1:1]=['-I',str(STAGE)]
        if '-MF' in named_map_command:named_map_command[named_map_command.index('-MF')+1]=str(STAGE/'NamedNodeMapBinding.d')
        original_named_map_object=named_map_command[named_map_command.index('-o')+1]
        named_map_command[named_map_command.index('-c')+1]=str(named_map_adapted)
        named_map_command[named_map_command.index('-o')+1]=str(STAGE/'NamedNodeMapBinding.o')
        with (STAGE/'NamedNodeMapBinding.log').open('w') as out:subprocess.run(named_map_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[original_named_map_object]=str(STAGE/'NamedNodeMapBinding.o')
    if os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'):
        header=BASE/'generated/LibWeb/Bindings/Document.h';header_text=header.read_text()
        declaration='    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name);'
        assert header_text.count(declaration)==1 and 'JS_DECLARE_NATIVE_FUNCTION(get_elements_by_class_name);' not in header_text and 'JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name_ns);' not in header_text and 'JS_DECLARE_NATIVE_FUNCTION(get_elements_by_name);' not in header_text
        collection_properties=('applets','anchors','images','embeds','plugins','links','forms','scripts')
        getter_declarations=''.join(f'\n    JS_DECLARE_NATIVE_FUNCTION({name}_getter);' for name in collection_properties)
        assert all(f'JS_DECLARE_NATIVE_FUNCTION({name}_getter);' not in header_text for name in collection_properties)
        assert 'JS_DECLARE_NATIVE_FUNCTION(create_element_ns);' not in header_text
        header_text=header_text.replace(declaration,declaration+'\n    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_class_name);\n    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_tag_name_ns);\n    JS_DECLARE_NATIVE_FUNCTION(get_elements_by_name);\n    JS_DECLARE_NATIVE_FUNCTION(create_document_fragment);\n    JS_DECLARE_NATIVE_FUNCTION(create_comment);\n    JS_DECLARE_NATIVE_FUNCTION(create_attribute);\n    JS_DECLARE_NATIVE_FUNCTION(create_attribute_ns);\n    JS_DECLARE_NATIVE_FUNCTION(create_element_ns);'+getter_declarations)
        (STAGE/'LibWeb/Bindings/Document.h').write_text(header_text)
        source=(BASE/'generated/LibWeb/Bindings/Document.cpp').read_text()
        source=source.replace('#include <LibWeb/DOM/Document.h>','#include <LibWeb/DOM/Document.h>\n#include <LibWeb/DOM/Attr.h>\n#include <LibWeb/DOM/Comment.h>\n#include <LibWeb/DOM/DocumentFragment.h>\n#include <LibWeb/DOM/Element.h>')
        init='    object.define_native_function(realm, "getElementsByTagName"_utf16_fly_string, get_elements_by_tag_name, 1, default_attributes);'
        assert source.count(init)==1 and '"getElementsByClassName"_utf16_fly_string' not in source
        assert '"getElementsByTagNameNS"_utf16_fly_string' not in source and '"getElementsByName"_utf16_fly_string' not in source
        source=source.replace(init,init+'\n    object.define_native_function(realm, "getElementsByClassName"_utf16_fly_string, get_elements_by_class_name, 1, default_attributes);\n    object.define_native_function(realm, "getElementsByTagNameNS"_utf16_fly_string, get_elements_by_tag_name_ns, 2, default_attributes);\n    object.define_native_function(realm, "getElementsByName"_utf16_fly_string, get_elements_by_name, 1, default_attributes);\n    object.define_native_function(realm, "createDocumentFragment"_utf16_fly_string, create_document_fragment, 0, default_attributes);\n    object.define_native_function(realm, "createComment"_utf16_fly_string, create_comment, 1, default_attributes);\n    object.define_native_function(realm, "createAttribute"_utf16_fly_string, create_attribute, 1, default_attributes);\n    object.define_native_function(realm, "createAttributeNS"_utf16_fly_string, create_attribute_ns, 2, default_attributes);\n    object.define_native_function(realm, "createElementNS"_utf16_fly_string, create_element_ns, 2, default_attributes);')
        accessor_anchor='    object.define_direct_accessor("currentScript"_utf16_fly_string, native_current_script_getter, native_current_script_setter, default_attributes);'
        assert source.count(accessor_anchor)==1 and all(f'"{name}"_utf16_fly_string' not in source for name in collection_properties)
        accessor_registration=''.join(f'''\n    auto native_{name}_getter = JS::NativeFunction::create(realm, {name}_getter, 0, "{name}"_utf16_fly_string, &realm, "get"sv);
    GC::Ptr<JS::NativeFunction> native_{name}_setter;
    object.define_direct_accessor("{name}"_utf16_fly_string, native_{name}_getter, native_{name}_setter, default_attributes);
''' for name in collection_properties)
        source=source.replace(accessor_anchor,accessor_anchor+accessor_registration)
        footer='} // namespace Web::Bindings'
        assert source.count(footer)==1
        source=source.replace(footer,'''JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::get_elements_by_class_name)
{
    WebIDL::log_trace(vm, "DocumentPrototype::get_elements_by_class_name");
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getElementsByClassName");
    auto class_name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto retval = impl->get_elements_by_class_name(class_name);
    return &const_cast<DOM::HTMLCollection&>(*retval);
}

'''+footer)
        source=source.replace(footer,'''JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::create_document_fragment)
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

'''+footer)
        source=source.replace(footer,'''JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::create_attribute)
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

'''+footer)
        source=source.replace(footer,'''JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::create_element_ns)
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

'''+footer)
        source=source.replace(footer,'''JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::get_elements_by_tag_name_ns)
{
    WebIDL::log_trace(vm, "DocumentPrototype::get_elements_by_tag_name_ns");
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

'''+footer)
        source=source.replace(footer,'''JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::get_elements_by_name)
{
    WebIDL::log_trace(vm, "DocumentPrototype::get_elements_by_name");
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getElementsByName");
    auto name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto retval = impl->get_elements_by_name(name);
    return &const_cast<DOM::NodeList&>(*retval);
}

'''+footer)
        collection_getters=''.join(f'''JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::{name}_getter)
{{
    WebIDL::log_trace(vm, "DocumentPrototype::{name}_getter");
    auto* impl = TRY(impl_from(vm));
    auto retval = impl->{name}();
    return &const_cast<DOM::HTMLCollection&>(*retval);
}}

''' for name in collection_properties)
        source=source.replace(footer,collection_getters+footer)
        adapted=STAGE/'DocumentClassCollectionBinding.cpp';adapted.write_text(source)
        cmd=json.loads((BASE/'tag_binding_Document.command.json').read_text())
        cmd[1:1]=['-I',str(STAGE)]
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'DocumentClassCollectionBinding.d')
        cmd[cmd.index('-c')+1]=str(adapted);cmd[cmd.index('-o')+1]=str(STAGE/'DocumentClassCollectionBinding.o')
        with (STAGE/'DocumentClassCollectionBinding.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(BASE/'tag_binding_Document.o')]=str(STAGE/'DocumentClassCollectionBinding.o')
    if os.getenv('LADYBIRD_NODE_STRUCTURAL_CANDIDATE'):
        assert os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'Node structural bindings require the candidate DOM binding profile'
        node_header=BASE/'generated/LibWeb/Bindings/Node.h'
        node_header_text=node_header.read_text()
        node_anchor='    JS_DECLARE_NATIVE_FUNCTION(remove_child);'
        node_methods=('is_equal_node','is_same_node','get_root_node','normalize','compare_document_position','contains','lookup_prefix','lookup_namespace_uri','is_default_namespace','owner_document_getter','parent_element_getter','last_child_getter','previous_sibling_getter')
        if os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE'):
            node_methods+=('clone_node_binding',)
        for name in node_methods:
            assert f'JS_DECLARE_NATIVE_FUNCTION({name});' not in node_header_text
        assert node_header_text.count(node_anchor)==1
        node_header_text=node_header_text.replace(node_anchor,node_anchor+''.join(f'\n    JS_DECLARE_NATIVE_FUNCTION({name});' for name in node_methods))
        (STAGE/'LibWeb/Bindings').mkdir(parents=True,exist_ok=True)
        (STAGE/'LibWeb/Bindings/Node.h').write_text(node_header_text)
        node_source=BASE/'generated/LibWeb/Bindings/Node.cpp'
        node_source_text=node_source.read_text()
        node_dom_include='#include <LibWeb/DOM/Node.h>'
        assert node_source_text.count(node_dom_include)==1
        node_source_text=node_source_text.replace(node_dom_include,node_dom_include+'\n#include <LibWeb/DOM/Document.h>\n#include <LibWeb/DOM/Element.h>')
        node_init='    object.define_native_function(realm, "removeChild"_utf16_fly_string, remove_child, 1, default_attributes);'
        assert node_source_text.count(node_init)==1
        node_source_text=node_source_text.replace(node_init,node_init+'\n    object.define_native_function(realm, "isEqualNode"_utf16_fly_string, is_equal_node, 1, default_attributes);\n    object.define_native_function(realm, "isSameNode"_utf16_fly_string, is_same_node, 1, default_attributes);\n    object.define_native_function(realm, "getRootNode"_utf16_fly_string, get_root_node, 0, default_attributes);\n    object.define_native_function(realm, "normalize"_utf16_fly_string, normalize, 0, default_attributes);\n    object.define_native_function(realm, "compareDocumentPosition"_utf16_fly_string, compare_document_position, 1, default_attributes);\n    object.define_native_function(realm, "contains"_utf16_fly_string, contains, 1, default_attributes);\n    object.define_native_function(realm, "lookupPrefix"_utf16_fly_string, lookup_prefix, 1, default_attributes);\n    object.define_native_function(realm, "lookupNamespaceURI"_utf16_fly_string, lookup_namespace_uri, 1, default_attributes);\n    object.define_native_function(realm, "isDefaultNamespace"_utf16_fly_string, is_default_namespace, 1, default_attributes);\n    auto native_owner_document_getter = JS::NativeFunction::create(realm, owner_document_getter, 0, "ownerDocument"_utf16_fly_string, &realm, "get"sv);\n    object.define_direct_accessor("ownerDocument"_utf16_fly_string, native_owner_document_getter, nullptr, default_attributes);\n    auto native_parent_element_getter = JS::NativeFunction::create(realm, parent_element_getter, 0, "parentElement"_utf16_fly_string, &realm, "get"sv);\n    object.define_direct_accessor("parentElement"_utf16_fly_string, native_parent_element_getter, nullptr, default_attributes);\n    auto native_last_child_getter = JS::NativeFunction::create(realm, last_child_getter, 0, "lastChild"_utf16_fly_string, &realm, "get"sv);\n    object.define_direct_accessor("lastChild"_utf16_fly_string, native_last_child_getter, nullptr, default_attributes);\n    auto native_previous_sibling_getter = JS::NativeFunction::create(realm, previous_sibling_getter, 0, "previousSibling"_utf16_fly_string, &realm, "get"sv);\n    object.define_direct_accessor("previousSibling"_utf16_fly_string, native_previous_sibling_getter, nullptr, default_attributes);'+('\n    object.define_native_function(realm, "cloneNode"_utf16_fly_string, clone_node_binding, 1, default_attributes);' if os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE') else ''))
        node_footer='} // namespace Web::Bindings'
        assert node_source_text.count(node_footer)==1
        node_source_text=node_source_text.replace(node_footer,'''JS_DEFINE_NATIVE_FUNCTION(NodePrototype::is_equal_node)
{
    auto* impl = TRY(impl_from(vm));
    DOM::Node* other = nullptr;
    if (vm.argument_count() > 0 && !vm.argument(0).is_nullish())
        other = TRY(impl_from(vm, vm.argument(0)));
    return JS::Value(impl->is_equal_node(other));
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::is_same_node)
{
    auto* impl = TRY(impl_from(vm));
    DOM::Node* other = nullptr;
    if (vm.argument_count() > 0 && !vm.argument(0).is_nullish())
        other = TRY(impl_from(vm, vm.argument(0)));
    return JS::Value(impl->is_same_node(other));
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::get_root_node)
{
    auto* impl = TRY(impl_from(vm));
    Bindings::GetRootNodeOptions options;
    if (vm.argument_count() > 0)
        options = TRY(convert_to_idl_value_for_get_root_node_options(vm, vm.argument(0)));
    auto root = impl->get_root_node(options);
    return &*root;
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::normalize)
{
    auto* impl = TRY(impl_from(vm));
    TRY(throw_dom_exception_if_needed(vm, [&] { return impl->normalize(); }));
    return JS::js_undefined();
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::compare_document_position)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "compareDocumentPosition");
    DOM::Node* other = nullptr;
    if (!vm.argument(0).is_nullish())
        other = TRY(impl_from(vm, vm.argument(0)));
    return JS::Value(impl->compare_document_position(other));
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::contains)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "contains");
    if (vm.argument(0).is_nullish())
        return JS::Value(false);
    auto* other = TRY(impl_from(vm, vm.argument(0)));
    if (other == impl)
        return JS::Value(false);
    return JS::Value(impl->compare_document_position(other) & DOM::Node::DOCUMENT_POSITION_CONTAINED_BY);
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::lookup_prefix)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "lookupPrefix");
    Optional<String> namespace_;
    if (!vm.argument(0).is_nullish())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto result = impl->lookup_prefix(namespace_);
    if (!result.has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *result);
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::lookup_namespace_uri)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "lookupNamespaceURI");
    Optional<String> prefix;
    if (!vm.argument(0).is_nullish())
        prefix = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto result = impl->lookup_namespace_uri(prefix);
    if (!result.has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *result);
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::is_default_namespace)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "isDefaultNamespace");
    Optional<String> namespace_;
    if (!vm.argument(0).is_nullish())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    return JS::Value(impl->is_default_namespace(namespace_));
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::parent_element_getter)
{
    auto* impl = TRY(impl_from(vm));
    auto parent = impl->parent_element();
    if (!parent)
        return JS::js_null();
    return &*parent;
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::last_child_getter)
{
    auto* impl = TRY(impl_from(vm));
    auto child = impl->last_child();
    if (!child)
        return JS::js_null();
    return &*child;
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::previous_sibling_getter)
{
    auto* impl = TRY(impl_from(vm));
    auto sibling = impl->previous_sibling();
    if (!sibling)
        return JS::js_null();
    return &*sibling;
}

JS_DEFINE_NATIVE_FUNCTION(NodePrototype::owner_document_getter)
{
    auto* impl = TRY(impl_from(vm));
    auto document = impl->owner_document();
    if (!document)
        return JS::js_null();
    return &*document;
}

'''+('''JS_DEFINE_NATIVE_FUNCTION(NodePrototype::clone_node_binding)
{
    auto* impl = TRY(impl_from(vm));
    bool subtree = vm.argument_count() > 0 && vm.argument(0).to_boolean();
    auto clone = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->clone_node_binding(subtree); }));
    return &*clone;
}

''' if os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE') else '')+node_footer)
        node_adapted=STAGE/'NodeStructuralBinding.cpp'
        node_adapted.write_text(node_source_text)
        node_command=json.loads((ROOT/'build/ladybird-native-layout/objects/generated_LibWeb_Bindings_Node.cpp.command.json').read_text())
        node_command[1:1]=['-I',str(STAGE)]
        if '-MF' in node_command:node_command[node_command.index('-MF')+1]=str(STAGE/'NodeStructuralBinding.d')
        original_node_object=node_command[node_command.index('-o')+1]
        node_command[node_command.index('-c')+1]=str(node_adapted)
        node_command[node_command.index('-o')+1]=str(STAGE/'NodeStructuralBinding.o')
        with (STAGE/'NodeStructuralBinding.log').open('w') as out:subprocess.run(node_command,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[original_node_object]=str(STAGE/'NodeStructuralBinding.o')
    if os.getenv('LADYBIRD_HEAP_64M_CANDIDATE'):
        source=ROOT/'build/ladybird-native-vm/platform-vm.cpp'
        cmd=json.loads((ROOT/'build/ladybird-native-vm/support-objects/platform-vm.cpp.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'PlatformGC.d')
        (STAGE/'PlatformGC.cpp').write_text(gc_heap_profile.adapt_platform(source.read_text(),64))
        cmd[cmd.index('-c')+1]=str(STAGE/'PlatformGC.cpp');cmd[cmd.index('-o')+1]=str(STAGE/'PlatformGC.o')
        with (STAGE/'PlatformGC.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(ROOT/'build/ladybird-native-vm/support-objects/platform-vm.cpp.o')]=str(STAGE/'PlatformGC.o')
    if os.getenv('LADYBIRD_SEARCH_INPUT_CANDIDATE') or os.getenv('LADYBIRD_HIDDEN_INPUT_CANDIDATE') or os.getenv('LADYBIRD_CHECKBOX_CANDIDATE'):
        if os.getenv('LADYBIRD_CHECKBOX_CANDIDATE'):
            from checkbox_input_profile import adapt
        elif os.getenv('LADYBIRD_HIDDEN_INPUT_CANDIDATE'):
            from hidden_input_profile import adapt
        else:
            from search_input_profile import adapt
        selection=ROOT/'build/ladybird-native-selection';source=STAGE/'SearchHTMLInputElement.cpp';source.write_text(adapt((selection/'HTMLInputElement.cpp').read_text()))
        cmd=json.loads((selection/'HTMLInputElement.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'SearchHTMLInputElement.d')
        cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(STAGE/'SearchHTMLInputElement.o')
        with (STAGE/'SearchHTMLInputElement.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(selection/'HTMLInputElement.o')]=str(STAGE/'SearchHTMLInputElement.o')
    if os.getenv('LADYBIRD_CHECKBOX_CANDIDATE'):
        generated=ROOT/'build/ladybird-bindings-regeneration/generated';selection=ROOT/'build/ladybird-native-selection'
        binding=(generated/'LibWeb/Bindings/HTMLInputElement.cpp').read_text()
        assert all(('"'+name+'"_utf16_fly_string') in binding for name in ('checked','defaultChecked','indeterminate')), 'regenerate checkbox bindings first'
        cmd=json.loads((selection/'binding_HTMLInputElement.command.json').read_text());cmd[1:1]=['-I',str(generated)]
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'CheckboxBinding.d')
        cmd[cmd.index('-c')+1]=str(generated/'LibWeb/Bindings/HTMLInputElement.cpp');cmd[cmd.index('-o')+1]=str(STAGE/'CheckboxBinding.o')
        with (STAGE/'CheckboxBinding.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(selection/'binding_HTMLInputElement.o')]=str(STAGE/'CheckboxBinding.o')
    if os.getenv('LADYBIRD_LANGUAGE_CANDIDATE'):
        generated=ROOT/'build/ladybird-bindings-regeneration/generated';source=generated/'LibWeb/Bindings/Navigator.cpp'
        cmd=json.loads((BASE/'tag_binding_Navigator.command.json').read_text());cmd[1:1]=['-I',str(generated)]
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'LanguageNavigator.d')
        cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(STAGE/'LanguageNavigator.o')
        with (STAGE/'LanguageNavigator.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(BASE/'tag_binding_Navigator.o')]=str(STAGE/'LanguageNavigator.o')
    if os.getenv('LADYBIRD_SVG_NAMESPACE_CANDIDATE'):
        from svg_parser_profile import adapt_element_factory, adapt_namespaced_attribute_callback
        source=ROOT/'experiments/ladybird-native-sites/element_factory.cpp'
        text=adapt_element_factory(source.read_text())
        adapted=STAGE/'SVGElementFactory.cpp';adapted.write_text(text)
        cmd=json.loads((ROOT/'build/ladybird-native-sites/ElementFactory.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'SVGElementFactory.d')
        cmd[cmd.index('-c')+1]=str(adapted);cmd[cmd.index('-o')+1]=str(STAGE/'SVGElementFactory.o')
        with (STAGE/'SVGElementFactory.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(ROOT/'build/ladybird-native-sites/ElementFactory.o')]=str(STAGE/'SVGElementFactory.o')
        source=ROOT/'experiments/ladybird-native-sites/element.cpp'
        text=adapt_namespaced_attribute_callback(source.read_text())
        if os.getenv('LADYBIRD_FLEX_BLOCK_FALLBACK_CANDIDATE'):
            text=flex_as_block_fallback(text)
        if os.getenv('LADYBIRD_DISPLAY_DIAGNOSTIC_CANDIDATE'):
            text=display_failure_diagnostic(text)
        adapted=STAGE/'SVGElement.cpp';adapted.write_text(text)
        cmd=json.loads((ROOT/'build/ladybird-native-sites/DOMElement.command.json').read_text())
        if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/'SVGElement.d')
        cmd[cmd.index('-c')+1]=str(adapted);cmd[cmd.index('-o')+1]=str(STAGE/'SVGElement.o')
        with (STAGE/'SVGElement.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(ROOT/'build/ladybird-native-selection/DOMElement.o')]=str(STAGE/'SVGElement.o')
    if os.getenv('LADYBIRD_ELEMENT_REGISTRY_CANDIDATE'):
        source=ROOT/'experiments/ladybird-native-sites/element_factory.cpp'
        command=json.loads((ROOT/'build/ladybird-native-sites/ElementFactory.command.json').read_text())
        if '-MF' in command:command[command.index('-MF')+1]=str(STAGE/'NativeRegistryElementFactory.d')
        command[command.index('-c')+1]=str(source);command[command.index('-o')+1]=str(STAGE/'NativeRegistryElementFactory.o')
        with (STAGE/'NativeRegistryElementFactory.log').open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
        replacements[str(ROOT/'build/ladybird-native-sites/ElementFactory.o')]=str(STAGE/'NativeRegistryElementFactory.o')
    if os.getenv('LADYBIRD_DISPLAY_LIST_CANDIDATE'):replacements[str(ROOT/'build/ladybird-native-layout/objects/profile_NativeViewportResources.cpp.o')]=str(STAGE/'NativeViewportResources.o')
    if os.getenv('LADYBIRD_DISPLAY_LIST_CANDIDATE'):replacements[str(ROOT/'build/ladybird-native-layout/objects/profile_NativeGfxLifetimes.cpp.o')]=str(STAGE/'NativeGfxLifetimes.o')
    if os.getenv('LADYBIRD_CSS_RULE_CANDIDATE'):replacements[str(ROOT/'build/ladybird-native-selection/NativeCSS.o')]=str(STAGE/'NativeCSS.o')
    old=str(ROOT/'build/ladybird-native-selection/rust-target/aarch64-nexatrode/release/liblibjs_rust.a')
    assert all(link.count(p)==1 for p in [old,*replacements])
    replacements[old]=str(archive)
    link=[replacements.get(x,x) for x in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
    link+=path_objects
    if os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE') and not os.getenv('LADYBIRD_NODE_CLONE_SKIP_XML_PARSER_CANDIDATE'):
        from libxml_build_probe import STAGE as xml_build
        link.append(str(xml_build/'libxml2.a'))
    elif os.getenv('LADYBIRD_INNER_HTML_CANDIDATE'):
        link.append(str(ROOT/'build/ladybird-libxml-native-probe/libxml2.a'))
    (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
    with (STAGE/'link.log').open('w') as out:subprocess.run(link,check=True,stdout=out,stderr=subprocess.STDOUT)
    for elf in BASE.glob('*.elf'):
        if elf.name!='libweb_probe.elf' and not (elf.name=='https-worker.elf' and os.getenv('LADYBIRD_UA_CANDIDATE')):shutil.copyfile(elf,STAGE/elf.name)
    if os.getenv('LADYBIRD_UA_CANDIDATE'):
        assert b'Ladybird-NexatrodeOS/0.1' in (STAGE/'https-worker.elf').read_bytes(), 'build the updated isolated HTTPS worker first'
    (STAGE/'input.system').write_text(browser_system())
    if os.getenv('LADYBIRD_HEAP_64M_CANDIDATE'):
        system=gc_heap_profile.adapt_system((STAGE/'input.system').read_text(),64)
        (STAGE/'input.system').write_text(system)
    manifest=json.loads((ROOT/'build/ladybird-native-fragments/build.json').read_text())
    sdk=next(Path(p).parent.parent for p in manifest['inputs'] if p.endswith('/bin/microkit'))
    cmd=[str(sdk/'bin/microkit'),str(STAGE/'input.system'),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/'loader.img'),'-r',str(STAGE/'report.txt')]
    with (STAGE/'compose.log').open('w') as out:subprocess.run(cmd,env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=out,stderr=subprocess.STDOUT,check=True)
    heap_mib=64 if os.getenv('LADYBIRD_HEAP_64M_CANDIDATE') else 32
    profiles={'heap_mib':heap_mib,'html_nodes':node_limit_target() if os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE') else 512,'top_level_html_bytes':1048576,'css_rules':css_rule_target(),'stylesheet_response_bytes':524288 if os.getenv('LADYBIRD_LARGE_CSS_CANDIDATE') else 16384,'script_response_bytes':65536 if os.getenv('LADYBIRD_LARGE_SCRIPT_CANDIDATE') else 16384,'dom_global_constructors':bool(os.getenv('LADYBIRD_LARGE_SCRIPT_CANDIDATE')),'url_search_params':bool(os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE')),'document_body_binding':bool(os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE')),'svg_namespace_dom':bool(os.getenv('LADYBIRD_SVG_NAMESPACE_CANDIDATE')),'svg_image_decode':bool(os.getenv('LADYBIRD_SVG_IMAGE_CANDIDATE')),'svg_path_raster':bool(os.getenv('LADYBIRD_SVG_IMAGE_CANDIDATE')),'svg_raster_max_edge':128 if os.getenv('LADYBIRD_SVG_IMAGE_CANDIDATE') else 0,'svg_shapes_max':32 if os.getenv('LADYBIRD_SVG_IMAGE_CANDIDATE') else 0,'recover_unsupported_pseudo_class':bool(os.getenv('LADYBIRD_SELECTOR_RECOVERY_CANDIDATE')),'last_resort_font':bool(os.getenv('LADYBIRD_FONT_FALLBACK_CANDIDATE')),'link_hit_boxes':link_hit_limit_target(),'dom_class_list':bool(os.getenv('LADYBIRD_DOM_CLASSLIST_CANDIDATE')),'element_matches_closest':bool(os.getenv('LADYBIRD_ELEMENT_SELECTOR_CANDIDATE')),'class_collections':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'element_tag_collections':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'namespace_tag_collections':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'document_name_collection':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'document_collection_properties':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'html_embed_element':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'element_attribute_names':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'element_attribute_introspection':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'named_node_map':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'attr_dom_metadata':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'document_attribute_factories':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'document_node_factories':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'document_element_namespace':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'element_namespace_metadata':bool(os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE')),'node_structural_methods':bool(os.getenv('LADYBIRD_NODE_STRUCTURAL_CANDIDATE')),'node_relationship_properties':bool(os.getenv('LADYBIRD_NODE_STRUCTURAL_CANDIDATE')),'node_clone':bool(os.getenv('LADYBIRD_NODE_CLONE_CANDIDATE')),'character_data_mutation_methods':bool(os.getenv('LADYBIRD_CHARACTER_DATA_METHODS_CANDIDATE')),'text_mutation_methods':bool(os.getenv('LADYBIRD_TEXT_METHODS_CANDIDATE')),'default_registry_element_factory':bool(os.getenv('LADYBIRD_ELEMENT_REGISTRY_CANDIDATE')),'flex_as_block_fallback':bool(os.getenv('LADYBIRD_FLEX_BLOCK_FALLBACK_CANDIDATE'))}
    profiles['mutation_observer']=bool(os.getenv('LADYBIRD_MUTATION_OBSERVER_CANDIDATE'))
    profiles['element_inner_html']=bool(os.getenv('LADYBIRD_INNER_HTML_CANDIDATE'))
    profiles['element_outer_html']=bool(os.getenv('LADYBIRD_OUTER_HTML_CANDIDATE'))
    (STAGE/'candidate-build.json').write_text(json.dumps({'archive':sha(archive),'elf':sha(STAGE/'libweb_probe.elf'),'loader':sha(STAGE/'loader.img'),'profiles':profiles,'shipping_profile_changed':False},indent=2)+'\n')
    print('PASS candidate linked and composed')
if __name__=='__main__':main()
