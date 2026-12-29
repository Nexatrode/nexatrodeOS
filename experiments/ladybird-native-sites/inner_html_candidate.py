"""Generate candidate-only upstream HTML fragment serialization objects."""
from pathlib import Path


def should_compile_target(name: str, only: set[str] | None, trusted_types_candidate: bool) -> bool:
    """Keep generated Element.innerHTML bindings in sync with Trusted Types candidate builds."""
    return not only or name in only or (trusted_types_candidate and name == "binding_Element")


def adapt_element_fragment_parser(source: str) -> str:
    """Use upstream Ladybird HTML fragment parsing in the isolated candidate."""
    old = "    return NativeHTML::parse_fragment(*this, markup);"
    new = """    auto new_children = TRY(HTML::HTMLParser::parse_html_fragment(
        *this, markup, HTML::HTMLParser::AllowDeclarativeShadowRoots::No, scripting_mode));
    auto fragment = realm().create<DOM::DocumentFragment>(document());
    for (auto& child : new_children)
        TRY(fragment->append_child(*child));
    return fragment;"""
    if source.count(old) != 1:
        raise ValueError("expected exactly one native HTML fragment bridge call")
    return source.replace(old, new, 1)


def _definition(source: str, signature: str) -> str:
    start = source.index(signature)
    opening = source.index("{", start)
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
    raise AssertionError(f"unterminated C++ definition: {signature}")


def prepare_navigable_methods_candidate(stage: Path, navigable_source: Path) -> Path:
    """Export upstream navigation readiness and scroll/load-guard methods."""
    source = navigable_source.read_text()
    namespace = "namespace Web::HTML {"
    namespace_start = source.index(namespace)
    includes = source[:namespace_start]
    signatures = (
        "void Navigable::set_has_session_history_entry_and_ready_for_navigation()",
        "bool Navigable::is_focused() const",
        "void Navigable::clear_navigation_load_event_guard()",
        "bool Navigable::has_inclusive_ancestor_with_visibility_hidden() const",
        "void Navigable::scroll_offset_did_change()",
        "void Navigable::perform_scroll_of_viewport_scrolling_box(",
        "GC::Ref<WebIDL::Promise> Navigable::perform_a_scroll_of_the_viewport(",
    )
    methods = [_definition(source, signature) for signature in signatures]
    candidate = stage / "profile/NavigableInnerHTMLCandidate.cpp"
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text(includes + namespace + "\n" + "\n\n".join(methods) + "\n}\n")
    return candidate


def prepare_traversable_focus_candidate(stage: Path, traversable_source: Path) -> Path:
    """Export the upstream focused-area accessor needed by native focus steps."""
    source = traversable_source.read_text()
    namespace = "namespace Web::HTML {"
    includes = source[:source.index(namespace)]
    method = _definition(source, "GC::Ptr<DOM::Node> TraversableNavigable::currently_focused_area()")
    candidate = stage / "profile/TraversableFocusInnerHTML.cpp"
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text(includes + namespace + "\n" + method + "\n}\n")
    return candidate


def prepare_iframe_load_steps_candidate(stage: Path, iframe_source: Path) -> Path:
    """Provide the upstream iframe load event algorithm without the iframe element implementation."""
    source = iframe_source.read_text()
    namespace = "namespace Web::HTML {"
    includes = source[:source.index(namespace)]
    method = _definition(source, "void run_iframe_load_event_steps(HTML::HTMLIFrameElement&")
    candidate = stage / "profile/IFrameLoadStepsInnerHTML.cpp"
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text(includes + namespace + "\n" + method + "\n}\n")
    return candidate


def prepare_content_blocker_candidate(stage: Path) -> Path:
    """Supply an explicit no-rules adapter while the Rust adblock crate is unavailable."""
    candidate = stage / "profile/ContentBlockerNoRules.cpp"
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text("""#include <LibWeb/Loader/ContentBlocker.h>

namespace Web {
ContentBlocker& ContentBlocker::the()
{
    static ContentBlocker blocker;
    return blocker;
}

ContentBlocker::ContentBlocker() = default;
ContentBlocker::~ContentBlocker() = default;

String ContentBlocker::cosmetic_style_sheet_for_url(URL::URL const&) const
{
    return {};
}

String ContentBlocker::cosmetic_style_sheet_for_url(URL::URL const&, ReadonlySpan<String>, ReadonlySpan<String>) const
{
    return {};
}
}
""")
    return candidate


def prepare_accumulated_visual_context_candidate(stage: Path, source_path: Path) -> Path:
    """Keep upstream visual contexts, omitting only basic clip paths.

    The bounded raster host handles a restricted set of color-matrix filters;
    preserve upstream filter resolution here so it can render supported filters
    and fall back for effects outside that profile.
    """
    source = source_path.read_text()
    clip_path_start = "        // FIXME: Support other geometry boxes. See: https://drafts.fxtf.org/css-masking/#typedef-geometry-box\n"
    clip_path_end = "\n        paintable_box.set_accumulated_visual_context(own_state);"
    assert source.count(clip_path_start) == 1 and source.count(clip_path_end) == 1
    start = source.index(clip_path_start)
    end = source.index(clip_path_end, start)
    source = source[:start] + source[end:]
    candidate = stage / "profile/AccumulatedVisualContextNoFilters.cpp"
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text(source)
    return candidate


def prepare_intrinsics_extension_candidate(stage: Path, source_path: Path) -> Path:
    """Add upstream interface-prototype factories for newly linked DOM units."""
    source = source_path.read_text()
    namespace_end = source.rfind("}\n")
    if namespace_end < 0:
        raise ValueError("expected a final Bindings namespace close")
    additions = """
template<>
WEB_API void Intrinsics::create_web_prototype_and_constructor<VisualViewportPrototype>(JS::Realm& realm)
{
    static constexpr InterfaceObjectMetadata metadata {
        .name = "VisualViewport"sv,
        .namespaced_name = "VisualViewport"sv,
        .ensure_parent_prototype = [](JS::Realm& realm) -> JS::Object& { return Web::Bindings::ensure_web_prototype<EventTargetPrototype>(realm, "EventTarget"_fly_string); },
        .ensure_parent_constructor = [](JS::Realm& realm) -> JS::NativeFunction& { return Web::Bindings::ensure_web_constructor<EventTargetPrototype>(realm, "EventTarget"_fly_string); },
        .initialize_constructor = &VisualViewportConstructor::initialize,
        .initialize_prototype = &VisualViewportPrototype::initialize,
        .define_unforgeable_attributes = &VisualViewportPrototype::define_unforgeable_attributes,
        .construct = &VisualViewportConstructor::construct,
        .has_immutable_prototype = false,
    };
    create_web_prototype_and_constructor(realm, metadata);
}
"""
    include_block = """#include <LibWeb/Bindings/VisualViewport.h>
"""
    first_namespace = source.index("namespace Web::Bindings {")
    source = source[:first_namespace] + include_block + source[first_namespace:namespace_end] + additions + source[namespace_end:]
    candidate = stage / "profile/InnerHTMLIntrinsics.cpp"
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text(source)
    return candidate


def prepare_serializers(stage: Path) -> tuple[Path, Path]:
    parser = stage / "source/Libraries/LibWeb/HTML/Parser/HTMLParser.cpp"
    source = parser.read_text()
    namespace = "namespace Web::HTML {"
    namespace_start = source.index(namespace) + len(namespace)
    helper_start = source.index("enum class AttributeMode", namespace_start)
    serializer_signature = "String HTMLParser::serialize_html_fragment("
    serializer_start = source.index(serializer_signature, helper_start)
    helper = source[helper_start:serializer_start]
    serializer = _definition(source, serializer_signature)
    generated = stage / "profile/HTMLFragmentSerializer.cpp"
    generated.write_text(source[:namespace_start] + "\n" + helper + serializer + "\n}\n")

    xml = stage / "source/Libraries/LibWeb/HTML/XMLSerializer.cpp"
    return generated, xml


def _without_definition(source: str, signature: str) -> str:
    start = source.index(signature)
    opening = source.index("{", start)
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                end = index + 1
                while end < len(source) and source[end] in " \t\r\n":
                    end += 1
                return source[:start] + source[end:]
    raise AssertionError(f"unterminated C++ definition: {signature}")


def remove_intrinsic_factories(source: str, names: tuple[str, ...]) -> str:
    """Remove factories already provided by another linked intrinsics unit."""
    for name in names:
        signature = (
            "WEB_API void Intrinsics::create_web_prototype_and_constructor<"
            f"{name}Prototype>(JS::Realm& realm)"
        )
        if signature not in source:
            continue
        signature_start = source.index(signature)
        signature_line = source.rfind("\n", 0, signature_start) + 1
        template_line_end = signature_line - 1
        template_line_start = source.rfind("\n", 0, template_line_end) + 1
        if source[template_line_start:template_line_end].strip() == "template<>":
            source = source[:template_line_start] + source[signature_start:]
        source = _without_definition(source, signature)
    return source


def prepare_trusted_types_candidate(stage: Path, headless_services: Path) -> tuple[Path, Path, Path]:
    """Use upstream Trusted Types and retain only non-upstream headless adapters."""
    trusted_types = stage / "source/Libraries/LibWeb/TrustedTypes/TrustedTypePolicy.cpp"
    services = headless_services.read_text()
    service_signature = "WebIDL::ExceptionOr<Utf16String> get_trusted_types_compliant_attribute_value("
    candidate_services = stage / "profile/HeadlessServicesTrustedTypes.cpp"
    services = _without_definition(services, service_signature)
    services = _without_definition(services, "void queue_mutation_observer_microtask()")
    # The integrated browser now links upstream form association and custom
    # element invalidation. These temporary layout-stage implementations were
    # needed before those units entered the native link, but would duplicate
    # their genuine upstream definitions here.
    services = _without_definition(services, "void invalidate_style_after_custom_element_state_change(")
    services = _without_definition(services, "void HTMLFormElement::add_associated_element(")
    services = _without_definition(services, "void HTMLFormElement::remove_associated_element(")
    candidate_services.write_text(services)
    scope = stage / "source/Libraries/LibWeb/HTML/WindowOrWorkerGlobalScope.cpp"
    method = _definition(
        scope.read_text(),
        "GC::Ref<TrustedTypes::TrustedTypePolicyFactory> WindowOrWorkerGlobalScopeMixin::trusted_types()",
    )
    candidate_scope = stage / "profile/TrustedTypesWindowMixin.cpp"
    candidate_scope.write_text(
        "#include <LibWeb/HTML/WindowOrWorkerGlobalScope.h>\n"
        "#include <LibWeb/TrustedTypes/TrustedTypePolicyFactory.h>\n"
        "namespace Web::HTML {\n" + method + "\n}\n"
    )
    return trusted_types, candidate_services, candidate_scope


def prepare_csp_report_broker(stage: Path, broker_source: Path, broker_header: Path) -> tuple[Path, Path]:
    """Add a bounded report-only POST command to the isolated HTTPS broker."""
    source = broker_source.read_text()
    header = broker_header.read_text()
    assert source.count('uintptr_t https_upload') == 1
    source = source.replace(
        "struct Request {unsigned magic,seq,command,length,body_length,reserved;char url[2048];};",
        "struct Request {unsigned magic,seq,command,length,body_length,reserved;char url[2048];};",
        1,
    )
    assert source.count("bool csp_report=false;") == 1
    assert source.count("r->command=command;") == 1
    source = source.replace("r->command=command;", "r->command=(command==1&&job&&job->csp_report)?3:command;", 1)
    method_overload = "unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body)"
    assert source.count(method_overload) == 1
    report_api = "unsigned post_csp_report(URL::URL url,ReadonlyBytes body,GC::Ref<Completion> callback){\n if(url.scheme()!=\"https\"sv||body.is_empty()||body.size()>16384||!allowed(url)||!can_queue_resource()){auto h=HTTP::HeaderList::create();callback->function()(false,url,*h,{},0);return 0;}\n auto keep=GC::make_root(callback);auto id=++tickets;VERIFY(id);auto job=callback->heap().allocate<Job>(id,move(url),65536,callback,Optional<ByteString>{});MUST(job->request_body.try_append(body));job->csp_report=true;queue.append(GC::make_root(job));return id;\n}"
    source += "\nnamespace NativeHTTPS {\n" + report_api + "\n}\n"
    redirect = "  if(HTTPSPolicy::redirect(r->status)){"
    assert source.count(redirect) == 1
    source = source.replace(redirect, "  if(job->csp_report&&HTTPSPolicy::redirect(r->status)){printf(\"NHTTPS|REPORT-REDIRECT-DENIED\\n\");finish(false);return;}\n" + redirect, 1)
    declaration = "Optional<URL::URL> response_url();"
    assert header.count(declaration) == 1
    header = header.replace(declaration, declaration + "\nunsigned post_csp_report(URL::URL,ReadonlyBytes,GC::Ref<Completion>);", 1)
    candidate_source = stage / "profile/CSPReportBroker.cpp"
    candidate_header = stage / "profile/broker.h"
    candidate_source.write_text(source)
    candidate_header.write_text(header)
    return candidate_source, candidate_header


def prepare_csp_violation_candidate(stage: Path) -> Path:
    """Keep upstream CSP reporting and JSON serialization, adapt only its send."""
    violation = stage / "source/Libraries/LibWeb/ContentSecurityPolicy/Violation.cpp"
    source = violation.read_text()
    source = source.replace("#include <LibWeb/Fetch/Fetching/Fetching.h>\n", "", 1)
    source = source.replace("#include <LibWeb/ContentSecurityPolicy/Violation.h>", "#include <LibWeb/ContentSecurityPolicy/Violation.h>\n#include \"broker.h\"", 1)
    start = source.index("                        auto request = Fetch::Infrastructure::Request::create(vm);")
    end_signature = "                        (void)Fetch::Fetching::fetch(realm, request, Fetch::Infrastructure::FetchAlgorithms::create(vm, {}));"
    end = source.index(end_signature, start) + len(end_signature)
    source = source[:start] + (
        "                        auto report_body = obtain_the_deprecated_serialization(realm);\n"
        "                        (void)NativeHTTPS::post_csp_report(endpoint.release_value(), report_body.bytes(), "
        "GC::create_function(realm.heap(), [](bool, URL::URL const&, HTTP::HeaderList const&, ReadonlyBytes, unsigned) {}));"
    ) + source[end:]
    candidate = stage / "profile/TrustedTypesViolation.cpp"
    candidate.write_text(source)
    return candidate
