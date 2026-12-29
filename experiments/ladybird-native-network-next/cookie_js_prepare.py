#!/usr/bin/env python3
"""Build an isolated browser candidate with document.cookie only, no HTTP cookies."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import network
from adjacent_dom_profile import html_only_parse_fragment
from csp_report_profile import broker_report_profile, https_report_profile
from csp_response_policy_profile import install_response_policy_profile
from csp_violation_profile import native_csp_report_profile
from csp_mime_adapter import patch_or_accept_upstream_mime

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASE = ROOT / 'build/ladybird-tokenizer-candidate'
STAGE = Path(os.getenv('LADYBIRD_COOKIE_JS_STAGE', ROOT / 'build/ladybird-cookie-js')).resolve()
INVENTORY = BASE / 'cookie-inventory'

def guard_mobile_present_probe_for_desktop(source):
    marker = ' VERIFY(paint_reject_invalid());printf("PAINT|CHECK|five-invalid-frame-requests-rejected\\n");'
    guarded = '\n'.join(('#ifndef LADYBIRD_DESKTOP_WINDOW', marker, '#endif'))
    if guarded in source:
        return source
    if source.count(marker) != 1:
        raise AssertionError('expected one mobile present-channel validation probe')
    return source.replace(marker, guarded)
FETCH_CORE_SOURCES = (
    ('FetchCoreController', 'Fetch/Infrastructure/FetchController.cpp'),
    ('FetchCoreParams', 'Fetch/Infrastructure/FetchParams.cpp'),
    ('FetchCoreRecord', 'Fetch/Infrastructure/FetchRecord.cpp'),
    ('FetchCoreTiming', 'Fetch/Infrastructure/FetchTimingInfo.cpp'),
    ('FetchCoreHTTP', 'Fetch/Infrastructure/HTTP.cpp'),
    ('FetchCoreBodies', 'Fetch/Infrastructure/HTTP/Bodies.cpp'),
    ('FetchCoreCORS', 'Fetch/Infrastructure/HTTP/CORS.cpp'),
    ('FetchCoreMIME', 'Fetch/Infrastructure/HTTP/MIME.cpp'),
    ('FetchCoreResponses', 'Fetch/Infrastructure/HTTP/Responses.cpp'),
    ('FetchCoreStatuses', 'Fetch/Infrastructure/HTTP/Statuses.cpp'),
    ('FetchCoreMIMEBlocking', 'Fetch/Infrastructure/MimeTypeBlocking.cpp'),
    ('FetchCorePartitionKey', 'Fetch/Infrastructure/NetworkPartitionKey.cpp'),
    ('FetchCoreNoSniff', 'Fetch/Infrastructure/NoSniffBlocking.cpp'),
    ('FetchCorePortBlocking', 'Fetch/Infrastructure/PortBlocking.cpp'),
    ('FetchCoreTask', 'Fetch/Infrastructure/Task.cpp'),
    ('FetchCoreChecks', 'Fetch/Fetching/Checks.cpp'),
    ('FetchCorePendingResponse', 'Fetch/Fetching/PendingResponse.cpp'),
    ('FetchCoreReceiver', 'Fetch/Fetching/FetchedDataReceiver.cpp'),
)
FETCH_STREAM_SOURCES = (
    ('FetchStreamReadable', 'LibWeb/Streams/ReadableStream.cpp'),
    ('FetchStreamReadableOperations', 'LibWeb/Streams/ReadableStreamOperations.cpp'),
    ('FetchStreamReadableTee', 'LibWeb/Streams/ReadableStreamTee.cpp'),
    ('FetchStreamReadablePipe', 'LibWeb/Streams/ReadableStreamPipeTo.cpp'),
    ('FetchStreamReader', 'LibWeb/Streams/ReadableStreamDefaultReader.cpp'),
    ('FetchStreamGenericReader', 'LibWeb/Streams/ReadableStreamGenericReader.cpp'),
    ('FetchStreamByteController', 'LibWeb/Streams/ReadableByteStreamController.cpp'),
    ('FetchStreamDefaultController', 'LibWeb/Streams/ReadableStreamDefaultController.cpp'),
    ('FetchStreamTransform', 'LibWeb/Streams/TransformStream.cpp'),
    ('FetchStreamTransformOperations', 'LibWeb/Streams/TransformStreamOperations.cpp'),
    ('FetchStreamTransformController', 'LibWeb/Streams/TransformStreamDefaultController.cpp'),
    ('FetchStreamAbstractOperations', 'LibWeb/Streams/AbstractOperations.cpp'),
    ('FetchHTTPHeader', 'LibHTTP/Header.cpp'),
    ('FetchHTTPMethod', 'LibHTTP/Method.cpp'),
    ('FetchMixedContent', 'LibWeb/MixedContent/AbstractOperations.cpp'),
    ('FetchReferrerPolicy', 'LibWeb/ReferrerPolicy/AbstractOperations.cpp'),
    ('FetchSecureContexts', 'LibWeb/SecureContexts/AbstractOperations.cpp'),
)
FETCH_WRITABLE_STREAM_SOURCES = (
    ('FetchStreamWritable', 'LibWeb/Streams/WritableStream.cpp'),
    ('FetchStreamWritableOperations', 'LibWeb/Streams/WritableStreamOperations.cpp'),
    ('FetchStreamWritableController', 'LibWeb/Streams/WritableStreamDefaultController.cpp'),
    ('FetchStreamWritableWriter', 'LibWeb/Streams/WritableStreamDefaultWriter.cpp'),
    ('FetchStreamBYOBReader', 'LibWeb/Streams/ReadableStreamBYOBReader.cpp'),
    ('FetchStreamBYOBRequest', 'LibWeb/Streams/ReadableStreamBYOBRequest.cpp'),
)
FETCH_PLATFORM_WEB_SOURCES = (
    ('FetchAbortSignal', 'LibWeb/DOM/AbortSignal.cpp'),
    ('FetchWebIDLBuffers', 'LibWeb/WebIDL/Buffers.cpp'),
    ('FetchReferrerPolicyValues', 'LibWeb/ReferrerPolicy/ReferrerPolicy.cpp'),
    ('FetchSRI', 'LibWeb/SRI/SRI.cpp'),
    ('FetchMemoryCache', 'LibHTTP/Cache/MemoryCache.cpp'),
    ('FetchStructuredSerialize', 'LibWeb/HTML/StructuredSerialize.cpp'),
    ('FetchMessagePort', 'LibWeb/HTML/MessagePort.cpp'),
    ('FetchMessageEvent', 'LibWeb/HTML/MessageEvent.cpp'),
)
ADJACENT_DEP_SOURCES = (
    ('AdjacentCSPNames', 'LibWeb/ContentSecurityPolicy/Directives/Names.cpp'),
    ('AdjacentCSPPolicy', 'LibWeb/ContentSecurityPolicy/Policy.cpp'),
    ('AdjacentCSPFactory', 'LibWeb/ContentSecurityPolicy/Directives/DirectiveFactory.cpp'),
    ('AdjacentCSPViolation', 'LibWeb/ContentSecurityPolicy/Violation.cpp'),
    ('AdjacentWorker', 'LibWeb/HTML/WorkerGlobalScope.cpp'),
    ('AdjacentInjectionSink', 'LibWeb/TrustedTypes/InjectionSink.cpp'),
    ('AdjacentTrustedFactory', 'LibWeb/TrustedTypes/TrustedTypePolicyFactory.cpp'),
    ('AdjacentTrustedScript', 'LibWeb/TrustedTypes/TrustedScript.cpp'),
    ('AdjacentTrustedScriptURL', 'LibWeb/TrustedTypes/TrustedScriptURL.cpp'),
    ('AdjacentXMLBuilder', 'LibWeb/XML/XMLDocumentBuilder.cpp'),
    ('AdjacentXMLParser', 'LibXML/Parser/Parser.cpp'),
    ('AdjacentSVGNames', 'LibWeb/SVG/TagNames.cpp'),
)
ADJACENT_BINDING_TYPES = ('CDATASection','ProcessingInstruction','TrustedHTML','TrustedScript','TrustedScriptURL','TrustedTypePolicyFactory','SecurityPolicyViolationEvent')
ADJACENT_SECURITY_BINDING_TYPES = ('TrustedHTML','TrustedScript','TrustedScriptURL','TrustedTypePolicyFactory','SecurityPolicyViolationEvent')
ADJACENT_SECURITY_SOURCES = (
    ('AdjacentCSPNames', 'ContentSecurityPolicy/Directives/Names.cpp'),
    ('AdjacentCSPPolicy', 'ContentSecurityPolicy/Policy.cpp'),
    ('AdjacentCSPFactory', 'ContentSecurityPolicy/Directives/DirectiveFactory.cpp'),
    ('AdjacentCSPViolation', 'ContentSecurityPolicy/Violation.cpp'),
    ('AdjacentWorker', 'HTML/WorkerGlobalScope.cpp'),
    ('AdjacentInjectionSink', 'TrustedTypes/InjectionSink.cpp'),
    ('AdjacentTrustedFactory', 'TrustedTypes/TrustedTypePolicyFactory.cpp'),
    ('AdjacentTrustedScript', 'TrustedTypes/TrustedScript.cpp'),
    ('AdjacentTrustedScriptURL', 'TrustedTypes/TrustedScriptURL.cpp'),
    ('AdjacentSVGNames', 'SVG/TagNames.cpp'),
)
ADJACENT_FETCH_SOURCES = (
    ('AdjacentFetchURL','Fetch/Infrastructure/URL.cpp'),
    ('AdjacentInfraJSON','Infra/JSON.cpp'),
    ('AdjacentViolationEvent','ContentSecurityPolicy/SecurityPolicyViolationEvent.cpp'),
    ('AdjacentFetchRequest','Fetch/Infrastructure/HTTP/Requests.cpp'),
    ('AdjacentFetchAlgorithms','Fetch/Infrastructure/FetchAlgorithms.cpp'),
    ('AdjacentFetching','Fetch/Fetching/Fetching.cpp'),
    ('AdjacentSVGScript','SVG/SVGScriptElement.cpp'),
    ('AdjacentSVGAttributes','SVG/AttributeNames.cpp'),
    ('AdjacentSVGAnimatedString','SVG/SVGAnimatedString.cpp'),
    ('AdjacentCSPBlocking','ContentSecurityPolicy/BlockingAlgorithms.cpp'),
    ('AdjacentCSPDirectiveOperations','ContentSecurityPolicy/Directives/DirectiveOperations.cpp'),
    ('AdjacentCSPKeywords','ContentSecurityPolicy/Directives/KeywordSources.cpp'),
)


def build_browser_storage_vault(storage_disposable, sdk):
    """Build the disposable browser vault from this checkout's Rust sources."""
    rust_target = ROOT / 'build/ladybird-browser-storage-cargo'
    sdk_include = sdk / 'board/qemu_virt_aarch64_el1/smp-debug/include'
    if not (storage_disposable / 'blk_client_vault.data').is_file():
        raise RuntimeError('marked disposable browser fixture is missing blk_client_vault.data')
    if not sdk_include.is_dir():
        raise RuntimeError(f'Microkit target headers are missing: {sdk_include}')

    features = ['development-crypto', 'storage-test', 'utm-browser-storage']
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_FAILURE_TEST'):
        features.append('utm-browser-storage-failure-test')
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_COW_INTERRUPTION_PHASE'):
        features.append('utm-browser-storage-interruption-test')
    command = [
        'cargo', 'build', '--locked', '--release', '--target', 'aarch64-sel4-microkit',
        '--target-dir', str(rust_target), '--features', ','.join(features),
        '--bin', 'rust_vault_disk',
    ]
    environment = dict(os.environ, SEL4_INCLUDE_DIRS=str(sdk_include))
    subprocess.run(command, cwd=ROOT / 'rust', check=True, env=environment)

    raw_elf = rust_target / 'aarch64-sel4-microkit/release/rust_vault_disk.elf'
    llvm_objcopy = shutil.which('llvm-objcopy') or '/opt/homebrew/opt/llvm/bin/llvm-objcopy'
    if not Path(llvm_objcopy).is_file():
        raise RuntimeError('llvm-objcopy is required to configure the disposable block client')
    configured_elf = STAGE / 'rust_vault_disk.elf'
    subprocess.run([
        llvm_objcopy, '--update-section',
        f'.blk_client_config={storage_disposable / "blk_client_vault.data"}',
        str(raw_elf), str(configured_elf),
    ], check=True)
    (STAGE / 'browser-storage-build.json').write_text(json.dumps({
        'profile': 'disposable-encrypted-browser-storage',
        'features': features,
        'target': 'aarch64-sel4-microkit',
        'board': 'qemu_virt_aarch64_el1',
        'configuration': 'smp-debug',
        'key': 'storage-test-only',
    }, indent=2) + '\n')


def build_browser_storage_desktop_frontend(link):
    """Link isolated encrypted-storage desktop and phone frontends."""
    define = '-DLADYBIRD_DESKTOP_WINDOW'
    from storage_desktop_link import (
        desktop_storage_compile_command,
        desktop_storage_link_command,
    )
    compile_templates = {
        'WindowHost': ROOT / 'build/ladybird-native-sites/WindowHost.command.json',
        'painter': ROOT / 'build/ladybird-native-network-next/painter.command.json',
    }
    for name, template_path, output in (
        ('WindowHost', compile_templates['WindowHost'], 'DesktopWindowHost.o'),
        ('painter', compile_templates['painter'], 'DesktopPainter.o'),
    ):
        template = json.loads(template_path.read_text())
        command = desktop_storage_compile_command(
            template, STAGE, STAGE / f'{name}.cpp', output)
        with (STAGE / f'{output}.log').open('w') as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)

    raster_inputs = [argument for argument in link if Path(argument).name == 'raster.o']
    if len(raster_inputs) != 1:
        raise RuntimeError(f'expected one base raster object, found {raster_inputs}')
    native_sites = ROOT / 'experiments/ladybird-native-sites'
    image_support = ROOT / 'experiments/ladybird-native-images'
    board = Path(link[link.index('-L') + 1]).parent
    raster_command = [
        '/opt/homebrew/opt/llvm/bin/clang', define,
        '--target=aarch64-none-elf', '-mcpu=cortex-a53', '-O2', '-g',
        '-ffreestanding', '-fno-stack-protector', '-ffunction-sections',
        '-fdata-sections', '-I', str(image_support),
        '-I', str(ROOT / 'experiments/ladybird-native-controls'), '-I', str(STAGE),
        '-I', str(ROOT / 'build/ladybird-native-paint'), '-I', str(board / 'include'),
        '-I', str(ROOT / 'build/netsurf-native/sysroot/include'), '-c',
        str(native_sites / 'raster.c'), '-o', str(STAGE / 'DesktopRaster.o'),
    ]
    with (STAGE / 'DesktopRaster.o.log').open('w') as log:
        subprocess.run(raster_command, check=True, stdout=log, stderr=subprocess.STDOUT)

    desktop_link = desktop_storage_link_command(link, STAGE, raster_inputs[0])
    (STAGE / 'desktop-link-command.json').write_text(json.dumps(desktop_link, indent=2) + '\n')
    with (STAGE / 'desktop-link.log').open('w') as log:
        subprocess.run(desktop_link, check=True, stdout=log, stderr=subprocess.STDOUT)

    # The phone uses channel 4 for HTTPS already. Compile its storage IPC shim
    # for channel 5, then give it the existing mobile surface/input adapters.
    fragment_manifest = json.loads((ROOT/'build/ladybird-native-fragments/build.json').read_text())
    sdk = next(Path(p).parent.parent for p in fragment_manifest['inputs'] if p.endswith('/bin/microkit'))
    c_compiler = Path(json.loads((ROOT/'build/ladybird-native-page/runtime-objects/HeadlessClient.command.json').read_text())[0]).with_name('clang')
    mobile_ipc = [str(c_compiler), '-DBROWSER_VAULT_CHANNEL=5', '-target', 'aarch64-none-elf',
        '-std=gnu11', '-ffreestanding', '-I', str(sdk/'board/qemu_virt_aarch64_el1/smp-debug/include'),
        '-c', str(HERE/'browser_storage_ipc.c'), '-o', str(STAGE/'MobileBrowserStorageIPC.o')]
    with (STAGE/'MobileBrowserStorageIPC.o.log').open('w') as log:
        subprocess.run(mobile_ipc, check=True, stdout=log, stderr=subprocess.STDOUT)

    mobile_define = '-DLADYBIRD_MOBILE_WINDOW'
    mobile_painter_source = (ROOT/'experiments/ladybird-native-sites/painter.cpp').read_text()
    mobile_demo = 'void demo(Web::DOM::Document& doc,Web::Page&){'
    mobile_ready = 'NativeWindow::install_jobs(doc.vm());active_document=&doc;enabled=true;load_page(0,false);printf("BROWSER|READY|interactive-local-forms\\n");'
    if mobile_painter_source.count(mobile_demo) != 1 or mobile_painter_source.count(mobile_ready) != 1:
        raise RuntimeError('native mobile painter storage probe insertion points changed')
    storage_probe = '''
static bool evaluate_mobile_storage_probe(Web::DOM::Document& doc,StringView source){
 Web::HTML::TemporaryExecutionContext context{doc.realm(),Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes};
 auto parsed=JS::Script::parse(source,doc.realm(),"mobile-encrypted-storage-probe"sv);VERIFY(!parsed.is_error());auto record=parsed.release_value();
 TemporaryChange script_context{Web::HTML::relevant_settings_object(doc).realm_execution_context().script_or_module,JS::ScriptOrModule{record}};
 auto value=doc.vm().run(*record);if(value.is_error()){auto error=value.error().value();auto& object=error.as_object();auto name=object.get_without_side_effects(doc.vm().names.name).to_string_without_side_effects().to_byte_string();auto message=object.get_without_side_effects(doc.vm().names.message).to_string_without_side_effects().to_byte_string();printf("BROWSER_STORAGE|JS-ERROR|%.*s:%.*s\\n",int(min(name.length(),size_t(48))),name.characters(),int(min(message.length(),size_t(160))),message.characters());return false;}return value.release_value().to_boolean();
}
'''
    mobile_painter_source = mobile_painter_source.replace(mobile_demo, storage_probe + mobile_demo)
    mobile_probe = '''
 auto storage_url=URL::Parser::basic_parse("https://storage.nexatrode.test/reboot-probe"sv);VERIFY(storage_url.has_value());
 install_https("<!doctype html><html><head><title>Encrypted storage check</title></head><body><h1>Browser storage check</h1></body></html>"sv,*storage_url);
 bool primary_origin=evaluate_mobile_storage_probe(*active_document,"window.origin === 'https://storage.nexatrode.test'"sv);
 bool api_ok=evaluate_mobile_storage_probe(*active_document,"typeof window.localStorage === 'object' && typeof window.localStorage.getItem === 'function'"sv);
 bool had_primary=primary_origin&&api_ok&&evaluate_mobile_storage_probe(*active_document,"window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted'"sv);
 bool primary_written=had_primary||(primary_origin&&api_ok&&evaluate_mobile_storage_probe(*active_document,"(() => { window.localStorage.setItem('reboot-probe','browser-vault-persisted'); return window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted'; })()"sv));
 bool quota_atomic=primary_written&&evaluate_mobile_storage_probe(*active_document,"(() => { try { window.localStorage.setItem('quota-probe','x'.repeat(262144)); return false; } catch(e) { return e.name === 'QuotaExceededError' && window.localStorage.getItem('quota-probe') === null && window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted'; } })()"sv);
 bool had_cookie=evaluate_mobile_storage_probe(*active_document,"document.cookie.includes('nxpersist=one')"sv);
 bool cookie_written=had_cookie||evaluate_mobile_storage_probe(*active_document,"(() => { document.cookie='nxpersist=one; Path=/; Max-Age=86400; Secure'; document.cookie='nxsession=one; Path=/; Secure'; return document.cookie.includes('nxpersist=one') && document.cookie.includes('nxsession=one'); })()"sv);
 auto other_url=URL::Parser::basic_parse("https://other.storage.nexatrode.test/reboot-probe"sv);VERIFY(other_url.has_value());
 install_https("<!doctype html><html><head><title>Origin isolation check</title></head><body><h1>Origin isolation check</h1></body></html>"sv,*other_url);
 bool isolated=evaluate_mobile_storage_probe(*active_document,had_primary?"window.localStorage.getItem('reboot-probe') === 'other-origin-value'"sv:"window.localStorage.getItem('reboot-probe') === null"sv);
 bool cookies_isolated=evaluate_mobile_storage_probe(*active_document,"!document.cookie.includes('nxpersist=') && !document.cookie.includes('nxsession=')"sv);
 bool other_written=had_primary||(isolated&&evaluate_mobile_storage_probe(*active_document,"(() => { window.localStorage.setItem('reboot-probe','other-origin-value'); return window.localStorage.getItem('reboot-probe') === 'other-origin-value'; })()"sv));
 auto primary_url=URL::Parser::basic_parse("https://storage.nexatrode.test/reboot-probe"sv);VERIFY(primary_url.has_value());
 install_https("<!doctype html><html><head><title>Encrypted storage check</title></head><body><h1>Browser storage check</h1></body></html>"sv,*primary_url);
 bool restored=evaluate_mobile_storage_probe(*active_document,"window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted' && document.cookie.includes('nxpersist=one')"sv);
 bool session_ok=had_cookie?!evaluate_mobile_storage_probe(*active_document,"document.cookie.includes('nxsession=')"sv):evaluate_mobile_storage_probe(*active_document,"document.cookie.includes('nxsession=one')"sv);
 if(primary_written&&quota_atomic&&cookie_written&&isolated&&cookies_isolated&&other_written&&restored&&session_ok){
  printf("BROWSER_STORAGE|JS-ISOLATED|localStorage\\nBROWSER_STORAGE|JS-QUOTA-ATOMIC\\nBROWSER_STORAGE|JS-COOKIE-ISOLATED|origin\\n");
  printf(had_primary?"BROWSER_STORAGE|JS-RECOVERED|localStorage\\n":"BROWSER_STORAGE|JS-STORED|localStorage\\n");
  printf(had_cookie?"BROWSER_STORAGE|JS-COOKIE-RECOVERED\\n":"BROWSER_STORAGE|JS-COOKIE-STORED\\n");
  if(had_cookie) printf("BROWSER_STORAGE|JS-SESSION-EVICTED\\n");
 }else printf("BROWSER_STORAGE|JS-FAIL|origin-or-persistence\\n");
 printf("BROWSER|READY|interactive-local-forms\\n");'''
    mobile_painter_source = mobile_painter_source.replace(mobile_ready, 'NativeWindow::install_jobs(doc.vm());active_document=&doc;enabled=true;' + mobile_probe)
    (STAGE/'MobileStoragePainter.cpp').write_text(mobile_painter_source)
    mobile_painter_template = ROOT/'build/ladybird-native-sites/mobile-painter-command.json'
    for name, template_path, output in (
        ('WindowHost', ROOT/'build/ladybird-native-sites/WindowHost.command.json', 'MobileStorageWindowHost.o'),
        # The native-sites mobile painter owns the keyboard, resize, and input
        # callbacks used by mobile_raster.o.  The older network-next painter
        # is desktop-only and leaves those symbols unresolved.
        ('painter', mobile_painter_template, 'MobileStoragePainter.o'),
    ):
        command = list(json.loads(template_path.read_text()))
        if command.count('-c') != 1 or command.count('-o') != 1:
            raise RuntimeError(f'{name} mobile compile template needs one source and output')
        source_path = STAGE/'MobileStoragePainter.cpp' if name == 'painter' else STAGE/'WindowHost.cpp'
        command[command.index('-c') + 1] = str(source_path)
        command[command.index('-o') + 1] = str(STAGE/output)
        if mobile_define not in command:
            command.insert(1, mobile_define)
        with (STAGE/(output+'.log')).open('w') as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)

    # Build the phone image from the current native-sites link graph.  The
    # tokenizer candidate's old link snapshot has different painter/runtime
    # objects and was the source of the unresolved mobile callback symbols.
    mobile_link = json.loads((ROOT/'build/ladybird-native-sites/mobile-link-command.json').read_text())
    mobile_painter_object = str(ROOT/'build/ladybird-native-sites/mobile_painter.o')
    mobile_window_object = str(ROOT/'build/ladybird-native-sites/WindowHost.o')
    # Keep the mobile Window implementation from its existing reduced profile,
    # replacing only the two storage accessors with upstream algorithms. Linking
    # NavigatorWindowStorage.o here also imports Location/Navigator constructors,
    # which the focused mobile graph intentionally does not provide.
    sys.path.insert(0, str(ROOT/'experiments/ladybird-native-layout'))
    from adapt import function as extract_cpp_function
    mobile_window_profile = (ROOT/'build/ladybird-native-images/profile/Window.cpp').read_text()
    upstream_window_profile = (ROOT/'build/ladybird-native-layout/source/Libraries/LibWeb/HTML/Window.cpp').read_text()
    for signature in (
        'WebIDL::ExceptionOr<GC::Ref<Storage>> Window::local_storage()',
        'WebIDL::ExceptionOr<GC::Ref<Storage>> Window::session_storage()',
    ):
        stub = signature + '\n{\nprintf("WINDOW|DENY|unprovided-window-service\\n");VERIFY_NOT_REACHED();\n}'
        if mobile_window_profile.count(stub) != 1:
            raise RuntimeError(f'mobile Window storage stub changed: {signature}')
        mobile_window_profile = mobile_window_profile.replace(
            stub, extract_cpp_function(upstream_window_profile, signature))
    active_windows_stub = 'void Window::for_each_active(Function<IterationDecision(Window&)> callback)\n{\nprintf("WINDOW|DENY|unprovided-window-service\\n");VERIFY_NOT_REACHED();\n}'
    if mobile_window_profile.count(active_windows_stub) != 1:
        raise RuntimeError('mobile Window active-window iteration stub changed')
    mobile_window_profile = mobile_window_profile.replace(
        active_windows_stub, extract_cpp_function(upstream_window_profile, 'void Window::for_each_active('))
    mobile_window_source = STAGE/'MobileStorageWindow.cpp'
    mobile_window_source.write_text(mobile_window_profile)
    mobile_window_command = list(json.loads((ROOT/'build/ladybird-native-images/Window.command.json').read_text()))
    mobile_window_command[mobile_window_command.index('-c') + 1] = str(mobile_window_source)
    mobile_window_command[mobile_window_command.index('-o') + 1] = str(STAGE/'MobileStorageWindow.o')
    with (STAGE/'MobileStorageWindow.o.log').open('w') as log:
        subprocess.run(mobile_window_command, check=True, stdout=log, stderr=subprocess.STDOUT)
    # The mobile-sites profile predates the generated Document.cookie binding.
    # Add just that upstream Web IDL accessor pair to its existing narrow
    # Document interface so the cookie jar already attached to CookiePageClient
    # is reachable from page scripts.
    sites_bindings = ROOT/'build/ladybird-native-sites/generated/LibWeb/Bindings'
    upstream_document_binding = ROOT/'build/ladybird-native-dom/generated/LibWeb/Bindings'
    document_binding_source = (sites_bindings/'Document.cpp').read_text()
    document_binding_header = (sites_bindings/'Document.h').read_text()
    cookie_accessor = '''    auto native_cookie_getter = JS::NativeFunction::create(realm, cookie_getter, 0, "cookie"_utf16_fly_string, &realm, "get"sv);

    auto native_cookie_setter = JS::NativeFunction::create(realm, cookie_setter, 1, "cookie"_utf16_fly_string, &realm, "set"sv);

    object.define_direct_accessor("cookie"_utf16_fly_string, native_cookie_getter, native_cookie_setter, default_attributes);

'''
    current_script_accessor = '    auto native_current_script_getter = JS::NativeFunction::create(realm, current_script_getter, 0, "currentScript"_utf16_fly_string, &realm, "get"sv);'
    if document_binding_source.count(current_script_accessor) != 1:
        raise RuntimeError('mobile Document currentScript binding insertion point changed')
    document_binding_source = document_binding_source.replace(current_script_accessor, cookie_accessor+current_script_accessor)
    cookie_functions = '\n\n'.join(extract_cpp_function((upstream_document_binding/'Document.cpp').read_text(), signature)
        for signature in ('JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::cookie_getter)',
                          'JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::cookie_setter)'))
    document_binding_marker = 'JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::url_getter)'
    if document_binding_source.count(document_binding_marker) != 1:
        raise RuntimeError('mobile Document getter implementation insertion point changed')
    document_binding_source = document_binding_source.replace(document_binding_marker, cookie_functions+'\n\n'+document_binding_marker)
    header_marker = '    JS_DECLARE_NATIVE_FUNCTION(current_script_getter);'
    if document_binding_header.count(header_marker) != 1:
        raise RuntimeError('mobile Document getter declarations insertion point changed')
    document_binding_header = document_binding_header.replace(header_marker,
        '    JS_DECLARE_NATIVE_FUNCTION(cookie_getter);\n    JS_DECLARE_NATIVE_FUNCTION(cookie_setter);\n\n'+header_marker)
    mobile_document_dir = STAGE/'generated/LibWeb/Bindings'
    mobile_document_dir.mkdir(parents=True, exist_ok=True)
    (mobile_document_dir/'Document.cpp').write_text(document_binding_source)
    (mobile_document_dir/'Document.h').write_text(document_binding_header)
    mobile_document_command = list(json.loads((ROOT/'build/ladybird-native-network-next/tag_binding_Document.command.json').read_text()))
    mobile_document_command[mobile_document_command.index('-c') + 1] = str(mobile_document_dir/'Document.cpp')
    mobile_document_command[mobile_document_command.index('-o') + 1] = str(STAGE/'MobileCookieDocumentBinding.o')
    mobile_document_command[1:1] = ['-I', str(STAGE/'generated')]
    with (STAGE/'MobileCookieDocumentBinding.o.log').open('w') as log:
        subprocess.run(mobile_document_command, check=True, stdout=log, stderr=subprocess.STDOUT)
    mobile_replacements = {
        mobile_painter_object: str(STAGE/'MobileStoragePainter.o'),
        mobile_window_object: str(STAGE/'MobileStorageWindowHost.o'),
    }
    # The current mobile link still inherits the network-sites broker object,
    # whose legacy Request layout has two extra words before the URL. Replace
    # it with the cookie/storage broker compiled from this stage so producer
    # and worker share the same wire offsets.
    current_https_broker = str(ROOT/'build/ladybird-native-sites/HTTPS.o')
    if current_https_broker in mobile_link:
        mobile_replacements[current_https_broker] = str(STAGE/'HTTPS.o')
    current_window_binding = str(ROOT/'build/ladybird-native-window/binding_Window.o')
    if current_window_binding in mobile_link:
        mobile_replacements[current_window_binding] = str(STAGE/'WindowSessionStorageBinding.o')
    current_document_binding = str(ROOT/'build/ladybird-native-sites/binding_Document.o')
    if current_document_binding in mobile_link:
        mobile_replacements[current_document_binding] = str(STAGE/'MobileCookieDocumentBinding.o')
    # Window's Web IDL getter calls into the upstream local/session storage
    # algorithms while retaining the mobile profile's other service stubs.
    current_window_implementation = str(ROOT/'build/ladybird-native-images/Window.o')
    if current_window_implementation in mobile_link:
        mobile_replacements[current_window_implementation] = str(STAGE/'MobileStorageWindow.o')
    if len(set(mobile_replacements)) != len(mobile_replacements):
        raise RuntimeError('mobile storage frontend link inputs must be distinct')
    for source in mobile_replacements:
        if mobile_link.count(source) != 1:
            raise RuntimeError(f'expected one current mobile storage link input: {source}')
    mobile_link = [mobile_replacements.get(argument, argument) for argument in mobile_link]
    mobile_link[mobile_link.index('-o') + 1] = str(STAGE/'ladybird_mobile_storage.elf')
    inventory = ROOT/'build/ladybird-tokenizer-candidate/cookie-inventory'
    mobile_link.extend((str(inventory/'ParsedCookie.o'), str(inventory/'CookieJar.o'),
                        str(STAGE/'CookiePage.o'), str(STAGE/'BrowserStorageRPC.o'),
                        str(STAGE/'MobileBrowserStorageIPC.o'),
                        str(STAGE/'NavigableActiveDocument.o')))
    mobile_link.extend(str(STAGE/(name+'.o')) for name in (
        'StorageBinding','StorageEventBinding','StorageIntrinsic','StorageEventIntrinsic',
        'StorageImplementation','StorageEvent','StorageBottle','StorageShelf','StorageEndpoint',
        'StorageKey','StorageSecureContextOperations','StorageEnvironmentSecureContext',
        'QuotaExceededErrorImplementation','QuotaExceededErrorBinding','QuotaExceededErrorIntrinsic',
        'WindowOrigin','WindowSecureContext'))
    (STAGE/'mobile-link-command.json').write_text(json.dumps(mobile_link, indent=2)+'\n')
    with (STAGE/'mobile-link.log').open('w') as log:
        subprocess.run(mobile_link, check=True, stdout=log, stderr=subprocess.STDOUT)

    manifest_path = STAGE / 'browser-storage-build.json'
    manifest = json.loads(manifest_path.read_text())
    manifest['desktop_window_adapter'] = True
    manifest['mobile_window_adapter'] = True
    manifest['saved_data_used'] = False
    manifest['regular_vm_touched'] = False
    manifest['pixel_wifi_touched'] = False
    manifest['artifacts'] = {
        name: hashlib.sha256((STAGE / name).read_bytes()).hexdigest()
        for name in ('ladybird_desktop.elf', 'ladybird_mobile_storage.elf', 'https-worker.elf', 'https-worker-mobile.elf')
    }
    manifest['mobile_https_worker'] = json.loads((STAGE / 'https-worker-mobile.json').read_text())
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')


def main():
    STAGE.mkdir(parents=True, exist_ok=True)
    if os.getenv('LADYBIRD_NODES_4096_CANDIDATE'):
        assert os.getenv('LADYBIRD_NODES_2048_CANDIDATE') and os.getenv('LADYBIRD_GC_BEFORE_NAV'), '4096-node candidate requires the diagnostic GC profile'
        layout=(ROOT/'experiments/ladybird-native-sites/layout_host.cpp').read_text()
        assert layout.count('if(++count>2048)')+layout.count('if(++count>PageLimits::layout_nodes)')==1
        (STAGE/'LayoutHost4096.cpp').write_text(layout.replace('if(++count>2048)','if(++count>4096)'))
    if os.getenv('LADYBIRD_NODES_2048_CANDIDATE'):
        assert os.getenv('LADYBIRD_PAGE_LIMIT_DIAGNOSTICS'), 'larger node experiment requires diagnostics'
    if os.getenv('LADYBIRD_GC_DIAGNOSTICS'):
        assert os.getenv('LADYBIRD_PAGE_LIMIT_DIAGNOSTICS'), 'GC diagnostics require parser diagnostics'
    if os.getenv('LADYBIRD_GC_BEFORE_NAV'):
        assert os.getenv('LADYBIRD_GC_DIAGNOSTICS'), 'navigation collection experiment requires GC diagnostics'
    if os.getenv('LADYBIRD_GC_PHASE_DIAGNOSTICS'):
        assert os.getenv('LADYBIRD_GC_BEFORE_NAV'), 'GC phase diagnostics require navigation collection'
    if os.getenv('LADYBIRD_GC_AVOID_PENDING'):
        assert os.getenv('LADYBIRD_GC_PHASE_DIAGNOSTICS'), 'pending-sweep experiment requires phase diagnostics'
    if os.getenv('LADYBIRD_LOADING_PARTIAL'):
        assert os.getenv('LADYBIRD_GC_BEFORE_NAV'), 'loading redraw experiment requires navigation timing'
    if os.getenv('LADYBIRD_LOADING_FALLBACK_TEST_BUILD'):
        assert os.getenv('LADYBIRD_LOADING_PARTIAL'), 'fallback fault injection requires loading redraw experiment'
    if os.getenv('LADYBIRD_RADIO_CANDIDATE'):
        assert os.getenv('LADYBIRD_NODES_2048_CANDIDATE'), 'radio candidate requires the isolated CSS build'
    if os.getenv('LADYBIRD_LABEL_CANDIDATE'):
        assert os.getenv('LADYBIRD_RADIO_CANDIDATE'), 'label candidate requires the radio candidate'
    if os.getenv('LADYBIRD_BACKGROUND_COLOR_ONLY_CANDIDATE'):
        assert os.getenv('LADYBIRD_VISIBILITY_CANDIDATE'), 'background candidate requires the experimental CSS parser'
    if os.getenv('LADYBIRD_INLINE_EVENT_CANDIDATE'):
        assert os.getenv('LADYBIRD_NODES_4096_CANDIDATE'), 'inline handler experiment requires the larger isolated profile'
        html=(ROOT/'build/ladybird-native-forms/profile/HTMLElement.cpp').read_text()
        marker='Base::attribute_changed(name,old_value,value,namespace_);\nif(is_form_associated_element()){form_node_attribute_changed(name,value);form_associated_element_attribute_changed(name,old_value,value,namespace_);}'
        assert html.count(marker)==1
        html=html.replace(marker,marker+'''
if(!namespace_.has_value()) {
#define __ENUMERATE(attribute_name, event_name) if(name==HTML::AttributeNames::attribute_name)element_event_handler_attribute_changed(event_name,value);
 ENUMERATE_GLOBAL_EVENT_HANDLERS(__ENUMERATE)
#undef __ENUMERATE
}
''')
        (STAGE/'InlineEventHTMLElement.cpp').write_text(html)
    if os.getenv('LADYBIRD_CSP_FETCH_LINK_PROBE'):
        assert os.getenv('LADYBIRD_INLINE_EVENT_CANDIDATE'), 'CSP Fetch link probe requires the inline handler experiment'
    if os.getenv('LADYBIRD_FETCH_CORE_LINK_PROBE'):
        assert os.getenv('LADYBIRD_CSP_FETCH_LINK_PROBE') or os.getenv('LADYBIRD_ADJACENT_FETCH_PROBE'), 'Fetch core probe requires a Fetch link probe'
    if os.getenv('LADYBIRD_FETCH_STREAM_LINK_PROBE'):
        assert os.getenv('LADYBIRD_FETCH_CORE_LINK_PROBE'), 'Fetch stream probe requires the Fetch core probe'
    if os.getenv('LADYBIRD_FETCH_WRITABLE_LINK_PROBE'):
        assert os.getenv('LADYBIRD_FETCH_STREAM_LINK_PROBE'), 'writable stream probe requires the stream probe'
    if os.getenv('LADYBIRD_FETCH_PLATFORM_WEB_LINK_PROBE'):
        assert os.getenv('LADYBIRD_FETCH_WRITABLE_LINK_PROBE'), 'web platform probe requires the writable stream probe'
        # MessagePort does not reference Core::System. Avoid pulling POSIX
        # headers into this compile-only native experiment; transport and IPC
        # still require real platform integration before this can run.
        port = (ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/HTML/MessagePort.cpp').read_text()
        assert port.count('#include <LibCore/System.h>\n') == 1 and 'Core::System::' not in port
        (STAGE/'FetchMessagePort.cpp').write_text(port.replace('#include <LibCore/System.h>\n', ''))
    if os.getenv('LADYBIRD_SRI_NATIVE_LINK_PROBE'):
        assert os.getenv('LADYBIRD_FETCH_PLATFORM_WEB_LINK_PROBE'), 'native SRI probe requires the web platform probe'
        for part in ('sha256', 'sha512', 'platform_util'):
            assert (ROOT/'build/ladybird-libxml-runtime-probe'/('sri-'+part+'.o')).is_file(), 'build the standalone SRI fixture first'
    if os.getenv('LADYBIRD_SCRIPT_SRI_CANDIDATE'):
        assert os.getenv('LADYBIRD_SUBRESOURCE_MIME_CANDIDATE'), 'script SRI requires the subresource MIME candidate'
        assert not os.getenv('LADYBIRD_SRI_NATIVE_LINK_PROBE'), 'choose either the runnable script candidate or the full Fetch link probe'
        for part in ('sha256', 'sha512', 'platform_util'):
            assert (ROOT/'build/ladybird-libxml-runtime-probe'/('sri-'+part+'.o')).is_file(), 'build the standalone SRI fixture first'
    if os.getenv('LADYBIRD_STYLE_SRI_CANDIDATE'):
        assert os.getenv('LADYBIRD_SCRIPT_SRI_CANDIDATE'), 'stylesheet SRI requires the native script SRI candidate'
        assert os.getenv('LADYBIRD_LARGE_CSS_CANDIDATE'), 'stylesheet SRI requires the matching 512 KiB stylesheet response-cap candidate'
    if os.getenv('LADYBIRD_SCRIPT_SRI_CANDIDATE') or os.getenv('LADYBIRD_SRI_NATIVE_LINK_PROBE'):
        from sri_source import write_patched
        write_patched(STAGE/'NativeSRI.cpp')
    if os.getenv('LADYBIRD_ADJACENT_DEPS_PROBE'):
        assert os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE'), 'adjacent dependencies require the adjacent HTML candidate'
        entities=Path('/Volumes/untitled/github/ladybird/Build/release/Libraries/LibWeb/HTML/Parser')
        target=STAGE/'adjacent-generated/LibWeb/HTML/Parser'
        target.mkdir(parents=True,exist_ok=True)
        for name in ('NamedCharacterReferences.h','NamedCharacterReferences.cpp'):
            shutil.copyfile(entities/name,target/name)
        mixin=(ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/HTML/WindowOrWorkerGlobalScope.cpp').read_text()
        begin='GC::Ref<TrustedTypes::TrustedTypePolicyFactory> WindowOrWorkerGlobalScopeMixin::trusted_types()'
        end='// https://html.spec.whatwg.org/multipage/webappapis.html#windoworworkerglobalscope-mixin:extract-an-origin'
        assert mixin.count(begin)==1 and mixin.count(end)==1
        method=begin+mixin.split(begin,1)[1].split(end,1)[0]
        (STAGE/'AdjacentWorkerMixin.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/HTML/WindowOrWorkerGlobalScope.h>\n#include <LibWeb/TrustedTypes/TrustedTypePolicyFactory.h>\nnamespace Web::HTML {\n'+method+'\n}\n')
    if os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE'):
        # DOMElement.cpp now calls the Rust tokenizer through this generated
        # header. Stage it beside the candidate's LibWeb sources so the
        # native-fragments compile recipe can resolve <LibWeb/...> includes.
        tokenizer_ffi = ROOT/'build/ladybird-native-web/generated/HTMLTokenizerRustFFI.h'
        assert tokenizer_ffi.is_file(), f'native tokenizer FFI header missing: {tokenizer_ffi}'
        staged_libweb = STAGE/'LibWeb'
        staged_libweb.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tokenizer_ffi, staged_libweb/'HTMLTokenizerRustFFI.h')
    if os.getenv('LADYBIRD_PARENT_NODE_CANDIDATE'):
        assert os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE') and os.getenv('LADYBIRD_BODY_CHILDREN_CANDIDATE'), 'ParentNode candidate requires combined fragment and body bindings'
    if os.getenv('LADYBIRD_CHILD_NODE_CANDIDATE'):
        assert os.getenv('LADYBIRD_PARENT_NODE_CANDIDATE'), 'ChildNode candidate builds on the ParentNode candidate'
    if os.getenv('LADYBIRD_NATIVE_LIBXML_PROBE'):
        assert os.getenv('LADYBIRD_ADJACENT_DEPS_PROBE'), 'native libxml probe requires adjacent dependency probe'
        assert (ROOT/'build/ladybird-libxml-native-probe/libxml2.a').is_file(), 'build the native libxml probe first'
    if os.getenv('LADYBIRD_ADJACENT_BINDING_PROBE'):
        assert os.getenv('LADYBIRD_NATIVE_LIBXML_PROBE'), 'adjacent binding probe requires native libxml probe'
    if os.getenv('LADYBIRD_ADJACENT_FETCH_PROBE'):
        assert os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE'), 'adjacent Fetch probe requires the HTML candidate'
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        assert os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE'), 'native CSP reports require the adjacent HTML security candidate'
    if os.getenv('LADYBIRD_SUBRESOURCE_MIME_CANDIDATE'):
        assert os.getenv('LADYBIRD_UPSTREAM_MIME_CANDIDATE'), 'subresource MIME requires upstream MIME extraction'
        subresource_base=ROOT/'build/ladybird-native-network-next'
        scripts=(subresource_base/'Scripts.cpp').read_text()
        before='  auto mime=response.header_list()->get("Content-Type"sv);'
        scripts=patch_or_accept_upstream_mime(scripts,before,'  auto mime=Web::Fetch::Infrastructure::extract_mime_type(*response.header_list());','mime->is_javascript()')
        before='!mime.has_value() || mime.value()!="text/javascript"sv'
        scripts=patch_or_accept_upstream_mime(scripts,before,'!mime.has_value() || !mime->is_javascript()','mime->is_javascript()')
        if '#include <LibWeb/Fetch/Infrastructure/HTTP/MIME.h>' not in scripts:
            scripts='#include <LibWeb/Fetch/Infrastructure/HTTP/MIME.h>\n'+scripts
        if os.getenv('LADYBIRD_SCRIPT_CHARSET_CANDIDATE'):
            before='  auto source=String::from_utf8(bytes);'
            assert scripts.count(before)==1
            scripts='#include <LibTextCodec/Decoder.h>\n'+scripts.replace(before,'''  auto fallback=self->document().encoding().has_value()?self->document().encoding()->bytes_as_string_view():"utf-8"sv;
  auto encoding=Web::Fetch::Infrastructure::legacy_extract_an_encoding(mime,fallback);
  auto decoder=TextCodec::decoder_for(encoding);
  ErrorOr<String> source=decoder.has_value()?TextCodec::convert_input_to_utf8_using_given_decoder_unless_there_is_a_byte_order_mark(*decoder,bytes):Error::from_string_literal("Script encoding unavailable");''')
            if os.getenv('LADYBIRD_SCRIPT_ATTRIBUTE_CHARSET_CANDIDATE'):
                before=' auto cors_attribute=el.attribute(HTML::AttributeNames::crossorigin);'
                assert scripts.count(before)==1
                scripts=scripts.replace(before,before+'\n auto script_charset=el.attribute(HTML::AttributeNames::charset);')
                before='[session,epoch,done,self=GC::Ref{el}](bool ok,Fetch::Infrastructure::Response& response,ReadonlyBytes bytes)'
                assert scripts.count(before)==1
                scripts=scripts.replace(before,'[session,epoch,done,self=GC::Ref{el},script_charset](bool ok,Fetch::Infrastructure::Response& response,ReadonlyBytes bytes)')
                marker='  auto encoding=Web::Fetch::Infrastructure::legacy_extract_an_encoding(mime,fallback);'
                assert scripts.count(marker)==1
                scripts=scripts.replace(marker,'''  if(script_charset.has_value())
   if(auto standardized=TextCodec::get_standardized_encoding(script_charset->bytes_as_string_view());standardized.has_value())fallback=standardized.value();
'''+marker)
        if os.getenv('LADYBIRD_SCRIPT_SRI_CANDIDATE'):
            marker=' auto cors_attribute=el.attribute(HTML::AttributeNames::crossorigin);'
            assert scripts.count(marker)==1
            scripts=scripts.replace(marker,marker+'\n auto script_integrity=el.attribute(HTML::AttributeNames::integrity);')
            capture='[session,epoch,done,self=GC::Ref{el},script_charset]' if os.getenv('LADYBIRD_SCRIPT_ATTRIBUTE_CHARSET_CANDIDATE') else '[session,epoch,done,self=GC::Ref{el}]'
            assert scripts.count(capture)==1
            scripts=scripts.replace(capture,capture[:-1]+',script_integrity]')
            marker='  auto mime=Web::Fetch::Infrastructure::extract_mime_type(*response.header_list());'
            assert scripts.count(marker)==1
            scripts=scripts.replace(marker,'''  if(ok && script_integrity.has_value()){
   if(bytes.size()>16384)ok=false;
   else {
    auto payload=ByteBuffer::copy(bytes);
    if(payload.is_error())ok=false;
    else {auto verified=Web::SRI::do_bytes_match_metadata_list(payload.value(),script_integrity->bytes_as_string_view());if(verified.is_error() || !verified.value())ok=false;}
   }
  }
'''+marker)
            scripts='#include <LibWeb/SRI/SRI.h>\n'+scripts
        if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
            assert os.getenv('LADYBIRD_SUBRESOURCE_MIME_CANDIDATE'), 'native CSP script request checks require the native subresource loader'
            from csp_native_external_script_profile import native_external_script_csp_profile
            scripts = native_external_script_csp_profile(scripts)
        (STAGE/'SubresourceScripts.cpp').write_text(scripts)
        links=(BASE/'HTMLLinkElement.cpp').read_text()
        before='    auto mime=response.header_list()->get("Content-Type"sv);\n    if(!mime.has_value() || mime.value()!="text/css"sv)success=false;'
        links=patch_or_accept_upstream_mime(links,before,'    auto mime=Web::Fetch::Infrastructure::extract_mime_type(*response.header_list());\n    if(!mime.has_value() || mime->essence()!="text/css"sv)success=false;','mime->essence()!="text/css"sv')
        if '#include <LibWeb/Fetch/Infrastructure/HTTP/MIME.h>' not in links:
            links='#include <LibWeb/Fetch/Infrastructure/HTTP/MIME.h>\n'+links
        if os.getenv('LADYBIRD_CSS_CHARSET_CANDIDATE'):
            before='    if(!mime.has_value() || mime->essence()!="text/css"sv)success=false;'
            assert links.count(before)==1
            links=links.replace(before,before+'\n    if(mime.has_value())if(auto charset=mime->parameters().get("charset"sv);charset.has_value())mime_type_charset=charset.value();')
        if os.getenv('LADYBIRD_STYLE_SRI_CANDIDATE'):
            marker='auto cors_attribute=attribute(AttributeNames::crossorigin);'
            assert links.count(marker)==1
            links=links.replace(marker,marker+'\nauto style_integrity=attribute(AttributeNames::integrity);')
            before='[self=GC::Ref{*this},fetch_generation](bool success,Fetch::Infrastructure::Response& response,ReadonlyBytes bytes)'
            assert links.count(before)==1
            links=links.replace(before,'[self=GC::Ref{*this},fetch_generation,style_integrity](bool success,Fetch::Infrastructure::Response& response,ReadonlyBytes bytes)')
            marker=' self->process_stylesheet_resource(success,response,bytes);'
            assert links.count(marker)==1
            links=links.replace(marker,''' if(success && style_integrity.has_value()){
  if(bytes.size()>16384)success=false;
  else {
   auto payload=ByteBuffer::copy(bytes);
   if(payload.is_error())success=false;
   else {auto verified=Web::SRI::do_bytes_match_metadata_list(payload.value(),style_integrity->bytes_as_string_view());if(verified.is_error() || !verified.value())success=false;}
  }
 }
'''+marker)
            links='#include <LibWeb/SRI/SRI.h>\n'+links
        (STAGE/'SubresourceLink.cpp').write_text(links)
        images=(subresource_base/'Images.cpp').read_text()
        before='req.set_source_url(m_document->url());req.set_destination(Web::Fetch::Infrastructure::Request::Destination::Image);'
        after=before+'if(m_native_cors_mode){req.set_request_mode(Web::Fetch::Infrastructure::Request::Mode::CORS);req.set_include_credentials(m_native_credentials?HTTP::Cookie::IncludeCredentials::Yes:HTTP::Cookie::IncludeCredentials::No);}'
        assert images.count(before)==1
        images=images.replace(before,after)
        before='state->mime=headers.get("Content-Type"sv).value_or(ByteString{});'
        images=patch_or_accept_upstream_mime(images,before,'auto mime=Web::Fetch::Infrastructure::extract_mime_type(headers);state->mime=mime.has_value()?mime->essence().to_byte_string():ByteString{};','extract_mime_type(headers)')
        if '#include <LibWeb/Fetch/Infrastructure/HTTP/MIME.h>' not in images:
            images='#include <LibWeb/Fetch/Infrastructure/HTTP/MIME.h>\n'+images
        if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
            from csp_native_external_script_profile import native_image_csp_profile
            images=native_image_csp_profile(images)
        (STAGE/'SubresourceImages.cpp').write_text(images)
        if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
            from csp_native_external_script_profile import native_stylesheet_csp_profile
            transport=native_stylesheet_csp_profile((BASE/'LinkTransport.cpp').read_text())
            (STAGE/'CSPReportLinkTransport.cpp').write_text(transport)
    if os.getenv('LADYBIRD_BODY_CHILDREN_CANDIDATE'):
        generated=ROOT/('build/ladybird-adjacent-bindings/generated/LibWeb/Bindings' if os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE') else 'build/ladybird-body-bindings/generated/LibWeb/Bindings')
        if os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE'):
            style=(ROOT/'build/ladybird-native-selection/StyleServices.cpp').read_text()
            marker='namespace Web::TrustedTypes {'
            assert style.count(marker)==1
            (STAGE/'AdjacentStyleServices.cpp').write_text(style.split(marker,1)[0])
    elif os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE'):
        raise RuntimeError('adjacent HTML candidate requires body and children bindings')
    if os.getenv('LADYBIRD_CSS_CHARSET_CANDIDATE'):
        assert os.getenv('LADYBIRD_SUBRESOURCE_MIME_CANDIDATE'), 'CSS charset requires subresource MIME candidate'
    if os.getenv('LADYBIRD_SCRIPT_CHARSET_CANDIDATE'):
        assert os.getenv('LADYBIRD_SUBRESOURCE_MIME_CANDIDATE'), 'script charset requires subresource MIME candidate'
    if os.getenv('LADYBIRD_SCRIPT_ATTRIBUTE_CHARSET_CANDIDATE'):
        assert os.getenv('LADYBIRD_SCRIPT_CHARSET_CANDIDATE'), 'script charset attribute requires script charset decoding'
    if os.getenv('LADYBIRD_VISIBILITY_CANDIDATE'):
        assert os.getenv('LADYBIRD_LABEL_CANDIDATE'), 'visibility candidate requires the label candidate'
        css_parser=(ROOT/'build/ladybird-native-selection/CSSParser.cpp').read_text()
        marker='    switch(property->id()) {\n#define NATIVE_INLINE_PROPERTY(property,css) case PropertyID::property:'
        assert css_parser.count(marker)==1
        css_parser=css_parser.replace(marker,'    switch(property->id()) {\n    case PropertyID::Visibility:\n#define NATIVE_INLINE_PROPERTY(property,css) case PropertyID::property:')
        if os.getenv('LADYBIRD_BACKGROUND_COLOR_ONLY_CANDIDATE'):
            marker='    switch(property->id()) {\n    case PropertyID::Visibility:'
            assert css_parser.count(marker)==1
            css_parser=css_parser.replace(marker,'''    if(property->id()==PropertyID::Background){
        auto tokens=TokenStream(declaration.value);
        auto color=parse_css_value(PropertyID::BackgroundColor,tokens,declaration.original_value_text);
        if(color.is_error() || color.value()->is_unresolved()){printf("LIBWEB|CSS|background-non-color-unsupported\\n");return {};}
        return StylePropertyAndName { StyleProperty { declaration.important, PropertyID::BackgroundColor, color.release_value() } };
    }
    switch(property->id()) {
    case PropertyID::Visibility:''')
        (STAGE/'VisibilityCSSParser.cpp').write_text(css_parser)
        css_properties=(ROOT/'build/ladybird-native-selection/CSSStyleProperties.cpp').read_text()
        marker='static bool native_inline_longhand(PropertyID id){switch(id){'
        assert css_properties.count(marker)==1
        (STAGE/'VisibilityCSSStyleProperties.cpp').write_text(css_properties.replace(marker,marker+'\n case PropertyID::Visibility:return true;'))
    if not os.getenv('LADYBIRD_PAGE_LIMIT_DIAGNOSTICS'):
        shutil.copyfile(BASE / 'page_limits.h', STAGE / 'page_limits.h')
    subprocess.run([sys.executable, str(HERE / 'cookie_port_probe.py')], check=True)
    binding_env = dict(os.environ, LADYBIRD_COOKIE_BINDINGS='1', LADYBIRD_CHECKBOX_BINDINGS='1')
    if os.getenv('LADYBIRD_PARENT_NODE_CANDIDATE'): binding_env['LADYBIRD_PARENT_NODE_BINDINGS']='1'
    if os.getenv('LADYBIRD_CHILD_NODE_CANDIDATE'): binding_env['LADYBIRD_CHILD_NODE_BINDINGS']='1'
    if os.getenv('LADYBIRD_SESSION_STORAGE_CANDIDATE'): binding_env['LADYBIRD_SESSION_STORAGE_BINDINGS']='1'
    else: binding_env.pop('LADYBIRD_SESSION_STORAGE_BINDINGS', None)
    if os.getenv('LADYBIRD_INLINE_EVENT_CANDIDATE'): binding_env['LADYBIRD_INLINE_EVENT_BINDINGS']='1'
    else: binding_env.pop('LADYBIRD_INLINE_EVENT_BINDINGS', None)
    if os.getenv('LADYBIRD_LABEL_CANDIDATE'): binding_env['LADYBIRD_LABEL_BINDINGS']='1'
    else: binding_env.pop('LADYBIRD_LABEL_BINDINGS', None)
    subprocess.run([sys.executable, str(HERE / 'tag_bindings.py')], check=True, env=binding_env)
    generated = ROOT / ('build/ladybird-adjacent-bindings/generated' if os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE') else ('build/ladybird-body-bindings/generated' if os.getenv('LADYBIRD_BODY_CHILDREN_CANDIDATE') else 'build/ladybird-cookie-bindings/generated'))
    if os.getenv('LADYBIRD_BODY_CHILDREN_CANDIDATE'):
        assert '"body"_utf16_fly_string' in (generated/'LibWeb/Bindings/Document.cpp').read_text(), 'generated Document bindings are missing body'
        element_bindings=(generated/'LibWeb/Bindings/Element.cpp').read_text()
        assert '"children"_utf16_fly_string' in element_bindings, 'generated Element bindings are missing children'
        if os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE'):
            assert '"insertAdjacentHTML"_utf16_fly_string' in element_bindings, 'generated adjacent HTML binding is missing'
            assert '"innerHTML"_utf16_fly_string' in element_bindings and '"outerHTML"_utf16_fly_string' in element_bindings, 'generated fragment bindings are missing innerHTML or outerHTML'
        if os.getenv('LADYBIRD_PARENT_NODE_CANDIDATE'):
            assert all(f'"{method}"_utf16_fly_string' in element_bindings for method in ('append', 'prepend', 'replaceChildren')), 'generated ParentNode mixin bindings are missing'
        if os.getenv('LADYBIRD_CHILD_NODE_CANDIDATE'):
            assert all(f'"{method}"_utf16_fly_string' in element_bindings for method in ('before', 'after', 'replaceWith', 'remove')), 'generated ChildNode mixin bindings are missing'
            document_bindings=(generated/'LibWeb/Bindings/Document.cpp').read_text()
            assert '"createDocumentFragment"_utf16_fly_string' in document_bindings and '"createComment"_utf16_fly_string' in document_bindings, 'generated Document fragment/comment factory bindings are missing'
            assert all(f'"{method}"_utf16_fly_string' in document_bindings for method in ('append', 'prepend', 'replaceChildren')), 'generated Document ParentNode bindings are missing'
            for interface, methods in (
                ('DocumentFragment', ('append', 'prepend', 'replaceChildren')),
                ('CharacterData', ('before', 'after', 'replaceWith', 'remove')),
                ('DocumentType', ('before', 'after', 'replaceWith', 'remove')),
            ):
                bindings=(generated/f'LibWeb/Bindings/{interface}.cpp').read_text()
                assert all(f'"{method}"_utf16_fly_string' in bindings for method in methods), f'generated {interface} mixin bindings are missing'
    if os.getenv('LADYBIRD_SESSION_STORAGE_CANDIDATE'):
        window_bindings=(generated/'LibWeb/Bindings/Window.cpp').read_text()
        storage_bindings=(generated/'LibWeb/Bindings/Storage.cpp').read_text()
        assert '"isSecureContext"_utf16_fly_string' in window_bindings, 'generated Window secure-context binding is missing'
        assert '"origin"_utf16_fly_string' in window_bindings, 'generated Window origin binding is missing'
        assert '"sessionStorage"_utf16_fly_string' in window_bindings, 'generated Window sessionStorage binding is missing'
        assert '"localStorage"_utf16_fly_string' in window_bindings, 'generated Window localStorage binding is missing'
        assert all(f'"{method}"_utf16_fly_string' in storage_bindings for method in ('length','key','getItem','setItem','removeItem','clear')), 'generated Storage API methods are missing'
    if os.getenv('LADYBIRD_LABEL_CANDIDATE'):
        factory=(ROOT/'experiments/ladybird-native-sites/element_factory.cpp').read_text()
        marker='        if(local=="input"sv)return document.realm().create<HTML::HTMLInputElement>(document,move(name));'
        assert factory.count(marker)==1
        factory='#include <LibWeb/HTML/HTMLLabelElement.h>\n'+factory.replace(marker,marker+'\n        if(local=="label"sv)return document.realm().create<HTML::HTMLLabelElement>(document,move(name));')
        (STAGE/'LabelElementFactory.cpp').write_text(factory)
        label=(ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/HTML/HTMLLabelElement.cpp').read_text()
        start=label.index('        // Recompute offsetX/offsetY relative to the control element')
        end=label.index('        click_event->set_bubbles(true);',start)
        label=label[:start]+'        NativePaint::retarget_label_mouse(*control_element, *click_event);\n\n'+label[end:]
        assert label.count('    HTML::run_focusing_steps(control_element);')==1
        label=label.replace('    HTML::run_focusing_steps(control_element);','    NativePaint::focus_label_control(*control_element);')
        marker='GC_DEFINE_ALLOCATOR(HTMLLabelElement);'
        assert label.count(marker)==1
        label=label.replace(marker,marker+'\n')
        marker='namespace Web::HTML {'
        assert label.count(marker)==1
        label=label.replace(marker,'namespace NativePaint { void retarget_label_mouse(Web::HTML::HTMLElement&, Web::UIEvents::MouseEvent&); void focus_label_control(Web::HTML::HTMLElement&); }\n'+marker)
        (STAGE/'HTMLLabelElement.cpp').write_text(label)
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        factory_path = STAGE/'LabelElementFactory.cpp' if os.getenv('LADYBIRD_LABEL_CANDIDATE') and (STAGE/'LabelElementFactory.cpp').exists() else ROOT/'experiments/ladybird-native-sites/element_factory.cpp'
        factory = factory_path.read_text()
        if '#include <LibWeb/HTML/HTMLMetaElement.h>' not in factory:
            factory = '#include <LibWeb/HTML/HTMLMetaElement.h>\n' + factory
        marker = '        if(local=="link"sv)return document.realm().create<HTML::HTMLLinkElement>(document,move(name));'
        assert factory.count(marker) == 1
        factory = factory.replace(marker, '        if(local=="meta"sv)return document.realm().create<HTML::HTMLMetaElement>(document,move(name));\n' + marker)
        (STAGE/'CSPReportElementFactory.cpp').write_text(factory)
        intrinsic_source = generated/'LibWeb/Bindings/IntrinsicDefinitions.cpp'
        intrinsic_text = intrinsic_source.read_text()
        intrinsic_pattern = r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<HTMLMetaElementPrototype>\(JS::Realm& realm\)\n\{.*?^\}'
        intrinsic_matches = re.findall(intrinsic_pattern, intrinsic_text, re.M | re.S)
        assert len(intrinsic_matches) == 1
        (STAGE/'CSPReportMetaIntrinsic.cpp').write_text(
            '#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n'
            '#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n'
            '#include <LibWeb/Bindings/HTMLMetaElement.h>\nnamespace Web::Bindings {\n'
            + intrinsic_matches[0] + '\n}\n')
        element_factory_source = (ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/DOM/ElementFactory.cpp').read_text()
        helper_start = element_factory_source.index('ErrorOr<FixedArray<FlyString>> valid_local_names_for_given_html_element_interface(')
        helper_end = element_factory_source.index('\nWebIDL::ExceptionOr<GC::Ref<Element>> create_element(', helper_start)
        namespace_start = element_factory_source.index('namespace Web::DOM {')
        (STAGE/'CSPReportCustomElementNames.cpp').write_text(
            element_factory_source[:namespace_start] + 'namespace Web::DOM {\n'
            + element_factory_source[helper_start:helper_end] + '\n}\n')
    header = (ROOT / 'experiments/ladybird-native-page/headless_page.h').read_text()
    header = header.replace('HeadlessPageClient', 'CookiePageClient')
    marker = '    virtual void page_did_change_title(Utf16String const& title) override { last_title=title; }'
    assert header.count(marker) == 1
    header = header.replace(marker, marker + '''
    virtual HTTP::Cookie::VersionedCookie page_did_request_cookie(URL::URL const&, HTTP::Cookie::Source) override;
    virtual void page_did_set_cookie(URL::URL const&, HTTP::Cookie::ParsedCookie const&, HTTP::Cookie::Source) override;
''')
    if os.getenv('LADYBIRD_SESSION_STORAGE_CANDIDATE'):
        storage_callbacks = '''
        virtual Optional<String> page_did_request_storage_item(Web::StorageAPI::StorageEndpointType, String const&, String const&) override;
        virtual WebView::StorageSetResult page_did_set_storage_item(Web::StorageAPI::StorageEndpointType, String const&, String const&, String const&) override;
        virtual void page_did_remove_storage_item(Web::StorageAPI::StorageEndpointType, String const&, String const&) override;
        virtual Vector<String> page_did_request_storage_keys(Web::StorageAPI::StorageEndpointType, String const&) override;
        virtual void page_did_clear_storage(Web::StorageAPI::StorageEndpointType, String const&) override;
'''
        header = header.replace(marker, marker + storage_callbacks)
    (STAGE / 'cookie_page.h').write_text(header)
    source = (ROOT / 'experiments/ladybird-native-page/headless_page.cpp').read_text()
    source = source.replace('"headless_page.h"', '"cookie_page.h"').replace('HeadlessPageClient', 'CookiePageClient')
    source += '''
#include <AK/NonnullOwnPtr.h>
#include <AK/HashMap.h>
#include <LibHTTP/Cookie/ParsedCookie.h>
#include <LibHTTP/HeaderList.h>
#include <LibWebView/CookieJar.h>
namespace NativeWeb {
static WebView::CookieJar& session_jar() { static auto jar=WebView::CookieJar::create(); return *jar; }
COOKIE_PROFILE_BRIDGE
HTTP::Cookie::VersionedCookie CookiePageClient::page_did_request_cookie(URL::URL const& url, HTTP::Cookie::Source source) {
    if(!ensure_browser_profile_loaded()) return {{}, {}};
    return {{}, session_jar().get_cookie(url,source)};
}
void CookiePageClient::page_did_set_cookie(URL::URL const& url, HTTP::Cookie::ParsedCookie const& cookie, HTTP::Cookie::Source source) {
    if (cookie.name.byte_count()+cookie.value.byte_count()>4096) return;
    if(!ensure_browser_profile_loaded()) return;
    session_jar().set_cookie(url,cookie,source);
    (void)persist_cookie_profile("javascript");
}
void cookie_store_response(URL::URL const& url, HTTP::HeaderList const& headers) {
    if(!ensure_browser_profile_loaded()) return;
    bool changed=false;
    headers.for_each_header_value("Set-Cookie"sv, [&](StringView value) {
        auto decoded=String::from_utf8(value);
        if (!decoded.is_error()) {
            auto cookie=HTTP::Cookie::parse_cookie(url,decoded.value());
            if (cookie.has_value()) { session_jar().set_cookie(url,*cookie,HTTP::Cookie::Source::Http); changed=true; }
        }
        return IterationDecision::Continue;
    });
    if(changed) (void)persist_cookie_profile("http-response");
}
String cookie_request_value(URL::URL const& url) {
    if(!ensure_browser_profile_loaded()) return {};
    auto value=session_jar().get_cookie(url,HTTP::Cookie::Source::Http);
    if (value.byte_count()>999) return {};
    for (auto byte:value.bytes()) if (byte<0x20 || byte>0x7e) return {};
    return value;
}
}
'''
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'):
        cookie_profile_bridge = 'static bool ensure_browser_profile_loaded();\nstatic bool commit_browser_profile();'
    else:
        cookie_profile_bridge = 'static bool ensure_browser_profile_loaded(){return true;}\nstatic bool commit_browser_profile(){return false;}'
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'):
        cookie_profile_commit_failure = '''
static bool persist_cookie_profile(char const* source) {
    if (commit_browser_profile()) return true;
    printf("BROWSER_STORAGE|COOKIE-COMMIT-FAILED|source=%s\\n", source);
    return false;
}
'''
    else:
        cookie_profile_commit_failure = '''
static bool persist_cookie_profile(char const* source) {
    (void)source;
    return commit_browser_profile();
}
'''
    source = source.replace('COOKIE_PROFILE_BRIDGE', cookie_profile_bridge + cookie_profile_commit_failure)
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'):
        assert os.getenv('LADYBIRD_SESSION_STORAGE_CANDIDATE'), 'encrypted localStorage requires the upstream Storage API candidate'
    if os.getenv('LADYBIRD_SESSION_STORAGE_CANDIDATE'):
        if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'):
            source += (HERE / 'browser_storage_adapter.inc').read_text()
        else:
            source += '''
#include <LibWeb/StorageAPI/StorageEndpoint.h>
#include <LibWebView/StorageSetResult.h>
namespace NativeWeb {
using LocalStorageItems = OrderedHashMap<String, String>;
static HashMap<String, LocalStorageItems> local_storage_by_origin;
static LocalStorageItems& local_storage_items(String const& storage_key) {
    return local_storage_by_origin.ensure(storage_key, [] { return LocalStorageItems {}; });
}
Optional<String> CookiePageClient::page_did_request_storage_item(Web::StorageAPI::StorageEndpointType endpoint, String const& storage_key, String const& key) {
    if (endpoint != Web::StorageAPI::StorageEndpointType::LocalStorage) return {};
    auto const& items = local_storage_items(storage_key);
    if (auto value = items.get(key); value.has_value()) return String(value.value());
    return {};
}
WebView::StorageSetResult CookiePageClient::page_did_set_storage_item(Web::StorageAPI::StorageEndpointType endpoint, String const& storage_key, String const& key, String const& value) {
    if (endpoint != Web::StorageAPI::StorageEndpointType::LocalStorage) return WebView::StorageOperationError::QuotaExceededError;
    auto& items = local_storage_items(storage_key);
    Optional<String> old_value;
    if (auto existing = items.get(key); existing.has_value()) old_value = String(existing.value());
    size_t current_bytes = 0;
    for (auto const& [existing_key, existing_value] : items) {
        if (existing_key == key) continue;
        current_bytes += existing_key.bytes().size() + existing_value.bytes().size();
    }
    if (current_bytes + key.bytes().size() + value.bytes().size() > Web::StorageAPI::StorageEndpoint::LOCAL_STORAGE_QUOTA)
        return WebView::StorageOperationError::QuotaExceededError;
    items.set(key, value);
    return old_value;
}
void CookiePageClient::page_did_remove_storage_item(Web::StorageAPI::StorageEndpointType endpoint, String const& storage_key, String const& key) {
    if (endpoint == Web::StorageAPI::StorageEndpointType::LocalStorage)
        local_storage_items(storage_key).remove(key);
}
Vector<String> CookiePageClient::page_did_request_storage_keys(Web::StorageAPI::StorageEndpointType endpoint, String const& storage_key) {
    Vector<String> keys;
    if (endpoint != Web::StorageAPI::StorageEndpointType::LocalStorage) return keys;
    for (auto const& [key, value] : local_storage_items(storage_key)) { (void)value; keys.append(key); }
    return keys;
}
void CookiePageClient::page_did_clear_storage(Web::StorageAPI::StorageEndpointType endpoint, String const& storage_key) {
    if (endpoint == Web::StorageAPI::StorageEndpointType::LocalStorage)
        local_storage_items(storage_key).clear();
}
}
'''
    (STAGE / 'CookiePage.cpp').write_text(source)
    source = (ROOT / 'experiments/ladybird-native-sites/window_host.cpp').read_text()
    source = source.replace('"headless_page.h"', '"cookie_page.h"').replace('HeadlessPageClient', 'CookiePageClient')
    if os.getenv('LADYBIRD_SESSION_STORAGE_CANDIDATE'):
        source = '#define NATIVE_SESSION_STORAGE_TAB_CONTEXT 1\n' + source
    (STAGE / 'WindowHost.cpp').write_text(source)
    painter = (BASE / 'painter.cpp').read_text()
    painter = guard_mobile_present_probe_for_desktop(painter)
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_RUNTIME_PROBE'):
        assert os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'), 'runtime storage probe requires the encrypted-storage candidate'
        marker = 'load_page(0,false);printf("BROWSER|READY|interactive-local-forms\\n");'
        assert painter.count(marker) == 1
        demo_signature = 'void demo(Web::DOM::Document& doc,Web::Page&){'
        assert painter.count(demo_signature) == 1
        painter = '#include <LibWeb/Page/Page.h>\n#include <LibWeb/StorageAPI/StorageEndpoint.h>\n#include <LibWebView/StorageSetResult.h>\n' + painter
        if (os.getenv('LADYBIRD_ENCRYPTED_STORAGE_FAILURE_TEST')
                or os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CORRUPTION_TEST')
                or os.getenv('LADYBIRD_ENCRYPTED_STORAGE_COW_INTERRUPTION_PHASE')):
            painter = '#include "browser_storage_rpc.h"\n' + painter
        storage_probe_helper = '''static bool evaluate_storage_probe(Web::DOM::Document& doc,StringView source){
 Web::HTML::TemporaryExecutionContext context{doc.realm(),Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes};
 auto parsed=JS::Script::parse(source,doc.realm(),"encrypted-storage-runtime-probe"sv);VERIFY(!parsed.is_error());auto record=parsed.release_value();
 TemporaryChange script_context{Web::HTML::relevant_settings_object(doc).realm_execution_context().script_or_module,JS::ScriptOrModule{record}};
 auto value=doc.vm().run(*record);if(value.is_error()){printf("BROWSER_STORAGE|JS-ERROR|%s\\n",value.error().value().to_string_without_side_effects().to_byte_string().characters());return false;}return value.release_value().to_boolean();
}
'''
        painter = painter.replace(demo_signature, storage_probe_helper + demo_signature)
        probe = '''
 load_page(0,false,NavKind::Replace,-1,"https://storage.nexatrode.test/reboot-probe");
#ifdef NATIVE_BROWSER_STORAGE_LEGACY_TEST
 bool legacy_read=evaluate_storage_probe(*active_document,"window.origin === 'https://storage.nexatrode.test' && window.localStorage.getItem('legacy-key') === 'legacy-value'"sv);
 printf("BROWSER_STORAGE|LEGACY-READ|ok=%u\\n",static_cast<unsigned>(legacy_read));
 if(!legacy_read){printf("BROWSER_STORAGE|LEGACY-PROBE-FAILED\\n");return;}
#ifdef NATIVE_BROWSER_STORAGE_LEGACY_TEST_OCCUPIED
 bool legacy_denied=evaluate_storage_probe(*active_document,"(() => { try { window.localStorage.setItem('legacy-write','blocked'); return false; } catch (error) { return error.name === 'QuotaExceededError' && window.localStorage.getItem('legacy-key') === 'legacy-value' && window.localStorage.getItem('legacy-write') === null; } })()"sv);
 printf("BROWSER_STORAGE|LEGACY-WRITE-%s|ok=1\\n",legacy_denied ? "DENIED" : "OK");
 printf("BROWSER|READY|interactive-local-forms\\n");
 return;
#else
 bool legacy_reopened=evaluate_storage_probe(*active_document,"window.localStorage.getItem('legacy-upgrade') === 'ok'"sv);
 if(legacy_reopened){printf("BROWSER_STORAGE|LEGACY-REOPENED|ok=1\\n");printf("BROWSER|READY|interactive-local-forms\\n");return;}
 bool legacy_upgraded=evaluate_storage_probe(*active_document,"(() => { window.localStorage.setItem('legacy-upgrade','ok'); return window.localStorage.getItem('legacy-key') === 'legacy-value' && window.localStorage.getItem('legacy-upgrade') === 'ok'; })()"sv);
 printf("BROWSER_STORAGE|LEGACY-UPGRADED|ok=%u\\n",static_cast<unsigned>(legacy_upgraded));
 printf("BROWSER|READY|interactive-local-forms\\n");
 return;
#endif
#endif
 bool had_persistent_cookie=evaluate_storage_probe(*active_document,"document.cookie.includes('nxpersist=one')"sv);
 bool cookie_write_ok=had_persistent_cookie||evaluate_storage_probe(*active_document,"(() => { document.cookie='nxpersist=one; Path=/; Max-Age=86400; Secure'; document.cookie='nxsession=one; Path=/; Secure'; return document.cookie.includes('nxpersist=one') && document.cookie.includes('nxsession=one'); })()"sv);
 bool primary_origin=evaluate_storage_probe(*active_document,"window.origin === 'https://storage.nexatrode.test'"sv);
 bool api_ok=evaluate_storage_probe(*active_document,"typeof window.localStorage === 'object' && typeof window.localStorage.getItem === 'function' && typeof window.localStorage.setItem === 'function'"sv);
 bool had_primary=primary_origin&&api_ok&&evaluate_storage_probe(*active_document,"window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted'"sv);
 bool primary_written=had_primary|| (primary_origin&&api_ok&&evaluate_storage_probe(*active_document,"(() => { window.localStorage.setItem('reboot-probe', 'browser-vault-persisted'); return window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted'; })()"sv));
 bool quota_atomic=primary_written&&evaluate_storage_probe(*active_document,"(() => { let threw=false; try { window.localStorage.setItem('quota-probe', 'x'.repeat(262144)); } catch (error) { threw=error.name === 'QuotaExceededError'; } return threw && window.localStorage.getItem('quota-probe') === null && window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted'; })()"sv);
 load_page(0,false,NavKind::Replace,-1,"https://other.storage.nexatrode.test/reboot-probe");
 bool other_origin=evaluate_storage_probe(*active_document,"window.origin === 'https://other.storage.nexatrode.test'"sv);
 bool other_api=other_origin&&evaluate_storage_probe(*active_document,"typeof window.localStorage === 'object' && typeof window.localStorage.getItem === 'function'"sv);
 bool other_isolated=other_api&&evaluate_storage_probe(*active_document,had_primary?"window.localStorage.getItem('reboot-probe') === 'other-origin-value'"sv:"window.localStorage.getItem('reboot-probe') === null"sv);
 bool other_cookie_isolated=evaluate_storage_probe(*active_document,"!document.cookie.includes('nxpersist=') && !document.cookie.includes('nxsession=')"sv);
 bool other_written=had_primary|| (other_isolated&&evaluate_storage_probe(*active_document,"(() => { window.localStorage.setItem('reboot-probe', 'other-origin-value'); return window.localStorage.getItem('reboot-probe') === 'other-origin-value'; })()"sv));
 load_page(0,false,NavKind::Replace,-1,"https://storage.nexatrode.test/reboot-probe");
 bool primary_restored=evaluate_storage_probe(*active_document,"window.origin === 'https://storage.nexatrode.test' && window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted'"sv);
 bool persistent_cookie_restored=evaluate_storage_probe(*active_document,"document.cookie.includes('nxpersist=one')"sv);
 bool session_cookie_lifetime=had_persistent_cookie?!evaluate_storage_probe(*active_document,"document.cookie.includes('nxsession=')"sv):evaluate_storage_probe(*active_document,"document.cookie.includes('nxsession=one')"sv);
 bool failed_cookie_recovered=had_persistent_cookie&&evaluate_storage_probe(*active_document,"document.cookie.includes('nxfailed=one')"sv);
#ifdef NATIVE_BROWSER_STORAGE_CORRUPTION_TEST
 if(NativeWeb::browser_storage_test_profile_is_rejected_on_corruption()){
  printf("BROWSER_STORAGE|CORRUPTION-REJECTED|visible-log\\n");
  printf("BROWSER|READY|interactive-local-forms\\n");
  return;
 }
#endif
 #ifdef NATIVE_BROWSER_STORAGE_FAILURE_TEST
 if(!had_persistent_cookie){
  if(!NativeWeb::browser_storage_test_fail_next_begin()) printf("BROWSER_STORAGE|FAILURE-TEST-ARM-FAILED\\n");
  else evaluate_storage_probe(*active_document,"(() => { document.cookie='nxfailed=one; Path=/; Max-Age=86400; Secure'; return document.cookie.includes('nxfailed=one'); })()"sv);
 }
 #endif
 if(!cookie_write_ok||!other_cookie_isolated||!persistent_cookie_restored||!session_cookie_lifetime||!primary_written||!quota_atomic||!other_isolated||!other_written||!primary_restored){printf("BROWSER_STORAGE|JS-FAIL|origin-or-persistence\\n");}
 else {
  printf("BROWSER_STORAGE|JS-ISOLATED|localStorage\\n");
  printf("BROWSER_STORAGE|JS-QUOTA-ATOMIC\\n");
  printf("BROWSER_STORAGE|JS-COOKIE-ISOLATED|origin\\n");
  printf(had_primary?"BROWSER_STORAGE|JS-RECOVERED|localStorage\\n":"BROWSER_STORAGE|JS-STORED|localStorage\\n");
  printf(had_persistent_cookie?"BROWSER_STORAGE|JS-COOKIE-RECOVERED\\n":"BROWSER_STORAGE|JS-COOKIE-STORED\\n");
  if(had_persistent_cookie) printf("BROWSER_STORAGE|JS-SESSION-EVICTED\\n");
  if(failed_cookie_recovered) printf("BROWSER_STORAGE|JS-FAILURE-WRITE-RECOVERED\\n");
 }
 printf("BROWSER|READY|interactive-local-forms\\n");'''
        painter = painter.replace(marker, probe)
        if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_COW_INTERRUPTION_PHASE'):
            phase = int(os.environ['LADYBIRD_ENCRYPTED_STORAGE_COW_INTERRUPTION_PHASE'])
            cow_probe = f'''#ifdef NATIVE_BROWSER_STORAGE_COW_INTERRUPTION_TEST
 bool cow_armed=evaluate_storage_probe(*active_document,"window.localStorage.getItem('__cow-armed') === '1'"sv);
 bool cow_target_exists=evaluate_storage_probe(*active_document,"window.localStorage.getItem('__cow-target') !== null"sv);
 bool cow_target_recovered=evaluate_storage_probe(*active_document,"window.localStorage.getItem('__cow-target') === 'recovered'"sv);
 if(!cow_armed){{
  bool marker_saved=evaluate_storage_probe(*active_document,"(() => {{ window.localStorage.setItem('__cow-armed','1'); return window.localStorage.getItem('__cow-armed') === '1'; }})()"sv);
  if(!marker_saved||!NativeWeb::browser_storage_test_interrupt_next_update({phase})) printf("BROWSER_STORAGE|COW-ARM-FAILED|phase={phase}\\n");
  evaluate_storage_probe(*active_document,"(() => {{ window.localStorage.setItem('__cow-target','x'.repeat(16384)); return window.localStorage.getItem('__cow-target') !== null; }})()"sv);
  printf("BROWSER_STORAGE|COW-INTERRUPT-RETURNED|phase={phase}\\n");
 }} else if(!cow_target_exists){{
  printf("BROWSER_STORAGE|COW-OLD-SNAPSHOT-RECOVERED|phase={phase}\\n");
  bool retry_saved=evaluate_storage_probe(*active_document,"(() => {{ window.localStorage.setItem('__cow-target','recovered'); return window.localStorage.getItem('__cow-target') === 'recovered'; }})()"sv);
  if(retry_saved) printf("BROWSER_STORAGE|COW-RETRY-WRITTEN|phase={phase}\\n");
  else printf("BROWSER_STORAGE|COW-RETRY-WRITE-FAILED|phase={phase}\\n");
 }} else if(cow_target_recovered){{
  printf("BROWSER_STORAGE|COW-RETRY-RECOVERED|phase={phase}\\n");
 }} else {{
  printf("BROWSER_STORAGE|COW-OLD-SNAPSHOT-LOST|phase={phase}\\n");
 }}
#endif
'''
            ready = ' printf("BROWSER|READY|interactive-local-forms\\n");'
            ready_position = painter.rfind(ready)
            assert ready_position >= 0
            painter = (
                painter[:ready_position]
                + cow_probe
                + painter[ready_position:]
            )
    if os.getenv('LADYBIRD_NODES_4096_CANDIDATE'):
        assert painter.count('if(++boxes>2048)')+painter.count('if(++boxes>PageLimits::layout_nodes)')==1
        painter=painter.replace('if(++boxes>2048)','if(++boxes>4096)')
    if os.getenv('LADYBIRD_RADIO_CANDIDATE'):
        import radio_input_profile as radio
        source = (BASE / 'SearchHTMLInputElement.cpp').read_text()
        upstream = Path('/Volumes/untitled/github/ladybird/Libraries/LibWeb/HTML/HTMLInputElement.cpp').read_text()
        (STAGE / 'RadioHTMLInputElement.cpp').write_text(radio.adapt(source, upstream))
        (STAGE / 'forms.inc').write_text(radio.forms((BASE / 'forms.inc').read_text()))
        painter = radio.painter(painter)
        if os.getenv('LADYBIRD_LABEL_CANDIDATE'):
            import label_pointer_profile
            painter=label_pointer_profile.adapt(painter)
            if os.getenv('LADYBIRD_VISIBILITY_CANDIDATE'):
                before='element && (is<Web::HTML::HTMLInputElement>(*element)||is<Web::HTML::HTMLButtonElement>(*element)))'
                assert painter.count(before)==1
                painter=painter.replace(before,'element && style.visibility()==Web::CSS::Visibility::Visible && (is<Web::HTML::HTMLInputElement>(*element)||is<Web::HTML::HTMLButtonElement>(*element)))')
                before='  rect(bx,by,bw,bh,color(style.background_color()));'
                assert painter.count(before)==1
                painter=painter.replace(before,'  if(style.visibility()==Web::CSS::Visibility::Visible){\n'+before)
                before='  for(auto const& line:used.line_boxes)for(auto const& fragment:line.fragments()){'
                assert painter.count(before)==1
                painter=painter.replace(before,'  }\n'+before+'\n   if(fragment.layout_node().computed_values().visibility()!=Web::CSS::Visibility::Visible)continue;')
            painter+='''
namespace NativePaint {
void retarget_label_mouse(Web::HTML::HTMLElement& target, Web::UIEvents::MouseEvent& event) {
 for(auto const& hit:controls)if(hit.target.ptr()==&target){event.set_offset_x(int(event.client_x()-hit.x));event.set_offset_y(int(event.client_y()+scroll_y-hit.y));return;}
}
void focus_label_control(Web::HTML::HTMLElement& target){if(active_document && &target.document()==active_document.ptr() && target.is_connected())focus_control(&target);}
}
'''
    else:
        (STAGE / 'forms.inc').unlink(missing_ok=True)
    marker = '  auto leaving=scroll_y;auto encoded=final.serialize().to_byte_string();'
    assert painter.count(marker) == 1
    painter = '#include <LibHTTP/HeaderList.h>\n#include <LibURL/URL.h>\nnamespace NativeWeb { void cookie_store_response(URL::URL const&, HTTP::HeaderList const&); }\n' + painter.replace(marker, '  NativeWeb::cookie_store_response(final,headers);\n' + marker)
    if os.getenv('LADYBIRD_UPSTREAM_MIME_CANDIDATE'):
        before='  auto type=mime.has_value()?Web::MimeSniff::MimeType::parse(*mime):Optional<Web::MimeSniff::MimeType>{};'
        assert painter.count(before)==1
        painter='#include <LibWeb/Fetch/Infrastructure/HTTP/MIME.h>\n'+painter.replace(before,'  auto type=Web::Fetch::Infrastructure::extract_mime_type(headers);')
    if os.getenv('LADYBIRD_HTML_CHARSET_CANDIDATE'):
        assert os.getenv('LADYBIRD_UPSTREAM_MIME_CANDIDATE'), 'HTML charset requires upstream MIME extraction'
        before='  auto html=String::from_utf8(bytes);'
        assert painter.count(before)==1
        painter='#include <LibTextCodec/Decoder.h>\n'+painter.replace(before,'''  auto encoding=Web::Fetch::Infrastructure::legacy_extract_an_encoding(type,"utf-8"sv);
  auto decoder=TextCodec::decoder_for(encoding);
  ErrorOr<String> html=decoder.has_value()?TextCodec::convert_input_to_utf8_using_given_decoder_unless_there_is_a_byte_order_mark(*decoder,bytes):Error::from_string_literal("HTML encoding unavailable");''')
    if os.getenv('LADYBIRD_DOCUMENT_ENCODING_CANDIDATE'):
        assert os.getenv('LADYBIRD_HTML_CHARSET_CANDIDATE') and os.getenv('LADYBIRD_SCRIPT_CHARSET_CANDIDATE') and os.getenv('LADYBIRD_CSS_CHARSET_CANDIDATE') and os.getenv('LADYBIRD_PAGE_LIMIT_DIAGNOSTICS'), 'document encoding requires HTML, script and CSS decoding and parser profile'
        before='  auto encoding=Web::Fetch::Infrastructure::legacy_extract_an_encoding(type,"utf-8"sv);'
        assert painter.count(before)==1
        painter=painter.replace(before,before+'''
  if(bytes.size()>=3 && bytes[0]==0xef && bytes[1]==0xbb && bytes[2]==0xbf)encoding="UTF-8"sv;
  else if(bytes.size()>=2 && bytes[0]==0xfe && bytes[1]==0xff)encoding="UTF-16BE"sv;
  else if(bytes.size()>=2 && bytes[0]==0xff && bytes[1]==0xfe)encoding="UTF-16LE"sv;
  auto selected_encoding=MUST(String::from_utf8(encoding));''')
        before='static void install_https(StringView html,URL::URL const& url,Function<void(Web::DOM::Document&)> did_activate={}){'
        assert painter.count(before)==1
        painter=painter.replace(before,'static void install_https(StringView html,URL::URL const& url,Function<void(Web::DOM::Document&)> did_activate={},Optional<String> document_encoding={}){')
        before='active_document=NativeWindow::replace(*previous,encoded.characters());NativeHTTPS::cancel_all();auto& doc=*active_document;'
        assert painter.count(before)==1
        painter=painter.replace(before,before+'if(document_encoding.has_value())doc.set_encoding(move(document_encoding));')
        before='   finish_navigation(encoded.characters(),mode,target,leaving,false);\n  });'
        assert painter.count(before)==1
        painter=painter.replace(before,'   finish_navigation(encoded.characters(),mode,target,leaving,false);\n  },selected_encoding);')
    if os.getenv('LADYBIRD_HTML_META_CHARSET_CANDIDATE'):
        assert os.getenv('LADYBIRD_DOCUMENT_ENCODING_CANDIDATE'), 'HTML meta charset requires document encoding'
        crate=ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/Rust'
        config=(crate/'cbindgen.toml').read_text()
        assert config.count('[parse]')==1 and '[export]\n' not in config
        config=config.replace('[parse]','namespaces = ["Web", "HTML", "Parser"]\n\n[export]\ninclude = ["rust_detect_encoding"]\n\n[parse]',1)
        config_path=STAGE/'meta-cbindgen.toml'
        config_path.write_text(config)
        ffi_target=STAGE/'meta-generated/LibWeb/HTML/Parser/RustFFI.h'
        ffi_target.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(['cbindgen','--config',str(config_path),'--output',str(ffi_target),str(crate)],check=True,env=dict(os.environ,CARGO_NET_OFFLINE='true'))
        assert 'rust_detect_encoding' in ffi_target.read_text(), 'generated encoding FFI missing expected declaration'
        before='  auto encoding=Web::Fetch::Infrastructure::legacy_extract_an_encoding(type,"utf-8"sv);'
        assert painter.count(before)==1
        painter='#include <LibWeb/HTML/Parser/HTMLEncodingDetection.h>\n'+painter.replace(before,'''  auto encoding=Web::Fetch::Infrastructure::legacy_extract_an_encoding(type,"invalid"sv);
  Optional<ByteString> prescanned_encoding;
  bool has_bom=(bytes.size()>=3 && bytes[0]==0xef && bytes[1]==0xbb && bytes[2]==0xbf) || (bytes.size()>=2 && ((bytes[0]==0xfe && bytes[1]==0xff)||(bytes[0]==0xff && bytes[1]==0xfe)));
  if(encoding=="invalid"sv && !has_bom){
   auto scan_document=GC::make_root(Web::DOM::Document::create(active_document->realm()));
   prescanned_encoding=Web::HTML::run_prescan_byte_stream_algorithm(*scan_document,bytes);
   if(prescanned_encoding.has_value())encoding=prescanned_encoding->view();
  }
  if(encoding=="invalid"sv)encoding="utf-8"sv;''')
    if os.getenv('LADYBIRD_UPSTREAM_HEADER_CANDIDATE'):
        before = '  NativeWeb::cookie_store_response(final,headers);'
        assert painter.count(before) == 1
        painter = '#include <LibHTTP/Header.h>\n' + painter.replace(before, '''  if(auto probe=headers.get("X-Ladybird-Header-Probe"sv); probe.has_value()) {
   auto parts=HTTP::get_decode_and_split_header_value(probe->view());
   if(parts.size()==3 && parts[0]=="alpha"sv && parts[1]=="\\"beta,gamma\\""sv && parts[2]=="delta"sv)
    printf("HTTP|UPSTREAM-HEADER|quoted-list-ok\\n");
  }
''' + before)
    if os.getenv('LADYBIRD_CSP_RESPONSE_GUARD'):
        before='  NativeWeb::cookie_store_response(final,headers);\n'+marker
        assert painter.count(before)==1
        painter=painter.replace(before,'  NativeWeb::cookie_store_response(final,headers);\n  if(headers.get("Content-Security-Policy"sv).has_value()){show_page_error(final,"Content Security Policy is not supported yet");return;}\n'+marker)
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        painter = install_response_policy_profile(painter)
    before = 'NativeHTTPS::fetch_navigation(move(url),1048576,GC::create_function'
    assert painter.count(before) == 1
    painter = painter.replace(before, 'NativeHTTPS::fetch_navigation(move(url),1048576,active_document->url(),GC::create_function')
    if os.getenv('LADYBIRD_LOADING_PARTIAL'):
        before = 'static uint64_t render(unsigned phase,float scroll){'
        assert painter.count(before) == 1
        painter = painter.replace(before, 'static bool loading_has_frame=false;static float loading_rendered_scroll=0;\n' + before)
        before = ' auto hash=paint_hash();printf("PAINT|FRAME|phase=%u|revision=%u|hash=%llu|width=%.0f|scroll=%.0f\\n",phase,revision,(unsigned long long)hash,viewport_width,scroll);return hash;'
        assert painter.count(before) == 1
        painter = painter.replace(before, ' loading_has_frame=true;loading_rendered_scroll=scroll;\n' + before)
        before = 'static void open_https(URL::URL url,NavKind mode=NavKind::Push,int target=-1){'
        helper = '''static void render_loading_chrome(){
 if(!loading_has_frame||rendered_capture_count!=capture_count||loading_rendered_scroll!=scroll_y){render(100,scroll_y);printf("PAINT|LOADING-CHROME|fallback\\n");return;}
 paint_begin();auto window_width=viewport_width+32;float wx=(800-window_width)/2,wy=22;
 paint_rect(wx+166,wy+44,window_width-226,21,address_focused?0xff38b8c9:0xffb9cfdd);
 paint_rect(wx+167,wy+45,window_width-228,19,address_focused&&select_all?0xffd7f1f6:0xfff9fcff);
 paint_clip(int((wx+168)*2),int((wy+44)*2),int((window_width-229)*2),44);
 text(wx+174,wy+59,11,StringView{address_text,__builtin_strlen(address_text)},0xff305b77);
 paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);paint_rect(wx+1,wy+416,window_width-2,39,0xffe8eef6);
 text(wx+16,wy+440,11,StringView{status_text,__builtin_strlen(status_text)},0xff45627c);
 for(int row=0;row<12;++row)paint_rect(pointer_x,pointer_y+row,1+row/2,1,0xff3eeaff);
 auto revision=paint_end();VERIFY(paint_present()==0);auto hash=paint_hash();
 printf("PAINT|FRAME|phase=100|revision=%u|hash=%llu|width=%.0f|scroll=%.0f\\n",revision,(unsigned long long)hash,viewport_width,scroll_y);
 printf("PAINT|LOADING-CHROME|partial\\n");
}
'''
        if os.getenv('LADYBIRD_LOADING_FALLBACK_TEST_BUILD'):
            before_helper = 'static void render_loading_chrome(){\n'
            assert helper.count(before_helper) == 1
            helper = helper.replace(before_helper, before_helper + ''' if(__builtin_strstr(address_text,"?fallback=missing-frame"))loading_has_frame=false;
 if(__builtin_strstr(address_text,"?fallback=changed-capture"))rendered_capture_count=capture_count+1;
 if(__builtin_strstr(address_text,"?fallback=changed-scroll"))loading_rendered_scroll=scroll_y+1;
''')
        assert painter.count(before) == 1
        painter = painter.replace(before, helper + before)
        before = 'status_text="Loading HTTPS - current page remains usable";printf("NHTTPS|LOADING|id=%u\\n",request);render(100,scroll_y);'
        assert painter.count(before) == 1
        painter = painter.replace(before, 'status_text="Loading HTTPS - current page remains usable";printf("NHTTPS|LOADING|id=%u\\n",request);render_loading_chrome();')
    if os.getenv('LADYBIRD_GC_BEFORE_NAV'):
        painter = '#include <stdint.h>\nextern "C" uint64_t native_us();\nextern "C" unsigned long native_gc_live();\nextern "C" unsigned long native_gc_reserved();\n' + painter
        before = 'static void open_https(URL::URL url,NavKind mode=NavKind::Push,int target=-1){'
        assert painter.count(before) == 1
        painter = painter.replace(before, before + '\n auto navigation_started=native_us();')
        loading_render = 'render_loading_chrome();' if os.getenv('LADYBIRD_LOADING_PARTIAL') else 'render(100,scroll_y);'
        before = ' status_text="Loading HTTPS - current page remains usable";printf("NHTTPS|LOADING|id=%u\\n",request);' + loading_render
        assert painter.count(before) == 1
        painter = painter.replace(before, before + '\n printf("NAV-PREP|us=%llu\\n",(unsigned long long)(native_us()-navigation_started));')
        before = ' }else NativeHTTPS::cancel(previous);'
        after = ''' }else NativeHTTPS::cancel(previous);
 auto& gc_heap=active_document->vm().heap();auto before_gc=native_gc_live();auto sweeping_before=gc_heap.is_incremental_sweep_active();auto gc_start=native_us();
 gc_heap.collect_garbage();auto gc_elapsed=native_us()-gc_start;
 printf("GC-NAV|before=%lu|after=%lu|reserved=%lu|us=%llu|sweeping-before=%u|sweeping-after=%u\\n",before_gc,native_gc_live(),native_gc_reserved(),(unsigned long long)gc_elapsed,sweeping_before,gc_heap.is_incremental_sweep_active());'''
        if os.getenv('LADYBIRD_GC_PHASE_DIAGNOSTICS'):
            after = after.replace('gc_heap.collect_garbage();', 'gc_heap.collect_garbage(GC::Heap::CollectionType::CollectGarbage,true);')
        if os.getenv('LADYBIRD_GC_AVOID_PENDING'):
            after = after.replace('gc_heap.collect_garbage(GC::Heap::CollectionType::CollectGarbage,true);', 'if(!sweeping_before)gc_heap.collect_garbage(GC::Heap::CollectionType::CollectGarbage,true);')
        assert painter.count(before) == 1
        painter = painter.replace(before, after)
    (STAGE / 'painter.cpp').write_text(painter)
    broker = (BASE / 'broker.h').read_text()
    before = 'unsigned fetch_navigation(URL::URL,size_t,GC::Ref<Completion>);'
    assert broker.count(before) == 1
    broker = broker.replace(before, 'unsigned fetch_navigation(URL::URL,size_t,URL::URL const&,GC::Ref<Completion>);\nunsigned fetch_resource(URL::URL,size_t,URL::URL const&,GC::Ref<Completion>,bool,bool);\nbool response_cookie_allowed();')
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        broker = broker_report_profile(broker)
    (STAGE / 'broker.h').write_text(broker)
    https = (BASE / 'HTTPS.cpp').read_text()
    # Linked stylesheets are capped at 512 KiB by ResourceLoader. Keep the
    # broker's non-navigation bound in sync so the fetcher does not reject
    # every stylesheet before it reaches the worker.
    before = 'cap>(navigation?1048576:65536)'
    after = 'cap>(navigation?1048576:524288)'
    if https.count(before) == 1:
        https = https.replace(before, after)
    elif https.count(after) != 1:
        raise AssertionError('HTTPS broker must retain the 1 MiB navigation and 512 KiB resource caps')
    def replace_once(old, new):
        nonlocal https
        assert https.count(old) == 1, old
        https = https.replace(old, new)
    https = '#include <LibURL/URL.h>\n#include <LibHTTP/HeaderList.h>\nnamespace NativeWeb { String cookie_request_value(URL::URL const&); void cookie_store_response(URL::URL const&, HTTP::HeaderList const&); }\n' + https
    replace_once('char origin[1024];};', 'char origin[1024];unsigned cookie_length;char cookie[1000];};')
    replace_once('bool tainted=false;ByteString request_origin;', 'bool tainted=false;bool cookie_allowed=false;ByteString request_origin;')
    replace_once('static Optional<URL::URL> delivering_url;', 'static bool delivering_cookie_allowed=false;\nbool response_cookie_allowed(){return delivering_cookie_allowed;}\nstatic Optional<URL::URL> delivering_url;')
    replace_once('auto previous=delivering_url;auto previous_origin=delivering_origin;', 'auto previous_cookie_allowed=delivering_cookie_allowed;delivering_cookie_allowed=job->cookie_allowed&&same_origin(job->initial,job->url);auto previous=delivering_url;auto previous_origin=delivering_origin;')
    replace_once('delivering_url=move(previous);delivering_origin=move(previous_origin);', 'delivering_url=move(previous);delivering_origin=move(previous_origin);delivering_cookie_allowed=previous_cookie_allowed;')
    replace_once('r->magic=magic;r->command=command;r->length=0;r->origin_length=0;', 'r->magic=magic;r->command=command;r->length=0;r->origin_length=0;r->cookie_length=0;__builtin_memset(r->cookie,0,sizeof(r->cookie));')
    replace_once('job->seq=seq;job->snapshot=false;', 'if(job->cookie_allowed&&same_origin(job->initial,job->url)){auto cookie=NativeWeb::cookie_request_value(job->url);r->cookie_length=cookie.byte_count();__builtin_memcpy(r->cookie,cookie.bytes().data(),r->cookie_length);}job->seq=seq;job->snapshot=false;')
    replace_once('unsigned fetch_navigation(URL::URL url,size_t cap,GC::Ref<Completion> callback){return fetch_impl(move(url),cap,callback,true,{});}', '''unsigned fetch_navigation(URL::URL url,size_t cap,URL::URL const& source,GC::Ref<Completion> callback){
 auto eligible=same_origin(url,source);auto ticket=fetch_impl(move(url),cap,callback,true,{});
 if(ticket)for(auto const& job:queue)if(job->id==ticket){job->cookie_allowed=eligible;break;}
 return ticket;
}''')
    replace_once('void cancel(unsigned ticket){', '''unsigned fetch_resource(URL::URL url,size_t cap,URL::URL const& source,GC::Ref<Completion> callback,bool cors,bool credentials){
 auto eligible=credentials&&same_origin(url,source);auto origin=cors?source.origin().serialize().to_byte_string():ByteString{};
 auto ticket=fetch_impl(move(url),cap,callback,false,move(origin));
 if(ticket)for(auto const& job:queue)if(job->id==ticket){job->cookie_allowed=eligible;break;}
 return ticket;
}
void cancel(unsigned ticket){''')
    replace_once('   job->url=target.release_value();send(1,job.ptr());return;', '   if(job->navigation||(job->cookie_allowed&&same_origin(job->initial,job->url)))NativeWeb::cookie_store_response(job->url,*job->headers);\n   if(!same_origin(job->initial,*target))job->cookie_allowed=false;\n   job->url=target.release_value();send(1,job.ptr());return;')
    before = '  if(r->status<200||r->status>=300){printf("NHTTPS|HTTP-ERROR|status=%u\\n",r->status);finish(false);return;}'
    after = '''  if(r->status<200||r->status>=300){
   if(r->status>=400&&(job->navigation||(job->cookie_allowed&&same_origin(job->initial,job->url))))NativeWeb::cookie_store_response(job->url,*job->headers);
   printf("NHTTPS|HTTP-ERROR|status=%u\\n",r->status);finish(false);return;
  }'''
    replace_once(before, after)
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        https = https_report_profile(https)
    (STAGE / 'HTTPS.cpp').write_text(https)
    loader = (BASE / 'ResourceLoader.cpp').read_text()
    before = 'bool allowed_kind=request.destination().has_value()&&(*request.destination()==Fetch::Infrastructure::Request::Destination::Style||*request.destination()==Fetch::Infrastructure::Request::Destination::Script);'
    after = 'bool allowed_kind=request.destination().has_value()&&(*request.destination()==Fetch::Infrastructure::Request::Destination::Style||*request.destination()==Fetch::Infrastructure::Request::Destination::Script||*request.destination()==Fetch::Infrastructure::Request::Destination::Image);'
    if loader.count(before) == 1:
        loader = loader.replace(before, after)
    else:
        assert loader.count(after) == 1, 'base resource loader must either need or already include image destinations'
    loader = '#include <LibHTTP/HeaderList.h>\n#include <LibURL/URL.h>\nnamespace NativeWeb { void cookie_store_response(URL::URL const&, HTTP::HeaderList const&); }\n' + loader
    before = '   if(ok){on_headers_received->function()(headers,status,{}, {},{});on_data_received->function()(Requests::ResponseData::from_bytes(body));}'
    assert loader.count(before) == 1
    loader = loader.replace(before, '   if(ok&&NativeHTTPS::response_cookie_allowed())NativeWeb::cookie_store_response(final,headers);\n' + before)
    before = 'if(cors)NativeHTTPS::fetch_cors(*request.url(),cap,callback,origin);else NativeHTTPS::fetch(*request.url(),cap,callback);return nullptr;'
    assert loader.count(before) == 1
    loader = loader.replace(before, 'NativeHTTPS::fetch_resource(*request.url(),cap,*request.source_url(),callback,cors,request.include_credentials()==HTTP::Cookie::IncludeCredentials::Yes);return nullptr;')
    (STAGE / 'ResourceLoader.cpp').write_text(loader)
    if os.getenv('LADYBIRD_PAGE_LIMIT_DIAGNOSTICS'):
        limits = (BASE / 'page_limits.h').read_text()
        if os.getenv('LADYBIRD_NODES_2048_CANDIDATE'):
            target = '4096' if os.getenv('LADYBIRD_NODES_4096_CANDIDATE') else '2048'
            assert limits.count('nodes=1024') + limits.count(f'nodes={target}') == 1
            limits = limits.replace('nodes=1024', f'nodes={target}')
        before = ' return n<=nodes && reserve<=nodes-n;'
        after = ''' auto ok=n<=nodes && reserve<=nodes-n;
 if(!ok)printf("PAGE-LIMIT|nodes=%zu|bytes=%zu|depth=%zu|formatting=%zu|attrs=%zu|reserve=%zu\\n",n,b,depth,formatting,attrs,reserve);
 return ok;'''
        assert limits.count(before) == 1
        (STAGE / 'page_limits.h').write_text('#include <stdio.h>\n' + limits.replace(before, after))
        parser_boundary_source = ROOT/'experiments/ladybird-native-completion/bridge.cpp' if os.getenv('LADYBIRD_CSP_REPORT_NATIVE') else BASE/'ParserBoundary.cpp'
        parser = parser_boundary_source.read_text()
        if os.getenv('LADYBIRD_NODES_2048_CANDIDATE'):
            target = '4096' if os.getenv('LADYBIRD_NODES_4096_CANDIDATE') else '2048'
            assert parser.count('state().nodes<1024') + parser.count(f'state().nodes<{target}') == 1
            parser = parser.replace('state().nodes<1024', f'state().nodes<{target}')
        before = ' size_t nodes=1,bytes=0;'
        assert parser.count(before) == 1
        parser = parser.replace(before, ' size_t nodes=1,bytes=0,diagnostic_previous=1,diagnostic_peak=0,diagnostic_tokens=0;')
        before = ' VERIFY(state().parser.ptr()==parser);'
        after = ''' VERIFY(state().parser.ptr()==parser);
 auto& diagnostic=state();auto delta=diagnostic.nodes-diagnostic.diagnostic_previous;
 diagnostic.diagnostic_previous=diagnostic.nodes;diagnostic.diagnostic_peak=max(diagnostic.diagnostic_peak,delta);++diagnostic.diagnostic_tokens;'''
        assert parser.count(before) == 1
        parser = parser.replace(before, after)
        before = ' printf("BLOCK|EOF|nodes=%zu|bytes=%zu|scripts=%u|sessions=%zu\\n",s->nodes,s->bytes,s->scripts,sessions.size());'
        after = ''' auto final_delta=s->nodes-s->diagnostic_previous;s->diagnostic_peak=max(s->diagnostic_peak,final_delta);
 printf("PAGE-TOKEN|tokens=%zu|peak-created=%zu|nodes=%zu\\n",s->diagnostic_tokens,s->diagnostic_peak,s->nodes);
''' + before
        assert parser.count(before) == 1
        parser = parser.replace(before, after)
        if os.getenv('LADYBIRD_GC_DIAGNOSTICS'):
            parser = 'extern "C" unsigned long native_gc_reserved();\nextern "C" unsigned long native_gc_live();\n' + parser
            marker = ' printf("PAGE-TOKEN|tokens=%zu|peak-created=%zu|nodes=%zu\\n",s->diagnostic_tokens,s->diagnostic_peak,s->nodes);'
            assert parser.count(marker) == 1
            parser = parser.replace(marker, marker + '\n printf("GC-PROBE|reserved=%lu|live=%lu\\n",native_gc_reserved(),native_gc_live());')
        if os.getenv('LADYBIRD_DOCUMENT_ENCODING_CANDIDATE'):
            marker=' auto parser=GC::Root<Web::HTML::HTMLParser>{Web::HTML::HTMLParser::create_for_decoded_string(document,html,mode,"UTF-8"sv)};'
            assert parser.count(marker)==1
            parser=parser.replace(marker,' auto document_encoding=document.encoding();\n'+marker+'\n if(document_encoding.has_value())document.set_encoding(move(document_encoding));')
        if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
            from csp_native_parser_profile import native_headless_inline_csp_profile
            parser = native_headless_inline_csp_profile(parser)
        (STAGE / 'ParserBoundary.cpp').write_text(parser)
    elif os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        # The CSP candidate changes the custom parser's inline-script path,
        # even when page-limit diagnostics are not enabled.
        from csp_native_parser_profile import native_headless_inline_csp_profile
        parser = native_headless_inline_csp_profile((ROOT/'experiments/ladybird-native-completion/bridge.cpp').read_text())
        (STAGE / 'ParserBoundary.cpp').write_text(parser)
    if os.getenv('LADYBIRD_GC_DIAGNOSTICS'):
        platform = (ROOT / 'build/ladybird-native-vm/platform-vm.cpp').read_text()
        marker = 'static size_t chunk_bytes;'
        assert platform.count(marker) == 1
        platform = platform.replace(marker, marker + '\nstatic size_t diagnostic_live_blocks;\nextern "C" size_t native_gc_live(){return diagnostic_live_blocks*HeapBlock::BLOCK_SIZE;}')
        marker = 'VERIFY(chunk_bytes<=native_gc_pool_size && chunk<=native_gc_pool_size-chunk_bytes);'
        assert platform.count(marker) == 1
        platform = platform.replace(marker, 'if(chunk_bytes>native_gc_pool_size || chunk>native_gc_pool_size-chunk_bytes)printf("GC-PROBE|exhausted|reserved=%zu|live=%zu\\n",chunk_bytes,native_gc_live());'+marker)
        marker = 'auto*p=m_free.take_last();memset(p,0,HeapBlock::BLOCK_SIZE);return p;'
        assert platform.count(marker) == 1
        platform = platform.replace(marker, 'auto*p=m_free.take_last();++diagnostic_live_blocks;memset(p,0,HeapBlock::BLOCK_SIZE);return p;')
        marker = '    memset(p,0,HeapBlock::BLOCK_SIZE);m_free.append(p);'
        assert platform.count(marker) == 1
        platform = platform.replace(marker, '    VERIFY(diagnostic_live_blocks);--diagnostic_live_blocks;memset(p,0,HeapBlock::BLOCK_SIZE);m_free.append(p);')
        (STAGE / 'PlatformGC.cpp').write_text(platform)
    if os.getenv('LADYBIRD_GC_PHASE_DIAGNOSTICS'):
        heap = (ROOT / 'build/ladybird-native-window/source/Libraries/LibGC/Heap.cpp').read_text()
        heap = '#include <stdint.h>\n#include <stdio.h>\nextern "C" uint64_t native_us();\n' + heap
        before = 'void Heap::collect_garbage(CollectionType collection_type, bool print_report)\n{\n    VERIFY(!m_collecting_garbage);\n\n    finish_pending_incremental_sweep();'
        after = 'void Heap::collect_garbage(CollectionType collection_type, bool print_report)\n{\n    VERIFY(!m_collecting_garbage);\n\n    auto profile_start=native_us();finish_pending_incremental_sweep();auto pending_us=native_us()-profile_start;'
        assert heap.count(before) == 1
        heap = heap.replace(before, after)
        start = heap.index('        if (report) {\n            size_t live_block_count = 0;', heap.index('void Heap::collect_garbage('))
        end = heap.index('\n        g_next_incremental_sweep_should_report = report;', start)
        heap = heap[:start] + '''        if (report) {
            printf("GC-PHASE|pending=%llu|roots=%lld|mark=%lld|finalize=%lld|weak=%lld|prune=%lld|callbacks=%lld\\n",
                (unsigned long long)pending_us,(long long)g_phase_timings.gather_roots_us,(long long)g_phase_timings.mark_live_cells_us,
                (long long)g_phase_timings.finalize_unmarked_cells_us,(long long)g_phase_timings.sweep_weak_blocks_us,
                (long long)g_phase_timings.prune_weak_containers_us,(long long)g_phase_timings.sweep_callbacks_us);
        }
''' + heap[end:]
        heap = heap.replace('        g_next_incremental_sweep_should_report = report;', '        g_next_incremental_sweep_should_report = false;', 1)
        (STAGE / 'GCHeap.cpp').write_text(heap)
    if os.getenv('LADYBIRD_NODES_2048_CANDIDATE'):
        css = (BASE / 'NativeCSS.cpp').read_text()
        target = '4096' if os.getenv('LADYBIRD_NODES_4096_CANDIDATE') else '2048'
        assert css.count('if(++count>1024)') + css.count(f'if(++count>{target})') == 1
        css = css.replace('if(++count>1024)', f'if(++count>{target})')
        if os.getenv('LADYBIRD_RADIO_CANDIDATE'):
            marker='input[type=checkbox]{width:13px;height:13px;min-height:0;}'
            assert css.count(marker) == 1
            css = css.replace(marker, marker+'input[type=radio]{width:13px;height:13px;min-height:0;}')
        (STAGE / 'NativeCSS.cpp').write_text(css)
    generated = ROOT / ('build/ladybird-adjacent-bindings/generated' if os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE') else ('build/ladybird-body-bindings/generated' if os.getenv('LADYBIRD_BODY_CHILDREN_CANDIDATE') else 'build/ladybird-cookie-bindings/generated'))
    jobs = [
        ('CookiePage', STAGE / 'CookiePage.cpp', ROOT / 'build/ladybird-native-page/runtime-objects/HeadlessClient.command.json'),
        ('WindowHost', STAGE / 'WindowHost.cpp', ROOT / 'build/ladybird-native-sites/WindowHost.command.json'),
        ('DocumentBinding', generated / 'LibWeb/Bindings/Document.cpp', ROOT / 'build/ladybird-native-network-next/tag_binding_Document.command.json'),
        ('painter', STAGE / 'painter.cpp', ROOT / 'build/ladybird-native-network-next/painter.command.json'),
        ('HTTPS', STAGE / 'HTTPS.cpp', ROOT / 'build/ladybird-native-network-next/HTTPS.command.json'),
        ('ResourceLoader', STAGE / 'ResourceLoader.cpp', ROOT / 'build/ladybird-native-network-next/ResourceLoader.command.json'),
    ]
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'):
        jobs.append(('BrowserStorageRPC', HERE/'browser_storage_rpc.cpp', ROOT/'build/ladybird-native-page/runtime-objects/HeadlessClient.command.json'))
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        from csp_native_script_profile import native_inline_script_csp_profile
        native_script_source = ROOT / 'build/ladybird-native-completion/HTMLScriptElement.cpp'
        native_script = native_inline_script_csp_profile(native_script_source.read_text())
        csp_script = STAGE / 'NativeCSPHTMLScriptElement.cpp'
        csp_script.write_text(native_script)
        jobs.append(('NativeCSPHTMLScriptElement', csp_script, ROOT / 'build/ladybird-native-completion/HTMLScriptElement.command.json'))
        jobs.append(('CSPReportMetaAdapter', HERE/'meta_element_csp_adapter.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
        jobs.append(('CSPReportMetaBinding', generated/'LibWeb/Bindings/HTMLMetaElement.cpp', ROOT/'build/ladybird-native-network-next/tag_binding_Document.command.json'))
        jobs.append(('CSPReportMetaIntrinsic', STAGE/'CSPReportMetaIntrinsic.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
        jobs.append(('CSPReportElementFactory', STAGE/'CSPReportElementFactory.cpp', ROOT/'build/ladybird-native-sites/ElementFactory.command.json'))
        jobs.append(('CSPReportCustomElementNames', STAGE/'CSPReportCustomElementNames.cpp', ROOT/'build/ladybird-native-sites/ElementFactory.command.json'))
        jobs.append(('CSPReportCustomElementInvalidator', ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/CSS/Invalidation/CustomElementInvalidator.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_PAGE_LIMIT_DIAGNOSTICS') or os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        jobs.append(('ParserBoundary', STAGE / 'ParserBoundary.cpp', ROOT / 'build/ladybird-native-network-next/ParserBoundary.command.json'))
    if os.getenv('LADYBIRD_SUBRESOURCE_MIME_CANDIDATE'):
        for name, original in (('SubresourceScripts','Scripts'),('SubresourceLink','HTMLLinkElement'),('SubresourceImages','Images')):
            jobs.append((name,STAGE/(name+'.cpp'),subresource_base/(original+'.command.json')))
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        jobs.append(('CSPReportLinkTransport',STAGE/'CSPReportLinkTransport.cpp',ROOT/'build/ladybird-native-network-next/LinkTransport.command.json'))
    if os.getenv('LADYBIRD_HTML_META_CHARSET_CANDIDATE'):
        jobs.append(('HTMLMetaEncoding',ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/HTML/Parser/HTMLEncodingDetection.cpp',ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_BODY_CHILDREN_CANDIDATE'):
        jobs.append(('BodyChildrenElementBinding', generated/'LibWeb/Bindings/Element.cpp', ROOT/'build/ladybird-native-network-next/tag_binding_Document.command.json'))
    if os.getenv('LADYBIRD_PARENT_NODE_CANDIDATE'):
        jobs.append(('ParentNodeOperations', ROOT/'build/ladybird-native-layout/source/Libraries/LibWeb/DOM/NodeOperations.cpp', ROOT/'build/ladybird-native-layout/objects/LibWeb_DOM_ParentNode.cpp.command.json'))
    if os.getenv('LADYBIRD_SESSION_STORAGE_CANDIDATE'):
        storage_source=ROOT/'build/ladybird-native-layout/source/Libraries/LibWeb'
        layout_port=ROOT/'build/ladybird-native-layout/port/Libraries/LibWeb'
        binding_stage=ROOT/('build/ladybird-adjacent-bindings' if os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE') else 'build/ladybird-cookie-bindings')
        sys.path.insert(0,str(ROOT/'experiments/ladybird-native-layout'))
        from adapt import function as extract_cpp_function
        navigator_window=(ROOT/'build/ladybird-native-network-next/NavigatorWindow.cpp').read_text()
        upstream_window=(storage_source/'HTML/Window.cpp').read_text()
        local_storage_stub='WebIDL::ExceptionOr<GC::Ref<Storage>> Window::local_storage()\n{\nprintf("WINDOW|DENY|unprovided-window-service\\n");VERIFY_NOT_REACHED();\n}'
        assert navigator_window.count(local_storage_stub)==1
        navigator_window=navigator_window.replace(local_storage_stub,extract_cpp_function(upstream_window,'WebIDL::ExceptionOr<GC::Ref<Storage>> Window::local_storage()'))
        session_storage_stub='WebIDL::ExceptionOr<GC::Ref<Storage>> Window::session_storage()\n{\nprintf("WINDOW|DENY|unprovided-window-service\\n");VERIFY_NOT_REACHED();\n}'
        assert navigator_window.count(session_storage_stub)==1
        navigator_window=navigator_window.replace(session_storage_stub,extract_cpp_function(upstream_window,'WebIDL::ExceptionOr<GC::Ref<Storage>> Window::session_storage()'))
        navigator_window_stub=extract_cpp_function(navigator_window,'void Window::for_each_active(')
        assert 'VERIFY_NOT_REACHED' in navigator_window_stub
        navigator_window=navigator_window.replace(navigator_window_stub,extract_cpp_function(upstream_window,'void Window::for_each_active('))
        navigator_window='#include <LibWeb/HTML/Storage.h>\n#include <LibWeb/StorageAPI/StorageBottle.h>\n'+navigator_window
        session_window_source=STAGE/'NavigatorWindowStorage.cpp'
        session_window_source.write_text(navigator_window)
        # The reduced headless profile does not otherwise need this upstream
        # mutator. Reuse it for active-document swaps within a retained tab.
        navigable_source=(storage_source/'HTML/Navigable.cpp').read_text()
        active_document_method=extract_cpp_function(navigable_source,'void Navigable::set_active_document(')
        active_document_source=STAGE/'NavigableActiveDocument.cpp'
        active_document_source.write_text('#include <LibWeb/HTML/Navigable.h>\n#include <LibWeb/DOM/Document.h>\nnamespace Web::HTML {\n'+active_document_method+'\n}\n')
        # The reduced upstream profile does not link the full Window mixin
        # translation unit. Keep these security-context getters as focused
        # upstream methods so Web IDL bindings can expose real document state.
        window_mixin_source=storage_source/'HTML/WindowOrWorkerGlobalScope.cpp'
        window_mixin=window_mixin_source.read_text()
        origin_method=extract_cpp_function(window_mixin,'String WindowOrWorkerGlobalScopeMixin::origin() const')
        secure_context_method=extract_cpp_function(window_mixin,'bool WindowOrWorkerGlobalScopeMixin::is_secure_context() const')
        (STAGE/'WindowOrigin.cpp').write_text('#include <LibWeb/HTML/WindowOrWorkerGlobalScope.h>\nnamespace Web::HTML {\n'+origin_method+'\n}\n')
        (STAGE/'WindowSecureContext.cpp').write_text('#include <LibWeb/HTML/WindowOrWorkerGlobalScope.h>\n#include <LibWeb/HTML/Scripting/Environments.h>\nnamespace Web::HTML {\n'+secure_context_method+'\n}\n')
        # The desktop-derived profile omits worker agents. Provide the
        # upstream secure-context rule for its supported top-level Window
        # environment without importing WorkerGlobalScope's desktop services.
        secure_context_source=STAGE/'StorageEnvironmentSecureContext.cpp'
        secure_context_source.write_text('''#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/SecureContexts/AbstractOperations.h>
namespace Web::HTML {
bool is_secure_context(Environment const& environment)
{
    return SecureContexts::is_url_potentially_trustworthy(environment.top_level_creation_url.value()) == SecureContexts::Trustworthiness::PotentiallyTrustworthy;
}
}
''')
        # QuotaExceededError is new to the storage binding surface. Compile
        # its generated binding and only its generated intrinsic specialization
        # rather than pulling in all of IntrinsicDefinitions.cpp.
        intrinsic_definitions=(ROOT/'build/ladybird-native-layout/generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
        namespace_marker='namespace Web::Bindings {'
        assert intrinsic_definitions.count(namespace_marker)==1
        specialization='template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<QuotaExceededErrorPrototype>(JS::Realm& realm)'
        from native_link_profile import extract_template_specialization
        quota_intrinsic=extract_template_specialization(intrinsic_definitions,specialization)
        quota_intrinsic_source=STAGE/'QuotaExceededErrorIntrinsic.cpp'
        quota_intrinsic_source.write_text(intrinsic_definitions[:intrinsic_definitions.index(namespace_marker)]+namespace_marker+'\n'+quota_intrinsic+'\n}\n')
        jobs += [
            ('WindowSessionStorageBinding', generated/'LibWeb/Bindings/Window.cpp', ROOT/'build/ladybird-native-network-next/tag_binding_Document.command.json'),
            ('StorageBinding', generated/'LibWeb/Bindings/Storage.cpp', ROOT/'build/ladybird-native-network-next/tag_binding_Document.command.json'),
            ('StorageEventBinding', generated/'LibWeb/Bindings/StorageEvent.cpp', ROOT/'build/ladybird-native-network-next/tag_binding_Document.command.json'),
            ('StorageIntrinsic', binding_stage/'StorageIntrinsic.cpp', ROOT/'build/ladybird-native-network-next/tag_CollectionIntrinsic.command.json'),
            ('StorageEventIntrinsic', binding_stage/'StorageEventIntrinsic.cpp', ROOT/'build/ladybird-native-network-next/tag_CollectionIntrinsic.command.json'),
            ('StorageImplementation', storage_source/'HTML/Storage.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('StorageEvent', storage_source/'HTML/StorageEvent.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('StorageBottle', storage_source/'StorageAPI/StorageBottle.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('StorageShelf', storage_source/'StorageAPI/StorageShelf.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('StorageEndpoint', storage_source/'StorageAPI/StorageEndpoint.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('StorageKey', storage_source/'StorageAPI/StorageKey.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('StorageSecureContextOperations', layout_port/'SecureContexts/AbstractOperations.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('StorageEnvironmentSecureContext', secure_context_source, ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('QuotaExceededErrorImplementation', layout_port/'WebIDL/QuotaExceededError.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('QuotaExceededErrorBinding', generated/'LibWeb/Bindings/QuotaExceededError.cpp', ROOT/'build/ladybird-native-selection/binding_HTMLInputElement.command.json'),
            ('QuotaExceededErrorIntrinsic', quota_intrinsic_source, ROOT/'build/ladybird-native-selection/binding_HTMLInputElement.command.json'),
            ('NavigatorWindowStorage', session_window_source, ROOT/'build/ladybird-native-network-next/tag_NavigatorWindow.command.json'),
            ('NavigableActiveDocument', active_document_source, ROOT/'build/ladybird-native-layout/objects/profile_Navigable.cpp.command.json'),
            ('WindowOrigin', STAGE/'WindowOrigin.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('WindowSecureContext', STAGE/'WindowSecureContext.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
        ]
    if os.getenv('LADYBIRD_CHILD_NODE_CANDIDATE'):
        for interface in ('CharacterData', 'DocumentType', 'DocumentFragment'):
            jobs.append(('NodeMixin'+interface+'Binding', generated/f'LibWeb/Bindings/{interface}.cpp', ROOT/'build/ladybird-native-selection/binding_HTMLInputElement.command.json'))
    if os.getenv('LADYBIRD_ADJACENT_DEPS_PROBE'):
        for name,relative in ADJACENT_DEP_SOURCES:
            jobs.append((name,ROOT/'build/ladybird-native-sites/source/Libraries'/relative,ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
        jobs.append(('AdjacentNamedEntities',STAGE/'adjacent-generated/LibWeb/HTML/Parser/NamedCharacterReferences.cpp',ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
        jobs.append(('AdjacentWorkerMixin',STAGE/'AdjacentWorkerMixin.cpp',ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_ADJACENT_BINDING_PROBE'):
        for name,relative in (('AdjacentCDATA','DOM/CDATASection.cpp'),('AdjacentProcessingInstruction','DOM/ProcessingInstruction.cpp'),('AdjacentEntities','HTML/Parser/Entities.cpp')):
            jobs.append((name,ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb'/relative,ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
        for name in ADJACENT_BINDING_TYPES:
            jobs.append(('AdjacentBinding'+name,generated/('LibWeb/Bindings/'+name+'.cpp'),ROOT/'build/ladybird-native-selection/binding_HTMLInputElement.command.json'))
            jobs.append(('AdjacentIntrinsic'+name,ROOT/'build/ladybird-adjacent-bindings'/(name+'Intrinsic.cpp'),ROOT/'build/ladybird-native-network-next/tag_CollectionIntrinsic.command.json'))
    if os.getenv('LADYBIRD_ADJACENT_FETCH_PROBE'):
        for name,relative in ADJACENT_FETCH_SOURCES:
            jobs.append((name,ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb'/relative,ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        for name,relative in (('CSPReportFetchURL','Fetch/Infrastructure/URL.cpp'),('CSPReportInfraJSON','Infra/JSON.cpp'),('CSPReportFetchRequest','Fetch/Infrastructure/HTTP/Requests.cpp'),('CSPReportViolationEvent','ContentSecurityPolicy/SecurityPolicyViolationEvent.cpp'),('CSPReportBlocking','ContentSecurityPolicy/BlockingAlgorithms.cpp'),('CSPReportDirectiveOperations','ContentSecurityPolicy/Directives/DirectiveOperations.cpp'),('CSPReportKeywords','ContentSecurityPolicy/Directives/KeywordSources.cpp')):
            jobs.append((name,ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb'/relative,ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
        csp_source = ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb'
        already_added = {'DirectiveFactory.cpp', 'DirectiveOperations.cpp', 'KeywordSources.cpp', 'Names.cpp'}
        for source in sorted((csp_source/'ContentSecurityPolicy/Directives').glob('*.cpp')):
            if source.name not in already_added:
                jobs.append(('CSPReportDirective'+source.stem, source, ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
        jobs.append(('CSPReportSandboxing', csp_source/'HTML/SandboxingFlagSet.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
        jobs.append(('CSPReportHTTPHeader', ROOT/'build/ladybird-native-sites/source/Libraries/LibHTTP/Header.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_NODES_2048_CANDIDATE'):
        jobs.append(('NativeCSS', STAGE / 'NativeCSS.cpp', ROOT / 'build/ladybird-native-selection/NativeCSS.command.json'))
    if os.getenv('LADYBIRD_GC_DIAGNOSTICS'):
        jobs.append(('PlatformGC', STAGE / 'PlatformGC.cpp', ROOT / 'build/ladybird-native-vm/support-objects/platform-vm.cpp.command.json'))
    if os.getenv('LADYBIRD_GC_PHASE_DIAGNOSTICS'):
        jobs.append(('GCHeap', STAGE / 'GCHeap.cpp', ROOT / 'build/ladybird-native-sites/WindowHost.command.json'))
    if os.getenv('LADYBIRD_RADIO_CANDIDATE'):
        jobs.append(('RadioHTMLInputElement', STAGE / 'RadioHTMLInputElement.cpp', ROOT / 'build/ladybird-native-selection/HTMLInputElement.command.json'))
    if os.getenv('LADYBIRD_NODES_4096_CANDIDATE'):
        jobs.append(('LayoutHost4096', STAGE/'LayoutHost4096.cpp', ROOT/'build/ladybird-native-sites/LayoutHost.command.json'))
    if os.getenv('LADYBIRD_INLINE_EVENT_CANDIDATE'):
        jobs.append(('InlineEventHTMLElement', STAGE/'InlineEventHTMLElement.cpp', ROOT/'build/ladybird-native-selection/HTMLElement.command.json'))
        for name,relative in (('InlineEventHandler','HTML/EventHandler.cpp'),('InlineEventFrameSet','HTML/HTMLFrameSetElement.cpp'),('InlineEventBeforeUnload','HTML/BeforeUnloadEvent.cpp'),('InlineEventCSP','ContentSecurityPolicy/BlockingAlgorithms.cpp'),('InlineEventCSPOperations','ContentSecurityPolicy/Directives/DirectiveOperations.cpp'),('InlineEventCSPViolation','ContentSecurityPolicy/Violation.cpp'),('InlineEventCSPKeywords','ContentSecurityPolicy/Directives/KeywordSources.cpp'),('InlineEventCSPNames','ContentSecurityPolicy/Directives/Names.cpp'),('InlineEventCSPPolicy','ContentSecurityPolicy/Policy.cpp'),('InlineEventCSPFactory','ContentSecurityPolicy/Directives/DirectiveFactory.cpp'),('InlineEventGamepadNames','Gamepad/EventNames.cpp')):
            jobs.append((name,ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb'/relative,ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
        for name in ('HTMLFrameSetElement','BeforeUnloadEvent'):
            jobs.append(('InlineBinding'+name,generated/('LibWeb/Bindings/'+name+'.cpp'),ROOT/'build/ladybird-native-selection/binding_HTMLInputElement.command.json'))
            jobs.append(('InlineIntrinsic'+name,ROOT/'build/ladybird-cookie-bindings'/(name+'Intrinsic.cpp'),ROOT/'build/ladybird-native-network-next/tag_CollectionIntrinsic.command.json'))
    if os.getenv('LADYBIRD_CSP_FETCH_LINK_PROBE'):
        for name, relative in (('CSPFetchURL', 'Fetch/Infrastructure/URL.cpp'), ('CSPInfraJSON', 'Infra/JSON.cpp'), ('CSPFetchRequest', 'Fetch/Infrastructure/HTTP/Requests.cpp'), ('CSPFetchAlgorithms', 'Fetch/Infrastructure/FetchAlgorithms.cpp'), ('CSPFetching', 'Fetch/Fetching/Fetching.cpp'), ('CSPWorkerGlobalScope', 'HTML/WorkerGlobalScope.cpp'), ('CSPViolationEvent', 'ContentSecurityPolicy/SecurityPolicyViolationEvent.cpp')):
            jobs.append((name, ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb'/relative, ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_FETCH_CORE_LINK_PROBE'):
        for name, relative in FETCH_CORE_SOURCES:
            jobs.append((name, ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb'/relative, ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_FETCH_STREAM_LINK_PROBE'):
        for name, relative in FETCH_STREAM_SOURCES:
            jobs.append((name, ROOT/'build/ladybird-native-sites/source/Libraries'/relative, ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    elif os.getenv('LADYBIRD_UPSTREAM_HEADER_CANDIDATE') or os.getenv('LADYBIRD_UPSTREAM_MIME_CANDIDATE'):
        jobs.append(('FetchHTTPHeader', ROOT/'build/ladybird-native-sites/source/Libraries/LibHTTP/Header.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_FETCH_WRITABLE_LINK_PROBE'):
        for name, relative in FETCH_WRITABLE_STREAM_SOURCES:
            jobs.append((name, ROOT/'build/ladybird-native-sites/source/Libraries'/relative, ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_FETCH_PLATFORM_WEB_LINK_PROBE'):
        for name, relative in FETCH_PLATFORM_WEB_SOURCES:
            source = STAGE/'FetchMessagePort.cpp' if name == 'FetchMessagePort' else STAGE/'NativeSRI.cpp' if name == 'FetchSRI' and os.getenv('LADYBIRD_SRI_NATIVE_LINK_PROBE') else ROOT/'build/ladybird-native-sites/source/Libraries'/relative
            jobs.append((name, source, ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_SCRIPT_SRI_CANDIDATE'):
        jobs.append(('ScriptSRI', STAGE/'NativeSRI.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_UPSTREAM_MIME_CANDIDATE') and not os.getenv('LADYBIRD_FETCH_CORE_LINK_PROBE'):
        jobs.append(('FetchCoreMIME', ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/Fetch/Infrastructure/HTTP/MIME.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'))
    if os.getenv('LADYBIRD_LABEL_CANDIDATE'):
        jobs += [
            ('LabelElementFactory', STAGE/'LabelElementFactory.cpp', ROOT/'build/ladybird-native-sites/ElementFactory.command.json'),
            ('HTMLLabelElement', STAGE/'HTMLLabelElement.cpp', ROOT/'build/ladybird-native-fragments/HTMLParser.command.json'),
            ('LabelBinding', generated/'LibWeb/Bindings/HTMLLabelElement.cpp', ROOT/'build/ladybird-native-selection/binding_HTMLInputElement.command.json'),
            ('LabelIntrinsic', ROOT/'build/ladybird-cookie-bindings/LabelIntrinsic.cpp', ROOT/'build/ladybird-native-network-next/tag_CollectionIntrinsic.command.json'),
        ]
    if os.getenv('LADYBIRD_VISIBILITY_CANDIDATE'):
        jobs.append(('VisibilityCSSParser', STAGE/'VisibilityCSSParser.cpp', ROOT/'build/ladybird-native-selection/CSSParser.command.json'))
        jobs.append(('VisibilityCSSStyleProperties', STAGE/'VisibilityCSSStyleProperties.cpp', ROOT/'build/ladybird-native-selection/CSSStyleProperties.command.json'))
    for name, source, recipe in jobs:
        cmd = json.loads(recipe.read_text())
        cmd[1:1] = ['-I', str(STAGE), '-I', str(generated), '-I', str(BASE), '-I', str(HERE)]
        if name in ('BrowserStorageRPC', 'painter') and os.getenv('LADYBIRD_ENCRYPTED_STORAGE_FAILURE_TEST'):
            cmd[1:1] = ['-DNATIVE_BROWSER_STORAGE_FAILURE_TEST']
        if name in ('BrowserStorageRPC', 'painter') and os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CORRUPTION_TEST'):
            cmd[1:1] = ['-DNATIVE_BROWSER_STORAGE_CORRUPTION_TEST']
        if name in ('BrowserStorageRPC', 'painter') and os.getenv('LADYBIRD_ENCRYPTED_STORAGE_COW_INTERRUPTION_PHASE'):
            phase = int(os.environ['LADYBIRD_ENCRYPTED_STORAGE_COW_INTERRUPTION_PHASE'])
            if phase not in (1, 2, 3):
                raise RuntimeError('COW interruption phase must be 1, 2, or 3')
            cmd[1:1] = [
                '-DNATIVE_BROWSER_STORAGE_COW_INTERRUPTION_TEST',
                f'-DNATIVE_BROWSER_STORAGE_COW_INTERRUPTION_PHASE={phase}',
            ]
        if name in ('BrowserStorageRPC', 'painter') and os.getenv('LADYBIRD_ENCRYPTED_STORAGE_LEGACY_TEST'):
            mode = os.environ['LADYBIRD_ENCRYPTED_STORAGE_LEGACY_TEST']
            if mode not in ('clear', 'occupied', 'history-occupied'):
                raise RuntimeError('legacy storage test mode must be clear, occupied, or history-occupied')
            if mode in ('occupied', 'history-occupied'):
                cmd[1:1] = ['-DNATIVE_BROWSER_STORAGE_LEGACY_TEST_OCCUPIED', '-DNATIVE_BROWSER_STORAGE_LEGACY_TEST']
            else:
                cmd[1:1] = ['-DNATIVE_BROWSER_STORAGE_LEGACY_TEST']
        if name == 'SubresourceImages':
            image_overlay = STAGE/'image-overlay/LibWeb/HTML'
            image_overlay.mkdir(parents=True, exist_ok=True)
            for header in ('ImageRequest.h','SharedResourceRequest.h'):
                shutil.copyfile(ROOT/'build/ladybird-native-images/source/Libraries/LibWeb/HTML'/header,image_overlay/header)
            cmd[1:1] = ['-I', str(STAGE/'image-overlay')]
        if (name == 'FetchSRI' and os.getenv('LADYBIRD_SRI_NATIVE_LINK_PROBE')) or name == 'ScriptSRI':
            cmd[1:1] = ['-I', str(HERE/'sri-port')]
        if name == 'CSPReportDirectiveOperations':
            cmd[1:1] = ['-I', str(HERE/'sri-port')]
        if os.getenv('LADYBIRD_ADJACENT_DEPS_PROBE'):
            cmd[1:1] = ['-I', str(STAGE/'adjacent-generated')]
        if os.getenv('LADYBIRD_HTML_META_CHARSET_CANDIDATE'):
            cmd[1:1] = ['-I', str(STAGE/'meta-generated')]
        if os.getenv('LADYBIRD_NATIVE_LIBXML_PROBE'):
            cmd[1:1] = ['-I', str(ROOT/'build/ladybird-libxml-native-probe'), '-I', '/Volumes/untitled/github/ladybird/Build/vcpkg/buildtrees/libxml2/src/v2.13.8-66cf7e0652.clean/include']
        if '-MF' in cmd: cmd[cmd.index('-MF') + 1] = str(STAGE / (name + '.d'))
        cmd[cmd.index('-c') + 1] = str(source)
        cmd[cmd.index('-o') + 1] = str(STAGE / (name + '.o'))
        with (STAGE / (name + '.log')).open('w') as log:
            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT)
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'):
        manifest = json.loads((ROOT/'build/ladybird-native-fragments/build.json').read_text())
        sdk = next(Path(p).parent.parent for p in manifest['inputs'] if p.endswith('/bin/microkit'))
        c_compiler = Path(json.loads((ROOT/'build/ladybird-native-page/runtime-objects/HeadlessClient.command.json').read_text())[0]).with_name('clang')
        c_cmd = [str(c_compiler), '-target', 'aarch64-none-elf', '-std=gnu11', '-ffreestanding',
            '-I', str(sdk/'board/qemu_virt_aarch64_el1/smp-debug/include'), '-c', str(HERE/'browser_storage_ipc.c'),
            '-o', str(STAGE/'BrowserStorageIPC.o')]
        with (STAGE/'BrowserStorageIPC.log').open('w') as log:
            subprocess.run(c_cmd, check=True, stdout=log, stderr=subprocess.STDOUT)
    link = json.loads((BASE / 'link-command.json').read_text())
    replacements = {
        str(ROOT / 'build/ladybird-native-sites/WindowHost.o'): str(STAGE / 'WindowHost.o'),
        str(BASE / 'painter.o'): str(STAGE / 'painter.o'),
        str(BASE / 'HTTPS.o'): str(STAGE / 'HTTPS.o'),
        str(ROOT / 'build/ladybird-native-layout/objects/LibURL_URL.cpp.o'): str(INVENTORY / 'URL.o'),
        str(ROOT / 'build/ladybird-native-window/PublicSuffix.o'): str(INVENTORY / 'PublicSuffix.o'),
    }
    document_binding_matches = [arg for arg in link if Path(arg).name in ('tag_binding_Document.o', 'binding_Document.o', 'DocumentClassCollectionBinding.o')]
    assert len(document_binding_matches) == 1, ('native Document binding object', document_binding_matches)
    replacements[document_binding_matches[0]] = str(STAGE / 'DocumentBinding.o')
    if os.getenv('LADYBIRD_SESSION_STORAGE_CANDIDATE'):
        window_binding_matches=[arg for arg in link if Path(arg).name == 'tag_binding_Window.o']
        assert len(window_binding_matches)==1, ('native Window binding object',window_binding_matches)
        replacements[window_binding_matches[0]]=str(STAGE/'WindowSessionStorageBinding.o')
        window_service_matches=[arg for arg in link if Path(arg).name == 'tag_NavigatorWindow.o']
        assert len(window_service_matches)==1, ('native Window service object',window_service_matches)
        replacements[window_service_matches[0]]=str(STAGE/'NavigatorWindowStorage.o')
        link.append(str(STAGE/'NavigableActiveDocument.o'))
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        original = str(ROOT / 'build/ladybird-native-completion/HTMLScriptElement.o')
        assert link.count(original) == 1, 'native HTMLScriptElement object is missing or duplicated in the candidate link'
        replacements[original] = str(STAGE / 'NativeCSPHTMLScriptElement.o')
        link_transport = str(BASE / 'LinkTransport.o')
        assert link.count(link_transport) == 1, 'native LinkTransport object is missing or duplicated in the candidate link'
        replacements[link_transport] = str(STAGE / 'CSPReportLinkTransport.o')
    resource_loader_matches = [arg for arg in link if Path(arg).name in ('ResourceLoader.o', 'NativeResourceLoader.o')]
    assert len(resource_loader_matches) == 1, ('native resource loader object', resource_loader_matches)
    replacements[resource_loader_matches[0]] = str(STAGE / 'ResourceLoader.o')
    if os.getenv('LADYBIRD_PAGE_LIMIT_DIAGNOSTICS'):
        parser_matches = [arg for arg in link if Path(arg).name == 'ParserBoundary.o']
        assert len(parser_matches) == 1, parser_matches
        replacements[parser_matches[0]] = str(STAGE / 'ParserBoundary.o')
    elif os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        parser_matches = [arg for arg in link if Path(arg).name == 'ParserBoundary.o']
        assert len(parser_matches) == 1, parser_matches
        replacements[parser_matches[0]] = str(STAGE / 'ParserBoundary.o')
    if os.getenv('LADYBIRD_SUBRESOURCE_MIME_CANDIDATE'):
        for name, original in (('SubresourceScripts','Scripts'),('SubresourceLink','HTMLLinkElement'),('SubresourceImages','Images')):
            matches = [arg for arg in link if Path(arg).name == original + '.o']
            assert len(matches) == 1, (original, matches)
            replacements[matches[0]] = str(STAGE / (name + '.o'))
        for name in ('HTMLImageElement','ImageRequest','SharedResourceRequest'):
            matches = [arg for arg in link if Path(arg).name == name + '.o']
            assert len(matches) == 1, (name,matches)
            replacements[matches[0]] = str(ROOT/'build/ladybird-native-images'/(name+'.o'))
        image_cors = str(ROOT/'build/ladybird-native-images'/'CORSSettingAttribute.o')
        assert image_cors not in link, 'native image CORS attribute object is already linked'
        link.append(image_cors)
    if os.getenv('LADYBIRD_BODY_CHILDREN_CANDIDATE'):
        element_binding_matches = [arg for arg in link if Path(arg).name in ('binding_Element.o', 'DOMElementBinding.o')]
        assert len(element_binding_matches) == 1, ('native Element binding object', element_binding_matches)
        replacements[element_binding_matches[0]] = str(STAGE/'BodyChildrenElementBinding.o')
    if os.getenv('LADYBIRD_PARENT_NODE_CANDIDATE'):
        link.append(str(STAGE/'ParentNodeOperations.o'))
    if os.getenv('LADYBIRD_CHILD_NODE_CANDIDATE'):
        for interface, original in (
            ('CharacterData', 'CharacterDataMutationBinding.o'),
            ('DocumentType', 'generated_LibWeb_Bindings_DocumentType.cpp.o'),
            ('DocumentFragment', 'generated_LibWeb_Bindings_DocumentFragment.cpp.o'),
        ):
            matches=[arg for arg in link if Path(arg).name == original]
            assert len(matches)==1, (original, matches)
            replacements[matches[0]]=str(STAGE/f'NodeMixin{interface}Binding.o')
    if os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE'):
        assert str(BASE/'SVGElement.o') in link, 'base must link the upstream Element implementation profile'
        assert str(BASE/'HTMLParserFragmentScripts.o') in link, 'base must link the upstream fragment-aware HTML parser'
    if os.getenv('LADYBIRD_NODES_2048_CANDIDATE'):
        replacements[str(BASE / 'NativeCSS.o')] = str(STAGE / 'NativeCSS.o')
    if os.getenv('LADYBIRD_GC_DIAGNOSTICS'):
        replacements[str(ROOT / 'build/ladybird-native-vm/support-objects/platform-vm.cpp.o')] = str(STAGE / 'PlatformGC.o')
    if os.getenv('LADYBIRD_GC_PHASE_DIAGNOSTICS'):
        replacements[str(ROOT / 'build/ladybird-native-window/GCHeap.o')] = str(STAGE / 'GCHeap.o')
    if os.getenv('LADYBIRD_RADIO_CANDIDATE'):
        replacements[str(BASE / 'SearchHTMLInputElement.o')] = str(STAGE / 'RadioHTMLInputElement.o')
    if os.getenv('LADYBIRD_NODES_4096_CANDIDATE'):
        replacements[str(ROOT/'build/ladybird-native-sites/LayoutHost.o')] = str(STAGE/'LayoutHost4096.o')
    if os.getenv('LADYBIRD_INLINE_EVENT_CANDIDATE'):
        replacements[str(ROOT/'build/ladybird-native-selection/HTMLElement.o')] = str(STAGE/'InlineEventHTMLElement.o')
    if os.getenv('LADYBIRD_LABEL_CANDIDATE'):
        replacements[str(ROOT/'build/ladybird-native-sites/ElementFactory.o')] = str(STAGE/'LabelElementFactory.o')
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        replacements[str(ROOT/'build/ladybird-native-sites/ElementFactory.o')] = str(STAGE/'CSPReportElementFactory.o')
    if os.getenv('LADYBIRD_VISIBILITY_CANDIDATE'):
        replacements[str(ROOT/'build/ladybird-native-selection/CSSParser.o')] = str(STAGE/'VisibilityCSSParser.o')
        replacements[str(ROOT/'build/ladybird-native-selection/CSSStyleProperties.o')] = str(STAGE/'VisibilityCSSStyleProperties.o')
    if os.getenv('LADYBIRD_FETCH_CORE_LINK_PROBE'):
        replacements[str(ROOT/'build/ladybird-native-sites/Responses.o')] = str(STAGE/'FetchCoreResponses.o')
    unmatched_replacements = [name for name in replacements if link.count(name) != 1]
    assert not unmatched_replacements, ('candidate object replacements are missing or duplicated', unmatched_replacements)
    link = [replacements.get(arg, arg) for arg in link]
    link[link.index('-o') + 1] = str(STAGE / 'libweb_probe.elf')
    link.extend(str(INVENTORY / (name + '.o')) for name in ('ParsedCookie', 'CookieJar'))
    link.append(str(STAGE / 'CookiePage.o'))
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'):
        link.extend((str(STAGE/'BrowserStorageRPC.o'),str(STAGE/'BrowserStorageIPC.o')))
    if os.getenv('LADYBIRD_SESSION_STORAGE_CANDIDATE'):
        link.extend(str(STAGE/(name+'.o')) for name in ('StorageBinding','StorageEventBinding','StorageIntrinsic','StorageEventIntrinsic','StorageImplementation','StorageEvent','StorageBottle','StorageShelf','StorageEndpoint','StorageKey','StorageSecureContextOperations','StorageEnvironmentSecureContext','QuotaExceededErrorImplementation','QuotaExceededErrorBinding','QuotaExceededErrorIntrinsic','WindowOrigin','WindowSecureContext'))
    if os.getenv('LADYBIRD_LABEL_CANDIDATE'):
        link.extend(str(STAGE/(name+'.o')) for name in ('HTMLLabelElement','LabelBinding','LabelIntrinsic'))
    if os.getenv('LADYBIRD_INLINE_EVENT_CANDIDATE'):
        link.extend(str(STAGE/(name+'.o')) for name in ('InlineEventHandler','InlineEventFrameSet','InlineEventBeforeUnload','InlineEventCSP','InlineEventCSPOperations','InlineEventCSPViolation','InlineEventCSPKeywords','InlineEventCSPNames','InlineEventCSPPolicy','InlineEventCSPFactory','InlineEventGamepadNames','InlineBindingHTMLFrameSetElement','InlineBindingBeforeUnloadEvent','InlineIntrinsicHTMLFrameSetElement','InlineIntrinsicBeforeUnloadEvent'))
    if os.getenv('LADYBIRD_CSP_FETCH_LINK_PROBE'):
        link.extend(str(STAGE/(name+'.o')) for name in ('CSPFetchURL','CSPInfraJSON','CSPFetchRequest','CSPFetchAlgorithms','CSPFetching','CSPWorkerGlobalScope','CSPViolationEvent'))
    if os.getenv('LADYBIRD_FETCH_CORE_LINK_PROBE'):
        link.extend(str(STAGE/(name+'.o')) for name, _ in FETCH_CORE_SOURCES if name != 'FetchCoreResponses')
    if os.getenv('LADYBIRD_FETCH_STREAM_LINK_PROBE'):
        link.extend(str(STAGE/(name+'.o')) for name, _ in FETCH_STREAM_SOURCES)
    elif os.getenv('LADYBIRD_UPSTREAM_HEADER_CANDIDATE') or os.getenv('LADYBIRD_UPSTREAM_MIME_CANDIDATE'):
        link.append(str(STAGE/'FetchHTTPHeader.o'))
    if os.getenv('LADYBIRD_FETCH_WRITABLE_LINK_PROBE'):
        link.extend(str(STAGE/(name+'.o')) for name, _ in FETCH_WRITABLE_STREAM_SOURCES)
    if os.getenv('LADYBIRD_FETCH_PLATFORM_WEB_LINK_PROBE'):
        link.extend(str(STAGE/(name+'.o')) for name, _ in FETCH_PLATFORM_WEB_SOURCES)
    if os.getenv('LADYBIRD_SRI_NATIVE_LINK_PROBE'):
        link.extend(str(ROOT/'build/ladybird-libxml-runtime-probe'/('sri-'+part+'.o')) for part in ('sha256','sha512','platform_util'))
    if os.getenv('LADYBIRD_SCRIPT_SRI_CANDIDATE'):
        link.append(str(STAGE/'ScriptSRI.o'))
        link.extend(str(ROOT/'build/ladybird-libxml-runtime-probe'/('sri-'+part+'.o')) for part in ('sha256','sha512','platform_util'))
    if os.getenv('LADYBIRD_UPSTREAM_MIME_CANDIDATE') and not os.getenv('LADYBIRD_FETCH_CORE_LINK_PROBE'):
        link.append(str(STAGE/'FetchCoreMIME.o'))
    if os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE'):
        # The current tokenizer candidate already links upstream fragment
        # algorithms, a fragment-aware parser, Trusted Types/CSP services,
        # and their generated interfaces. This combined candidate changes
        # only the generated Element binding surface.
        assert str(BASE/'SVGElement.o') in link
        assert str(BASE/'HTMLParserFragmentScripts.o') in link
    if os.getenv('LADYBIRD_ADJACENT_DEPS_PROBE'):
        link.extend(str(STAGE/(name+'.o')) for name,_ in ADJACENT_DEP_SOURCES)
        link.append(str(STAGE/'AdjacentNamedEntities.o'))
        link.append(str(STAGE/'AdjacentWorkerMixin.o'))
    if os.getenv('LADYBIRD_NATIVE_LIBXML_PROBE'):
        link.append(str(ROOT/'build/ladybird-libxml-native-probe/libxml2.a'))
    if os.getenv('LADYBIRD_ADJACENT_BINDING_PROBE'):
        link.extend(str(STAGE/(name+'.o')) for name in ('AdjacentCDATA','AdjacentProcessingInstruction','AdjacentEntities'))
        for name in ADJACENT_BINDING_TYPES:
            link.extend([str(STAGE/('AdjacentBinding'+name+'.o')),str(STAGE/('AdjacentIntrinsic'+name+'.o'))])
    if os.getenv('LADYBIRD_ADJACENT_FETCH_PROBE'):
        link.extend(str(STAGE/(name+'.o')) for name,_ in ADJACENT_FETCH_SOURCES)
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        link.extend(str(STAGE/(name+'.o')) for name in ('CSPReportFetchURL','CSPReportInfraJSON','CSPReportFetchRequest','CSPReportViolationEvent','CSPReportBlocking','CSPReportDirectiveOperations','CSPReportKeywords'))
        link.extend(str(STAGE/(name+'.o')) for name in ('CSPReportMetaAdapter','CSPReportMetaBinding','CSPReportMetaIntrinsic','CSPReportCustomElementNames','CSPReportCustomElementInvalidator'))
        csp_sources = ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/ContentSecurityPolicy/Directives'
        already_added = {'DirectiveFactory.cpp', 'DirectiveOperations.cpp', 'KeywordSources.cpp', 'Names.cpp'}
        link.extend(str(STAGE/('CSPReportDirective'+source.stem+'.o')) for source in sorted(csp_sources.glob('*.cpp')) if source.name not in already_added)
        csp_common = ['CSPReportSandboxing']
        if not (os.getenv('LADYBIRD_UPSTREAM_HEADER_CANDIDATE') or os.getenv('LADYBIRD_UPSTREAM_MIME_CANDIDATE')):
            csp_common.append('CSPReportHTTPHeader')
        link.extend(str(STAGE/(name+'.o')) for name in csp_common)
        sri_runtime = ROOT/'build/ladybird-libxml-runtime-probe'
        if not os.getenv('LADYBIRD_SCRIPT_SRI_CANDIDATE'):
            link.append(str(sri_runtime/'sri.o'))
            link.extend(str(sri_runtime/('sri-'+part+'.o')) for part in ('sha256','sha512','platform_util'))
    if os.getenv('LADYBIRD_HTML_META_CHARSET_CANDIDATE'):
        link.append(str(STAGE/'HTMLMetaEncoding.o'))
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'):
        # This tokenizer link snapshot predates the generated aggregate
        # LinkIntrinsics object and can contain a second explicit
        # HTMLCollection intrinsic specialization. Keep the aggregate copy.
        collection_intrinsics = [arg for arg in link if Path(arg).name == 'tag_CollectionIntrinsic.o']
        if len(collection_intrinsics) > 1:
            raise RuntimeError('duplicate HTMLCollection intrinsic object in browser storage link')
        if collection_intrinsics:
            link.remove(collection_intrinsics[0])
        image_constructor = str(ROOT/'build/ladybird-native-images/ImageConstructor.o')
        if image_constructor not in link:
            link.append(image_constructor)
    (STAGE / 'link-command.json').write_text(json.dumps(link, indent=2) + '\n')
    with (STAGE / 'link.log').open('w') as log:
        subprocess.run(link, check=True, stdout=log, stderr=subprocess.STDOUT)
    for elf in BASE.glob('*.elf'):
        if elf.name != 'libweb_probe.elf': shutil.copyfile(elf, STAGE / elf.name)
    for name in ('input.system', 'fixture.json'):
        shutil.copyfile(BASE / name, STAGE / name)
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'):
        storage_disposable = Path(os.getenv('LADYBIRD_BROWSER_STORAGE_DISPOSABLE_DIR', ROOT/'build/ladybird-browser-storage-disposable')).resolve()
        assert storage_disposable.is_relative_to(ROOT/'build') and (storage_disposable/'.disposable-fixture').is_file(), 'refusing storage fixture without a marked disposable build directory'
        from system_compose import browser_storage_system
        (STAGE/'input.system').write_text(browser_storage_system())
        fragment_manifest = json.loads((ROOT/'build/ladybird-native-fragments/build.json').read_text())
        sdk = next(Path(p).parent.parent for p in fragment_manifest['inputs'] if p.endswith('/bin/microkit'))
        build_browser_storage_vault(storage_disposable, sdk)
        for name in ('blk_driver.elf','blk_virt.elf'):
            shutil.copyfile(storage_disposable/name,STAGE/name)
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_FAILURE_TEST'):
        assert os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'), 'storage failure test requires the encrypted-storage candidate'
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CORRUPTION_TEST'):
        assert os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'), 'storage corruption test requires the encrypted-storage candidate'
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_COW_INTERRUPTION_PHASE'):
        phase = int(os.environ['LADYBIRD_ENCRYPTED_STORAGE_COW_INTERRUPTION_PHASE'])
        assert phase in (1, 2, 3), 'COW interruption phase must be 1, 2, or 3'
        assert os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'), 'COW interruption test requires the encrypted-storage candidate'
    if os.getenv('LADYBIRD_CSP_REPORT_NATIVE'):
        system=ET.parse(STAGE/'input.system')
        network.map_upload(system.getroot())
        system.write(STAGE/'input.system',encoding='unicode')
    if os.getenv('LADYBIRD_NODES_4096_CANDIDATE'):
        system = ET.parse(STAGE/'input.system')
        pool = system.find("memory_region[@name='gc_pool']")
        assert pool is not None and pool.get('size') in ('0x2000000', '0x4000000')
        pool.set('size', '0x4000000')
        mapping = system.find(".//map[@setvar_vaddr='native_gc_pool']")
        assert mapping is not None
        mapping.set('setvar_size', 'native_gc_pool_size')
        system.write(STAGE/'input.system', encoding='unicode')
    for name in ('test-fixture-tls', 'bad-cert'):
        shutil.copytree(BASE / name, STAGE / name, dirs_exist_ok=True)
    subprocess.run([sys.executable, str(HERE / 'cookie_worker_build.py')], check=True)
    if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE'):
        # The worker build can replace https-worker.elf; link and hash both
        # final artifacts only after it has completed.
        build_browser_storage_desktop_frontend(link)
    manifest = json.loads((ROOT / 'build/ladybird-native-fragments/build.json').read_text())
    sdk = next(Path(p).parent.parent for p in manifest['inputs'] if p.endswith('/bin/microkit'))
    cmd = [str(sdk / 'bin/microkit'), str(STAGE / 'input.system'), '--board', 'qemu_virt_aarch64_el1', '--config', 'smp-debug', '--search-path', str(STAGE), '-o', str(STAGE / 'loader.img'), '-r', str(STAGE / 'report.txt')]
    with (STAGE / 'compose.log').open('w') as log:
        subprocess.run(cmd, check=True, env=dict(os.environ, MICROKIT_SDK=str(sdk)), stdout=log, stderr=subprocess.STDOUT)
    print('PASS isolated encrypted localStorage candidate composed' if os.getenv('LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE') else 'PASS isolated document.cookie candidate composed')


if __name__ == '__main__':
    main()
