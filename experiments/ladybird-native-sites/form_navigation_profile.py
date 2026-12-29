# SPDX-License-Identifier: BSD-2-Clause
"""Route bounded upstream GET and URL-encoded POST forms through native HTTPS."""

from pathlib import Path


SIGNATURE = "WebIDL::ExceptionOr<void> HTMLFormElement::submit_form(GC::Ref<HTMLElement> submitter, SubmitFormOptions options)"
NEXT_METHOD = "// https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#resetting-a-form"
PLAN_SIGNATURE = "void HTMLFormElement::plan_to_navigate_to("
NEXT_PLAN_METHOD = "// https://html.spec.whatwg.org/multipage/forms.html#dom-form-item"
INTERACTIVE_SIGNATURE = "bool HTMLFormElement::interactively_validate_constraints()"
NEXT_INTERACTIVE_METHOD = "// https://html.spec.whatwg.org/multipage/forms.html#dom-form-checkvalidity"


def _method(source: str, signature: str = SIGNATURE, next_method: str = NEXT_METHOD) -> str:
    try:
        start = source.index(signature)
        end = source.index(next_method, start)
    except ValueError as error:
        raise AssertionError("upstream HTMLFormElement::submit_form shape changed") from error
    method = source[start:end]
    assert method.rstrip().endswith("}")
    return method


def enable_get_form_navigation(upstream_source: str, bounded_profile: str | None = None) -> str:
    """Keep upstream validation and serialization; admit only bounded URL-encoded POST."""
    upstream = _method(upstream_source)
    method_line = "    auto method = method_state_from_form_element(submitter);"
    assert upstream.count(method_line) == 1
    guard = method_line + '''
    // Dialog handling needs a browsing context that this one-tab profile does
    // not implement. Keep ordinary POST validation/serialization upstream.
    if (method == MethodAttributeState::Dialog) {
        printf("FORM-NAVIGATION-BLOCKED|dialog\\n");
        return {};
    }'''
    upstream = upstream.replace(method_line, guard, 1)
    assert "construct_entry_list(realm, *this, submitter, encoding)" in upstream
    assert "mutate_action_url" in upstream
    assert "FORM-NAVIGATION-BLOCKED|dialog" in upstream
    choose_target = """    // 21. Let noopener be the result of getting an element's noopener with form, parsed action, and target.
    auto no_opener = get_an_elements_noopener(*parsed_action, target);

    // 22. Let targetNavigable be the first return value of applying the rules for choosing a navigable given target,
    //     form's node navigable, and noopener.
    auto target_navigable = form_document->navigable()->choose_a_navigable(target, no_opener).navigable;

    // 23. If targetNavigable is null, then return.
    if (!target_navigable) {
        dbgln("Failed to submit form: choose_a_browsing_context returning a null browsing context");
        return {};
    }"""
    assert upstream.count(choose_target) == 1
    upstream = upstream.replace(choose_target, """    // This one-tab browser profile admits only the current browsing context.
    if (!target.is_empty() && !target.equals_ignoring_ascii_case("_self"sv)) {
        printf("FORM-NAVIGATION-BLOCKED|named-target\\n");
        return {};
    }
    auto target_navigable = form_document->navigable();""", 1)
    if bounded_profile is None:
        return upstream

    bounded = _method(bounded_profile)
    assert "SUBMISSION-BLOCKED|no-network" in bounded
    result = bounded_profile.replace(bounded, upstream, 1)

    interactive = _method(result, INTERACTIVE_SIGNATURE, NEXT_INTERACTIVE_METHOD)
    result = result.replace(interactive, """bool HTMLFormElement::interactively_validate_constraints()
{
    // Static validation still fires upstream invalid events and returns false
    // when controls are invalid. This host has no native validation bubble.
    return statically_validate_constraints().result;
}

""", 1)

    plan = _method(result, PLAN_SIGNATURE, NEXT_PLAN_METHOD)
    navigate_call = """        MUST(target_navigable->navigate({ .url = url,
            .source_document = this->document(),
            .document_resource = post_resource,
            .response = nullptr,
            .exceptions_enabled = false,
            .history_handling = history_handling,
            .form_data_entry_list = move(entry_list),
            .referrer_policy = referrer_policy,
            .user_involvement = user_involvement }));"""
    assert plan.count(navigate_call) == 1
    plan = plan.replace(navigate_call, """        if (auto* post = post_resource.get_pointer<POSTResource>()) {
            if (post->request_content_type != POSTResource::RequestContentType::ApplicationXWWWFormUrlencoded || !post->request_body.has_value() || post->request_body->size() > 16384) {
                printf("FORM-NAVIGATION-BLOCKED|unsupported-post\\n");
                return;
            }
            if (!this->document().navigable() || target_navigable.ptr() != this->document().navigable().ptr()) {
                printf("FORM-NAVIGATION-BLOCKED|non-current-target\\n");
                return;
            }
            auto serialized_url = url.serialize().to_byte_string();
            native_browser_form_post(serialized_url.characters(), post->request_body->data(), post->request_body->size());
            return;
        }
        if (!post_resource.has<Empty>()) {
            printf("FORM-NAVIGATION-BLOCKED|unsupported-post\\n");
            return;
        }
        if (!this->document().navigable() || target_navigable.ptr() != this->document().navigable().ptr()) {
            printf("FORM-NAVIGATION-BLOCKED|non-current-target\\n");
            return;
        }
        auto serialized_url = url.serialize().to_byte_string();
        native_browser_form_navigate(serialized_url.characters());""")
    result = result.replace(_method(result, PLAN_SIGNATURE, NEXT_PLAN_METHOD), plan, 1)
    if "extern \"C\" void native_browser_form_navigate(char const*);" not in result:
        result = 'extern "C" void native_browser_form_navigate(char const*);\n' + result
    if 'extern "C" void native_browser_form_post(char const*, unsigned char const*, size_t);' not in result:
        result = '#include <stddef.h>\nextern "C" void native_browser_form_post(char const*, unsigned char const*, size_t);\n' + result
    assert "target_navigable->navigate(" not in plan
    return result


def without_duplicate_bitmap_lifetime(source: str) -> str:
    """Keep the shared native lifetime shims except Bitmap's upstream definition.

    The GET-form candidate links upstream LibGfx/Bitmap.cpp for create_wrapper,
    which already owns Bitmap::~Bitmap(). The baseline native-page lifetime
    object also contains that destructor, so the candidate must omit its copy.
    """
    signature = "Bitmap::~Bitmap()"
    start = source.index(signature)
    opening = source.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        if source[end] == "{":
            depth += 1
        elif source[end] == "}":
            depth -= 1
        end += 1
    line_start = source.rfind("\n", 0, start) + 1
    line_end = source.find("\n", end)
    if line_end < 0:
        line_end = len(source)
    return source[:line_start] + source[line_end + (line_end < len(source)):]


def adapt_text_input_validation(profile_source: str, upstream_source: str) -> str:
    """Reuse upstream input states with the native renderer and form host."""
    def method(source: str, method_signature: str) -> str:
        start = source.index(method_signature)
        opening = source.index("{", start)
        depth = 1
        end = opening + 1
        while depth:
            if source[end] == "{":
                depth += 1
            elif source[end] == "}":
                depth -= 1
            end += 1
        return source[start:end]

    result = profile_source
    for signature in (
        "bool HTMLInputElement::is_presentational_hint(FlyString const& name) const",
        "void HTMLInputElement::apply_presentational_hints(Vector<CSS::StyleProperty>& properties) const",
        "bool HTMLInputElement::pattern_applies() const",
        "Optional<regex::ECMAScriptRegex> HTMLInputElement::compiled_pattern_regular_expression() const",
        "bool HTMLInputElement::suffering_from_being_missing() const",
        "bool HTMLInputElement::suffering_from_a_type_mismatch() const",
        "WebIDL::Long HTMLInputElement::max_length() const",
        "WebIDL::ExceptionOr<void> HTMLInputElement::set_max_length(WebIDL::Long value)",
        "WebIDL::Long HTMLInputElement::min_length() const",
        "WebIDL::ExceptionOr<void> HTMLInputElement::set_min_length(WebIDL::Long value)",
    ):
        upstream_method = method(upstream_source, signature)
        profile_method = method(result, signature)
        assert "VERIFY_NOT_REACHED()" in profile_method or (
            signature in {
                "bool HTMLInputElement::suffering_from_being_missing() const",
                "bool HTMLInputElement::suffering_from_a_type_mismatch() const",
            }
            and "VERIFY(type_state()==TypeAttributeState::Text);" in profile_method
        )
        assert "VERIFY_NOT_REACHED()" not in upstream_method
        result = result.replace(profile_method, upstream_method, 1)
    assert "case TypeAttributeState::Text" in result
    assert "compiled_pattern_regular_expression() const" in result

    # Native controls use the DOM value directly. Keep upstream type parsing
    # and value modes, and leave platform pickers and shadow widgets disabled.
    for signature in (
        "Utf16String HTMLInputElement::value() const",
        "void HTMLInputElement::set_type(String const& type)",
        "Optional<String> HTMLInputElement::optional_value() const",
        "GC::Ptr<FileAPI::FileList> HTMLInputElement::files()",
        "void HTMLInputElement::reset_algorithm()",
        "void HTMLInputElement::signal_a_type_change()",
        "bool HTMLInputElement::multiple_applies() const",
        "bool HTMLInputElement::checked_applies(TypeAttributeState type_state)",
        "bool HTMLInputElement::required_applies() const",
    ):
        result = result.replace(method(result, signature), method(upstream_source, signature), 1)

    result = result.replace('VERIFY(type_state()==TypeAttributeState::Text);', '')
    result = result.replace(method(result, "GC::Ptr<Layout::Node> HTMLInputElement::create_layout_node("), """GC::Ptr<Layout::Node> HTMLInputElement::create_layout_node(GC::Ref<CSS::ComputedProperties> style)
{
    if (type_state() == TypeAttributeState::Hidden)
        return nullptr;
    return Element::create_layout_node_for_display_type(document(), style->display(), style, this);
}""", 1)
    result = result.replace(method(result, "bool HTMLInputElement::is_focusable() const"), """bool HTMLInputElement::is_focusable() const
{
    return type_state() != TypeAttributeState::Hidden && enabled() && meets_focusable_area_rendering_requirements();
}""", 1)
    result = result.replace(method(result, "bool HTMLInputElement::can_have_text_editing_cursor() const"), """bool HTMLInputElement::can_have_text_editing_cursor() const
{
    return is_single_line() || type_state() == TypeAttributeState::URL;
}""", 1)
    result = result.replace(method(result, "bool HTMLInputElement::uses_button_layout() const"), """bool HTMLInputElement::uses_button_layout() const
{
    // The native painter draws input buttons directly into their CSS box.
    return false;
}""", 1)
    result = result.replace(method(result, "bool HTMLInputElement::value_as_number_applies() const"), """bool HTMLInputElement::value_as_number_applies() const
{
    return first_is_one_of(type_state(), TypeAttributeState::Number, TypeAttributeState::Range);
}""", 1)

    signature = "void HTMLInputElement::form_associated_element_attribute_changed("
    result = result.replace(method(result, signature), """void HTMLInputElement::form_associated_element_attribute_changed(FlyString const& name, Optional<String> const& old_value, Optional<String> const& value, Optional<FlyString> const& namespace_)
{
    FormAssociatedElement::form_associated_element_attribute_changed(name, old_value, value, namespace_);
    if (namespace_.has_value())
        return;
    if (name == AttributeNames::type) {
        auto new_type = parse_type_attribute(value.value_or(String {}));
        if (new_type != m_type)
            type_attribute_changed(m_type, new_type);
    } else if (name == AttributeNames::checked && !m_dirty_checkedness) {
        set_checked(value.has_value());
        m_dirty_checkedness = false;
    } else if (name == AttributeNames::value && !m_dirty_value) {
        m_value = value_sanitization_algorithm(Utf16String::from_utf8(value.value_or(String {})));
    } else if (m_type == TypeAttributeState::Range && first_is_one_of(name, AttributeNames::min, AttributeNames::max, AttributeNames::step)) {
        m_value = value_sanitization_algorithm(m_value);
    }
}""", 1)

    # Reuse the upstream value-mode transition without rebuilding shadow controls
    # or positioning a selection in a nonexistent shadow editor.
    signature = "void HTMLInputElement::type_attribute_changed("
    type_changed = method(upstream_source, signature)
    # The native host refreshes style after every type change below.
    start = type_changed.index("    if (checked_applies(old_state)")
    end = type_changed.index("    // 1. If the previous state", start)
    type_changed = type_changed[:start] + type_changed[end:]
    start = type_changed.index("    clear_element_reference_pseudo_elements();")
    end = type_changed.index("    // 5. Signal", start)
    type_changed = type_changed[:start] + "    m_selected_files = nullptr;\n\n" + type_changed[end:]
    type_changed = type_changed[:type_changed.index("    // 7. Let previouslySelectable")]
    type_changed += """    set_needs_style_update(true);
    set_needs_layout_tree_update(true, DOM::SetNeedsLayoutTreeUpdateReason::StyleChange);
    set_needs_repaint();
}"""
    result = result.replace(method(result, signature), type_changed, 1)

    signature = "Utf16String HTMLInputElement::value_sanitization_algorithm(Utf16String const& value) const"
    sanitization = method(upstream_source, signature)
    # Keep upstream text, email, URL and number sanitation. Retain the native
    # range widget's minimum/maximum behavior while date/time pickers are absent.
    start = sanitization.index("    // https://html.spec.whatwg.org/multipage/input.html#date-state")
    end = sanitization.index("    // https://html.spec.whatwg.org/multipage/input.html#color-state", start)
    sanitization = sanitization[:start] + """    else if (type_state() == TypeAttributeState::Range) {
        auto minimum = min().value_or(0);
        auto maximum = AK::max(minimum, max().value_or(100));
        auto number = parse_floating_point_number(value);
        double numeric = (!is_valid_floating_point_number(value) || !number.has_value() || !isfinite(number.value())
            || (!m_dirty_value && !has_attribute(AttributeNames::value)))
            ? minimum + (maximum - minimum) / 2.0
            : number.value();
        return Utf16String::number(clamp(numeric, minimum, maximum));
    }
""" + sanitization[end:]
    result = result.replace(method(result, signature), sanitization, 1)

    # Reuse upstream checkbox and radio state changes. Dispatch trusted input
    # and change events in this standalone host and route submit and reset
    # buttons through the existing bounded form implementation.
    for toggle_signature in (
        "void HTMLInputElement::set_checked_binding(bool checked)",
        "void HTMLInputElement::set_indeterminate(bool value)",
        "void HTMLInputElement::set_checked_within_group()",
        "void HTMLInputElement::legacy_pre_activation_behavior()",
        "void HTMLInputElement::legacy_cancelled_activation_behavior()",
        "void HTMLInputElement::legacy_cancelled_activation_behavior_was_not_called()",
    ):
        if toggle_signature in result and toggle_signature in upstream_source:
            profile_toggle = method(result, toggle_signature)
            upstream_toggle = method(upstream_source, toggle_signature)
            assert "FORMS|DENY|specialised-input-service" in profile_toggle
            assert "FORMS|DENY|specialised-input-service" not in upstream_toggle
            result = result.replace(profile_toggle, upstream_toggle, 1)

    checked_signature = "void HTMLInputElement::set_checked(bool checked)"
    if checked_signature in result:
        result = result.replace(method(result, checked_signature), '''void HTMLInputElement::set_checked(bool checked)
{
    m_dirty_checkedness = true;
    if (m_checked == checked)
        return;
    m_checked = checked;
    set_needs_style_update(true);
    set_needs_repaint();
}
''', 1)

    activation_signature = "bool HTMLInputElement::has_activation_behavior() const"
    if activation_signature in result:
        result = result.replace(method(result, activation_signature), '''bool HTMLInputElement::has_activation_behavior() const
{
    return has_input_activation_behavior();
}
''', 1)

    activation_signature = "WebIDL::ExceptionOr<void> HTMLInputElement::run_input_activation_behavior(DOM::Event const& event)"
    if activation_signature in result:
        result = result.replace(method(result, activation_signature), '''WebIDL::ExceptionOr<void> HTMLInputElement::run_input_activation_behavior(DOM::Event const& event)
{
    if (type_state() == TypeAttributeState::SubmitButton || type_state() == TypeAttributeState::ResetButton) {
        auto* owner = form();
        if (!owner || is_actually_disabled() || !document().is_fully_active())
            return {};
        if (type_state() == TypeAttributeState::ResetButton)
            owner->reset_form();
        else
            TRY(owner->submit_form(*this, { .user_involvement = user_navigation_involvement(event) }));
        return {};
    }
    if (!first_is_one_of(type_state(), TypeAttributeState::Checkbox, TypeAttributeState::RadioButton) || !is_connected())
        return {};
    auto input = DOM::Event::create(realm(), HTML::EventNames::input);
    input->set_bubbles(true);
    input->set_composed(true);
    input->set_is_trusted(true);
    dispatch_event(*input);
    auto change = DOM::Event::create(realm(), HTML::EventNames::change);
    change->set_bubbles(true);
    change->set_is_trusted(true);
    dispatch_event(*change);
    return {};
}
''', 1)

    activation_signature = "void HTMLInputElement::activation_behavior(DOM::Event const& event)"
    if activation_signature in result:
        result = result.replace(method(result, activation_signature), '''void HTMLInputElement::activation_behavior(DOM::Event const& event)
{
    if (!has_input_activation_behavior())
        return;
    run_input_activation_behavior(event).release_value_but_fixme_should_propagate_errors();
}
''', 1)

    activation_signature = "bool HTMLInputElement::has_input_activation_behavior() const"
    if activation_signature in result:
        result = result.replace(method(result, activation_signature), '''bool HTMLInputElement::has_input_activation_behavior() const
{
    return first_is_one_of(type_state(), TypeAttributeState::Checkbox, TypeAttributeState::RadioButton,
        TypeAttributeState::SubmitButton, TypeAttributeState::ResetButton);
}
''', 1)

    # Arrow-key stepping reuses upstream numeric primitives. They operate on
    # the input value and min/max/step attributes without needing the browser's
    # platform picker or shadow-widget service.
    for number_signature in (
        "bool HTMLInputElement::checked_applies() const",
        "bool HTMLInputElement::has_selectable_text() const",
        "bool HTMLInputElement::selection_or_range_applies_for_type_state(TypeAttributeState type_state)",
        "Optional<double> HTMLInputElement::min() const",
        "Optional<double> HTMLInputElement::max() const",
        "double HTMLInputElement::default_step() const",
        "double HTMLInputElement::step_scale_factor() const",
        "Optional<double> HTMLInputElement::allowed_value_step() const",
        "double HTMLInputElement::step_base() const",
        "double HTMLInputElement::value_as_number() const",
        "WebIDL::ExceptionOr<void> HTMLInputElement::set_value_as_number(double value)",
        "WebIDL::ExceptionOr<void> HTMLInputElement::step_up(WebIDL::Long n)",
        "WebIDL::ExceptionOr<void> HTMLInputElement::step_down(WebIDL::Long n)",
        "WebIDL::ExceptionOr<void> HTMLInputElement::step_up_or_down(bool is_down, WebIDL::Long n)",
        "bool HTMLInputElement::step_applies() const",
        "bool HTMLInputElement::step_up_or_down_applies() const",
        "bool HTMLInputElement::is_number_underflowing(double number) const",
        "bool HTMLInputElement::is_number_overflowing(double number) const",
        "bool HTMLInputElement::is_number_mismatching_step(double number) const",
    ):
        if number_signature not in result or number_signature not in upstream_source:
            continue
        upstream_method = method(upstream_source, number_signature)
        profile_method = method(result, number_signature)
        assert "FORMS|DENY|specialised-input-service" in profile_method
        assert "FORMS|DENY|specialised-input-service" not in upstream_method
        result = result.replace(profile_method, upstream_method, 1)

    # The upstream overload switches across date, time and week input states,
    # which would pull those unrelated parsers into this bounded text/number
    # profile. Number/range operations can use the shared floating-point parser.
    for signature, body in (
        ("Utf16String HTMLInputElement::convert_number_to_string(double input) const", """Utf16String HTMLInputElement::convert_number_to_string(double input) const
{
    VERIFY(first_is_one_of(type_state(), TypeAttributeState::Number, TypeAttributeState::Range));
    return Utf16String::number(input);
}"""),
        ("Optional<double> HTMLInputElement::convert_string_to_number(StringView input) const", """Optional<double> HTMLInputElement::convert_string_to_number(StringView input) const
{
    if (!first_is_one_of(type_state(), TypeAttributeState::Number, TypeAttributeState::Range) || !is_valid_floating_point_number(input))
        return {};
    auto number = parse_floating_point_number(input);
    if (!number.has_value() || !isfinite(number.value()))
        return {};
    return number;
}"""),
        ("Optional<double> HTMLInputElement::convert_string_to_number(Utf16String const& input) const", """Optional<double> HTMLInputElement::convert_string_to_number(Utf16String const& input) const
{
    return convert_string_to_number(input.to_utf8());
}"""),
    ):
        if signature not in result or signature not in upstream_source:
            continue
        profile_method = method(result, signature)
        assert "FORMS|DENY|specialised-input-service" in profile_method
        result = result.replace(profile_method, body, 1)

    return result


def prepare(stage: Path) -> None:
    source = stage / "source/Libraries/LibWeb/HTML/HTMLFormElement.cpp"
    profile = stage / "profile/HTMLFormElement.cpp"
    profile.write_text(enable_get_form_navigation(source.read_text(), profile.read_text()))
