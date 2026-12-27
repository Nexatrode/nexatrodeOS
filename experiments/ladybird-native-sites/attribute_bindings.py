"""Adapters that expose upstream Attr and NamedNodeMap WebIDL APIs."""


def _declare(header_text, declarations):
    existing = [f"JS_DECLARE_NATIVE_FUNCTION({name});" in header_text for name in declarations]
    if all(existing):
        return header_text
    assert not any(existing), "generated binding header has a partial adapter; refusing to duplicate declarations"
    anchor = "private:\n\n\n};"
    assert header_text.count(anchor) == 1
    methods = "\n".join(f"    JS_DECLARE_NATIVE_FUNCTION({name});" for name in declarations)
    return header_text.replace(anchor, f"private:\n\n{methods}\n\n}};")


def adapt_attr(source, header_text):
    names = (
        "namespace_uri_getter", "prefix_getter", "local_name_getter", "name_getter",
        "value_getter", "value_setter", "owner_element_getter", "specified_getter",
    )
    header_text = _declare(header_text, names)
    tag = '    object.define_direct_property(vm.well_known_symbol_to_string_tag(), JS::PrimitiveString::create(vm, "Attr"_string), JS::Attribute::Configurable);'
    assert source.count(tag) == 1 and "namespace_uri_getter" not in source
    source = source.replace("#include <LibWeb/DOM/Attr.h>", "#include <LibWeb/DOM/Attr.h>\n#include <LibWeb/DOM/Element.h>\n#include <LibWeb/WebIDL/AbstractOperations.h>")
    registrations = '''    auto native_namespace_uri_getter = JS::NativeFunction::create(realm, namespace_uri_getter, 0, "namespaceURI"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("namespaceURI"_utf16_fly_string, native_namespace_uri_getter, nullptr, default_attributes);
    auto native_prefix_getter = JS::NativeFunction::create(realm, prefix_getter, 0, "prefix"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("prefix"_utf16_fly_string, native_prefix_getter, nullptr, default_attributes);
    auto native_local_name_getter = JS::NativeFunction::create(realm, local_name_getter, 0, "localName"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("localName"_utf16_fly_string, native_local_name_getter, nullptr, default_attributes);
    auto native_name_getter = JS::NativeFunction::create(realm, name_getter, 0, "name"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("name"_utf16_fly_string, native_name_getter, nullptr, default_attributes);
    auto native_value_getter = JS::NativeFunction::create(realm, value_getter, 0, "value"_utf16_fly_string, &realm, "get"sv);
    auto native_value_setter = JS::NativeFunction::create(realm, value_setter, 1, "value"_utf16_fly_string, &realm, "set"sv);
    object.define_direct_accessor("value"_utf16_fly_string, native_value_getter, native_value_setter, default_attributes);
    auto native_owner_element_getter = JS::NativeFunction::create(realm, owner_element_getter, 0, "ownerElement"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("ownerElement"_utf16_fly_string, native_owner_element_getter, nullptr, default_attributes);
    auto native_specified_getter = JS::NativeFunction::create(realm, specified_getter, 0, "specified"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("specified"_utf16_fly_string, native_specified_getter, nullptr, default_attributes);
'''
    source = source.replace(tag, registrations + tag)
    footer = "} // namespace Web::Bindings"
    assert source.count(footer) == 1
    methods = r'''[[maybe_unused]] static JS::ThrowCompletionOr<DOM::Attr*> impl_from(JS::VM& vm)
{
    auto value = vm.this_value();
    if (value.is_nullish())
        value = &vm.current_realm()->global_object();
    if (auto impl = value.as_if<DOM::Attr>())
        return impl.ptr();
    return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "Attr");
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::namespace_uri_getter)
{
    auto* impl = TRY(impl_from(vm));
    if (!impl->namespace_uri().has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *impl->namespace_uri());
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::prefix_getter)
{
    auto* impl = TRY(impl_from(vm));
    if (!impl->prefix().has_value())
        return JS::js_null();
    return JS::PrimitiveString::create(vm, *impl->prefix());
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::local_name_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::PrimitiveString::create(vm, impl->local_name());
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::name_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::PrimitiveString::create(vm, impl->name());
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::value_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::PrimitiveString::create(vm, impl->value());
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::value_setter)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "value");
    auto value = TRY(WebIDL::to_string(vm, vm.argument(0)));
    TRY(throw_dom_exception_if_needed(vm, [&] { return impl->set_value(value); }));
    return JS::js_undefined();
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::owner_element_getter)
{
    auto* impl = TRY(impl_from(vm));
    auto* owner = impl->owner_element();
    if (!owner)
        return JS::js_null();
    return owner;
}

JS_DEFINE_NATIVE_FUNCTION(AttrPrototype::specified_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::Value(impl->specified());
}

'''
    return source.replace(footer, methods + footer), header_text


def adapt_named_node_map(source, header_text):
    names = (
        "length_getter", "item", "get_named_item", "get_named_item_ns",
        "remove_named_item", "remove_named_item_ns", "set_named_item", "set_named_item_ns",
    )
    header_text = _declare(header_text, names)
    tag = '    object.define_direct_property(vm.well_known_symbol_to_string_tag(), JS::PrimitiveString::create(vm, "NamedNodeMap"_string), JS::Attribute::Configurable);'
    assert source.count(tag) == 1 and "length_getter" not in source
    source = source.replace("#include <LibWeb/DOM/NamedNodeMap.h>", "#include <LibWeb/DOM/NamedNodeMap.h>\n#include <LibWeb/DOM/Attr.h>\n#include <LibWeb/WebIDL/AbstractOperations.h>")
    registrations = '''    auto native_length_getter = JS::NativeFunction::create(realm, length_getter, 0, "length"_utf16_fly_string, &realm, "get"sv);
    object.define_direct_accessor("length"_utf16_fly_string, native_length_getter, nullptr, default_attributes);
    object.define_native_function(realm, "item"_utf16_fly_string, item, 1, default_attributes);
    object.define_native_function(realm, "getNamedItem"_utf16_fly_string, get_named_item, 1, default_attributes);
    object.define_native_function(realm, "getNamedItemNS"_utf16_fly_string, get_named_item_ns, 2, default_attributes);
    object.define_native_function(realm, "removeNamedItem"_utf16_fly_string, remove_named_item, 1, default_attributes);
    object.define_native_function(realm, "removeNamedItemNS"_utf16_fly_string, remove_named_item_ns, 2, default_attributes);
    object.define_native_function(realm, "setNamedItem"_utf16_fly_string, set_named_item, 1, default_attributes);
    object.define_native_function(realm, "setNamedItemNS"_utf16_fly_string, set_named_item_ns, 1, default_attributes);
'''
    source = source.replace(tag, registrations + tag)
    footer = "} // namespace Web::Bindings"
    assert source.count(footer) == 1
    methods = r'''[[maybe_unused]] static JS::ThrowCompletionOr<DOM::NamedNodeMap*> impl_from(JS::VM& vm)
{
    auto value = vm.this_value();
    if (value.is_nullish())
        value = &vm.current_realm()->global_object();
    if (auto impl = value.as_if<DOM::NamedNodeMap>())
        return impl.ptr();
    return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "NamedNodeMap");
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::length_getter)
{
    auto* impl = TRY(impl_from(vm));
    return JS::Value(static_cast<WebIDL::UnsignedLong>(impl->length()));
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::item)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "item");
    auto index = TRY(WebIDL::convert_to_int<WebIDL::UnsignedLong>(vm, vm.argument(0), WebIDL::EnforceRange::No, WebIDL::Clamp::No));
    auto* attribute = impl->item(index);
    if (!attribute)
        return JS::js_null();
    return &const_cast<DOM::Attr&>(*attribute);
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::get_named_item)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "getNamedItem");
    auto name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto* attribute = impl->get_named_item(name);
    if (!attribute)
        return JS::js_null();
    return &const_cast<DOM::Attr&>(*attribute);
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::get_named_item_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "getNamedItemNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_null())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    auto* attribute = impl->get_named_item_ns(namespace_, local_name);
    if (!attribute)
        return JS::js_null();
    return &const_cast<DOM::Attr&>(*attribute);
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::remove_named_item)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "removeNamedItem");
    auto name = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto* attribute = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->remove_named_item(name); }));
    return &const_cast<DOM::Attr&>(*attribute);
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::remove_named_item_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 2)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountMany, "removeNamedItemNS", "2");
    Optional<FlyString> namespace_;
    if (!vm.argument(0).is_null())
        namespace_ = TRY(WebIDL::to_string(vm, vm.argument(0)));
    auto local_name = TRY(WebIDL::to_string(vm, vm.argument(1)));
    auto* attribute = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->remove_named_item_ns(namespace_, local_name); }));
    return &const_cast<DOM::Attr&>(*attribute);
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::set_named_item)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "setNamedItem");
    auto attribute = vm.argument(0).as_if<DOM::Attr>();
    if (!attribute)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "Attr");
    auto replaced = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->set_named_item(*attribute); }));
    if (!replaced)
        return JS::js_null();
    return &*replaced;
}

JS_DEFINE_NATIVE_FUNCTION(NamedNodeMapPrototype::set_named_item_ns)
{
    auto* impl = TRY(impl_from(vm));
    if (vm.argument_count() < 1)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::BadArgCountOne, "setNamedItemNS");
    auto attribute = vm.argument(0).as_if<DOM::Attr>();
    if (!attribute)
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAnObjectOfType, "Attr");
    auto replaced = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->set_named_item_ns(*attribute); }));
    if (!replaced)
        return JS::js_null();
    return &*replaced;
}

'''
    return source.replace(footer, methods + footer), header_text
