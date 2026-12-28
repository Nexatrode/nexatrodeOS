#!/usr/bin/env python3
"""Build an isolated Ladybird profile with vault-backed localStorage."""

import hashlib
import importlib.util
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "build/ladybird-native-sites"
OUT = ROOT / "build/ladybird-native-storage-profile"
NETWORK = ROOT / "experiments/ladybird-native-network-next"
COOKIE = ROOT / "experiments/ladybird-native-sites/cookie_profile.py"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def strip_storage_runtime_images():
    toolchain = json.loads((BASE / "build.json").read_text())
    clang = next(Path(path) for path in toolchain.get("inputs", {}) if path.endswith("/clang++"))
    strip = clang.with_name("llvm-strip")
    images = {
        "libweb_probe.elf": OUT / "libweb_probe.elf",
        "ladybird_desktop.elf": OUT / "ladybird_desktop.elf",
        "ladybird_mobile.elf": OUT / "ladybird_mobile.elf",
        "ladybird_mobile_storage.elf": OUT / "ladybird_mobile_storage.elf",
    }
    removed = {}
    for name, image in images.items():
        if not image.is_file():
            raise FileNotFoundError(image)
        before = image.stat().st_size
        subprocess.run([strip, "--strip-debug", image], check=True)
        after = image.stat().st_size
        if after >= before:
            raise RuntimeError(f"{name}: debug stripping removed no bytes")
        removed[name] = before - after
    for manifest_name in ("browser-storage-build.json", "storage-candidate.json"):
        manifest_path = OUT / manifest_name
        if not manifest_path.is_file():
            continue
        manifest = json.loads(manifest_path.read_text())
        for key, image in images.items():
            if key in manifest.get("artifacts", {}):
                manifest["artifacts"][key] = sha(image)
        manifest["runtime_elf_debug_stripped"] = True
        manifest["runtime_elf_debug_bytes_removed"] = removed
        temporary = manifest_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(manifest, indent=2) + "\n")
        temporary.replace(manifest_path)
    return removed


def run(command, log, *, cwd=None, env=None):
    with log.open("w") as stream:
        subprocess.run(list(map(str, command)), check=True, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT)


def load_cookie_profile():
    spec = importlib.util.spec_from_file_location("ladybird_cookie_profile", COOKIE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.OUT = OUT
    module.COOKIE_INVENTORY = ROOT / "build/ladybird-native-cookie-probe/cookie-inventory"
    return module


def compile_storage_page_client(cookie):
    header = (ROOT / "experiments/ladybird-native-sites/cookie_page.h").read_text()
    includes = '#include <LibWeb/StorageAPI/StorageEndpoint.h>\n#include <LibWebView/StorageSetResult.h>\n'
    header = header.replace('#include <LibURL/Origin.h>', '#include <LibURL/Origin.h>\n' + includes)
    anchor = '    virtual void page_did_set_cookie(URL::URL const&, HTTP::Cookie::ParsedCookie const&, HTTP::Cookie::Source) override;'
    overrides = '''
    virtual Optional<String> page_did_request_storage_item(Web::StorageAPI::StorageEndpointType, String const&, String const&) override;
    virtual WebView::StorageSetResult page_did_set_storage_item(Web::StorageAPI::StorageEndpointType, String const&, String const&, String const&) override;
    virtual void page_did_remove_storage_item(Web::StorageAPI::StorageEndpointType, String const&, String const&) override;
    virtual Vector<String> page_did_request_storage_keys(Web::StorageAPI::StorageEndpointType, String const&) override;
    virtual void page_did_clear_storage(Web::StorageAPI::StorageEndpointType, String const&) override;
    virtual Web::HTML::WorkerAgentId start_worker_agent(Web::HTML::WorkerAgentStartRequest&&) override;
    virtual void close_worker_agent(Web::HTML::WorkerAgentId, Web::HTML::WorkerAgentOwnerToken) override;
'''
    if header.count(anchor) != 1:
        raise RuntimeError("CookiePageClient storage override insertion point changed")
    (OUT / "cookie_page.h").write_text(header.replace(anchor, anchor + "\n" + overrides))
    source = (ROOT / "experiments/ladybird-native-sites/cookie_page.cpp").read_text()
    source = source.replace("session_jar()", "session_cookie_jar()")
    namespace_anchor = "namespace NativeWeb {"
    if source.count(namespace_anchor) != 1:
        raise RuntimeError("cookie page namespace insertion point changed")
    source = source.replace(namespace_anchor, namespace_anchor + "\nstatic bool ensure_browser_profile_loaded();\nstatic bool persist_cookie_profile(char const*);", 1)
    request_anchor = "    return { {}, session_cookie_jar().get_cookie(url, source) };"
    if source.count(request_anchor) != 1:
        raise RuntimeError("cookie request insertion point changed")
    source = source.replace(request_anchor, "    if (!ensure_browser_profile_loaded()) {\n        printf(\"BROWSER_STORAGE|COOKIE-LOAD-FAILED|source=page-request\\n\");\n        return {};\n    }\n" + request_anchor, 1)
    capacity_anchor = "    auto& jar = session_cookie_jar();\n    (void)jar.get_cookie(url, source); // Purge expired cookies before enforcing the entry cap."
    if source.count(capacity_anchor) != 1:
        raise RuntimeError("cookie mutation insertion point changed")
    source = source.replace(capacity_anchor, "    if (!ensure_browser_profile_loaded()) {\n        printf(\"BROWSER_STORAGE|COOKIE-LOAD-FAILED|source=mutation\\n\");\n        return;\n    }\n" + capacity_anchor, 1)
    update_anchor = "    if (removes_existing_cookie)\n        (void)jar.get_cookie(url, source);"
    if source.count(update_anchor) != 1:
        raise RuntimeError("cookie update persistence insertion point changed")
    source = source.replace(update_anchor, update_anchor + "\n    (void)persist_cookie_profile(\"cookie-update\");", 1)
    request_value_anchor = "    auto& jar = session_cookie_jar();\n    // Upstream retrieval performs expiration and last-access bookkeeping."
    if source.count(request_value_anchor) != 1:
        raise RuntimeError("cookie header insertion point changed")
    source = source.replace(request_value_anchor, "    if (!ensure_browser_profile_loaded()) {\n        printf(\"BROWSER_STORAGE|COOKIE-LOAD-FAILED|source=http-request\\n\");\n        return {};\n    }\n" + request_value_anchor, 1)
    adapter = (NETWORK / "browser_storage_adapter.inc").read_text().replace("session_jar()", "session_cookie_jar()")
    source += "\n\n" + adapter + "\n"
    generated = OUT / "StorageCookiePage.cpp"
    generated.write_text(source)
    command = json.loads((BASE / "WindowHost.command.json").read_text())
    command[1:1] = ["-I", str(OUT), "-I", str(NETWORK)]
    command[command.index("-c") + 1] = str(generated)
    command[command.index("-o") + 1] = str(OUT / "StorageCookiePage.o")
    run(command, OUT / "StorageCookiePage.log")


def compile_storage_worker_hooks(enabled=False):
    name = "StorageWorkerHooksEnabled" if enabled else "StorageWorkerHooksDisabled"
    command = json.loads((BASE / "WindowHost.command.json").read_text())
    command[1:1] = ["-I", str(OUT)]
    if enabled:
        command.insert(1, "-DLADYBIRD_STORAGE_WORKERS=1")
    command[command.index("-c") + 1] = str(COOKIE.with_name("storage_worker_hooks.cpp"))
    command[command.index("-o") + 1] = str(OUT / (name + ".o"))
    run(command, OUT / (name + ".log"))


def compile_storage_window_host():
    source = (ROOT / "experiments/ladybird-native-sites/window_host.cpp").read_text()
    if source.count('#include "headless_page.h"') != 1 or source.count("HeadlessPageClient") != 5:
        raise RuntimeError("window_host.cpp CookiePageClient insertion point changed")
    source = source.replace('#include "headless_page.h"', '#include "cookie_page.h"')
    source = source.replace("HeadlessPageClient", "CookiePageClient")
    adapted = OUT / "CookieWindowHost.cpp"
    adapted.write_text(source)
    command = json.loads((BASE / "WindowHost.command.json").read_text())
    command[1:1] = ["-I", str(OUT), "-I", str(ROOT / "experiments/ladybird-native-sites")]
    command[command.index("-c") + 1] = str(adapted)
    command[command.index("-o") + 1] = str(OUT / "CookieWindowHost.o")
    run(command, OUT / "CookieWindowHost.log")


def compile_storage_window_impl():
    import sys as _sys
    if str(ROOT / "experiments/ladybird-native-layout") not in _sys.path:
        _sys.path.insert(0, str(ROOT / "experiments/ladybird-native-layout"))
    from adapt import function as extract_cpp_function

    window_profile = (BASE / "profile/Window.cpp").read_text()
    upstream_window = (BASE / "source/Libraries/LibWeb/HTML/Window.cpp").read_text()
    upstream_mixin = (BASE / "source/Libraries/LibWeb/HTML/WindowOrWorkerGlobalScope.cpp").read_text()
    local_stub = (
        "WebIDL::ExceptionOr<GC::Ref<Storage>> Window::local_storage()\n"
        "{\n"
        'printf("WINDOW|DENY|%s\\n",__PRETTY_FUNCTION__);VERIFY_NOT_REACHED();\n'
        "}"
    )
    if window_profile.count(local_stub) != 1:
        raise RuntimeError("Window::local_storage fail-closed stub changed in profile/Window.cpp")
    window_profile = window_profile.replace(
        local_stub,
        extract_cpp_function(upstream_window, "WebIDL::ExceptionOr<GC::Ref<Storage>> Window::local_storage()"),
    )
    extra_methods = "\n\n".join((
        extract_cpp_function(upstream_mixin, "String WindowOrWorkerGlobalScopeMixin::origin() const"),
        extract_cpp_function(upstream_mixin, "bool WindowOrWorkerGlobalScopeMixin::is_secure_context() const"),
    ))
    window_profile += "\nnamespace Web::HTML {\n" + extra_methods + "\n}\n"
    adapted = OUT / "StorageWindow.cpp"
    adapted.write_text(window_profile)
    for command_name, output_name in (
        ("UpstreamWindowAnimationFrames.command.json", "StorageWindow.o"),
        ("UpstreamWindowAnimationFramesMobile.command.json", "StorageWindowMobile.o"),
    ):
        command = json.loads((BASE / command_name).read_text())
        command[command.index("-c") + 1] = str(adapted)
        command[command.index("-o") + 1] = str(OUT / output_name)
        run(command, OUT / f"{output_name}.log")


def compile_storage_window_binding():
    import sys as _sys
    if str(ROOT / "experiments/ladybird-native-layout") not in _sys.path:
        _sys.path.insert(0, str(ROOT / "experiments/ladybird-native-layout"))
    from adapt import function as extract_cpp_function

    sites_bindings = BASE / "generated/LibWeb/Bindings"
    upstream_bindings = ROOT / "build/ladybird-native-dom/generated/LibWeb/Bindings"
    window_cpp = (sites_bindings / "Window.cpp").read_text()
    window_h = (sites_bindings / "Window.h").read_text()
    upstream_window_cpp = (upstream_bindings / "Window.cpp").read_text()

    header_anchor = "    JS_DECLARE_NATIVE_FUNCTION(session_storage_getter);"
    if window_h.count(header_anchor) != 1:
        raise RuntimeError("Window.h session_storage_getter anchor changed")
    window_h = window_h.replace(
        header_anchor,
        header_anchor + "\n\n"
        "    JS_DECLARE_NATIVE_FUNCTION(local_storage_getter);\n\n"
        "    JS_DECLARE_NATIVE_FUNCTION(origin_getter);\n\n"
        "    JS_DECLARE_NATIVE_FUNCTION(origin_setter);\n\n"
        "    JS_DECLARE_NATIVE_FUNCTION(is_secure_context_getter);",
    )

    init_anchor = '    object.define_direct_accessor("sessionStorage"_utf16_fly_string, native_session_storage_getter, native_session_storage_setter, default_attributes);'
    if window_cpp.count(init_anchor) != 1:
        raise RuntimeError("Window.cpp sessionStorage accessor anchor changed")
    storage_accessors = '''
    auto native_local_storage_getter = JS::NativeFunction::create(realm, local_storage_getter, 0, "localStorage"_utf16_fly_string, &realm, "get"sv);
    GC::Ptr<JS::NativeFunction> native_local_storage_setter;
    object.define_direct_accessor("localStorage"_utf16_fly_string, native_local_storage_getter, native_local_storage_setter, default_attributes);

    auto native_origin_getter = JS::NativeFunction::create(realm, origin_getter, 0, "origin"_utf16_fly_string, &realm, "get"sv);
    auto native_origin_setter = JS::NativeFunction::create(realm, origin_setter, 1, "origin"_utf16_fly_string, &realm, "set"sv);
    object.define_direct_accessor("origin"_utf16_fly_string, native_origin_getter, native_origin_setter, default_attributes);

    auto native_is_secure_context_getter = JS::NativeFunction::create(realm, is_secure_context_getter, 0, "isSecureContext"_utf16_fly_string, &realm, "get"sv);
    GC::Ptr<JS::NativeFunction> native_is_secure_context_setter;
    object.define_direct_accessor("isSecureContext"_utf16_fly_string, native_is_secure_context_getter, native_is_secure_context_setter, default_attributes);'''
    window_cpp = window_cpp.replace(init_anchor, init_anchor + "\n" + storage_accessors)

    fn_anchor = "JS_DEFINE_NATIVE_FUNCTION(WindowGlobalMixin::session_storage_getter)"
    if window_cpp.count(fn_anchor) != 1:
        raise RuntimeError("Window.cpp session_storage_getter implementation anchor changed")
    injected_fns = "\n\n".join(
        extract_cpp_function(upstream_window_cpp, sig)
        for sig in (
            "JS_DEFINE_NATIVE_FUNCTION(WindowGlobalMixin::local_storage_getter)",
            "JS_DEFINE_NATIVE_FUNCTION(WindowGlobalMixin::origin_getter)",
            "JS_DEFINE_NATIVE_FUNCTION(WindowGlobalMixin::origin_setter)",
            "JS_DEFINE_NATIVE_FUNCTION(WindowGlobalMixin::is_secure_context_getter)",
        )
    )
    window_cpp = window_cpp.replace(fn_anchor, injected_fns + "\n\n" + fn_anchor)

    generated_dir = OUT / "generated/LibWeb/Bindings"
    generated_dir.mkdir(parents=True, exist_ok=True)
    (generated_dir / "Window.h").write_text(window_h)
    (generated_dir / "Window.cpp").write_text(window_cpp)

    command = json.loads((BASE / "binding_Window.command.json").read_text())
    command[1:1] = ["-I", str(OUT / "generated")]
    command[command.index("-c") + 1] = str(generated_dir / "Window.cpp")
    command[command.index("-o") + 1] = str(OUT / "StorageWindowBinding.o")
    run(command, OUT / "StorageWindowBinding.log")


def compile_rpc_objects():
    command = json.loads((BASE / "HTTPS.command.json").read_text())
    command[1:1] = ["-I", str(NETWORK)]
    command[command.index("-c") + 1] = str(NETWORK / "browser_storage_rpc.cpp")
    command[command.index("-o") + 1] = str(OUT / "BrowserStorageRPC.o")
    run(command, OUT / "BrowserStorageRPC.log")

    sdk_include = next(Path(command[index + 1]) for index, value in enumerate(command[:-1])
        if value == "-I" and "/sdk/board/" in command[index + 1] and command[index + 1].endswith("/include"))
    headless = json.loads((ROOT / "build/ladybird-native-page/runtime-objects/HeadlessClient.command.json").read_text())
    cc = Path(headless[0]).with_name("clang")
    for target, channel in (("desktop", 4), ("mobile", 6)):
        output = OUT / f"BrowserStorageIPC-{target}.o"
        run((cc, "-target", "aarch64-none-elf", "-std=gnu11", "-ffreestanding", "-I", sdk_include,
             f"-DBROWSER_VAULT_CHANNEL={channel}", "-c", NETWORK / "browser_storage_ipc.c", "-o", output), OUT / f"BrowserStorageIPC-{target}.log")


def compile_storage_painter(cookie, cookie_only=False):
    source = (BASE / "profile/NativeFetchPainter.cpp").read_text()
    anchor = "void demo(Web::DOM::Document& doc,Web::Page&){"
    ready = 'load_page(0,false);printf("BROWSER|READY|interactive-local-forms\\n");'
    split_ready = 'load_page(0,false);\n printf("BROWSER|READY|interactive-local-forms\\n");'
    if source.count(anchor) != 1 or source.count(ready) + source.count(split_ready) != 1:
        raise RuntimeError("storage probe insertion point changed in native painter")
    if source.count(split_ready) == 1:
        ready = split_ready
    navigation_state = "static unsigned navigation_request,navigation_job;"
    if source.count(navigation_state) == 1:
        if source.count("static bool navigation_starting;") == 0:
            source = source.replace(navigation_state, navigation_state + "\nstatic bool navigation_starting;")
        elif source.count("static bool navigation_starting;") != 1:
            raise RuntimeError("native navigation startup state is duplicated")
    elif source.count("static bool navigation_starting;") != 1:
        raise RuntimeError("native navigation startup state insertion point changed")
    loading_render = 'printf("NHTTPS|LOADING|id=%u\\n",request);render(100,scroll_y);'
    loading_render_fixed = 'printf("NHTTPS|LOADING|id=%u\\n",request);navigation_starting=true;render(100,scroll_y);navigation_starting=false;'
    if source.count(loading_render) == 1:
        source = source.replace(loading_render, loading_render_fixed)
    elif source.count("navigation_starting=true;render(100,scroll_y);navigation_starting=false;") != 1:
        raise RuntimeError("native HTTPS bootstrap paint insertion point changed")
    in_flight_guard = "VERIFY(https_document || navigation_transition || (active_document && NativeHTML::pending(*active_document)) || (boxes>3 && glyphs>40));"
    in_flight_guard_fixed = "VERIFY(https_document || navigation_transition || navigation_job || navigation_starting || NativeHTTPS::pending() || (active_document && (!active_document->layout_is_up_to_date() || active_document->url().serialize()==\"about:blank\"sv)) || (active_document && NativeHTML::pending(*active_document)) || (boxes>3 && glyphs>40));"
    if source.count(in_flight_guard) == 1:
        source = source.replace(in_flight_guard, in_flight_guard_fixed)
    elif source.count(in_flight_guard_fixed) != 1:
        raise RuntimeError("native painter navigation-in-flight guard changed")
    layout_update_guard = "if(!NativePaint::address_redraw_pending && !NativePaint::active_document->layout_is_up_to_date()){"
    layout_update_guard_fixed = "if(!NativePaint::address_redraw_pending && !NativePaint::navigation_job && !NativeHTTPS::pending() && !NativePaint::active_document->layout_is_up_to_date()){"
    if source.count(layout_update_guard) == 1:
        source = source.replace(layout_update_guard, layout_update_guard_fixed)
    elif source.count(layout_update_guard_fixed) != 1:
        raise RuntimeError("native layout-update navigation guard insertion point changed")
    for display_list_call in (
        "upstream_display_list_used=native_display_list_render(0,oy,https_document?0:scroll,360,content_height());",
        "upstream_display_list_used=native_display_list_render(ox,oy,https_document?0:scroll,viewport_width,346);",
    ):
        guarded_call = 'if(!navigation_starting && active_document && active_document->layout_is_up_to_date() && active_document->url().scheme()!="about"sv)\n  ' + display_list_call
        if source.count(display_list_call) == 1:
            source = source.replace(display_list_call, guarded_call)
        elif source.count(guarded_call) != 1:
            raise RuntimeError("native display-list bootstrap guard insertion point changed")
    # The probe follows real upstream document activation. Navigation is
    # asynchronous, so evaluating immediately after open_location would test
    # the previous about:blank realm rather than the newly committed origin.
    helper = r'''static unsigned storage_probe_phase=0;
static bool storage_probe_had_value=false,storage_probe_write_ok=false,storage_probe_quota_ok=false,storage_probe_isolation_ok=false,storage_probe_other_write_ok=false;
static bool evaluate_storage_probe(Web::DOM::Document& doc,StringView source){
 Web::HTML::TemporaryExecutionContext context{doc.realm(),Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes};
 auto parsed=JS::Script::parse(source,doc.realm(),"browser-storage-probe"sv);VERIFY(!parsed.is_error());auto record=parsed.release_value();
 TemporaryChange script_context{Web::HTML::relevant_settings_object(doc).realm_execution_context().script_or_module,JS::ScriptOrModule{record}};
 auto value=doc.vm().run(*record);if(value.is_error()){printf("BROWSER_STORAGE|JS-ERROR\\n");return false;}return value.release_value().to_boolean();
}
static void run_storage_probe(Web::DOM::Document& doc){
 auto url=doc.url().serialize().to_byte_string();
 if(storage_probe_phase==0&&url=="https://storage.nexatrode.test/reboot-probe"sv){
  bool api=evaluate_storage_probe(doc,"window.origin==='https://storage.nexatrode.test' && typeof localStorage==='object'"sv);
  storage_probe_had_value=api&&evaluate_storage_probe(doc,"localStorage.getItem('nx-native-probe')==='persisted'"sv);
  storage_probe_write_ok=storage_probe_had_value||(api&&evaluate_storage_probe(doc,"(()=>{localStorage.setItem('nx-native-probe','persisted');return localStorage.getItem('nx-native-probe')==='persisted'})()"sv));
  storage_probe_quota_ok=storage_probe_write_ok&&evaluate_storage_probe(doc,"(()=>{try{localStorage.setItem('nx-too-large','x'.repeat(262144));return false}catch(e){return e.name==='QuotaExceededError'&&localStorage.getItem('nx-too-large')===null&&localStorage.getItem('nx-native-probe')==='persisted'}})()"sv);
  storage_probe_phase=1;NativePaint::open_location("https://other.storage.nexatrode.test/reboot-probe",NativePaint::NavKind::Replace,-1);
  return;
 }
 if(storage_probe_phase==1&&url=="https://other.storage.nexatrode.test/reboot-probe"sv){
  storage_probe_isolation_ok=evaluate_storage_probe(doc,"window.origin==='https://other.storage.nexatrode.test'&&localStorage.getItem('nx-native-probe')===null"sv);
  storage_probe_other_write_ok=storage_probe_isolation_ok&&evaluate_storage_probe(doc,"(()=>{localStorage.setItem('nx-native-probe','other');return localStorage.getItem('nx-native-probe')==='other'})()"sv);
  storage_probe_phase=2;NativePaint::open_location("https://storage.nexatrode.test/reboot-probe",NativePaint::NavKind::Replace,-1);
  return;
 }
 if(storage_probe_phase==2&&url=="https://storage.nexatrode.test/reboot-probe"sv){
  bool recovered=evaluate_storage_probe(doc,"localStorage.getItem('nx-native-probe')==='persisted'"sv);
  if(recovered&&storage_probe_write_ok&&storage_probe_quota_ok&&storage_probe_isolation_ok&&storage_probe_other_write_ok){
   printf("BROWSER_STORAGE|JS-ISOLATED|localStorage\\nBROWSER_STORAGE|JS-QUOTA-ATOMIC\\n");
   printf(storage_probe_had_value?"BROWSER_STORAGE|JS-RECOVERED|localStorage\\n":"BROWSER_STORAGE|JS-STORED|localStorage\\n");
  }
  else printf("BROWSER_STORAGE|JS-FAIL|origin-or-persistence\\n");
  storage_probe_phase=3;
 }
}
#ifdef LADYBIRD_MOBILE_WINDOW
static void run_mobile_storage_probe(){
 auto storage_url=URL::Parser::basic_parse("https://storage.nexatrode.test/reboot-probe"sv);VERIFY(storage_url.has_value());
 install_https("<!doctype html><html><head><title>Encrypted storage check</title></head><body><h1>Browser storage check</h1></body></html>"sv,*storage_url);
 bool primary_origin=evaluate_storage_probe(*active_document,"window.origin === 'https://storage.nexatrode.test'"sv);
 bool api_ok=evaluate_storage_probe(*active_document,"typeof window.localStorage === 'object' && typeof window.localStorage.getItem === 'function'"sv);
 bool had_primary=primary_origin&&api_ok&&evaluate_storage_probe(*active_document,"window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted'"sv);
 bool primary_written=had_primary||(primary_origin&&api_ok&&evaluate_storage_probe(*active_document,"(() => { window.localStorage.setItem('reboot-probe','browser-vault-persisted'); return window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted'; })()"sv));
 bool quota_atomic=primary_written&&evaluate_storage_probe(*active_document,"(() => { try { window.localStorage.setItem('quota-probe','x'.repeat(262144)); return false; } catch(e) { return e.name === 'QuotaExceededError' && window.localStorage.getItem('quota-probe') === null && window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted'; } })()"sv);
 bool had_cookie=evaluate_storage_probe(*active_document,"document.cookie.includes('nxpersist=one')"sv);
 bool cookie_written=had_cookie||evaluate_storage_probe(*active_document,"(() => { document.cookie='nxpersist=one; Path=/; Max-Age=86400; Secure'; document.cookie='nxsession=one; Path=/; Secure'; return document.cookie.includes('nxpersist=one') && document.cookie.includes('nxsession=one'); })()"sv);
 auto other_url=URL::Parser::basic_parse("https://other.storage.nexatrode.test/reboot-probe"sv);VERIFY(other_url.has_value());
 install_https("<!doctype html><html><head><title>Origin isolation check</title></head><body><h1>Origin isolation check</h1></body></html>"sv,*other_url);
 bool isolated=evaluate_storage_probe(*active_document,had_primary?"window.localStorage.getItem('reboot-probe') === 'other-origin-value'"sv:"window.localStorage.getItem('reboot-probe') === null"sv);
 bool cookies_isolated=evaluate_storage_probe(*active_document,"!document.cookie.includes('nxpersist=') && !document.cookie.includes('nxsession=')"sv);
 bool other_written=had_primary||(isolated&&evaluate_storage_probe(*active_document,"(() => { window.localStorage.setItem('reboot-probe','other-origin-value'); return window.localStorage.getItem('reboot-probe') === 'other-origin-value'; })()"sv));
 auto primary_url=URL::Parser::basic_parse("https://storage.nexatrode.test/reboot-probe"sv);VERIFY(primary_url.has_value());
 install_https("<!doctype html><html><head><title>Encrypted storage check</title></head><body><h1>Browser storage check</h1></body></html>"sv,*primary_url);
 bool restored=evaluate_storage_probe(*active_document,"window.localStorage.getItem('reboot-probe') === 'browser-vault-persisted' && document.cookie.includes('nxpersist=one')"sv);
 bool session_ok=had_cookie?!evaluate_storage_probe(*active_document,"document.cookie.includes('nxsession=')"sv):evaluate_storage_probe(*active_document,"document.cookie.includes('nxsession=one')"sv);
 if(primary_written&&quota_atomic&&cookie_written&&isolated&&cookies_isolated&&other_written&&restored&&session_ok){
  printf("BROWSER_STORAGE|JS-ISOLATED|localStorage\\nBROWSER_STORAGE|JS-QUOTA-ATOMIC\\nBROWSER_STORAGE|JS-COOKIE-ISOLATED|origin\\n");
  printf(had_primary?"BROWSER_STORAGE|JS-RECOVERED|localStorage\\n":"BROWSER_STORAGE|JS-STORED|localStorage\\n");
  printf(had_cookie?"BROWSER_STORAGE|JS-COOKIE-RECOVERED\\n":"BROWSER_STORAGE|JS-COOKIE-STORED\\n");
  if(had_cookie) printf("BROWSER_STORAGE|JS-SESSION-EVICTED\\n");
 }else printf("BROWSER_STORAGE|JS-FAIL|origin-or-persistence\\n");
}
#endif
'''
    if cookie_only:
        helper = r'''static unsigned storage_probe_phase=0;
static bool evaluate_storage_probe(Web::DOM::Document& doc,StringView source){
 Web::HTML::TemporaryExecutionContext context{doc.realm(),Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes};
 auto parsed=JS::Script::parse(source,doc.realm(),"browser-cookie-only-probe"sv);VERIFY(!parsed.is_error());auto record=parsed.release_value();
 TemporaryChange script_context{Web::HTML::relevant_settings_object(doc).realm_execution_context().script_or_module,JS::ScriptOrModule{record}};
 auto value=doc.vm().run(*record);if(value.is_error()){printf("BROWSER_STORAGE|COOKIE-ONLY|JS-ERROR\\n");return false;}return value.release_value().to_boolean();
}
static void run_storage_probe(Web::DOM::Document& doc){
 auto url=doc.url().serialize().to_byte_string();
 if(storage_probe_phase==0&&url=="https://storage.nexatrode.test/cookie-vault-persist-first.html"sv){
  bool ok=evaluate_storage_probe(doc,"document.cookie.includes('vaultpersistent=one')&&document.cookie.includes('vaultsession=one')&&!document.cookie.includes('vaulthidden=')"sv);
  printf("BROWSER_STORAGE|COOKIE-ONLY|ok=%u\\n",ok?1u:0u);storage_probe_phase=1;
 }
}
#ifdef LADYBIRD_MOBILE_WINDOW
static void run_mobile_storage_probe(){}
#endif
'''
    fetch_call = "}),{},method,move(request_headers),request_body);"
    if source.count(fetch_call) != 1:
        raise RuntimeError("native HTTPS painter fetch adaptation point changed")
    source = source.replace(fetch_call, "}),{},method,move(request_headers),request_body,true,active_document->url().origin());")
    paint_include = '#include "paint.h"'
    if source.count(paint_include) != 1:
        raise RuntimeError("cookie page client include insertion point changed")
    source = source.replace(paint_include, paint_include + '\n#include "cookie_page.h"')
    source = source.replace(anchor, helper + anchor)
    standalone_start = (
        'active_document=NativeWindow::replace(doc,"about:blank");open_location("https://storage.nexatrode.test/cookie-vault-persist-first.html",NavKind::Replace,-1);printf("BROWSER|READY|interactive-local-forms\\n");'
        if cookie_only else
        'active_document=NativeWindow::replace(doc,"about:blank");open_location("https://storage.nexatrode.test/reboot-probe",NavKind::Replace,-1);printf("BROWSER|READY|interactive-local-forms\\n");'
    )
    probe_start = (
        '\n#if defined(LADYBIRD_DESKTOP_WINDOW)\n '
        'load_page(0,false);printf("BROWSER|READY|interactive-local-forms\\n");\n'
        '#elif defined(LADYBIRD_MOBILE_WINDOW)\n '
        'run_mobile_storage_probe();load_page(0,false);printf("BROWSER|READY|interactive-local-forms\\n");\n'
        '#else\n ' + standalone_start + '\n#endif\n'
    )
    source = source.replace(ready, probe_start)
    source = source.replace('extern "C" void native_browser_document_created(Web::DOM::Document* document){',
        'extern "C" void native_browser_document_created(Web::DOM::Document* document){')
    callback_anchor = ' NativePaint::adopt_committed_document();\n printf("BROWSER|NAVIGATION-DOCUMENT-CREATED\\n");'
    if source.count(callback_anchor) != 1:
        raise RuntimeError("document activation storage probe insertion point changed")
    source = source.replace(callback_anchor, callback_anchor + '\n NativePaint::run_storage_probe(*document);')
    navigation_anchor = '  auto navigation=navigable->navigate({.url=final,.source_document=*navigation_source,.response=response,.history_handling=history_handling,.user_involvement=Web::HTML::UserNavigationInvolvement::BrowserUI});'
    navigation_diagnostic = '  auto active_document=navigable->active_document();\n  auto active_window=navigable->active_window();\n  printf("BROWSER_STORAGE|NAVIGABLE-STATE|active_window=%u|active_document=%u|source_window=%u|source_navigable=%u|source_is_active=%u|ready=%u\\n",active_window?1u:0u,active_document?1u:0u,navigation_source->window()?1u:0u,navigation_source->navigable().ptr()==navigable.ptr()?1u:0u,active_document==navigation_source,navigable->has_session_history_entry_and_ready_for_navigation()?1u:0u);\n'
    if source.count(navigation_anchor) != 1:
        raise RuntimeError("upstream navigation diagnostic insertion point changed")
    source = source.replace(navigation_anchor, navigation_diagnostic + navigation_anchor)
    adapted = OUT / "StoragePainter.cpp"
    adapted.write_text(source)
    template = json.loads((BASE / "painter.command.json").read_text())
    for kind, define in (("probe", None), ("desktop", "-DLADYBIRD_DESKTOP_WINDOW"), ("mobile", "-DLADYBIRD_MOBILE_WINDOW")):
        command = list(template)
        if define:
            command.insert(1, define)
            command.insert(1, "-DNATIVE_BROWSER_RUNTIME=1")
        command.insert(1, "-I")
        command.insert(2, str(OUT))
        command.insert(3, "-I")
        command.insert(4, str(NETWORK))
        command[command.index("-c") + 1] = str(adapted)
        name = "StorageProbePainter.o" if kind == "probe" else f"Storage{kind.title()}Painter.o"
        command[command.index("-o") + 1] = str(OUT / name)
        run(command, OUT / f"{name}.log")


def link_with_storage(cookie, kind):
    suffix = "desktop" if kind == "desktop" else "mobile"
    window_object = "UpstreamWindowAnimationFrames.o" if kind == "desktop" else "UpstreamWindowAnimationFramesMobile.o"
    storage_window_object = "StorageWindow.o" if kind == "desktop" else "StorageWindowMobile.o"
    command = json.loads((BASE / f"{suffix}-link-command.json").read_text())
    replacements = {
        str(BASE / "WindowHost.o"): str(OUT / "CookieWindowHost.o"),
        str(BASE / window_object): str(OUT / storage_window_object),
        str(BASE / "binding_Window.o"): str(OUT / "StorageWindowBinding.o"),
        str(BASE / "binding_Document.o"): str(OUT / "CookieDocumentBinding.o"),
        str(BASE / "ResourceLoader.o"): str(OUT / "CookieResourceLoader.o"),
        str(BASE / f"{suffix}_painter.o"): str(OUT / f"Storage{suffix.title()}Painter.o"),
        str(BASE / "HTTPS.o"): str(OUT / "CookieHTTPS.o"),
        str(ROOT / "build/ladybird-native-layout/objects/LibURL_URL.cpp.o"): str(cookie.COOKIE_INVENTORY / "URL.o"),
        str(ROOT / "build/ladybird-native-window/PublicSuffix.o"): str(cookie.COOKIE_INVENTORY / "PublicSuffix.o"),
    }
    for source, target in replacements.items():
        if command.count(source) != 1:
            raise RuntimeError(f"expected one {source} in {kind} link command")
        command = [target if value == source else value for value in command]
    command.extend(str(cookie.COOKIE_INVENTORY / name) for name in ("ParsedCookie.o", "CookieJar.o"))
    command.extend((str(OUT / "StorageCookiePage.o"), str(OUT / "BrowserStorageRPC.o"), str(OUT / f"BrowserStorageIPC-{kind}.o")))
    command.append(str(OUT / "StorageWorkerHooksDisabled.o"))
    output = OUT / f"ladybird_{kind}.elf"
    command[command.index("-o") + 1] = str(output)
    (OUT / f"{kind}-storage-link-command.json").write_text(json.dumps(command, indent=2) + "\n")
    run(command, OUT / f"{kind}-link.log")
    return output


def link_probe(cookie):
    command = json.loads((BASE / "link-command.json").read_text())
    replacements = {
        str(BASE / "WindowHost.o"): str(OUT / "CookieWindowHost.o"),
        str(BASE / "UpstreamWindowAnimationFrames.o"): str(OUT / "StorageWindow.o"),
        str(BASE / "binding_Window.o"): str(OUT / "StorageWindowBinding.o"),
        str(BASE / "binding_Document.o"): str(OUT / "CookieDocumentBinding.o"),
        str(BASE / "ResourceLoader.o"): str(OUT / "CookieResourceLoader.o"),
        str(BASE / "painter.o"): str(OUT / "StorageProbePainter.o"),
        str(BASE / "HTTPS.o"): str(OUT / "CookieHTTPS.o"),
        str(ROOT / "build/ladybird-native-layout/objects/LibURL_URL.cpp.o"): str(cookie.COOKIE_INVENTORY / "URL.o"),
        str(ROOT / "build/ladybird-native-window/PublicSuffix.o"): str(cookie.COOKIE_INVENTORY / "PublicSuffix.o"),
    }
    for source, target in replacements.items():
        if command.count(source) != 1:
            raise RuntimeError(f"expected one {source} in probe link command")
        command = [target if value == source else value for value in command]
    command.extend(str(cookie.COOKIE_INVENTORY / name) for name in ("ParsedCookie.o", "CookieJar.o"))
    command.extend((str(OUT / "StorageCookiePage.o"), str(OUT / "BrowserStorageRPC.o"),
                    str(OUT / "BrowserStorageIPC-desktop.o"), str(OUT / "StorageWorkerHooksDisabled.o")))
    output = OUT / "libweb_probe.elf"
    command[command.index("-o") + 1] = str(output)
    run(command, OUT / "probe-link.log")
    return output


def compose_disposable_loader(base, probe, template_override=None):
    """Compose a browser-only encrypted vault image from blank test config."""
    donor = ROOT / "build/utm-vault-key-storage"
    fixture = ROOT / "build/ladybird-browser-storage-disposable"
    if not donor.is_dir() or not all((donor / name).is_file() for name in (
        "blk_client_vault.data", "blk_driver.elf", "blk_virt.elf"
    )):
        raise RuntimeError("the isolated UTM vault-storage fixture is unavailable")
    fixture.mkdir(parents=True, exist_ok=True)
    (fixture / ".disposable-fixture").write_text(
        "Browser-storage QEMU fixture only. Contains no VM disk, vault key, wallet, or chat data.\n"
    )
    for name in ("blk_client_vault.data", "blk_driver.elf", "blk_virt.elf"):
        shutil.copyfile(donor / name, fixture / name)

    stage = OUT / "utm"
    stage.mkdir(exist_ok=True)
    # image_decoder.elf is referenced by input.system but is generated by the
    # base build after its inherited artifact manifest is written. Keep it in
    # the composed profile explicitly so Microkit can resolve every program
    # image at compose time.
    program_images = set(base.get("artifacts", {})) | {"image_decoder.elf"}
    for name in sorted(program_images):
        source = BASE / name
        if not name.endswith(".elf"):
            continue
        if not source.is_file():
            raise FileNotFoundError(f"required Microkit program image is missing: {source}")
        expected = base.get("artifacts", {}).get(name)
        if expected and sha(source) != expected:
            raise RuntimeError(f"base program image changed since manifest: {name}")
        shutil.copyfile(source, stage / name)
    shutil.copyfile(probe, stage / "libweb_probe.elf")
    for name in ("test-fixture-tls", "bad-cert"):
        shutil.copytree(BASE / name, stage / name, dirs_exist_ok=True)
    for name in ("fixture.json", "build-mode.json"):
        shutil.copyfile(BASE / name, stage / name)

    system_compose_path = NETWORK / "system_compose.py"
    spec = importlib.util.spec_from_file_location("ladybird_browser_storage_system", system_compose_path)
    system_compose = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(system_compose)
    (stage / "input.system").write_text(system_compose.browser_storage_system())

    fragments = json.loads((ROOT / "build/ladybird-native-fragments/build.json").read_text())
    sdk = next(Path(path).parent.parent for path in fragments["inputs"] if path.endswith("/bin/microkit"))
    sdk_include = sdk / "board/qemu_virt_aarch64_el1/smp-debug/include"
    rust_target = ROOT / "build/ladybird-browser-storage-cargo"
    environment = dict(os.environ, SEL4_INCLUDE_DIRS=str(sdk_include))
    cargo = shutil.which("cargo") or "/opt/homebrew/bin/cargo"
    command = [cargo, "build", "--locked", "--release", "--target", "aarch64-sel4-microkit",
        "--target-dir", str(rust_target), "--features", "development-crypto,storage-test,utm-browser-storage",
        "--bin", "rust_vault_disk"]
    run(command, OUT / "vault-cargo.log", cwd=ROOT / "rust", env=environment)
    raw_vault = rust_target / "aarch64-sel4-microkit/release/rust_vault_disk.elf"
    configured_vault = stage / "rust_vault_disk.elf"
    objcopy = shutil.which("llvm-objcopy") or "/opt/homebrew/opt/llvm/bin/llvm-objcopy"
    run((objcopy, "--update-section", f".blk_client_config={fixture / 'blk_client_vault.data'}", raw_vault, configured_vault), OUT / "vault-configure.log")
    for name in ("blk_driver.elf", "blk_virt.elf"):
        shutil.copyfile(fixture / name, stage / name)

    sdk_bin = sdk / "bin/microkit"
    compose = [str(sdk_bin), str(stage / "input.system"), "--board", "qemu_virt_aarch64_el1",
        "--config", "smp-debug", "--search-path", str(stage), "-o", str(stage / "loader.img"),
        "-r", str(stage / "report.txt")]
    run(compose, OUT / "utm-compose.log")
    template = (
        template_override.resolve()
        if template_override is not None
        else next(BASE.glob("*.utm/config.plist"), None)
        or (BASE / "config-visible.plist" if (BASE / "config-visible.plist").is_file() else None)
    )
    if template is None or not template.is_file():
        raise RuntimeError("no native-sites UTM template is available for a fresh disposable run")
    return stage, template


def main():
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cookie-only", action="store_true", help="build a probe that checks cookies without touching localStorage")
    parser.add_argument("--template", type=Path, help="sanitized public UTM config.plist template")
    parser.add_argument("--worker-candidate", action="store_true",
        help="also link worker-enabled desktop and mobile images with vault-backed storage")
    parser.add_argument("--strip-existing-runtime-images", action="store_true",
        help="strip non-loadable DWARF from the already linked storage-profile images")
    parser.add_argument("--output", type=Path, default=OUT,
        help="isolated candidate stage; must remain inside this worktree's build directory")
    args = parser.parse_args()
    OUT = args.output.resolve()
    if not OUT.is_relative_to(ROOT / "build"):
        parser.error("--output must be inside this worktree's build directory")
    OUT.mkdir(parents=True, exist_ok=True)
    if args.strip_existing_runtime_images:
        removed = strip_storage_runtime_images()
        print(f"PASS stripped storage-profile runtime ELF debug bytes: {json.dumps(removed, sort_keys=True)}")
        return
    cookie = load_cookie_profile()
    cookie.test_cookie_policy()
    base = json.loads((BASE / "build.json").read_text())
    for name, expected in base.get("artifacts", {}).items():
        if sha(BASE / name) != expected:
            raise RuntimeError(f"base artifact changed since manifest: {name}")
    mobile_https_worker = base.get("mobile_https_worker")
    if (not isinstance(mobile_https_worker, dict)
            or mobile_https_worker.get("artifact") != "https-worker-mobile.elf"
            or mobile_https_worker.get("tcp_layout") != "private-slot-4"
            or "desktop-tcp" not in mobile_https_worker.get("features", [])):
        raise RuntimeError("base manifest is missing the mobile HTTPS worker contract")
    cookie.ensure_cookie_inventory()
    compile_storage_page_client(cookie)
    compile_storage_worker_hooks()
    compile_storage_window_host()
    compile_storage_window_impl()
    compile_storage_window_binding()
    cookie.compile_cookie_broker()
    cookie.compile_cookie_resource_loader()
    cookie.compile_cookie_document_binding()
    compile_rpc_objects()
    compile_storage_painter(cookie, cookie_only=args.cookie_only)
    probe = link_probe(cookie)
    desktop = link_with_storage(cookie, "desktop")
    mobile = link_with_storage(cookie, "mobile")
    shutil.copyfile(mobile, OUT / "ladybird_mobile_storage.elf")
    strip_storage_runtime_images()
    for name in ("https-worker.elf", "https-worker-mobile.elf", "image_decoder.elf"):
        source = BASE / name
        expected = base.get("artifacts", {}).get(name)
        if not expected or sha(source) != expected:
            raise RuntimeError(f"base worker is missing or changed: {name}")
        shutil.copyfile(source, OUT / name)
    shutil.copytree(BASE / "licenses", OUT / "licenses", dirs_exist_ok=True)
    source_names = (
        "ladybird_desktop.elf", "ladybird_mobile.elf",
        "https-worker.elf", "https-worker-mobile.elf", "image_decoder.elf",
    )
    source_fingerprints = {name: sha(BASE / name) for name in source_names}
    source_manifest = BASE / "build.json"
    source_manifest_fingerprint = sha(source_manifest)
    stage, template = compose_disposable_loader(base, probe, args.template)
    browser_storage_manifest = {
        "profile": "disposable-encrypted-browser-storage",
        "key": "storage-test-only",
        "desktop_window_adapter": True,
        "mobile_window_adapter": True,
        "mobile_https_worker": mobile_https_worker,
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
        "base_manifest": str(source_manifest),
        "base_manifest_sha256": source_manifest_fingerprint,
        "base_artifacts": source_fingerprints,
        "runtime_verified": False,
        "artifacts": {
            name: sha(OUT / name)
            for name in (
                "ladybird_desktop.elf", "ladybird_mobile_storage.elf",
                "https-worker.elf", "https-worker-mobile.elf", "image_decoder.elf",
            )
        },
    }
    (OUT / "browser-storage-build.json").write_text(
        json.dumps(browser_storage_manifest, indent=2) + "\n"
    )
    manifest = {
        "profile": "ladybird-vault-backed-browser-storage-candidate",
        "probe_mode": "cookie-only" if args.cookie_only else "localstorage-and-cookies",
        "base_manifest": str(BASE / "build.json"),
        "base_manifest_sha256": source_manifest_fingerprint,
        "base_artifacts": source_fingerprints,
        "features": {
            "localStorage": "encrypted vault snapshot, fail-closed on unavailable or malformed storage",
            "sessionStorage": "per-page-context memory storage",
            "cookies": "persistent cookies share the encrypted vault snapshot; session cookies remain memory-only",
            "desktop_vault_channel": 4,
            "mobile_vault_channel": 6,
            "runtime_verified": False,
            "disposable_data_only": True,
        },
        "artifacts": {probe.name: sha(probe), desktop.name: sha(desktop), mobile.name: sha(mobile),
            "ladybird_mobile_storage.elf": sha(OUT / "ladybird_mobile_storage.elf"),
            "https-worker.elf": sha(OUT / "https-worker.elf"),
            "https-worker-mobile.elf": sha(OUT / "https-worker-mobile.elf"),
            "image_decoder.elf": sha(OUT / "image_decoder.elf"),
            "utm/loader.img": sha(stage / "loader.img")},
        "disposable_utm": {"template": str(template), "loader": str(stage / "loader.img"),
            "system": str(stage / "input.system"), "blank_disk_created_by": "storage_runtime_e2e.py"},
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
    }
    (OUT / "storage-candidate.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"PASS vault-backed browser stage linked for desktop and mobile: {OUT}")
    if args.worker_candidate:
        from worker_agent_browser_candidate_build import build as build_worker_browser
        compile_storage_worker_hooks(enabled=True)
        for target in ("desktop", "mobile"):
            build_worker_browser(target, storage_link=OUT / f"{target}-storage-link-command.json")
        print(f"PASS worker-enabled storage frontends linked for desktop and mobile: {OUT}")


if __name__ == "__main__":
    main()
