/* SPDX-License-Identifier: BSD-2-Clause */
#include <LibWeb/Bindings/HTMLSourceElement.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/HTML/AttributeNames.h>
#include <LibWeb/HTML/HTMLImageElement.h>
#include <LibWeb/HTML/HTMLSourceElement.h>
#include <LibWeb/HTML/TagNames.h>

namespace Web::HTML {

GC_DEFINE_ALLOCATOR(HTMLSourceElement);

HTMLSourceElement::HTMLSourceElement(DOM::Document& document, DOM::QualifiedName name)
    : HTMLElement(document, move(name))
{
}

HTMLSourceElement::~HTMLSourceElement() = default;

void HTMLSourceElement::initialize(JS::Realm& realm)
{
    WEB_SET_PROTOTYPE_FOR_INTERFACE(HTMLSourceElement);
    Base::initialize(realm);
}

static void update_picture_images(DOM::Element& picture)
{
    picture.for_each_child_of_type<HTMLImageElement>([](auto& image) {
        image.update_the_image_data(true);
        return IterationDecision::Continue;
    });
}

static void update_following_picture_images(HTMLSourceElement& source)
{
    auto picture = source.parent_element();
    if (!picture || picture->local_name() != TagNames::picture)
        return;
    for (auto* sibling = source.next_sibling(); sibling; sibling = sibling->next_sibling()) {
        if (auto* image = as_if<HTMLImageElement>(sibling))
            image->update_the_image_data(true);
    }
}

void HTMLSourceElement::inserted()
{
    Base::inserted();
    if (auto picture = parent_element(); picture && picture->local_name() == TagNames::picture)
        update_picture_images(*picture);
}

void HTMLSourceElement::removed_from(IsSubtreeRoot is_subtree_root, DOM::Node* old_ancestor, DOM::Node& old_root)
{
    Base::removed_from(is_subtree_root, old_ancestor, old_root);
    if (is_subtree_root == IsSubtreeRoot::Yes && old_ancestor && is<DOM::Element>(*old_ancestor)) {
        auto& old_parent = static_cast<DOM::Element&>(*old_ancestor);
        if (old_parent.local_name() == TagNames::picture)
            update_picture_images(old_parent);
    }
}

void HTMLSourceElement::moved_from(IsSubtreeRoot is_subtree_root, GC::Ptr<Node> old_ancestor)
{
    Base::moved_from(is_subtree_root, old_ancestor);
    if (is_subtree_root == IsSubtreeRoot::Yes && old_ancestor && is<DOM::Element>(*old_ancestor)) {
        auto& old_parent = static_cast<DOM::Element&>(*old_ancestor);
        if (old_parent.local_name() == TagNames::picture)
            update_picture_images(old_parent);
    }
    if (auto picture = parent_element(); picture && picture->local_name() == TagNames::picture)
        update_picture_images(*picture);
}

void HTMLSourceElement::attribute_changed(FlyString const& name, Optional<String> const& old_value,
                                         Optional<String> const& value, Optional<FlyString> const& namespace_)
{
    Base::attribute_changed(name, old_value, value, namespace_);
    if (name.is_one_of(HTML::AttributeNames::srcset, HTML::AttributeNames::sizes,
                       HTML::AttributeNames::media, HTML::AttributeNames::type,
                       HTML::AttributeNames::width, HTML::AttributeNames::height))
        update_following_picture_images(*this);
}

}
