#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""The desktop/mobile site profile uses the upstream parser controller."""
import unittest
import importlib.util
import json
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


class UpstreamParserProfile(unittest.TestCase):
    def test_parser_pop_activates_the_real_upstream_style_element(self):
        factory = (HERE / "element_factory.cpp").read_text()
        profile = (HERE / "upstream_parser_profile.py").read_text()
        fixture = (HERE / "fixture_server.py").read_text()
        self.assertIn('#include <LibWeb/HTML/HTMLStyleElement.h>', factory)
        self.assertIn('if(ns==Namespace::HTML && local=="style"sv)', factory)
        self.assertIn('create<HTML::HTMLStyleElement>(document,move(name))', factory)
        self.assertIn('style_element->update_a_style_block();', profile)
        self.assertIn('</style></head><body><div id="rule-budget-target"></div><script>', fixture)
        self.assertNotIn("setTimeout", fixture[fixture.index("large_rule_css="):fixture.index("content['/formatting.html']")])

    def test_integrated_profile_removes_the_prerequisite_import_map_rejection(self):
        spec = importlib.util.spec_from_file_location(
            "upstream_parser_profile", HERE / "upstream_parser_profile.py"
        )
        profile = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(profile)
        guard = 'if(m_script_type==ScriptType::ImportMap){printf("SCRIPT|UNSUPPORTED|importmap\\n");NativeScripts::error(*this);return;}'
        source = "before;" + guard + "after;"
        enabled = profile.enable_native_import_map_execution(source)
        self.assertEqual(enabled, "before;after;")
        self.assertIn("ImportMapParseResult::create(realm(), source_text.to_byte_string(), document().base_url())", (HERE / "upstream_parser_profile.py").read_text())

    def test_packaged_module_subdirectories_keep_relative_urls(self):
        spec = importlib.util.spec_from_file_location("package_assets", HERE / "package_assets.py")
        package_assets = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(package_assets)
        with tempfile.TemporaryDirectory() as temporary:
            stage = Path(temporary)
            (stage / "assets" / "packages").mkdir(parents=True)
            (stage / "assets" / "packages" / "helper.js").write_text("export const value=1;\n")
            (stage / "assets" / "scoped-data.json").write_text('{"value":43}\n')
            package_assets.generate(stage)
            manifest = json.loads((stage / "assets-manifest.json").read_text())
            generated = (stage / "Assets.cpp").read_text()
            self.assertIn("packages/helper.js", manifest)
            self.assertIn("resource://ladybird-demo/assets/packages/helper.js", generated)
            self.assertIn('"application/json"sv', generated)

    def test_history_api_candidate_has_a_live_fragment_traversal_fixture(self):
        fixture = (HERE / "fixture_server.py").read_text()
        exercise = (HERE / "exercise.py").read_text()
        build = (HERE / "build.py").read_text()
        for marker in (
            "history-api-present",
            "history-push-one",
            "history-push-two",
            "history-replace-state",
            "history-popstate-back",
            "history-popstate-forward",
        ):
            self.assertIn(marker, fixture)
            self.assertIn(marker, exercise)
        self.assertIn("LADYBIRD_SITE_HISTORY_API_ONLY", exercise)
        self.assertIn("LADYBIRD_NATIVE_HISTORY_API_CANDIDATE=1", build)

    def test_default_browser_reuses_one_upstream_tab_context(self):
        build = (HERE / "build.py").read_text()
        host = (HERE / "window_host.cpp").read_text()
        exercise = (HERE / "exercise.py").read_text()
        self.assertIn("NATIVE_SESSION_STORAGE_TAB_CONTEXT=1", build)
        self.assertIn("tab_navigables.append(nav)", host)
        self.assertIn('WINDOW|TAB-CONTEXT|REUSED', host)
        self.assertIn("HISTORY\\|COMMIT\\|kind=push", exercise)
        self.assertNotIn("WINDOW\\|TAB-CONTEXT\\|REUSED", exercise)

    def test_preparation_emits_upstream_controller_sources(self):
        profile = (HERE / "upstream_parser_profile.py").read_text()
        for source in ("HTMLParser.cpp", "HTMLTokenizer.cpp", "FFIHelpers.cpp", "Microtask.cpp"):
            self.assertIn(source, profile)
        bridge = (HERE / "upstream_parser_bridge.cpp").read_text()
        self.assertIn("HTMLParser::create_for_decoded_string", bridge)

    def test_upstream_parser_bounds_text_before_expensive_layout(self):
        limits = (HERE / "page_limits.h").read_text()
        bridge = (HERE / "upstream_parser_bridge.cpp").read_text()
        self.assertIn("constexpr size_t text_bytes=bytes", limits)
        self.assertIn("PageLimits::admit_text(state().bytes,n)", bridge)
        self.assertIn("return !NativePage::failure;", bridge)
        self.assertNotIn("state().parser->abort()", bridge)

    def test_site_prepare_replaces_generated_profile_instead_of_merging(self):
        prepare = (HERE / "prepare.py").read_text()
        self.assertIn("for name in ('source','generated','profile'):", prepare)
        self.assertIn("for name in ('assets','idl','licenses'):sync_tree(BASE/name,STAGE/name)", prepare)
        self.assertNotIn("shutil.copytree(BASE/'profile',STAGE/'profile',dirs_exist_ok=True)", prepare)
        scripts_path = HERE.parent / "ladybird-native-scripts" / "scripts_profile.py"
        spec = importlib.util.spec_from_file_location("scripts_profile", scripts_path)
        scripts_profile = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(scripts_profile)
        initial = "readonly attribute DOMString readyState;"
        once = scripts_profile.ensure_current_script_binding(initial)
        self.assertEqual(scripts_profile.ensure_current_script_binding(once), once)
        self.assertEqual(once.count("currentScript"), 1)

        spec = importlib.util.spec_from_file_location("site_prepare", HERE / "prepare.py")
        site_prepare = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(site_prepare)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "base-profile"
            destination = root / "stage-profile"
            source.mkdir()
            destination.mkdir()
            (source / "binding-profile.json").write_text("pinned profile")
            (destination / "stale-generated-binding.cpp").write_text("old overlay")
            site_prepare.sync_tree(source, destination)
            self.assertEqual(sorted(p.name for p in destination.iterdir()), ["binding-profile.json"])

    def test_document_write_limit_header_survives_native_content_blocker_adapter(self):
        build = (HERE / "build.py").read_text()
        self.assertIn("if '#include \"page_limits.h\"' not in text:", build)
        self.assertIn("text='#include \"page_limits.h\"\\n'+text", build)

    def test_event_loop_does_not_root_discarded_documents(self):
        prepare = (HERE / "prepare.py").read_text()
        self.assertIn("relevant_settings_object(*document).discarded()", prepare)
        self.assertIn("Only fully active navigable documents need CSS/layout work", prepare)
        self.assertIn("if(!document->is_active()||!document->is_fully_active())continue;", prepare)

    def test_build_links_controller_instead_of_duplicate_tree_builder_bridge(self):
        build = (HERE / "build.py").read_text()
        prepare = (HERE / "prepare.py").read_text()
        self.assertIn("upstream_parser_profile", prepare)
        for unit in ("HTMLParser", "HTMLTokenizer", "FFIHelpers", "Microtask"):
            self.assertIn("'" + unit + "'", build)
        self.assertIn("ParserBoundary", build)
        self.assertNotIn("('ParserBridge',STAGE/'profile'/('ParserBridge.cpp'))", build)

    def test_controller_stops_on_navigation_and_quota_failure(self):
        bridge = (HERE / "upstream_parser_bridge.cpp").read_text()
        self.assertIn("NativeParser::live", bridge)
        self.assertIn("HTMLParser::create_for_decoded_string", bridge)
        self.assertIn("parser.abort()", bridge)
        self.assertIn("document->detach_parser()", bridge)
        self.assertIn("PageLimits::admit", bridge)

    def test_upstream_parser_end_state_owns_document_load_lifecycle(self):
        profile = (HERE / "upstream_parser_profile.py").read_text()
        bridge = (HERE / "upstream_parser_bridge.cpp").read_text()
        build = (HERE / "build.py").read_text()
        self.assertNotIn("NativeScripts::parser_finished(*document)", profile)
        self.assertIn("Keep upstream EOF and its native HTMLParserEndState lifecycle intact", profile)
        self.assertIn("m_html_parser_end_state->schedule_progress_check()", profile)
        self.assertIn("m_parser->schedule_resume_check()", profile)
        self.assertIn("keep the parser attached until that state finishes loading", bridge)
        self.assertIn("doc.schedule_html_parser_end_check()", build)
        self.assertIn("The upstream HTMLParserEndState owns script queues and lifecycle events", build)

    def test_pageshow_uses_the_upstream_page_transition_event(self):
        profile = (HERE / "upstream_parser_profile.py").read_text()
        build = (HERE / "build.py").read_text()
        prepare = (HERE / "prepare.py").read_text()
        window_host = (HERE / "window_host.cpp").read_text()
        self.assertIn("fire_a_page_transition_event(", profile)
        self.assertIn("PageTransitionEventIntrinsic.cpp", profile)
        self.assertIn("NativePageTransitionEventBinding", build)
        self.assertIn('define_intrinsic_accessor("PageTransitionEvent"', build)
        self.assertIn("event instanceof PageTransitionEvent&&event.persisted===false&&event.isTrusted&&event.bubbles&&event.cancelable", prepare)
        self.assertIn("native-pageshow-PageTransitionEvent", window_host)
        self.assertIn("package_native_assets(STAGE)", prepare)
        self.assertIn("package_assets", prepare)

    def test_fragment_parser_gets_a_scoped_native_quota_state(self):
        profile = (HERE / "upstream_parser_profile.py").read_text()
        bridge = (HERE / "upstream_parser_bridge.cpp").read_text()
        self.assertIn("is_parsing_fragment() const { return m_parsing_fragment; }", profile)
        self.assertIn("if(parser.is_parsing_fragment())", bridge)
        self.assertIn("parser.heap().allocate<State>(parser.document())", bridge)

    def test_parser_inserted_inline_classics_keep_upstream_execution_path(self):
        profile = (HERE / "upstream_parser_profile.py").read_text()
        self.assertIn('assert script.count("NativeScripts::admit(*this)") == 1', profile)
        self.assertIn("Dynamic inline execution remains outside this profile", profile)
        self.assertIn("parser_document && !has_attribute(AttributeNames::async) && !has_attribute(AttributeNames::defer)", profile)
        self.assertIn("mark_as_ready(Result(move(script)))", profile)
        self.assertIn('blocking_stylesheet_gate = "m_parser_document->has_a_style_sheet_that_is_blocking_scripts()"', profile)
        self.assertIn("script = script.replace(blocking_guard, \"\")", profile)

    def test_parser_completion_checks_inline_classic_and_module_execution(self):
        painter = (HERE / "painter.cpp").read_text()
        build = (HERE / "build.py").read_text()
        self.assertIn("parser-data-types-and-inline-classic", painter)
        self.assertIn("parser-inline-module-ran", painter)
        self.assertIn("globalThis.parserModule===true", painter)
        self.assertIn('get_element_by_id("next"_fly_string)', painter)
        self.assertIn('scripts_text.replace(old_parser_check,"",1)', build)
        self.assertIn('scripts_text.replace(old_module_error_check,"",1)', build)

    def test_module_profile_loads_bounded_static_import_graph(self):
        profile = (HERE / "upstream_parser_profile.py").read_text()
        self.assertIn("external_module_guard", profile)
        self.assertIn("script = script.replace(external_module_guard, \"\")", profile)
        self.assertIn("NativeModules::fetch_external(*this, *url", profile)
        self.assertIn("NativeScripts::fetch(*this,*url", profile)
        self.assertIn("void fetch_external(Web::HTML::HTMLScriptElement&", (HERE / "native_modules.h").read_text())
        self.assertIn("register_import_map(as<Window>(relevant_global_object(*this)))", profile)
        module_impl = (HERE / "native_modules.cpp").read_text()
        self.assertIn('url.scheme() != "https"sv && url.scheme() != "resource"sv', module_impl)
        self.assertIn('url.origin() != document_url.origin()', module_impl)
        self.assertIn('MODULE|REJECTED|external-root-origin', module_impl)
        self.assertIn("NativeScripts::error(*this)", profile)
        self.assertIn("if (m_script_type == ScriptType::Module && !has_attribute(HTML::AttributeNames::src))", profile)
        self.assertIn("mark_as_ready(Result { GC::Ref<Script> { *module_script } })", profile)
        self.assertIn("module_record->load_requested_modules({})", profile)
        self.assertIn("module_record->link(realm().vm())", profile)
        self.assertIn("WebIDL::react_to_promise(loading", profile)
        modules = (HERE / "native_modules.cpp").read_text()
        self.assertIn("max_pending_module_fetches = 16", modules)
        self.assertIn("max_module_records = 64", modules)
        self.assertIn("MODULE|CACHE-HIT", modules)
        self.assertIn("module_cors_response_allowed", modules)
        self.assertIn("Access-Control-Allow-Origin", modules)
        self.assertIn("module_response_stays_on_requested_origin", modules)
        self.assertIn("response.url_list().first().origin().serialize().to_byte_string() == target_origin", modules)
        self.assertIn("HTTPS or the packaged resource origin", modules)
        self.assertIn("Web::HTML::resolve_module_specifier(*referring_script, specifier)", modules)
        self.assertIn("finish_loading_imported_module", modules)
        self.assertIn("vm.set_dynamic_imports_allowed(true)", modules)
        self.assertIn("host_get_supported_import_attributes", modules)
        self.assertIn('attribute.value == "json"sv', modules)
        self.assertIn("create_a_json_module_script", modules)
        self.assertIn("MimeType::parse(header.value())", modules)
        self.assertIn("module_type == \"json\"sv", modules)
        self.assertIn("bool dynamic_import = payload.has<GC::Ref<JS::PromiseCapability>>()", modules)
        self.assertIn("Static module import requires a module referrer", modules)
        self.assertIn("settings = &script.settings_object()", modules)
        self.assertIn("MODULE|STALE-COMPLETION-SUPPRESSED", modules)
        self.assertIn("LibWeb/SRI/SRI.h", modules)
        self.assertIn("SRI::do_bytes_match_metadata_list", modules)
        self.assertIn("MODULE|INTEGRITY-REJECTED|external-root", modules)
        self.assertIn("host_get_import_meta_properties", modules)
        self.assertIn('properties.set("url"_utf16_fly_string', modules)
        self.assertIn("module_script.base_url()->serialize()", modules)
        self.assertIn("resolve_module_specifier(*module_script, specifier)", modules)
        self.assertIn('properties.set("resolve"_utf16_fly_string', modules)
        self.assertIn("JS::NativeFunction::create(module_record.realm()", modules)
        self.assertIn("module-dependency.js", (HERE / "prepare.py").read_text())
        self.assertIn("module-leaf.js", (HERE / "prepare.py").read_text())
        self.assertIn("nestedValue", (HERE / "prepare.py").read_text())
        self.assertIn("external-module.js", (HERE / "prepare.py").read_text())
        self.assertIn("external-module-bad-integrity.js", (HERE / "prepare.py").read_text())
        self.assertIn("dynamic-module.js", (HERE / "prepare.py").read_text())
        self.assertIn("import.meta.url", (HERE / "prepare.py").read_text())
        self.assertIn("import.meta.resolve('./module-dependency.js')", (HERE / "prepare.py").read_text())
        self.assertIn("module-data.json", (HERE / "prepare.py").read_text())
        self.assertIn("json-module.js", (HERE / "prepare.py").read_text())
        self.assertIn("json-module-ran", (HERE / "prepare.py").read_text())
        self.assertIn("importmap-module.js", (HERE / "prepare.py").read_text())
        self.assertIn("script_trial==29", (HERE / "painter.cpp").read_text())
        self.assertIn("script_trial==30", (HERE / "painter.cpp").read_text())
        self.assertIn("type:'json'", (HERE / "painter.cpp").read_text())
        self.assertIn("import-map-module-ran", (HERE / "prepare.py").read_text())
        script_profile = (HERE.parent / "ladybird-native-scripts" / "scripts_profile.py").read_text()
        # The lower-level scripts profile intentionally denies import maps;
        # native-sites must remove that guard only when its upstream parser,
        # ImportMapParseResult, and Window registration path are linked.
        self.assertIn('ScriptType::ImportMap){printf("SCRIPT|UNSUPPORTED|importmap', script_profile)
        self.assertNotIn("a=script.index('    // -> \"importmap\"'", script_profile)
        self.assertIn("m_script_type!=ScriptType::ImportMap", script_profile)
        self.assertIn("prepare_script();", script_profile)
        self.assertIn("keeps their JSON out of the generic inline-JavaScript bridge", script_profile)
        upstream_script = (HERE.parents[1] / "build/ladybird-native-sites/source/Libraries/LibWeb/HTML/HTMLScriptElement.cpp").read_text()
        self.assertIn("ImportMapParseResult::create(realm(), source_text.to_byte_string(), base_url)", upstream_script)
        self.assertIn("register_import_map(as<Window>(relevant_global_object(*this)))", upstream_script)
        parser_profile = (HERE / "upstream_parser_profile.py").read_text()
        self.assertIn("ImportMapParseResult::create(realm(), source_text.to_byte_string(), document().base_url())", parser_profile)
        build = (HERE / "build.py").read_text()
        self.assertIn("('ImportMapParseResult',STAGE/'source/Libraries/LibWeb/HTML/Scripting/ImportMapParseResult.cpp')", build)
        self.assertIn("('ImportMap',STAGE/'source/Libraries/LibWeb/HTML/Scripting/ImportMap.cpp')", build)
        self.assertIn("resolve_url_like_module_specifier(", build)
        self.assertIn("('ModuleSpecifierResolver',resolver_source)", build)
        resolver = (HERE.parents[1] / "build/ladybird-native-sites/profile/ModuleSpecifierResolver.cpp").read_text()
        self.assertIn("DOMURL::parse(specifier, base_url)", resolver)
        self.assertIn("DOMURL::parse(specifier)", resolver)
        self.assertIn('"application/json" if name.endswith(".json")', (HERE / "package_assets.py").read_text())
        self.assertIn("importedValue===42", (HERE / "painter.cpp").read_text())
        self.assertIn("globalThis.externalModule===true", (HERE / "painter.cpp").read_text())
        self.assertIn("script_trial==23", (HERE / "painter.cpp").read_text())
        self.assertIn("script_trial==24", (HERE / "painter.cpp").read_text())
        self.assertIn("cross-origin-module-blocked", (HERE / "painter.cpp").read_text())
        self.assertIn("script_trial==25", (HERE / "painter.cpp").read_text())
        self.assertIn("dynamic-module-import-ran", (HERE / "painter.cpp").read_text())
        self.assertIn("script_trial==26", (HERE / "painter.cpp").read_text())
        self.assertIn("cross-origin-dynamic-import-blocked", (HERE / "painter.cpp").read_text())
        self.assertIn("script_trial==27", (HERE / "painter.cpp").read_text())
        self.assertIn("script_trial==28", (HERE / "painter.cpp").read_text())
        self.assertIn("json-module-script", (HERE / "painter.cpp").read_text())
        self.assertIn("dynamic-module-script-ran", (HERE / "prepare.py").read_text())
        site_exercise = (HERE / "exercise.py").read_text()
        self.assertIn("append_module_trials", site_exercise)
        self.assertIn("['external-module-ran']", site_exercise)
        self.assertIn("['external-module-sri-blocked']", site_exercise)
        self.assertIn("external-module-sri-blocked", (HERE / "painter.cpp").read_text())
        self.assertIn("['cross-origin-module-blocked']", site_exercise)
        self.assertIn("['dynamic-module-import-ran']", site_exercise)
        self.assertIn("['cross-origin-dynamic-import-blocked']", site_exercise)
        self.assertIn("['dynamic-module-script-ran']", site_exercise)
        self.assertIn("['json-module-ran']", site_exercise)
        self.assertIn("['import-map-module-ran']", site_exercise)
        self.assertIn("['dynamic-json-module-ran']", site_exercise)
        self.assertIn("['import-map-scopes-and-prefixes']", site_exercise)
        self.assertIn("scoped-data.json", (HERE / "prepare.py").read_text())
        self.assertIn("import-map-scopes-and-prefixes", (HERE / "prepare.py").read_text())
        self.assertIn("script_trial==31", (HERE / "painter.cpp").read_text())
        transport = (HERE / "link_transport.cpp").read_text()
        self.assertIn("request.set_request_mode(Web::Fetch::Infrastructure::Request::Mode::CORS)", transport)
        self.assertIn("request.set_include_credentials(cross_origin&&!include_credentials?HTTP::Cookie::IncludeCredentials::No", transport)
        self.assertIn('request_headers->set({"Origin"sv,doc.url().origin().serialize().to_byte_string()})', transport)
        painter = (HERE / "painter.cpp").read_text()
        self.assertIn("document.addEventListener('DOMContentLoaded',()=>__scriptCheck('parser-inline-module-ran'", painter)

    def test_parser_blocking_external_classic_script_pauses_and_resumes(self):
        painter = (HERE / "painter.cpp").read_text()
        exercise = (HERE / "exercise.py").read_text()
        self.assertIn("parser-blocking-external-resumed", painter)
        self.assertIn("BLOCK|EXPECTED-PAUSE", painter)
        self.assertIn("LADYBIRD_PARSER_BLOCKING_ONLY", exercise)
        self.assertIn("if(script_trial==22)", painter)
        self.assertIn("range(21)", exercise)
        self.assertIn("parser_blocking_external=True", exercise)

    def test_default_profile_retains_parser_across_external_classic_script_waits(self):
        profile = (HERE / "upstream_parser_profile.py").read_text()
        bridge = (HERE / "upstream_parser_bridge.cpp").read_text()
        bridge_header = (HERE / "parser_bridge.h").read_text()
        build = (HERE / "build.py").read_text()
        self.assertIn("NativeParser::Scope native_scope", profile)
        self.assertIn("set_post_parse_action", bridge)
        self.assertIn("pending_parsing_blocking_script", profile)
        self.assertIn("bool pending(Web::DOM::Document const&)", bridge_header)
        self.assertIn("NativeHTML::pending(doc)", build)
        self.assertIn("script = script.replace(blocking_guard, \"\")", profile)
        self.assertNotIn("does not yet suspend parse for stylesheet-blocking scripts", profile)

    def test_promise_jobs_without_a_realm_keep_null_realm_execution_semantics(self):
        host = (HERE / "window_host.cpp").read_text()
        self.assertIn("GC::Ptr<Web::HTML::EnvironmentSettingsObject> job_settings", host)
        self.assertIn("if(realm)job_settings=", host)
        self.assertIn("active_document.ptr()", host)
        self.assertIn("JS::ExecutionContext::create(0,ReadonlySpan<JS::Value>{},0)", host)
        self.assertIn("queue_a_microtask(queue_document", host)
        self.assertIn("if(job_settings)", host)


if __name__ == "__main__":
    unittest.main()
