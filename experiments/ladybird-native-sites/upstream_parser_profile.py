#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Overlay the pinned upstream parser controller with NexatrodeOS limits/hooks."""
from pathlib import Path


def enable_native_import_map_execution(script: str) -> str:
    unsupported_guard = 'if(m_script_type==ScriptType::ImportMap){printf("SCRIPT|UNSUPPORTED|importmap\\n");NativeScripts::error(*this);return;}'
    assert script.count(unsupported_guard) == 1, "native scripts import-map guard changed"
    # The scripts prerequisite conservatively rejects import maps. This
    # integrated profile supplies upstream ImportMapParseResult parsing and
    # registration, so remove that earlier guard rather than rejecting the
    # feature before the upstream path can run.
    return script.replace(unsupported_guard, "", 1)


def prepare(stage: Path, root: Path, here: Path) -> None:
    import sys

    layout = root / "experiments/ladybird-native-layout"
    if str(layout) not in sys.path:
        sys.path.insert(0, str(layout))
    from adapt import function
    from extend import patch

    upstream = stage / "source"
    parser_header_path = upstream / "Libraries/LibWeb/HTML/Parser/HTMLParser.h"
    parser_header = parser_header_path.read_text()
    parser_created_marker = "    bool is_script_created() const { return m_script_created; }"
    assert parser_header.count(parser_created_marker) == 1
    parser_header_path.write_text(parser_header.replace(
        parser_created_marker,
        parser_created_marker + "\n    bool is_parsing_fragment() const { return m_parsing_fragment; }",
        1,
    ))
    parser_path = upstream / "Libraries/LibWeb/HTML/Parser/HTMLParser.cpp"
    parser = parser_path.read_text()

    def replace_once(old: str, new: str) -> None:
        nonlocal parser
        assert parser.count(old) == 1, old[:120]
        parser = parser.replace(old, new)

    def account_all(old: str) -> None:
        nonlocal parser
        count = parser.count(old)
        assert count > 0, old[:120]
        lines = old.splitlines(keepends=True)
        first = lines[0]
        indent = first[: len(first) - len(first.lstrip())]
        parser = parser.replace(old, indent + "NativeParser::created();\n" + old)
        assert parser.count("NativeParser::created();\n" + old) == count

    replace_once(
        """        if (result == RustFfiHtmlParserRunResult::Ok)
            break;""",
        """        // A native text insertion may reject the final chunk while
        // the Rust parser is already preparing to hand back a pending script.
        if (NativePage::failure) {
            m_stop_parsing = true;
            break;
        }
        if (result == RustFfiHtmlParserRunResult::Ok)
            break;
        // The native admission profile returns a recoverable result at the
        // token boundary; never throw or longjmp across the Rust callback.
        if (result == RustFfiHtmlParserRunResult::Unsupported) {
            if (!NativePage::failure)
                NativePage::fail("This HTML feature is not supported yet");
            m_stop_parsing = true;
            break;
        }""",
    )
    replace_once(
        "auto is_value = token.attribute(AttributeNames::is);",
        """auto is_value = token.attribute(AttributeNames::is);
    if (is_value.has_value()) {
        NativePage::fail("Customized built-in elements are not supported yet");
        // Finish only this admitted token. The next token is rejected before
        // tree construction or script execution.
        is_value.clear();
    }""",
    )
    replace_once(
        "return node_from_html_parser_ffi(node).document().allow_declarative_shadow_roots();",
        'printf("PARSER|DSR-ALLOW-CHECK\\n"); return true; // Enabled by the native browser\'s bounded parser policy.',
    )
    replace_once(
        "    auto& host_element = as<DOM::Element>(node_from_html_parser_ffi(host));",
        '    printf("PARSER|DSR-ATTACH-CALLBACK\\n");\n    auto& host_element = as<DOM::Element>(node_from_html_parser_ffi(host));',
    )
    replace_once(
        "if (local_name == HTML::TagNames::link && namespace_ == Namespace::HTML) {",
        "if (local_name == HTML::TagNames::link && namespace_ == Namespace::HTML && is<HTMLLinkElement>(*element)) {",
    )
    parser = parser.replace("ffi_string(", "NativeParser::string(").replace("ffi_fly_string(", "NativeParser::identifier(")
    replace_once(
        "auto data = Utf16String::from_utf8(NativeParser::string(data_ptr, data_len));",
        """// Script and stylesheet source have their own admission limits.
    AK::String source;
    if (auto* script = as_if<HTMLScriptElement>(parent_node))
        source = NativeParser::inline_script_text(*script, data_ptr, data_len);
    else if (is<HTMLStyleElement>(parent_node))
        source = NativeParser::stylesheet_text(data_ptr, data_len);
    else
        source = NativeParser::string(data_ptr, data_len);
    if (NativePage::failure)
        return;
    auto data = Utf16String::from_utf8(source);""",
    )
    for old, new in (
        (
            "dom_element.append_attribute(local_name, NativeParser::string(value_ptr, value_len));",
            "dom_element.append_attribute(local_name, NativeParser::attribute_value(local_name, value_ptr, value_len));",
        ),
        (
            "token_attribute.value = NativeParser::string(attribute.value_ptr, attribute.value_len);",
            "token_attribute.value = NativeParser::attribute_value(token_attribute.local_name, attribute.value_ptr, attribute.value_len);",
        ),
        (
            "auto document_type = html_parser.document().realm().create<DOM::DocumentType>(html_parser.document());",
            "NativeParser::created();\n    auto document_type = html_parser.document().realm().create<DOM::DocumentType>(html_parser.document());",
        ),
        ("return reinterpret_cast<size_t>(comment.ptr());", "NativeParser::created();\n    return reinterpret_cast<size_t>(comment.ptr());"),
        ("return reinterpret_cast<size_t>(element.ptr());", "NativeParser::created();\n    return reinterpret_cast<size_t>(element.ptr());"),
        (
            "void HTMLParser::configure_element_created_by_rust_parser(DOM::Element& element)\n{",
            "void HTMLParser::configure_element_created_by_rust_parser(DOM::Element& element)\n{\n    if (!document().window() && !m_parsing_fragment)\n        return;",
        ),
        (
            "process_script_end_tag_from_rust_parser(as<HTMLScriptElement>(node_from_html_parser_ffi(script)));",
            """if (!document().window() && !m_parsing_fragment)
                NativeParser::headless(document(), as<DOM::Element>(node_from_html_parser_ffi(script)));
            else
                process_script_end_tag_from_rust_parser(as<HTMLScriptElement>(node_from_html_parser_ffi(script)));
            if (!NativeParser::live(*this)) {
                m_stop_parsing = true;
                printf("PARSER|RETIRED-BEFORE-NEXT-TOKEN\\n");
                break;
            }
            if (NativePage::failure) {
                m_stop_parsing = true;
                break;
            }""",
        ),
        ("script.set_string_text(script.child_text_content());", "// Native bounded preparation collects script source after admission."),
        (
            "script.prepare_script(Badge<HTMLParser> {});",
            "script.prepare_script(Badge<HTMLParser> {});\n    NativeParser::prepared();",
        ),
        (
            "form_element_ptr = as<HTMLFormElement>(node_from_html_parser_ffi(form_element));",
            "form_element_ptr = as_if<HTMLFormElement>(node_from_html_parser_ffi(form_element));",
        ),
    ):
        replace_once(old, new)

    account_all("        auto text = parent_node.document().realm().create<DOM::Text>(parent_node.document(), data);")
    account_all("    auto text = parent_node.document().realm().create<DOM::Text>(parent_node.document(), data);")

    parser = patch(
        parser,
        "void HTMLParser::start_the_speculative_html_parser()",
        "// Optional speculative prefetch is disabled in the restricted native transport profile.\n    VERIFY(!m_active_speculative_html_parser);",
    )
    parser = patch(
        parser,
        "void HTMLParser::stop_the_speculative_html_parser()",
        "VERIFY(!m_active_speculative_html_parser);",
    )
    parser = patch(
        parser,
        "bool HTMLParser::process_svg_script_end_tag_from_rust_parser(",
        'NativePage::fail("SVG scripts are not supported by the native profile");\n    return true;',
    )
    replace_once(
        "document().take_pending_parsing_blocking_svg_script({})->execute_pending_parser_blocking_script({});",
        'NativePage::fail("SVG scripts are not supported by the native profile");',
    )
    replace_once("media_element.set_muted(true);", 'NativePage::fail("Media elements are not supported by the native profile");')
    parser = patch(
        parser,
        'extern "C" void ladybird_html_parser_handle_element_popped(',
        """auto& popped_node = node_from_html_parser_ffi(element);
    // Ladybird's update-a-style-block algorithm normally runs when style
    // children change or the node is inserted, but the HTML algorithm also
    // requires a final update when the parser pops </style>. The native Rust
    // tree builder exposes that exact boundary here; install the upstream
    // stylesheet before a following parser-blocking script executes.
    if (auto* style_element = as_if<HTML::HTMLStyleElement>(popped_node))
        style_element->update_a_style_block();
    // Option and optgroup nodes use their upstream HTML element classes in the
    // native select profile; no platform picker work is needed at parser pop.""",
    )
    # Keep Ladybird's upstream declarative-shadow-root callback intact. The
    # native document enables this parser feature explicitly, while token and
    # node admission remain bounded by the same page limits as ordinary DOM.
    (stage / "HTMLParser.cpp").write_text(
        '#include "parser_host.h"\n#include "page_limits.h"\n#include "scripts.h"\n#include <LibWeb/HTML/HTMLStyleElement.h>\n#include <stdio.h>\n' + parser
    )

    # Keep upstream parser and document alive across asynchronous parser
    # blocking script and stylesheet waits. A parser remains attached to its
    # document until its post-parse callback or explicit cancellation.
    parser = (stage / "HTMLParser.cpp").read_text()
    run_marker = "void HTMLParser::run(HTMLTokenizer::StopAtInsertionPoint stop_at_insertion_point)\n{\n    m_stop_parsing = false;"
    run_replacement = """void HTMLParser::run(HTMLTokenizer::StopAtInsertionPoint stop_at_insertion_point)
{
    if (m_aborted)
        return;
    if (!m_parsing_fragment && !NativeParser::live(*this)) {
        NativeParser::retire_stale(*this);
        return;
    }
    NativeParser::Scope native_scope { *this };
    if (!m_parsing_fragment && !NativeParser::live(*this)) {
        NativeParser::retire_stale(*this);
        return;
    }
    m_stop_parsing = false;"""
    assert parser.count(run_marker) == 1
    parser = parser.replace(run_marker, run_replacement)
    resume_marker = """    if (m_aborted || m_stop_parsing)
        return;

    auto pending = document().pending_parsing_blocking_script();"""
    resume_replacement = """    if (m_aborted || m_stop_parsing)
        return;
    if (!NativeParser::live(*this)) {
        printf("PARSER|STALE-RESUME-SUPPRESSED\\n");
        NativeParser::retire_stale(*this);
        return;
    }
    NativeParser::Scope native_scope { *this };

    auto pending = document().pending_parsing_blocking_script();"""
    assert parser.count(resume_marker) == 1
    parser = parser.replace(resume_marker, resume_replacement)
    completion_marker = "m_post_parse_action = [this] { the_end(*m_document, this); };"
    assert parser.count(completion_marker) == 1
    parser = parser.replace(
        completion_marker,
        "m_post_parse_action = [this] { NativeParser::finish(*this); };",
        1,
    )
    (stage / "HTMLParser.cpp").write_text(parser)
    (stage / "HTMLTokenizer.cpp").write_text((upstream / "Libraries/LibWeb/HTML/Parser/HTMLTokenizer.cpp").read_text())
    (stage / "FFIHelpers.cpp").write_text((upstream / "AK/FFIHelpers.cpp").read_text())

    event_loop = (upstream / "Libraries/LibWeb/HTML/EventLoop/EventLoop.cpp").read_text()
    (stage / "Microtask.cpp").write_text(
        "#include <LibWeb/HTML/EventLoop/EventLoop.h>\nnamespace Web::HTML {\n"
        + function(event_loop, "void perform_a_microtask_checkpoint()")
        + "\n}\n"
    )

    document_path = stage / "profile/Document.cpp"
    document = document_path.read_text()
    document_write_open_path = """    if (!(m_parser && m_parser->tokenizer().is_insertion_point_defined())) {
        // 1. If document's unload counter is greater than 0 or document's ignore-destructive-writes counter is greater than 0, then return.
        if (m_unload_counter > 0 || m_ignore_destructive_writes_counter > 0)
            return {};

        // 2. Run the document open steps with document.
        TRY(open());
    }
"""
    assert document.count(document_write_open_path) == 1
    document = document.replace(
        document_write_open_path,
        """    if (!(m_parser && m_parser->tokenizer().is_insertion_point_defined())) {
        if (m_unload_counter > 0 || m_ignore_destructive_writes_counter > 0)
            return {};
        // The native profile supports only parser-inserted writes. Exposing
        // document.open() here would also enable destructive post-load writes.
        return WebIDL::NotSupportedError::create(realm(), "document.write requires the active parser insertion point"_utf16);
    }
""",
        1,
    )
    write_insertion = "    // 10. Insert string into the input stream just before the insertion point."
    assert document.count(write_insertion) == 1
    document = document.replace(
        write_insertion,
        """    // Bound the transient UTF-16 input before the tokenizer expands it to UTF-32.
    // The parser's cumulative byte/node accounting still applies to inserted tokens.
    if (string.length() > PageLimits::bytes) {
        NativePage::fail("document.write exceeds the native parser input limit");
        return {};
    }

""" + write_insertion,
        1,
    )
    # The shared seL4 dependency adapter disables this upstream callback for
    # the older host parser. Restore the real progress/resume behavior for the
    # upstream HTMLParserEndState and parser now used by native-sites.
    document = patch(
        document,
        "void Document::schedule_html_parser_end_check()",
        """if (m_html_parser_end_state)
    m_html_parser_end_state->schedule_progress_check();
if (m_parser)
    m_parser->schedule_resume_check();""",
    )
    document_path.write_text(document)

    # The shared headless Window adapter traps page-transition events. The
    # upstream HTMLParserEndState dispatches a trusted pageshow event after
    # load, so restore the actual upstream algorithm and its generated event
    # prototype for the native page lifecycle.
    window_path = stage / "profile/Window.cpp"
    window = window_path.read_text()
    upstream_window = (upstream / "Libraries/LibWeb/HTML/Window.cpp").read_text()
    window_method = function(window, "void Window::fire_a_page_transition_event(")
    upstream_method = function(upstream_window, "void Window::fire_a_page_transition_event(")
    assert window.count(window_method) == 1
    window = window.replace(window_method, upstream_method, 1)
    for include in (
        "#include <LibWeb/Bindings/PageTransitionEvent.h>",
        "#include <LibWeb/HTML/PageTransitionEvent.h>",
    ):
        if include not in window:
            window = include + "\n" + window
    window_path.write_text(window)

    intrinsic_definitions = (stage / "generated/LibWeb/Bindings/IntrinsicDefinitions.cpp").read_text()
    import re
    intrinsic = re.findall(
        r"template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<PageTransitionEventPrototype>\(JS::Realm& realm\)\n\{.*?^\}",
        intrinsic_definitions,
        re.M | re.S,
    )
    assert len(intrinsic) == 1
    (stage / "profile/PageTransitionEventIntrinsic.cpp").write_text(
        "#include <LibJS/Runtime/Realm.h>\n"
        "#include <LibWeb/Bindings/Intrinsics.h>\n"
        "#include <LibWeb/Bindings/InterfaceObject.h>\n"
        "#include <LibWeb/Bindings/PageTransitionEvent.h>\n"
        "#include <LibWeb/Bindings/Event.h>\n"
        "namespace Web::Bindings {\n" + intrinsic[0] + "\n}\n"
    )

    # Keep upstream EOF and its native HTMLParserEndState lifecycle intact.
    parser = (stage / "HTMLParser.cpp").read_text()
    eof_marker = """    if (!document->browsing_context()) {
        // Parsed via DOMParser, no need to wait for load events.
        document->update_readiness(HTML::DocumentReadyState::Complete);
        return;
    }

    // Steps 5-11 are handled by the HTMLParserEndState state machine."""
    assert parser.count(eof_marker) == 1

    script_path = stage / "profile/HTMLScriptElement.cpp"
    script = enable_native_import_map_execution(script_path.read_text())
    external_module_guard = 'if(m_script_type==ScriptType::Module && has_attribute(AttributeNames::src)){printf("SCRIPT|UNSUPPORTED|external-module\\n");NativeScripts::error(*this);return;}'
    assert script.count(external_module_guard) == 1
    # The native ResourceLoader and host module hook provide bounded resources.
    script = script.replace(external_module_guard, "")
    native_fetch = '''        NativeScripts::fetch(*this,*url,GC::create_function(heap(),[self=GC::Ref{*this}](GC::Ptr<Script> result){
            if(!NativeScripts::active(self->document())){self->native_retire();printf("SCRIPT|STALE-COMPLETION-SUPPRESSED\\n");return;}
            if(result)self->mark_as_ready(Result{GC::Ref<Script>{*result}});else self->mark_as_ready(ResultState::Null{});
        }));'''
    module_fetch = '''        if (m_script_type == ScriptType::Module) {
            NativeModules::fetch_external(*this, *url, GC::create_function(heap(), [self = GC::Ref { *this }](GC::Ptr<Script> result) {
                if (!NativeScripts::active(self->document())) {
                    self->native_retire();
                    printf("SCRIPT|STALE-COMPLETION-SUPPRESSED\\n");
                    return;
                }
                if (result)
                    self->mark_as_ready(Result { GC::Ref<Script> { *result } });
                else
                    self->mark_as_ready(ResultState::Null {});
            }));
        } else {
            NativeScripts::fetch(*this,*url,GC::create_function(heap(),[self=GC::Ref{*this}](GC::Ptr<Script> result){
                if(!NativeScripts::active(self->document())){self->native_retire();printf("SCRIPT|STALE-COMPLETION-SUPPRESSED\\n");return;}
                if(result)self->mark_as_ready(Result{GC::Ref<Script>{*result}});else self->mark_as_ready(ResultState::Null{});
            }));
        }'''
    assert script.count(native_fetch) == 1
    script = script.replace(native_fetch, module_fetch)
    inline_guards = (
        "if(!has_attribute(AttributeNames::src)){if(!is_parser_inserted())printf(\"SCRIPT|UNSUPPORTED|dynamic-inline\\n\");return;}",
        "if(m_script_type==ScriptType::Classic && !has_attribute(AttributeNames::src)){if(!is_parser_inserted())printf(\"SCRIPT|UNSUPPORTED|dynamic-inline\\n\");return;}",
    )
    matched_guards = [guard for guard in inline_guards if script.count(guard) == 1]
    assert len(matched_guards) == 1
    inline_guard = matched_guards[0]
    script = script.replace(
        inline_guard,
        """if (m_script_type == ScriptType::Classic && !has_attribute(AttributeNames::src)) {
        // Let upstream prepare_script_text, CSP, currentScript, and inline
        // ClassicScript execution handle parser-inserted classic scripts.
        // Dynamic inline execution remains outside this profile.
        if (!is_parser_inserted()) {
            printf("SCRIPT|UNSUPPORTED|dynamic-inline\\n");
            return;
        }
    }""",
    )
    # The inherited shared admission check counts all eligible script elements,
    # including parser-inserted inline scripts, exactly once.
    assert script.count("NativeScripts::admit(*this)") == 1
    blocking_guard = "if(parser_document && !has_attribute(AttributeNames::async) && !has_attribute(AttributeNames::defer)){printf(\"SCRIPT|UNSUPPORTED|parser-blocking\\n\");NativeScripts::error(*this);return;}"
    assert script.count(blocking_guard) == 1
    script = script.replace(blocking_guard, "")
    inline_result = "    // 36. If el's type is \"classic\" and el has a src attribute, or el's type is \"module\":"
    assert script.count(inline_result) == 1
    inline_body = '''    // Restore upstream inline module graph loading in the bounded native profile.
    // Restore upstream inline classic-script preparation in the bounded native profile.
    if (!has_attribute(HTML::AttributeNames::src) && m_script_type == ScriptType::Classic) {
        auto base_url = document().base_url();
        auto script = ClassicScript::create(m_document->url().to_byte_string(), source_text_utf8, settings_object, base_url, m_source_line_number);
        mark_as_ready(Result(move(script)));
    }

'''
    script = script.replace(inline_result, inline_body + inline_result)
    module_ready_marker = "    }\n\n    // 37. Otherwise:"
    module_ready = '''        if (m_script_type == ScriptType::Module && !has_attribute(HTML::AttributeNames::src)) {
            auto module = ModuleScript::create_a_javascript_module_script(
                m_document->url().to_byte_string(), source_text_utf8.bytes_as_string_view(), settings_object, document().base_url());
            if (module.is_error()) {
                mark_as_ready(ResultState::Null {});
                return;
            }
            auto module_script = module.release_value();
            printf("SCRIPT|MODULE-CREATED|parse-error=%u\\n", !module_script->parse_error().is_null());
            if (!module_script->parse_error().is_null()) {
                module_script->set_error_to_rethrow(module_script->parse_error());
            } else if (module_script->record().has<GC::Ref<JS::SourceTextModule>>()) {
                // Module graph loading is asynchronous because each imported
                // module uses the native bounded resource transport. Keep this
                // element unready until the graph has loaded and linked.
                auto module_record = module_script->record().get<GC::Ref<JS::SourceTextModule>>();
                auto& loading = module_record->load_requested_modules({});
                WebIDL::react_to_promise(loading,
                    GC::create_function(heap(), [this, module_script, module_record](JS::Value) -> WebIDL::ExceptionOr<JS::Value> {
                        if (!NativeScripts::active(*m_document))
                            return JS::js_undefined();
                        auto link_result = module_record->link(realm().vm());
                        if (link_result.is_throw_completion())
                            module_script->set_error_to_rethrow(link_result.release_error().value());
                        printf("SCRIPT|MODULE-LINKED|status=%u\\n", static_cast<unsigned>(module_record->status()));
                        mark_as_ready(Result { GC::Ref<Script> { *module_script } });
                        return JS::js_undefined();
                    }),
                    GC::create_function(heap(), [this, module_script](JS::Value error) -> WebIDL::ExceptionOr<JS::Value> {
                        if (!NativeScripts::active(*m_document))
                            return JS::js_undefined();
                        module_script->set_error_to_rethrow(error);
                        printf("SCRIPT|MODULE-LOAD-ERROR\\n");
                        mark_as_ready(Result { GC::Ref<Script> { *module_script } });
                        return JS::js_undefined();
                    }));
                return;
            }
            mark_as_ready(Result { GC::Ref<Script> { *module_script } });
        }
'''
    assert script.count(module_ready_marker) == 1
    # Keep the closing brace for the step-36 classic/external-module branch;
    # the module readiness block belongs inside that branch, before step 37.
    script = script.replace(module_ready_marker, module_ready + "    }\n\n    // 37. Otherwise:", 1)
    import_map_marker = "    // 36. If el's type is \"classic\" and el has a src attribute, or el's type is \"module\":"
    assert script.count(import_map_marker) == 1
    inline_import_map = '''    // Import maps are parsed by Ladybird before step 36, then registered by
    // the upstream execute_script() branch. Keep JSON out of the generic JS path.
    if (m_script_type == ScriptType::ImportMap && !has_attribute(HTML::AttributeNames::src)) {
        auto import_map = ImportMapParseResult::create(realm(), source_text.to_byte_string(), document().base_url());
        mark_as_ready(Result { move(import_map) });
    }

'''
    script = script.replace(import_map_marker, inline_import_map + import_map_marker, 1)
    import_map_error = '''    else if (m_script_type == ScriptType::ImportMap) {
        HTML::TemporaryExecutionContext execution_context { realm() };

        // 1. Register an import map given el's relevant global object and el's result.
        NativeScripts::error(*this);
    }'''
    import_map_registration = '''    else if (m_script_type == ScriptType::ImportMap) {
        HTML::TemporaryExecutionContext execution_context { realm() };

        // 1. Register an import map given el's relevant global object and el's result.
        m_result.get<GC::Ref<ImportMapParseResult>>()->register_import_map(as<Window>(relevant_global_object(*this)));
    }'''
    assert script.count(import_map_error) == 1
    script = script.replace(import_map_error, import_map_registration, 1)
    module_ready_callback = """            m_steps_to_run_when_the_result_is_ready = [this] {
                // set el's ready to be parser-executed to true. (The parser will handle executing the script.)
                m_ready_to_be_parser_executed = true;
            };"""
    module_queue_start = script.index('// 4. Otherwise, if el has a defer attribute or el\'s type is "module":')
    module_queue_end = script.index("// 5. Otherwise:", module_queue_start)
    module_queue = script[module_queue_start:module_queue_end]
    assert module_queue.count(module_ready_callback) == 1
    module_queue = module_queue.replace(module_ready_callback, module_ready_callback.replace(
        "m_ready_to_be_parser_executed = true;",
        'm_ready_to_be_parser_executed = true;\n                printf("SCRIPT|MODULE-READY-TO-EXECUTE\\n");',
    ), 1)
    script = script[:module_queue_start] + module_queue + script[module_queue_end:]
    module_execute = "(void)as<ModuleScript>(*m_result.get<GC::Ref<Script>>()).run();"
    assert script.count(module_execute) == 1
    script = script.replace(module_execute, 'printf("SCRIPT|MODULE-EXECUTE\\n");\n        ' + module_execute, 1)
    script = '#include <AK/Time.h>\n' + script
    for kind in ("Classic", "Module"):
        run = f"(void)as<{kind}Script>(*m_result.get<GC::Ref<Script>>()).run();"
        assert script.count(run) == 1
        script = script.replace(run, f"""auto execution_started = MonotonicTime::now();
        {run}
        printf("SCRIPT|TIMING|kind={kind.lower()}|run_us=%lld\\n",
            static_cast<long long>((MonotonicTime::now() - execution_started).to_microseconds()));""", 1)
    blocking_stylesheet_gate = "m_parser_document->has_a_style_sheet_that_is_blocking_scripts()"
    assert script.count(blocking_stylesheet_gate) == 1

    # Preserve upstream's stylesheet-blocking check; HTMLParser suspends and
    # resumes the parse when the pending stylesheet/script becomes ready.
    script_path.write_text(
        '#include <LibJS/Runtime/Error.h>\n'
        '#include <LibJS/Runtime/ModuleRequest.h>\n'
        '#include "native_modules.h"\n'
        '#include <LibWeb/ContentSecurityPolicy/BlockingAlgorithms.h>\n' + script
    )

    header = (root / "experiments/ladybird-native-blocking-scripts/parser_host.h").read_text()
    declaration = "AK::String string(u8 const*,size_t);"
    assert header.count(declaration) == 1
    (stage / "parser_host.h").write_text(header.replace(
        declaration,
        declaration + "\nAK::String stylesheet_text(u8 const*,size_t);"
        "\nAK::String attribute_value(AK::FlyString const&, u8 const*, size_t);"
        "\nAK::String inline_script_text(Web::HTML::HTMLScriptElement&, u8 const*, size_t);",
    ))
    (stage / "profile/ParserBoundary.cpp").write_text((here / "upstream_parser_bridge.cpp").read_text())
