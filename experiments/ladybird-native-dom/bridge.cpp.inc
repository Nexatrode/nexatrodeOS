/* SPDX-License-Identifier: BSD-2-Clause */
// Replaces the first fixture's hand-written JavaScript properties with upstream
// generated WebIDL accessors, native PlatformObjects, and prototype inheritance.
// The backing records remain explicitly experimental until Document is ported.
#include <LibWeb/DOM/ExperimentalNode.h>
#include <LibWeb/DOM/StaticNodeList.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/Bindings/HostDefined.h>
#include <LibWeb/Bindings/NodeList.h>

static Web::DOM::ExperimentalNode& wrap_native(JS::Realm& realm, size_t id)
{
    VERIFY(id);
    node(id);
    if (!tree.wrappers[id - 1]) {
        if (id == 1)
            tree.wrappers[id - 1] = realm.create<Web::DOM::ExperimentalDocument>(realm, id, tree.generation).ptr();
        else
            tree.wrappers[id - 1] = realm.create<Web::DOM::ExperimentalNode>(realm, id, tree.generation).ptr();
    }
    return static_cast<Web::DOM::ExperimentalNode&>(*tree.wrappers[id - 1]);
}

static JS::Value wrap(JS::Realm& realm, size_t id)
{
    return id ? JS::Value(&wrap_native(realm, id)) : JS::js_null();
}

namespace Web::DOM {
GC_DEFINE_ALLOCATOR(ExperimentalNode);
GC_DEFINE_ALLOCATOR(ExperimentalDocument);

ExperimentalNode::ExperimentalNode(JS::Realm& realm, size_t id, size_t epoch)
    : PlatformObject(realm), m_id(id), m_epoch(epoch)
{
}
void ExperimentalNode::initialize(JS::Realm& realm)
{
    WEB_SET_PROTOTYPE_FOR_INTERFACE(ExperimentalNode);
    Base::initialize(realm);
}
JS::ThrowCompletionOr<void> ExperimentalNode::validate() const
{
    if (m_epoch != tree.generation)
        return invalid(vm());
    ::node(m_id);
    return {};
}
JS::ThrowCompletionOr<String> ExperimentalNode::text_content() const
{
    TRY(validate());
    return ::text_content(m_id);
}
JS::ThrowCompletionOr<void> ExperimentalNode::set_text_content(String const& text)
{
    TRY(validate());
    if (text.bytes().size() > max_bytes - tree.bytes)
        return invalid(vm());
    account(text.bytes().size());
    while (!::node(m_id).children.is_empty())
        detach(::node(m_id).children[0]);
    if (::node(m_id).kind == Kind::Text)
        ::node(m_id).text = text;
    else if (!text.is_empty())
        insert_text(m_id, 0, text);
    return {};
}
JS::ThrowCompletionOr<String> ExperimentalNode::id() const
{
    TRY(validate());
    return attribute(m_id, "id"sv).value_or(String {});
}
JS::ThrowCompletionOr<void> ExperimentalNode::set_id(String const& value)
{
    TRY(validate());
    if (value.bytes().size() > 1024 || value.bytes().size() + 2 > max_bytes - tree.bytes)
        return invalid(vm());
    set_attribute(m_id, string("id"sv), string(value.bytes_as_string_view()));
    return {};
}
JS::ThrowCompletionOr<GC::Ref<ExperimentalNode>> ExperimentalNode::append_child(ExperimentalNode& child)
{
    TRY(validate());
    TRY(child.validate());
    if (cycle(m_id, child.m_id) || child.m_id == 1 || ::node(m_id).kind == Kind::Text)
        return invalid(vm());
    insert(m_id, 0, child.m_id);
    return child;
}
ExperimentalDocument::ExperimentalDocument(JS::Realm& realm, size_t id, size_t epoch)
    : ExperimentalNode(realm, id, epoch)
{
}
void ExperimentalDocument::initialize(JS::Realm& realm)
{
    WEB_SET_PROTOTYPE_FOR_INTERFACE(ExperimentalDocument);
    Base::initialize(realm);
}
JS::ThrowCompletionOr<ExperimentalNode*> ExperimentalDocument::get_element_by_id(String const& wanted)
{
    TRY(validate());
    auto id = find_id(1, wanted.bytes_as_string_view());
    return id ? &wrap_native(realm(), id) : nullptr;
}
JS::ThrowCompletionOr<GC::Ref<ExperimentalNode>> ExperimentalDocument::create_element(String const& name)
{
    TRY(validate());
    if (name.is_empty() || name.bytes().size() > 64 || !name.is_ascii())
        return invalid(vm());
    for (auto c : name.bytes())
        if (!is_ascii_alpha(c))
            return invalid(vm());
    auto lower = name.to_ascii_lowercase();
    return wrap_native(realm(), make(Kind::Element, string(lower.bytes_as_string_view())));
}
JS::ThrowCompletionOr<ExperimentalNode*> ExperimentalDocument::body()
{
    TRY(validate());
    auto id = find_tag(1, "body"sv);
    return id ? &wrap_native(realm(), id) : nullptr;
}
}

static void bindings_init(JS::Realm& realm)
{
    namespace B = Web::Bindings;
    auto intrinsics = realm.create<B::Intrinsics>(realm);
    realm.set_host_defined(AK::make<B::HostDefined>(intrinsics));
    realm.global_object().define_direct_property(key("ExperimentalNode"sv),
        &B::ensure_web_constructor<B::ExperimentalNodePrototype>(realm, "ExperimentalNode"_fly_string), JS::Attribute::Configurable);
    realm.global_object().define_direct_property(key("ExperimentalDocument"sv),
        &B::ensure_web_constructor<B::ExperimentalDocumentPrototype>(realm, "ExperimentalDocument"_fly_string), JS::Attribute::Configurable);
    auto nodes = Web::DOM::StaticNodeList::create(realm, {});
    realm.global_object().define_direct_property(key("emptyNodes"sv), nodes, JS::Attribute::Configurable);
}

static void bindings_check(JS::VM& vm, JS::Realm& realm)
{
    check(vm, realm, R"JS(
        document instanceof ExperimentalDocument && document instanceof ExperimentalNode &&
        document.body instanceof ExperimentalNode && !Object.hasOwn(document.body, 'textContent') &&
        Object.getOwnPropertyDescriptor(ExperimentalNode.prototype,'textContent').get instanceof Function &&
        (() => { try { new ExperimentalNode(); return false; } catch(e) { return e instanceof TypeError; } })() &&
        (() => { try { ExperimentalNode.prototype.appendChild.call({},document.body); return false; } catch(e) { return e instanceof TypeError; } })() &&
        (() => { try { document.body.appendChild(); return false; } catch(e) { return e instanceof TypeError; } })() &&
        (() => { try { document.body.appendChild(Object.create(ExperimentalNode.prototype)); return false; } catch(e) { return e instanceof TypeError; } })() &&
        (() => { try { document.body.appendChild(document.body); return false; } catch(e) { return e instanceof TypeError; } })()
    )JS"sv);
    printf("LIBWEB|CHECK|generated-WebIDL-prototypes-brands-and-arguments\n");
    check(vm, realm, R"JS(
        emptyNodes.length === 0 && emptyNodes.item(0) === null && emptyNodes.item(-1) === null &&
        emptyNodes[0] === undefined && [...emptyNodes].length === 0 &&
        Object.prototype.toString.call(emptyNodes) === '[object NodeList]' &&
        (() => { try { Object.getPrototypeOf(emptyNodes).item.call({},0); return false; } catch(e) { return e instanceof TypeError; } })() &&
        (() => { const n=document.createElement('p'); n.id={toString(){return 'converted'}}; n.textContent=123; document.body.appendChild(n); return document.getElementById('converted')===n && n.textContent==='123'; })()
    )JS"sv);
    printf("LIBWEB|CHECK|upstream-DOM-NodeList-and-IDL-conversion\n");
}

static void bindings_stale_check(JS::VM& vm, JS::Realm& realm)
{
    check(vm, realm, R"JS(
        (() => { try { savedNode.id='stale'; return false; } catch(e) { return e instanceof TypeError; } })() &&
        (() => { try { document.body.appendChild(savedNode); return false; } catch(e) { return e instanceof TypeError; } })() &&
        (() => { try { document.body.id=Symbol(); return false; } catch(e) { return e instanceof TypeError; } })() &&
        emptyNodes.length === 0 && emptyNodes.item(Infinity) === null && [...emptyNodes].length === 0
    )JS"sv);
    printf("LIBWEB|CHECK|generated-binding-stale-receiver-child-and-conversion-denial\n");
}
