#!/usr/bin/env python3
"""Build an isolated session-cookie candidate from the current native-sites profile."""

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from prepare import manifest_tool_from

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "build/ladybird-native-sites"
PROBE = ROOT / "build/ladybird-native-cookie-probe"
OUT = ROOT / "build/ladybird-native-cookie-profile"
COOKIE_INVENTORY = PROBE / "cookie-inventory"
COOKIE_SOURCE = BASE / "source/Libraries"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, log_path=None):
    command = list(map(str, command))
    # Commands are cached from prior native stages. Reuse their validated
    # flags and objects while following the toolchain fingerprint that the
    # current stage selected, instead of invoking a removed Homebrew Cellar
    # path after an LLVM patch upgrade.
    tool_name = Path(command[0]).name
    manifests = (BASE / "build.json", ROOT / "build/ladybird-native-layout/build.json")
    if tool_name in ("clang", "clang++"):
        command[0] = str(manifest_tool_from(manifests, "clang")) + ("++" if tool_name == "clang++" else "")
    elif tool_name == "ld.lld":
        command[0] = str(manifest_tool_from(manifests, "ld.lld"))
    if log_path:
        with log_path.open("w") as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
    else:
        subprocess.run(command, check=True)


def test_cookie_policy():
    source = ROOT / "experiments/ladybird-native-sites/cookie_policy_test.cpp"
    executable = OUT / "cookie-policy-test"
    run(("c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", source, "-o", executable), OUT / "cookie-policy-test.log")
    run((executable,))


def ensure_cookie_inventory():
    required = ("ParsedCookie.o", "CookieJar.o", "URL.o", "PublicSuffix.o", "cookie-link-probe.elf")
    if all((COOKIE_INVENTORY / name).is_file() for name in required):
        return
    # Reuse the upstream cookie probe, but point it at the current renderer's
    # command and object graph rather than the retired tokenizer snapshot.
    spec = importlib.util.spec_from_file_location(
        "ladybird_cookie_port_probe", ROOT / "experiments/ladybird-native-network-next/cookie_port_probe.py"
    )
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    PROBE.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BASE / "link-command.json", PROBE / "link-command.json")
    shutil.copyfile(BASE / "libweb_probe.elf", PROBE / "libweb_probe.elf")
    probe.BASE = BASE
    probe.STAGE = COOKIE_INVENTORY
    probe.SOURCE = COOKIE_SOURCE
    probe.main()


def compile_cookie_page_client():
    source = ROOT / "experiments/ladybird-native-sites/cookie_page.cpp"
    command = json.loads((BASE / "WindowHost.command.json").read_text())
    command[command.index("-c") + 1] = str(source)
    command[command.index("-o") + 1] = str(OUT / "CookiePageClient.o")
    run(command, OUT / "CookiePageClient.log")


def compile_cookie_window_host():
    source = (ROOT / "experiments/ladybird-native-sites/window_host.cpp").read_text()
    assert source.count('#include "headless_page.h"') == 1
    source = source.replace('#include "headless_page.h"', '#include "cookie_page.h"')
    assert source.count("HeadlessPageClient") == 5
    source = source.replace("HeadlessPageClient", "CookiePageClient")
    adapted = OUT / "CookieWindowHost.cpp"
    adapted.write_text(source)
    command = json.loads((BASE / "WindowHost.command.json").read_text())
    command.insert(1, "-I")
    command.insert(2, str(ROOT / "experiments/ladybird-native-sites"))
    command[command.index("-c") + 1] = str(adapted)
    command[command.index("-o") + 1] = str(OUT / "CookieWindowHost.o")
    run(command, OUT / "CookieWindowHost.log")


def compile_cookie_painter():
    # Keep the current integrated painter candidate, including its upstream
    # Fetch bindings and mobile diagnostics. Starting from painter.cpp here
    # silently drops the native-fetch profile when layering cookie support.
    source = (BASE / "profile/NativeFetchPainter.cpp").read_text()
    call = "}),{},method,move(request_headers),request_body);"
    assert source.count(call) == 1
    source = source.replace(call, "}),{},method,move(request_headers),request_body,true,active_document->url().origin());")
    include = '#include "paint.h"'
    assert source.count(include) == 1
    source = source.replace(include, include + '\n#include "cookie_page.h"')
    adapted = OUT / "CookiePainter.cpp"
    adapted.write_text(source)
    template = json.loads((BASE / "painter.command.json").read_text())
    for kind, define in (("probe", None), ("desktop", "-DLADYBIRD_DESKTOP_WINDOW"), ("mobile", "-DLADYBIRD_MOBILE_WINDOW")):
        command = list(template)
        if define:
            command.insert(1, define)
        command[command.index("-c") + 1] = str(adapted)
        object_name = "CookieProbePainter.o" if kind == "probe" else f"Cookie{kind.title()}Painter.o"
        command[command.index("-o") + 1] = str(OUT / object_name)
        run(command, OUT / f"Cookie{kind.title()}Painter.log")


def compile_cookie_broker():
    # Preserve the site's current CSP-report broker profile and add bounded
    # first-party cookie headers to eligible browser requests. The request's
    # top-level-navigation bit is passed through for SameSite evaluation.
    source = (BASE / "profile/CSPReportBroker.cpp").read_text()
    source = '#include "cookie_page.h"\n' + source
    cookie_header = r'''auto headers=job->request_headers;if(job->first_party_cookies){auto cookie=NativeWeb::cookie_request_value(job->url,job->cookie_initiator,job->method,job->top_level_navigation);if(!cookie.is_empty()){StringBuilder request_headers;request_headers.append(headers);if(!headers.is_empty()&&headers.characters()[headers.length()-1]!='\n')request_headers.append("\r\n"sv);request_headers.append("Cookie: "sv);request_headers.append(cookie);request_headers.append("\r\n"sv);auto candidate=request_headers.to_byte_string();if(candidate.length()<=1024&&s.length()+origin.length()+method.length()+candidate.length()+2<=2047)headers=move(candidate);else printf("COOKIE|REQUEST-OMITTED|header-budget\n");}}size_t metadata_length='''
    replacements = (
        (
            "ByteString h,ReadonlyBytes request_body = {},bool navigation=false):id(ticket),url(move(u)),initial(url),cap(c),done(f),origin(move(o)),method(m),request_headers(move(h)),top_level_navigation(navigation){",
            "ByteString h,ReadonlyBytes request_body = {},bool navigation=false,bool allow_cookies = false,Optional<URL::Origin> cookie_site = {}):id(ticket),url(move(u)),initial(url),cap(c),done(f),origin(move(o)),method(m),request_headers(move(h)),top_level_navigation(navigation),first_party_cookies(allow_cookies),cookie_initiator(move(cookie_site)){",
        ),
        (
            "ByteString request_headers;ByteBuffer request_body;",
            "ByteString request_headers;ByteBuffer request_body;bool first_party_cookies=false;Optional<URL::Origin> cookie_initiator;",
        ),
        (
            "r->reserved=0;\n if(job){",
            "r->reserved=0;__builtin_memset(r->url,0,sizeof(r->url));\n if(job){",
        ),
        (
            "auto headers=job->request_headers;size_t metadata_length=",
            cookie_header,
        ),
        (
            "unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body){",
            "unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body,bool first_party_cookies,Optional<URL::Origin> cookie_initiator){",
        ),
        (
            "unsigned fetch_navigation(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body){",
            "unsigned fetch_navigation(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body,bool first_party_cookies,Optional<URL::Origin> cookie_initiator){",
        ),
        (
            "unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin){return fetch(move(url),cap,callback,move(origin),\"GET\"sv,{});}",
            "unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body){return fetch(move(url),cap,callback,move(origin),method,move(headers),request_body,false,{});}\nunsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin){return fetch(move(url),cap,callback,move(origin),\"GET\"sv,{});}",
        ),
        (
            "method,move(headers),request_body)));return id;",
            "method,move(headers),request_body,false,first_party_cookies,move(cookie_initiator))));return id;",
        ),
        (
            "method,move(headers),request_body,true)));return id;",
            "method,move(headers),request_body,true,first_party_cookies,move(cookie_initiator))));return id;",
        ),
        (
            "if(HTTPSPolicy::redirect(r->status)){",
            "if(job->first_party_cookies)NativeWeb::cookie_store_response(job->url,*job->headers);if(HTTPSPolicy::redirect(r->status)){",
        ),
        (
            "auto job=active;VERIFY(job);active=nullptr;",
            "auto job=active;VERIFY(job);active=nullptr;auto* request=reinterpret_cast<Request*>(https_request);__builtin_memset(request->url,0,sizeof(request->url));request->length=0;request->reserved=0;",
        ),
    )
    for old, new in replacements:
        if source.count(old) != 1:
            raise RuntimeError(f"cookie broker adaptation point changed: {old[:90]}")
        source = source.replace(old, new)
    adapted = OUT / "CookieBroker.cpp"
    adapted.write_text(source)
    header = (ROOT / "experiments/ladybird-native-sites/broker.h").read_text()
    declaration = "bool first_party_cookies,Optional<URL::Origin> cookie_initiator);"
    if declaration not in header:
        old = "ReadonlyBytes body = {});"
        assert header.count(old) == 1
        header = header.replace(old, old + "\nunsigned fetch(URL::URL, size_t, GC::Ref<Completion>, Optional<ByteString>, StringView, ByteString, ReadonlyBytes body, " + declaration)
    navigation_declaration = "unsigned fetch_navigation(URL::URL, size_t, GC::Ref<Completion>, Optional<ByteString>, StringView, ByteString, ReadonlyBytes body, bool first_party_cookies, Optional<URL::Origin> cookie_initiator);"
    if navigation_declaration not in header:
        old_navigation = "unsigned fetch_navigation(URL::URL,size_t,GC::Ref<Completion>,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes body);"
        assert header.count(old_navigation) == 1
        header = header.replace(old_navigation, navigation_declaration)
    (OUT / "broker.h").write_text(header)
    command = json.loads((BASE / "HTTPS.command.json").read_text())
    command[1:1] = ["-I", str(OUT)]
    command[command.index("-c") + 1] = str(adapted)
    command[command.index("-o") + 1] = str(OUT / "CookieHTTPS.o")
    run(command, OUT / "CookieHTTPS.log")


def compile_cookie_resource_loader():
    source = (BASE / "profile/ResourceLoader.cpp").read_text()
    assert source.count('#include "broker.h"') == 1
    source = source.replace('#include "broker.h"', '#include "broker.h"\n#include "cookie_page.h"')
    old_cors_gate = 'if(cross_origin && (request.request_mode()!=Fetch::Infrastructure::Request::Mode::CORS || request.include_credentials()==HTTP::Cookie::IncludeCredentials::Yes))'
    previous_cors_gate = 'if(cross_origin && request.request_mode()!=Fetch::Infrastructure::Request::Mode::CORS)'
    new_cors_gate = 'if(cross_origin && request.request_mode()!=Fetch::Infrastructure::Request::Mode::CORS && request.request_mode()!=Fetch::Infrastructure::Request::Mode::NoCORS)'
    if source.count(old_cors_gate) == 1:
        source = source.replace(old_cors_gate, new_cors_gate)
    elif source.count(previous_cors_gate) == 1:
        source = source.replace(previous_cors_gate, new_cors_gate)
    elif source.count(new_cors_gate) != 1:
        # Some validated HTTPS bases predate the upstream CORS request-mode
        # gate and enforce same-origin at the native transport boundary
        # instead. In that profile every credential-bearing fetch already
        # passes this guard; never accept a profile lacking either boundary.
        same_origin_gate = "!NativeHTTPS::same_origin(*request.url(),*request.source_url())"
        if source.count(same_origin_gate) < 1:
            raise RuntimeError("native resource loader has neither a recognized CORS gate nor a same-origin transport guard")
    new = 'bool allow_cookies=request.include_credentials()==HTTP::Cookie::IncludeCredentials::Yes;Optional<URL::Origin> cookie_initiator;if(allow_cookies&&request.source_url().has_value())cookie_initiator=request.source_url()->origin();auto ticket=NativeHTTPS::fetch(*request.url(),NativeHTTPS::MAX_RESPONSE_BYTES,GC::create_function(m_heap,'
    current = 'auto ticket=NativeHTTPS::fetch(*request.url(),NativeHTTPS::MAX_RESPONSE_BYTES,GC::create_function(m_heap,'
    legacy = 'auto ticket=NativeHTTPS::fetch(*request.url(),65536,GC::create_function(m_heap,'
    per_destination = 'auto ticket=NativeHTTPS::fetch(*request.url(),response_cap,GC::create_function(m_heap,'
    if source.count(per_destination) == 1:
        source = source.replace(per_destination, new.replace('NativeHTTPS::MAX_RESPONSE_BYTES', 'response_cap'))
    elif source.count(current) == 1:
        source = source.replace(current, new)
    elif source.count(legacy) == 1:
        source = source.replace(legacy, new)
    else:
        raise RuntimeError("native resource loader response cap changed")
    old = 'move(cors_origin),request.method(),forwarded_headers.to_byte_string(),request_body);'
    new = 'move(cors_origin),request.method(),forwarded_headers.to_byte_string(),request_body,allow_cookies,move(cookie_initiator));'
    assert source.count(old) == 1
    source = source.replace(old, new)
    adapted = OUT / "CookieResourceLoader.cpp"
    adapted.write_text(source)
    command = json.loads((BASE / "ResourceLoader.command.json").read_text())
    command.insert(1, "-I")
    command.insert(2, str(ROOT / "experiments/ladybird-native-sites"))
    command[command.index("-c") + 1] = str(adapted)
    command[command.index("-o") + 1] = str(OUT / "CookieResourceLoader.o")
    run(command, OUT / "CookieResourceLoader.log")


def extract_function(source: str, signature: str) -> str:
    start = source.find(signature)
    if start < 0:
        raise RuntimeError(f"missing upstream binding function: {signature}")
    brace = source.find("{", start)
    if brace < 0:
        raise RuntimeError(f"missing body for upstream binding function: {signature}")
    depth = 0
    for index in range(brace, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start : index + 1]
    raise RuntimeError(f"unterminated upstream binding function: {signature}")


def compile_cookie_document_binding():
    generated = BASE / "generated/LibWeb/Bindings"
    upstream = ROOT / "build/ladybird-native-dom/generated/LibWeb/Bindings"
    candidate = OUT / "generated/LibWeb/Bindings"
    candidate.mkdir(parents=True, exist_ok=True)

    # Reuse the normal native-sites Document binding profile so its upstream
    # body, collections, factories, and selectors accessors survive the cookie
    # profile link. Starting from raw generated bindings silently dropped these
    # default-profile adapters when cookies were promoted into the final ELFs.
    binding = (BASE / "profile/DocumentBodyBinding.cpp").read_text()
    header = (generated / "Document.h").read_text()
    upstream_binding = (upstream / "Document.cpp").read_text()
    current_script = '    auto native_current_script_getter = JS::NativeFunction::create(realm, current_script_getter, 0, "currentScript"_utf16_fly_string, &realm, "get"sv);'
    cookie_accessor = '''    auto native_cookie_getter = JS::NativeFunction::create(realm, cookie_getter, 0, "cookie"_utf16_fly_string, &realm, "get"sv);
    auto native_cookie_setter = JS::NativeFunction::create(realm, cookie_setter, 1, "cookie"_utf16_fly_string, &realm, "set"sv);
    object.define_direct_accessor("cookie"_utf16_fly_string, native_cookie_getter, native_cookie_setter, default_attributes);
'''
    assert binding.count(current_script) == 1
    binding = binding.replace(current_script, cookie_accessor + current_script)
    cookie_functions = "\n\n".join(
        extract_function(upstream_binding, signature)
        for signature in (
            "JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::cookie_getter)",
            "JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::cookie_setter)",
        )
    )
    url_getter = "JS_DEFINE_NATIVE_FUNCTION(DocumentPrototype::url_getter)"
    assert binding.count(url_getter) == 1
    binding = binding.replace(url_getter, cookie_functions + "\n\n" + url_getter)
    declaration = "    JS_DECLARE_NATIVE_FUNCTION(current_script_getter);"
    assert header.count(declaration) == 1
    header = header.replace(
        declaration,
        "    JS_DECLARE_NATIVE_FUNCTION(cookie_getter);\n    JS_DECLARE_NATIVE_FUNCTION(cookie_setter);\n\n" + declaration,
    )
    (candidate / "Document.cpp").write_text(binding)
    (candidate / "Document.h").write_text(header)
    command = json.loads((BASE / "binding_Document.command.json").read_text())
    command[1:1] = ["-I", str(OUT / "generated")]
    command[command.index("-c") + 1] = str(candidate / "Document.cpp")
    command[command.index("-o") + 1] = str(OUT / "CookieDocumentBinding.o")
    run(command, OUT / "CookieDocumentBinding.log")


def link_profile(link_kind: str):
    suffix = "desktop" if link_kind == "desktop" else "mobile" if link_kind == "mobile" else "probe"
    command = json.loads((BASE / ("link-command.json" if suffix == "probe" else f"{suffix}-link-command.json")).read_text())
    painter_source = BASE / ("painter.o" if suffix == "probe" else f"{suffix}_painter.o")
    painter_target = OUT / ("CookieProbePainter.o" if suffix == "probe" else f"Cookie{suffix.title()}Painter.o")
    replacements = {
        str(BASE / "WindowHost.o"): str(OUT / "CookieWindowHost.o"),
        str(BASE / "binding_Document.o"): str(OUT / "CookieDocumentBinding.o"),
        str(BASE / "ResourceLoader.o"): str(OUT / "CookieResourceLoader.o"),
        str(painter_source): str(painter_target),
        str(BASE / "HTTPS.o"): str(OUT / "CookieHTTPS.o"),
        str(ROOT / "build/ladybird-native-layout/objects/LibURL_URL.cpp.o"): str(COOKIE_INVENTORY / "URL.o"),
        str(ROOT / "build/ladybird-native-window/PublicSuffix.o"): str(COOKIE_INVENTORY / "PublicSuffix.o"),
    }
    for path in replacements:
        if command.count(path) != 1:
            raise RuntimeError(f"expected exactly one {path} in {suffix} link command")
    command = [replacements.get(arg, arg) for arg in command]
    command.extend(
        str(COOKIE_INVENTORY / name)
        for name in ("ParsedCookie.o", "CookieJar.o")
    )
    command.append(str(OUT / "CookiePageClient.o"))
    output = OUT / ("libweb_probe.elf" if suffix == "probe" else f"ladybird_{suffix}.elf")
    command[command.index("-o") + 1] = str(output)
    run(command, OUT / f"{suffix}-link.log")
    return output


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    test_cookie_policy()
    base_manifest = json.loads((BASE / "build.json").read_text())
    for name in ("ladybird_desktop.elf", "ladybird_mobile.elf", "https-worker.elf", "https-worker-mobile.elf", "ticker.elf"):
        expected = base_manifest.get("artifacts", {}).get(name)
        if expected and sha(BASE / name) != expected:
            raise RuntimeError(f"base artifact changed since manifest: {name}")

    ensure_cookie_inventory()
    compile_cookie_page_client()
    compile_cookie_window_host()
    compile_cookie_broker()
    compile_cookie_resource_loader()
    compile_cookie_painter()
    compile_cookie_document_binding()
    probe = link_profile("probe")
    desktop = link_profile("desktop")
    mobile = link_profile("mobile")

    # Make the isolated cookie candidate directly bootable by the same
    # disposable UTM harness as native-sites. Keep the original stage
    # immutable; only the two browser ELFs and recomposed loader differ.
    for name in base_manifest.get("artifacts", {}):
        if name in ("libweb_probe.elf", "ladybird_desktop.elf", "ladybird_mobile.elf"):
            continue
        shutil.copyfile(BASE / name, OUT / name)
    # `input.system` references the bounded image-decoder protection domain.
    # Keep this explicit because older HTTPS manifests can omit it from the
    # artifact inventory even though the composed system requires the image.
    image_decoder = BASE / "image_decoder.elf"
    if image_decoder.is_file():
        expected = base_manifest.get("artifacts", {}).get("image_decoder.elf")
        if expected and sha(image_decoder) != expected:
            raise RuntimeError("base image decoder changed since manifest")
        shutil.copyfile(image_decoder, OUT / image_decoder.name)
    for name in ("fixture.json", "fixture_config.h", "build-mode.json"):
        shutil.copyfile(BASE / name, OUT / name)
    # This file is produced by the normal native-sites composition, rather
    # than the upstream browser dependency manifest. Always carry the current
    # bounded NexatrodeOS desktop/mobile system into the cookie profile.
    if (BASE / "input.system").is_file():
        shutil.copyfile(BASE / "input.system", OUT / "input.system")
    for name in ("test-fixture-tls", "bad-cert"):
        source = BASE / name
        if (OUT / name).exists():
            shutil.rmtree(OUT / name)
        shutil.copytree(source, OUT / name)

    sdk = next(Path(path).parent.parent for path in base_manifest["inputs"] if path.endswith("/bin/microkit"))
    compose = [str(sdk / "bin/microkit"), str(OUT / "input.system"), "--board", "qemu_virt_aarch64_el1", "--config", "smp-debug", "--search-path", str(OUT), "-o", str(OUT / "loader.img"), "-r", str(OUT / "cookie-report.txt")]
    with (OUT / "cookie-compose.log").open("w") as log:
        subprocess.run(compose, env=dict(__import__("os").environ, MICROKIT_SDK=str(sdk)), check=True, stdout=log, stderr=subprocess.STDOUT)

    manifest = dict(base_manifest)
    manifest["upstream_displaylist_candidate"] = bool(
        json.loads((OUT / "build-mode.json").read_text()).get("upstream_displaylist_candidate", False)
    )
    manifest["cookie_profile"] = {
        "engine": "upstream HTTP::Cookie and WebView::CookieJar",
        "document_cookie": True,
        "jar": "64-entry memory-only session jar; new cookies rejected once full",
        "http_cookie_transport": "top-level, same-origin, and CORS-approved credentialed HTTPS requests; response Set-Cookie parsed and bounded Cookie request header sent",
        "subresource_cookie_transport": "same-origin credentialed requests and cross-origin CORS requests with credentials include; upstream validates ACAO and ACAC before exposing the response",
        "persistent_storage": False,
        "same_site_context_validation": True,
        "same_site_policy": "Strict requires a same-site initiator; Lax/Default allow cross-site top-level safe methods but not subresources; None may be sent cross-site on explicit credentialed CORS requests; upstream requires an exact ACAO origin and ACAC true",
        "same_site_policy_unit_tests": "passed",
        "runtime_verified": False,
        "release_ready": False,
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
    }
    artifacts = dict(manifest.get("artifacts", {}))
    for name, path in (
        ("libweb_probe.elf", probe),
        ("ladybird_desktop.elf", desktop),
        ("ladybird_mobile.elf", mobile),
    ):
        artifacts[name] = sha(path)
    for name in base_manifest.get("artifacts", {}):
        if name not in ("libweb_probe.elf", "ladybird_desktop.elf", "ladybird_mobile.elf"):
            artifacts[name] = sha(OUT / name)
    artifacts["loader.img"] = sha(OUT / "loader.img")
    manifest["inputs"] = dict(manifest.get("inputs", {}))
    manifest["port_sources"] = dict(manifest.get("port_sources", {}))
    for path in (
        ROOT / "experiments/ladybird-native-sites/cookie_page.cpp",
        ROOT / "experiments/ladybird-native-sites/cookie_page.h",
        ROOT / "experiments/ladybird-native-sites/cookie_policy.h",
        ROOT / "experiments/ladybird-native-sites/cookie_policy_test.cpp",
        ROOT / "experiments/ladybird-native-sites/cookie_profile.py",
        ROOT / "experiments/ladybird-native-sites/cookie_utm.py",
        ROOT / "experiments/ladybird-native-sites/README.md",
        ROOT / "experiments/ladybird-native-sites/fixture_server.py",
        ROOT / "experiments/ladybird-native-sites/exercise.py",
        ROOT / "experiments/ladybird-native-sites/utm.py",
    ):
        manifest["inputs"][str(path)] = sha(path)
        if str(path) in manifest["port_sources"]:
            manifest["port_sources"][str(path)] = sha(path)
    for path in (
        ROOT / "experiments/ladybird-native-sites/cookie_page.cpp",
        ROOT / "experiments/ladybird-native-sites/cookie_page.h",
        ROOT / "experiments/ladybird-native-sites/cookie_policy.h",
        ROOT / "experiments/ladybird-native-sites/cookie_policy_test.cpp",
        ROOT / "experiments/ladybird-native-sites/cookie_profile.py",
        ROOT / "experiments/ladybird-native-sites/README.md",
    ):
        manifest["port_sources"][str(path)] = sha(path)
    for name in ("https-worker.elf", "https-worker-mobile.elf", "ticker.elf"):
        artifacts[name] = sha(OUT / name)
    shutil.copytree(BASE / "licenses", OUT / "licenses", dirs_exist_ok=True)
    for path in (desktop, mobile):
        path.chmod(0o755)
    manifest["artifacts"] = artifacts
    (OUT / "build.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("PASS native-sites session-cookie candidate linked for desktop and mobile")


if __name__ == "__main__":
    main()
