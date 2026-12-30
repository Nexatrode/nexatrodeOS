from pathlib import Path
import sys
import unittest
import os
import json
import importlib.util
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-sites"))
from window_fetch_bindings import COMPUTED_STYLE_DECLARATION, extend_window_profile
from fixture_server import routes


class WindowFetchBindingTest(unittest.TestCase):
    def test_linked_script_and_stylesheet_budgets_are_bounded(self):
        limits = (ROOT / "experiments/ladybird-native-sites/linked_resource_limits.h").read_text()
        transport = (ROOT / "experiments/ladybird-native-sites/link_transport.cpp").read_text()
        css = (ROOT / "experiments/ladybird-native-sites/native_css.cpp").read_text()
        classic_scripts = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        modules = (ROOT / "experiments/ladybird-native-sites/native_modules.cpp").read_text()
        parser = (ROOT / "experiments/ladybird-native-sites/page_limits.h").read_text()
        self.assertIn("linked_bytes = 64 * 1024", limits)
        self.assertIn("https_stylesheet_bytes = 512 * 1024", limits)
        self.assertIn("document_stylesheet_bytes = 1024 * 1024", limits)
        self.assertIn("script_bytes = 256 * 1024", limits)
        self.assertIn("document_script_bytes = 4 * 1024 * 1024", limits)
        self.assertIn("can_append_linked_bytes(state->body.size(),data.bytes().size(),state->limit)", transport)
        self.assertIn("admits_linked_bytes(css.length())", css)
        self.assertIn("NativeLinks::reserve_stylesheet_source(document(),", classic_scripts)
        self.assertIn("reserve_external_source(self->document(),bytes.size())", classic_scripts)
        self.assertEqual(modules.count("NativeScripts::reserve_external_source("), 2)
        self.assertIn("text_bytes=bytes", parser, "total page text remains bounded by the document budget")

    def test_author_css_rule_work_has_one_document_wide_bound(self):
        limits = (ROOT / "experiments/ladybird-native-sites/css_limits.h").read_text()
        css = (ROOT / "experiments/ladybird-native-sites/native_css.cpp").read_text()
        fixture = routes()
        page = fixture["/large-rule-sheet.html"][1]
        oversized = fixture["/rule-limit.html"][1]
        self.assertIn("author_rule_visits = 512", limits)
        self.assertIn("if(!NativeCSSLimits::admits_rules(visited,1,limit))", css)
        self.assertEqual(css.count("size_t visited=0;"), 1)
        self.assertEqual(css.count("size_t linked_visited=0;"), 1)
        self.assertIn("linked_visited,NativeCSSLimits::https_stylesheet_rule_visits", css)
        self.assertIn("large-css-rule-sheet", page.decode())
        self.assertGreater(page.count(b"color:#123456"), 300)
        self.assertGreater(oversized.count(b"p{color:red}"), 512)

    def test_large_text_fixture_fits_parser_budget_and_paints_by_viewport(self):
        limits = (ROOT / "experiments/ladybird-native-sites/page_limits.h").read_text()
        painter = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()
        raster = (ROOT / "experiments/ladybird-native-sites/raster.c").read_text()
        fixture = routes()
        page = fixture["/large-text.html"][1]
        self.assertIn("text_bytes=bytes", limits)
        self.assertIn("PageLimits::intersects_vertical_viewport", painter)
        self.assertIn("glyphs>=32768", painter)
        self.assertIn("NATIVE_DISPLAY_LIST_CAPACITY 32768u", raster)
        self.assertGreater(page.count(b"Lorem ipsum"), 0)
        self.assertGreater(len(b"Lorem ipsum dolor sit amet, consectetur adipiscing elit. " * 700), 24 * 1024)
        self.assertLess(len(b"Lorem ipsum dolor sit amet, consectetur adipiscing elit. " * 700), 512 * 1024)
        self.assertIn(b"length===39900", page)

    def test_default_desktop_and_mobile_profile_enables_native_fetch(self):
        build_path = ROOT / "experiments/ladybird-native-sites/build.py"
        with patch.dict(os.environ):
            os.environ.pop("LADYBIRD_NATIVE_FETCH_CANDIDATE", None)
            spec = importlib.util.spec_from_file_location("ladybird_sites_default_build", build_path)
            self.assertIsNotNone(spec)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        self.assertTrue(module.FETCH_API_ENABLED)

    def test_fetch_api_can_be_explicitly_disabled_for_dependency_isolation(self):
        build_path = ROOT / "experiments/ladybird-native-sites/build.py"
        with patch.dict(os.environ, {"LADYBIRD_NATIVE_FETCH_CANDIDATE": "0"}):
            spec = importlib.util.spec_from_file_location("ladybird_sites_fetch_disabled_build", build_path)
            self.assertIsNotNone(spec)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        self.assertFalse(module.FETCH_API_ENABLED)

    def test_window_profile_exposes_upstream_fetch_mixin(self):
        original = {"HTML/Window": "long setTimeout(TimerHandler handler, optional long timeout = 0);"}
        updated = extend_window_profile(original)
        declaration = updated["HTML/Window"]
        self.assertIn("[NewObject] Promise<Response> fetch(RequestInfo input, optional RequestInit init = {});", declaration)
        self.assertIn(COMPUTED_STYLE_DECLARATION, declaration)
        self.assertIn("setTimeout", declaration)
        self.assertNotIn("HTML/WindowOrWorkerGlobalScope", updated)

    def test_candidate_window_profile_exposes_upstream_trusted_types_mixin_member(self):
        original = {"HTML/Window": "long setTimeout(TimerHandler handler, optional long timeout = 0);"}
        updated = extend_window_profile(original, trusted_types=True)
        self.assertIn("readonly attribute TrustedTypePolicyFactory trustedTypes;", updated["HTML/Window"])
        self.assertNotIn("HTML/WindowOrWorkerGlobalScope", updated)

    @unittest.skipUnless(os.getenv("LADYBIRD_NATIVE_FETCH_CANDIDATE"), "candidate-only test")
    def test_window_profile_keeps_only_the_native_fetch_mixin(self):
        window_idl = (ROOT / "build/ladybird-native-sites/idl/LibWeb/HTML/Window.idl").read_text()
        self.assertIn("Promise<Response> fetch(RequestInfo input", window_idl)
        self.assertNotIn("Window includes", window_idl)

    def test_desktop_and_mobile_link_use_generated_window_fetch_binding(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        self.assertIn("('binding_Window',STAGE/'generated/LibWeb/Bindings/Window.cpp')", build)
        self.assertIn("replace[str(ROOT/'build/ladybird-native-window/binding_Window.o')]=byname['binding_Window']", build)
        self.assertIn("fetch_api_enabled=FETCH_API_ENABLED", build)

    @unittest.skipUnless(os.getenv("LADYBIRD_NATIVE_FETCH_CANDIDATE"), "candidate-only test")
    def test_candidate_link_contains_upstream_fetch_providers(self):
        command = json.loads((ROOT / "build/ladybird-native-sites/link-command.json").read_text())
        linked = set(command)
        providers = (
            "FetchHTTPResponses.o",
            "FetchPreloadEntry.o",
            "FetchMixedContent.o",
            "FetchReferrerPolicy.o",
            "FetchReferrerPolicyEnum.o",
            "FetchResourceTiming.o",
            "FetchPerformanceEntry.o",
            "FetchPerformanceObserver.o",
            "FetchPerformanceObserverEntryList.o",
            "FetchPerformanceEventNames.o",
            "FetchHighResolutionPerformance.o",
            "FetchWindowPerformance.o",
            "HTTPUtilities.o",
            "FetchBlobURLStore.o",
            "FetchStorageKey.o",
            "FetchSRI.o",
            "HTMLSandboxingFlagSet.o",
            "RequireTrustedTypesForDirective.o",
            "FetchTrustedScript.o",
            "FetchTrustedHTML.o",
            "FetchTrustedScriptURL.o",
            "FetchInjectionSink.o",
            "FetchTrustedTypePolicyFactory.o",
            "binding_PerformanceEntry.o",
            "binding_Performance.o",
            "binding_PerformanceObserverEntryList.o",
            "binding_PerformanceResourceTiming.o",
            "ResourceLoaderHSTS.o",
        )
        missing = [provider for provider in providers if not any(path.endswith(provider) for path in linked)]
        self.assertEqual(missing, [])
        # The combined profile replaces the Fetch adapter with the full policy.
        policies = {Path(path).name for path in linked} & {"FetchTrustedTypePolicy.o", "TrustedTypePolicy.o"}
        self.assertEqual(len(policies), 1, policies)

    def test_runtime_fixture_checks_response_body_and_origin_denial(self):
        content = routes()
        page = content["/fetch-api.html"][1].decode()
        self.assertIn("new Request('/fetch-api-data.txt'", page)
        self.assertIn("window.fetch(request)", page)
        self.assertIn("typeof Request==='function'&&typeof Headers==='function'", page)
        self.assertIn("response instanceof Response", page)
        self.assertIn("response.text()", page)
        self.assertIn("/cors-allow.txt", page)
        self.assertIn("fetch-api-cors-credentials-allowed", page)
        self.assertIn("fetch-api-cors-credentials-wildcard-denied", page)
        self.assertIn("fetch-api-cors-credentials-no-acac-denied", page)
        self.assertIn("fetch-api-no-cors-subresource-script", page)
        self.assertIn("fetch-api-no-cors-subresource-style", page)
        self.assertIn("fetch-api-no-cors-subresource-image", page)
        self.assertIn("credentials:'include'", page)
        self.assertEqual(content["/fetch-api-data.txt"], ("text/plain", b"Ladybird native fetch works"))
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        self.assertIn("LADYBIRD_SITE_FETCH_API_ONLY", exercise)
        self.assertIn("fetch-api-cors-denied", exercise)

    def test_runtime_fixture_exercises_cross_origin_es_module_graph_policy(self):
        content = routes(18443, 18445)
        page = content["/fetch-api.html"][1].decode()
        anonymous_page = content["/module-cors-anonymous.html"][1].decode()
        credentialed_page = content["/module-cors-credentials.html"][1].decode()
        module_fixture = content["/module-cors-fixture.js"][1].decode()
        for label in (
            "module-cors-exact-origin", "module-cors-wildcard",
            "module-cors-missing-denied", "module-cors-mismatch-denied",
            "module-cors-redirect-denied",
        ):
            self.assertIn(label, anonymous_page)
        for label in (
            "module-cors-credentials-allowed", "module-cors-credentials-wildcard-denied",
            "module-cors-credentials-no-acac-denied",
        ):
            self.assertIn(label, credentialed_page)
        for label in (
            "module-cors-exact-origin", "module-cors-wildcard",
            "module-cors-missing-denied", "module-cors-mismatch-denied",
            "module-cors-redirect-denied", "module-cors-credentials-allowed",
            "module-cors-credentials-wildcard-denied", "module-cors-credentials-no-acac-denied",
        ):
            self.assertIn(label, module_fixture)
        self.assertIn("moduleCorsAllowed===true", module_fixture)
        self.assertIn("element.crossOrigin='use-credentials'", module_fixture)
        for path in (
            "module-cors-allowed.js", "module-cors-wildcard.js", "module-cors-missing.js",
            "module-cors-mismatch.js", "module-cors-redirect.js", "module-cors-credentialed.js",
            "module-cors-credentialed-wildcard.js", "module-cors-credentialed-no-acac.js",
        ):
            self.assertIn(f'https://10.0.2.2:18445/{path}', anonymous_page + credentialed_page)
        self.assertIn('crossorigin="use-credentials" src="https://10.0.2.2:18445/module-cors-credentialed.js"', credentialed_page)
        self.assertEqual(content["/module-cors-allowed.js"][0], "text/javascript")
        self.assertIn("module-cors-dependency.js", content["/module-cors-allowed.js"][1].decode())
        self.assertIn("moduleCorsDependency=42", content["/module-cors-dependency.js"][1].decode())
        self.assertIn("module-cors-credentialed-dependency.js", content["/module-cors-credentialed.js"][1].decode())

        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("headers['Access-Control-Allow-Origin']=self.headers.get('Origin','')", fixture)
        self.assertIn("headers['Access-Control-Allow-Origin']='*'", fixture)
        self.assertIn("headers['Access-Control-Allow-Origin']='https://wrong-origin.invalid'", fixture)
        self.assertIn("module-cors-redirect-final.js", fixture)

        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        for marker in (
            "module-cors-exact-origin", "module-cors-wildcard",
            "module-cors-missing-denied", "module-cors-mismatch-denied",
            "module-cors-redirect-denied", "module-cors-credentials-allowed",
            "module-cors-credentials-wildcard-denied", "module-cors-credentials-no-acac-denied",
        ):
            self.assertIn(marker, exercise)
        self.assertIn("anonymous_module_requests=[row for row in cors_module_requests", exercise)
        self.assertIn("all('cors-session=present' in (row['cookie'] or '')", exercise)
        self.assertIn("module_paths.count('/module-cors-redirect-final.js')==1", exercise)

    def test_credentialed_cors_fixture_checks_upstream_gate_and_cookie_context(self):
        profile = (ROOT / "experiments/ladybird-native-sites/cookie_profile.py").read_text()
        self.assertIn(
            "if(cross_origin && request.request_mode()!=Fetch::Infrastructure::Request::Mode::CORS && request.request_mode()!=Fetch::Infrastructure::Request::Mode::NoCORS)",
            profile,
        )
        self.assertIn(
            "bool allow_cookies=request.include_credentials()==HTTP::Cookie::IncludeCredentials::Yes",
            profile,
        )
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("headers['Access-Control-Allow-Origin']=self.headers.get('Origin','')", fixture)
        self.assertIn("headers['Access-Control-Allow-Credentials']='true'", fixture)
        self.assertIn("headers['Access-Control-Allow-Origin']='*'", fixture)
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        self.assertIn("'cors-session=present'", exercise)
        self.assertIn("paths.count('/cors-credentials-wildcard.txt')", exercise)
        self.assertIn("paths.count('/cors-credentials-no-acac.txt')", exercise)

    def test_cross_origin_no_cors_resources_are_allowed_without_credentials(self):
        loader = (ROOT / "experiments/ladybird-native-sites/resource_loader_profile.py").read_text()
        self.assertIn(
            "request.request_mode()!=Fetch::Infrastructure::Request::Mode::CORS && request.request_mode()!=Fetch::Infrastructure::Request::Mode::NoCORS",
            loader,
        )
        self.assertIn("if(cross_origin && request.request_mode()==Fetch::Infrastructure::Request::Mode::CORS)", loader)
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        self.assertIn("row['path']=='/cross-navigation-final.html' and row['port']==cfg['cors_port']", exercise)

    def test_document_and_resource_response_caps_match_worker_and_parser_bounds(self):
        broker_h = (ROOT / "experiments/ladybird-native-sites/broker.h").read_text()
        broker_cpp = (ROOT / "experiments/ladybird-native-sites/broker.cpp").read_text()
        painter = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()
        loader = (ROOT / "experiments/ladybird-native-sites/resource_loader_profile.py").read_text()
        limits = (ROOT / "experiments/ladybird-native-sites/page_limits.h").read_text()
        worker_http = (ROOT / "experiments/ladybird-native-sites/https-worker/src/http.rs").read_text()
        self.assertIn("MAX_RESPONSE_BYTES=2*1024*1024", broker_h)
        self.assertIn("MAX_DOCUMENT_RESPONSE_BYTES=512*1024", broker_h)
        self.assertEqual(broker_cpp.count("cap>MAX_RESPONSE_BYTES"), 2)
        self.assertIn("NativeHTTPS::MAX_DOCUMENT_RESPONSE_BYTES", painter)
        self.assertIn("NativeHTTPS::MAX_RESPONSE_BYTES", loader)
        cookie_profile = (ROOT / "experiments/ladybird-native-sites/cookie_profile.py").read_text()
        self.assertIn("elif source.count(legacy) == 1", cookie_profile)
        self.assertIn("bytes=512*1024", limits)
        self.assertIn("pub const BODY_MAX: usize = 2 * 1024 * 1024", worker_http)

    def test_focused_routes_skip_inherited_image_baseline(self):
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        focused_branch = exercise.split("elif qmp_only:", 1)[0]
        for route in (
            "LADYBIRD_SITE_FETCH_API_ONLY",
            "LADYBIRD_SITE_ANIMATION_FRAME_ONLY",
            "LADYBIRD_SITE_MUTATION_OBSERVER_ONLY",
            "LADYBIRD_SITE_FLEX_ONLY",
            "LADYBIRD_PARSER_BLOCKING_ONLY",
            "LADYBIRD_SITE_GET_FORMS_ONLY",
            "LADYBIRD_SITE_BODY_SETTER_ONLY",
            "LADYBIRD_SITE_URL_SEARCH_PARAMS_ONLY",
            "LADYBIRD_SITE_DOCUMENT_COLLECTION_ONLY",
            "LADYBIRD_SITE_DOCUMENT_NAME_LIST_ONLY",
            "LADYBIRD_SITE_DOCUMENT_FACTORIES_ONLY",
            "LADYBIRD_SITE_PARENT_NODE_ONLY",
            "LADYBIRD_SITE_NODE_CONNECTED_ONLY",
            "LADYBIRD_SITE_INPUT_ONLY",
        ):
            self.assertIn(route, focused_branch)

    def test_fetch_abort_fixture_covers_transport_cancel_and_recovery(self):
        content = routes()
        self.assertIn("/fetch-cancel.html", content)
        page = content["/fetch-cancel.html"][1].decode()
        self.assertIn("new AbortController()", page)
        self.assertIn("fetch-abort-controller-global", page)
        self.assertIn("controller.abort()", page)
        self.assertIn("error.name==='AbortError'", page)
        self.assertIn("/fetch-api-slow.txt", page)
        self.assertIn("/fetch-api-recovery.txt", page)
        self.assertEqual(content["/fetch-api-slow.txt"], ("text/plain", b"this response should be canceled"))
        server = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("if path in ('/fetch-api-slow.txt','/xhr-native-slow.txt'):time.sleep(3)", server)
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        self.assertIn("fetch-abort-rejected", exercise)
        self.assertIn("NHTTPS\\|CANCEL\\|active", exercise)
        self.assertIn("HTTPS\\|CANCEL\\|command_seq=", exercise)
        self.assertIn("HTTPS\\|DONE\\|id=", exercise)
        self.assertIn("fetch-api-recovery.txt", exercise)

    def test_fetch_candidate_installs_upstream_abort_globals_on_window(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        self.assertIn("fetch_binding_names=('Request','Response','Headers','AbortController','AbortSignal','XMLHttpRequest'", build)
        self.assertIn("('DOM_AbortController',STAGE/'source/Libraries/LibWeb/DOM/AbortController.cpp')", build)

    def test_fetch_candidate_adds_a_mobile_runtime_probe(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        mobile = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        self.assertIn("NativeFetchPainter.cpp", build)
        self.assertIn('("api", "constructors", "request", "same-origin-response", "same-origin-body", "cross-origin-denied")', mobile)
        self.assertIn("run_native_fetch_https_probe(Web::DOM::Document& doc)", build)
        self.assertIn("window.fetch('https://example.com/')", build)
        self.assertIn("same-origin-body", build)
        self.assertIn("run_native_fetch_https_probe(*committed);", build)
        self.assertIn('NativeHTML::after_parse(doc,[document=GC::Ref{doc},url,expected_generation,collect_inline_css]', (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text())
        self.assertIn("NATIVE_FETCH_API_CANDIDATE", build)
        self.assertIn("api-returned", build)
        self.assertIn("after-same-origin-fetch", build)
        painter = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()
        for checkpoint in ("api-returned", "before-fetch", "after-same-origin-fetch"):
            self.assertIn(f"__nativeFetchCheck('{checkpoint}'", build)
        self.assertNotIn("NFETCH|AUTO-NAVIGATION", painter)
        self.assertNotIn("NFETCH|AUTO-NAVIGATION", mobile)
        self.assertNotIn('id=\\"fetch-probe\\"', painter)
        self.assertNotIn('key("x")', mobile)

    def test_mobile_fetch_probe_does_not_navigate_without_user_input(self):
        painter = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()
        ready = painter.index('printf("BROWSER|READY|interactive-local-forms')
        startup = painter[ready:ready + 900]
        self.assertNotIn("NFETCH|AUTO-NAVIGATION", painter)
        self.assertNotIn('"https://example.com/"', startup)
        mobile = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        self.assertIn('enter_address("https://example.com/")', mobile)
        self.assertIn('if fetch_candidate:', mobile)
        fetch_branch = mobile[mobile.index("    if fetch_candidate:", mobile.index("fetch_start = 0")):]
        fetch_branch = fetch_branch.split('\n    go_home()\n    screen("ladybird-mobile-home"', 1)[0]
        self.assertIn("        go_home()\n        screen(\"ladybird-mobile-home\", [\"LADYBIRD\", \"SIMPLEX\", \"NEXAWAL\"])\n        tap(300, 190)\n        until(lambda: ui()[1] == 18 and browser()[3] == 1)", fetch_branch)

    @unittest.skipUnless(os.getenv("LADYBIRD_NATIVE_FETCH_CANDIDATE"), "candidate-only test")
    def test_browser_pump_dispatches_fetch_queued_by_microtasks(self):
        painter = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()
        pump = painter[painter.index('extern "C" void native_browser_pump()'):]
        polls = [index for index in range(len(pump)) if pump.startswith("NativeHTTPS::poll();", index)]
        checkpoint = pump.rindex("web_loop.perform_a_microtask_checkpoint();")
        self.assertGreaterEqual(len(polls), 2)
        self.assertGreater(polls[-1], checkpoint)
        first_poll = pump.index("NativeHTTPS::poll();")
        core_pumps = [index for index in range(len(pump)) if pump.startswith("Core::EventLoop::current().pump(Core::EventLoop::WaitMode::PollForEvents)", index)]
        self.assertGreaterEqual(len(core_pumps), 2)
        self.assertGreater(core_pumps[-1], first_poll)
        self.assertGreater(core_pumps[-1], polls[-1], "deferred commits queued by the final Fetch/Promise turn must be drained before document adoption")
        self.assertIn("for(unsigned turn=0;turn<16;++turn)if(!Core::EventLoop::current().pump", pump)
        mobile = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        self.assertIn('"NHTTPS|COMPLETE|seq=', (ROOT / "experiments/ladybird-native-sites/broker.cpp").read_text())
        self.assertNotIn('"NHTTPS|DONE|"', mobile)
        worker = (ROOT / "experiments/ladybird-native-sites/https-worker/src/main.rs").read_text()
        self.assertIn('"HTTPS|DONE|id={}|host={}|status={}|bytes={}|ms={}"', worker)

    @unittest.skipUnless(os.getenv("LADYBIRD_NATIVE_FETCH_CANDIDATE"), "candidate-only test")
    def test_fetch_candidate_traces_native_resource_loader_policy_and_completion(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        loader = (ROOT / "experiments/ladybird-native-sites/resource_loader_profile.py").read_text()
        self.assertIn("name in ('HTTPS','painter','ResourceLoader') and FETCH_API_ENABLED", build)
        self.assertIn('NFETCH|LOADER|url=', loader)
        self.assertIn('NFETCH|LOADER-DENIED|cross-origin-policy', loader)
        self.assertIn('bool cross_origin=request.url()->scheme()=="https"sv && request.source_url().has_value()', loader)
        self.assertIn('NFETCH|LOADER-COMPLETE|ok=', loader)
        self.assertIn('NFETCH|LOADER-HEADERS|status=', loader)
        self.assertIn('NFETCH|LOADER-DATA|bytes=', loader)
        self.assertIn('NFETCH|LOADER-CALLBACKS-RETURNED', loader)
        build_script = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        self.assertIn("__nativeFetchCheck('same-origin-response',false,error.message)", build_script)
        self.assertIn('pending_response_source.write_text(instrument_pending_response(', build_script)
        instrumentation = (ROOT / "experiments/ladybird-native-sites/pending_response_instrumentation.py").read_text()
        self.assertIn('NFETCH|PENDING|when-loaded|resolved=', instrumentation)
        self.assertIn('NFETCH|PENDING|deferred-callback-entered', instrumentation)

    @unittest.skipUnless(os.getenv("LADYBIRD_NATIVE_FETCH_CANDIDATE"), "candidate-only test")
    def test_native_fetch_request_is_kept_alive_until_completion_or_abort(self):
        profile = (ROOT / "experiments/ladybird-native-sites/resource_loader_profile.py").read_text()
        self.assertIn("RefPtr<Requests::Request> request;", profile)
        self.assertIn("cancel_state->request=cancel_request", profile)
        self.assertIn("cancel_state->request=nullptr", profile)


if __name__ == "__main__":
    unittest.main()
