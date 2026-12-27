/* SPDX-License-Identifier: BSD-2-Clause */
#include <LibWeb/Bindings/HTMLMetaElement.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/ContentSecurityPolicy/Directives/Names.h>
#include <LibWeb/ContentSecurityPolicy/PolicyList.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/HTMLHeadElement.h>
#include <LibWeb/HTML/HTMLMetaElement.h>
#include <LibWeb/HTML/PolicyContainers.h>

namespace Web::HTML {

GC_DEFINE_ALLOCATOR(HTMLMetaElement);

HTMLMetaElement::HTMLMetaElement(DOM::Document& document, DOM::QualifiedName qualified_name)
    : HTMLElement(document, move(qualified_name))
{
}

HTMLMetaElement::~HTMLMetaElement() = default;

void HTMLMetaElement::initialize(JS::Realm& realm)
{
    WEB_SET_PROTOTYPE_FOR_INTERFACE(HTMLMetaElement);
    Base::initialize(realm);
}

Optional<HTMLMetaElement::HttpEquivAttributeState> HTMLMetaElement::http_equiv_state() const
{
    auto value = get_attribute_value(HTML::AttributeNames::http_equiv);
    if (value.equals_ignoring_ascii_case("content-security-policy"sv))
        return HttpEquivAttributeState::ContentSecurityPolicy;
    return {};
}

void HTMLMetaElement::inserted()
{
    Base::inserted();

    // This adapter intentionally carries only the upstream meta-CSP insertion
    // algorithm. Other meta pragmas are outside this candidate's supported set.
    if (!is<HTMLHeadElement>(parent()) || http_equiv_state() != HttpEquivAttributeState::ContentSecurityPolicy)
        return;

    auto input = get_attribute_value(AttributeNames::content);
    if (input.is_empty())
        return;

    auto& realm = this->realm();
    auto policy = ContentSecurityPolicy::Policy::parse_a_serialized_csp(
        realm.heap(), input, ContentSecurityPolicy::Policy::Source::Meta, ContentSecurityPolicy::Policy::Disposition::Enforce);
    policy->remove_directive({}, ContentSecurityPolicy::Directives::Names::ReportUri);
    policy->remove_directive({}, ContentSecurityPolicy::Directives::Names::FrameAncestors);
    policy->remove_directive({}, ContentSecurityPolicy::Directives::Names::Sandbox);
    policy->set_self_origin({}, document().origin());

    auto policy_list = ContentSecurityPolicy::PolicyList::from_object(realm.global_object());
    VERIFY(policy_list);
    policy_list->enforce_policy(policy);
}

void HTMLMetaElement::removed_from(IsSubtreeRoot is_subtree_root, Node* old_ancestor, Node& old_root)
{
    Base::removed_from(is_subtree_root, old_ancestor, old_root);
}

void HTMLMetaElement::attribute_changed(FlyString const& local_name, Optional<String> const& old_value, Optional<String> const& value, Optional<FlyString> const& namespace_)
{
    Base::attribute_changed(local_name, old_value, value, namespace_);
}

}
