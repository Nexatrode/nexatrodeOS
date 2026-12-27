# SPDX-License-Identifier: BSD-2-Clause
import unittest
from pathlib import Path

from form_navigation_profile import (
    adapt_text_input_validation,
    enable_get_form_navigation,
    without_duplicate_bitmap_lifetime,
)


UPSTREAM = r"""
WebIDL::ExceptionOr<void> HTMLFormElement::submit_form(GC::Ref<HTMLElement> submitter, SubmitFormOptions options)
{
    auto method = method_state_from_form_element(submitter);
    if (method == MethodAttributeState::Dialog)
        return {};
    auto parsed_action = action_from_form_element(submitter);
    auto form_document = document();
    auto target = get_an_elements_target({});
    // 21. Let noopener be the result of getting an element's noopener with form, parsed action, and target.
    auto no_opener = get_an_elements_noopener(*parsed_action, target);

    // 22. Let targetNavigable be the first return value of applying the rules for choosing a navigable given target,
    //     form's node navigable, and noopener.
    auto target_navigable = form_document->navigable()->choose_a_navigable(target, no_opener).navigable;

    // 23. If targetNavigable is null, then return.
    if (!target_navigable) {
        dbgln("Failed to submit form: choose_a_browsing_context returning a null browsing context");
        return {};
    }
    auto entry_list_or_null = TRY(construct_entry_list(realm, *this, submitter, encoding));
    auto action = action_from_form_element(submitter);
    mutate_action_url(action);
    return {};
}

void HTMLFormElement::plan_to_navigate_to(URL::URL url, Variant<Empty, String, POSTResource> post_resource, GC::ConservativeVector<XHR::FormDataEntry> entry_list, GC::Ref<Navigable> target_navigable, Bindings::NavigationHistoryBehavior history_handling, UserNavigationInvolvement user_involvement)
{
    queue_an_element_task(Task::Source::DOMManipulation, [this, url, post_resource, target_navigable, entry_list = move(entry_list), history_handling, referrer_policy, user_involvement]() {
        MUST(target_navigable->navigate({ .url = url,
            .source_document = this->document(),
            .document_resource = post_resource,
            .response = nullptr,
            .exceptions_enabled = false,
            .history_handling = history_handling,
            .form_data_entry_list = move(entry_list),
            .referrer_policy = referrer_policy,
            .user_involvement = user_involvement }));
    });
}
bool HTMLFormElement::interactively_validate_constraints()
{
    run_focusing_steps(control);
    return true;
}
// https://html.spec.whatwg.org/multipage/forms.html#dom-form-checkvalidity
bool HTMLFormElement::check_validity() {}
// https://html.spec.whatwg.org/multipage/forms.html#dom-form-item
void HTMLFormElement::item_value() {}

// https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#resetting-a-form
void HTMLFormElement::reset_form()
{
}
"""


class GetFormNavigationProfileTest(unittest.TestCase):
    def test_native_input_webidl_exposes_range_numeric_properties(self):
        prepare = (Path(__file__).resolve().parent / "prepare.py").read_text()
        fixture = (Path(__file__).resolve().parent / "fixture_server.py").read_text()
        for declaration in (
            "[CEReactions] attribute DOMString type;",
            "[CEReactions, Reflect] attribute DOMString min;",
            "[CEReactions, Reflect] attribute DOMString max;",
            "[CEReactions, Reflect] attribute DOMString step;",
            "attribute unrestricted double valueAsNumber;",
            "[CEReactions, Reflect] attribute DOMString pattern;",
            "[CEReactions, Reflect=checked] attribute boolean defaultChecked;",
            "[CEReactions] attribute boolean checked;",
            "readonly attribute boolean willValidate;",
            "readonly attribute ValidityState validity;",
            "readonly attribute Utf16DOMString validationMessage;",
            "boolean checkValidity();",
            "boolean reportValidity();",
            "undefined setCustomValidity(DOMString error);",
            "undefined stepUp(optional long n = 1);",
            "undefined stepDown(optional long n = 1);",
        ):
            self.assertIn(declaration, prepare)
        self.assertIn("HTML/HTMLFormElement", prepare)
        self.assertIn("boolean checkValidity();", prepare)
        self.assertIn("boolean reportValidity();", prepare)
        self.assertIn("level.type==='range'", fixture)
        self.assertIn("level.valueAsNumber===4", fixture)
        self.assertIn("typeof level.stepUp==='function'", fixture)
        self.assertIn("email-url-validation-api", fixture)
        self.assertIn("TypeAttributeState::Email", (Path(__file__).resolve().parent / "form_navigation_profile.py").read_text())
        self.assertIn("TypeAttributeState::URL", (Path(__file__).resolve().parent / "form_navigation_profile.py").read_text())

    def test_native_toggle_controls_are_admitted_without_text_widget_services(self):
        profile = (Path(__file__).resolve().parent / "form_navigation_profile.py").read_text()
        fixture = (Path(__file__).resolve().parent / "fixture_server.py").read_text()
        mobile = (Path(__file__).resolve().parents[2] / "tests" / "mobile_ladybird_input.py").read_text()
        self.assertIn('get_attribute_value(HTML::AttributeNames::type)=="checkbox"sv', profile)
        self.assertIn('get_attribute_value(HTML::AttributeNames::type)=="radio"sv', profile)
        self.assertIn("TypeAttributeState::Checkbox", profile)
        self.assertIn("TypeAttributeState::RadioButton", profile)
        self.assertIn("set_checked_within_group()", profile)
        self.assertIn("name==HTML::AttributeNames::checked&&!m_dirty_checkedness", profile)
        self.assertIn("a.checked&&!b.checked", fixture)
        self.assertIn("input->set_is_trusted(true)", profile)
        self.assertIn("change->set_is_trusted(true)", profile)
        self.assertIn("return first_is_one_of(type_state(), TypeAttributeState::Checkbox, TypeAttributeState::RadioButton);", profile)
        self.assertIn("checkbox-activated", fixture)
        self.assertIn("radio-group-activated", fixture)
        self.assertIn("LADYBIRD_MOBILE_TOGGLE_CONTROLS_ONLY", mobile)

    def test_candidate_restores_upstream_text_constraint_prerequisites(self):
        is_hint = "bool HTMLInputElement::is_presentational_hint(FlyString const& name) const"
        apply_hints = "void HTMLInputElement::apply_presentational_hints(Vector<CSS::StyleProperty>& properties) const"
        predicate = "bool HTMLInputElement::pattern_applies() const"
        compiled = "Optional<regex::ECMAScriptRegex> HTMLInputElement::compiled_pattern_regular_expression() const"
        profile = (is_hint + "\n{ VERIFY_NOT_REACHED(); }\n" +
                   apply_hints + "\n{ VERIFY_NOT_REACHED(); }\n" +
                   predicate + "\n{\nprintf(\"DENY\\n\");VERIFY_NOT_REACHED();\n}\n" +
                   compiled + "\n{\nprintf(\"DENY\\n\");VERIFY_NOT_REACHED();\n}\n" +
                   "bool HTMLInputElement::suffering_from_being_missing() const\n{ VERIFY(type_state()==TypeAttributeState::Text);return false; }\n" +
                   "bool HTMLInputElement::suffering_from_a_type_mismatch() const\n{ VERIFY(type_state()==TypeAttributeState::Text);return false; }\n" +
                   "WebIDL::Long HTMLInputElement::max_length() const\n{ VERIFY_NOT_REACHED(); }\n" +
                   "WebIDL::ExceptionOr<void> HTMLInputElement::set_max_length(WebIDL::Long value)\n{ VERIFY_NOT_REACHED(); }\n" +
                   "WebIDL::Long HTMLInputElement::min_length() const\n{ VERIFY_NOT_REACHED(); }\n" +
                   "WebIDL::ExceptionOr<void> HTMLInputElement::set_min_length(WebIDL::Long value)\n{ VERIFY_NOT_REACHED(); }")
        upstream = (is_hint + "\n{ return Base::is_presentational_hint(name); }\n" +
                    apply_hints + "\n{ Base::apply_presentational_hints(properties); }\n" +
                    predicate + "\n{\nswitch (type_state()) { case TypeAttributeState::Text: return true; default: return false; }\n}\n" +
                    compiled + "\n{\nif (!has_attribute(HTML::AttributeNames::pattern)) return {};\nreturn {};\n}\n" +
                    "bool HTMLInputElement::suffering_from_being_missing() const\n{ return has_attribute(HTML::AttributeNames::required) && value().is_empty(); }\n" +
                    "bool HTMLInputElement::suffering_from_a_type_mismatch() const\n{ return false; }\n" +
                    "WebIDL::Long HTMLInputElement::max_length() const\n{ return 4; }\n" +
                    "WebIDL::ExceptionOr<void> HTMLInputElement::set_max_length(WebIDL::Long value)\n{ return {}; }\n" +
                    "WebIDL::Long HTMLInputElement::min_length() const\n{ return 1; }\n" +
                    "WebIDL::ExceptionOr<void> HTMLInputElement::set_min_length(WebIDL::Long value)\n{ return {}; }")
        adapted = adapt_text_input_validation(profile, upstream)
        self.assertNotIn("VERIFY_NOT_REACHED", adapted)
        self.assertIn("HTMLInputElement::is_presentational_hint(FlyString const& name) const\n{ return Base::is_presentational_hint(name); }", adapted)
        self.assertIn("HTMLInputElement::apply_presentational_hints(Vector<CSS::StyleProperty>& properties) const\n{ Base::apply_presentational_hints(properties); }", adapted)
        self.assertIn("case TypeAttributeState::Text", adapted)
        self.assertIn("if (!has_attribute(HTML::AttributeNames::pattern)) return {};", adapted)
        self.assertIn("HTMLInputElement::max_length() const\n{ return 4; }", adapted)
        self.assertIn("HTMLInputElement::set_max_length(WebIDL::Long value)\n{ return {}; }", adapted)
        self.assertIn("HTMLInputElement::min_length() const\n{ return 1; }", adapted)
        self.assertIn("HTMLInputElement::set_min_length(WebIDL::Long value)\n{ return {}; }", adapted)

    def test_candidate_relinks_input_element_with_only_the_upstream_pattern_predicate_restored(self):
        build = (Path(__file__).resolve().parent / "build.py").read_text()
        self.assertIn("adapt_text_input_validation", build)
        self.assertIn("HTMLInputElementGetForms", build)
        self.assertIn("build/ladybird-native-forms/HTMLInputElement.o", build)

    def test_candidate_lifetime_overlay_removes_only_bitmap_destructor(self):
        lifetimes = '''namespace Gfx {
Bitmap::~Bitmap() { m_data = nullptr; }
}
namespace Core {
AnonymousBufferImpl::~AnonymousBufferImpl() { m_data = nullptr; }
}
namespace Gfx { ShareableBitmap::~ShareableBitmap() = default; }
'''
        adapted = without_duplicate_bitmap_lifetime(lifetimes)
        self.assertNotIn("Bitmap::~Bitmap()", adapted)
        self.assertIn("AnonymousBufferImpl::~AnonymousBufferImpl()", adapted)
        self.assertIn("ShareableBitmap::~ShareableBitmap()", adapted)

    def test_reproducible_build_declares_the_native_get_form_dependency_closure(self):
        build = (Path(__file__).resolve().parent / "build.py").read_text()
        for object_name in (
            "HTMLFormElement",
            "PaintableBox",
            "Paintable",
            "HTML_GamepadEventNames",
            "BeforeUnloadEvent",
            "HTMLFrameSetElement",
            "PredefinedColorSpace",
            "HTMLFormEventHandler",
            "HTMLFieldSetElement",
            "HTMLSelectElement",
            "HTMLOptionElement",
            "HTMLLegendElement",
            "HTMLDataListElement",
            "HTMLHRElement",
            "HTMLStyleElement",
            "DOMStyleElementBase",
            "FormControlInfrastructure",
            "XHR_FormData",
            "FileAPI_Blob",
            "FileAPI_File",
            "FileAPI_FileList",
            "HTMLSlotElement",
            "SecurityPolicyViolationEvent",
        ):
            self.assertIn(object_name, build, f"missing reproducible GET-form object: {object_name}")

    def test_candidate_uses_the_existing_native_same_agent_message_port_adapter(self):
        build = (Path(__file__).resolve().parent / "build.py").read_text()
        self.assertIn("message_port_adapter.write_overlay", build)
        self.assertIn("('HTML_MessagePort',message_port_source)", build)
        self.assertIn("ipc_attachment_candidate.cpp", build)

    def test_profile_secure_context_adapter_keeps_upstream_inverse_check(self):
        prepare = (Path(__file__).resolve().parent / "prepare.py").read_text()
        self.assertIn("extract_upstream_function(env_upstream,'bool is_non_secure_context(Environment const& environment)')", prepare)
        build = (Path(__file__).resolve().parent / "build.py").read_text()
        self.assertIn("!HTML::is_secure_context(principal_host_defined_environment_settings_object(realm))", build)

    def test_preserves_upstream_get_and_post_algorithms_but_blocks_dialog(self):
        result = enable_get_form_navigation(UPSTREAM)
        self.assertIn("auto entry_list_or_null = TRY(construct_entry_list(realm, *this, submitter, encoding));", result)
        self.assertIn("mutate_action_url", result)
        self.assertIn("method_state_from_form_element(submitter)", result)
        self.assertIn("MethodAttributeState::Dialog", result)
        self.assertIn("FORM-NAVIGATION-BLOCKED|dialog", result)
        self.assertNotIn("FORM-NAVIGATION-BLOCKED|non-get", result)
        self.assertNotIn("SUBMISSION-BLOCKED|no-network", result)

    def test_queues_same_tab_navigation_through_the_native_loader_handoff(self):
        blocked = UPSTREAM.replace(
            "    auto method = method_state_from_form_element(submitter);",
            '    printf("FORMS|SUBMISSION-BLOCKED|no-network\\n");\n    return {};',
            1,
        )
        result = enable_get_form_navigation(UPSTREAM, blocked)
        self.assertIn('native_browser_form_navigate(serialized_url.characters())', result)
        self.assertIn('target_navigable.ptr() != this->document().navigable().ptr()', result)
        self.assertIn('post_resource.get_pointer<POSTResource>()', result)
        self.assertIn('POSTResource::RequestContentType::ApplicationXWWWFormUrlencoded', result)
        self.assertIn('post->request_body->size() > 16384', result)
        self.assertIn('native_browser_form_post(serialized_url.characters(), post->request_body->data(), post->request_body->size())', result)
        self.assertIn('post_resource.has<Empty>()', result)
        self.assertNotIn('target_navigable->navigate(', result)
        self.assertIn('return statically_validate_constraints().result;', result)
        self.assertNotIn('run_focusing_steps(control)', result)
        self.assertIn('FORM-NAVIGATION-BLOCKED|named-target', result)

    def test_requires_expected_upstream_shape(self):
        with self.assertRaises(AssertionError):
            enable_get_form_navigation("void HTMLFormElement::submit_form() { return {}; }")

if __name__ == "__main__":
    unittest.main()
