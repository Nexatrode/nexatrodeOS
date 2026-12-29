/* SPDX-License-Identifier: BSD-2-Clause */
// The native observable array keeps the upstream adoption callbacks and also
// routes descriptor writes and length changes through them.
JS::ThrowCompletionOr<bool> ObservableArray::internal_set(JS::PropertyKey const& key, JS::Value value, JS::Value receiver, JS::CacheableSetPropertyMetadata* metadata, PropertyLookupPhase phase)
{
    return Object::internal_set(key, value, receiver, metadata, phase);
}

JS::ThrowCompletionOr<bool> ObservableArray::internal_define_own_property(JS::PropertyKey const& key, JS::PropertyDescriptor& descriptor, Optional<JS::PropertyDescriptor>* previous)
{
    if (key == vm().names.length) {
        if (descriptor.is_accessor_descriptor() || !descriptor.writable.value_or(true))
            return false;
        if (!descriptor.value.has_value())
            return Base::internal_define_own_property(key, descriptor, previous);

        auto number = TRY(descriptor.value->to_number(vm()));
        auto length = number.as_double();
        if (!(length >= 0 && length <= NativeResourceLimits::document_stylesheets) || length != static_cast<unsigned>(length))
            return vm().throw_completion<JS::RangeError>("Invalid adopted stylesheet array length"sv);
        descriptor.value = number;
        auto old_length = indexed_array_like_size();
        GC::RootVector<JS::Value> removed;
        for (auto index = static_cast<unsigned>(length); index < old_length; ++index) {
            if (auto entry = indexed_get(index); entry.has_value() && !removed.contains_slow(entry->value))
                removed.append(entry->value);
        }
        auto changed = TRY(Base::internal_define_own_property(key, descriptor));
        if (changed) {
            for (auto value : removed)
                did_remove(value);
        }
        return changed;
    }

    if (!key.is_number())
        return Base::internal_define_own_property(key, descriptor, previous);

    auto index = key.as_number();
    if (index >= NativeResourceLimits::document_stylesheets)
        return vm().throw_completion<JS::RangeError>("Too many adopted stylesheets"sv);
    if (descriptor.is_accessor_descriptor() || !descriptor.configurable.value_or(true)
        || !descriptor.writable.value_or(true) || !descriptor.enumerable.value_or(true))
        return false;

    auto old = indexed_get(index);
    // Indexed properties are always ordinary writable, enumerable data
    // properties. New properties with omitted fields default to false in JS.
    if (!old.has_value() && (!descriptor.configurable.value_or(false) || !descriptor.writable.value_or(false)
            || !descriptor.enumerable.value_or(false) || !descriptor.value.has_value()))
        return false;
    if (!descriptor.value.has_value() || (old.has_value() && JS::same_value(old->value, *descriptor.value)))
        return true;

    auto value = *descriptor.value;
    if (m_on_set_an_indexed_value)
        TRY(Bindings::throw_dom_exception_if_needed(vm(), [&] { return m_on_set_an_indexed_value->function()(value); }));
    indexed_put(index, value);
    if (old.has_value())
        did_remove(old->value);
    return true;
}

JS::ThrowCompletionOr<bool> ObservableArray::internal_delete(JS::PropertyKey const& key)
{
    auto old = key.is_number() ? indexed_get(key.as_number()) : Optional<JS::ValueAndAttributes> {};
    auto deleted = TRY(Base::internal_delete(key));
    if (deleted && old.has_value())
        did_remove(old->value);
    return deleted;
}

void ObservableArray::did_remove(JS::Value value)
{
    if (!m_on_delete_an_indexed_value)
        return;
    // The same sheet can appear more than once. It owns this scope until
    // the last entry disappears.
    for (u32 index = 0; index < indexed_array_like_size(); ++index) {
        auto entry = indexed_get(index);
        if (entry.has_value() && JS::same_value(entry->value, value))
            return;
    }
    MUST(m_on_delete_an_indexed_value->function()(value));
}

JS::ThrowCompletionOr<void> ObservableArray::append(JS::Value value)
{
    if (indexed_array_like_size() >= NativeResourceLimits::document_stylesheets)
        return vm().throw_completion<JS::RangeError>("Too many adopted stylesheets"sv);
    if (m_on_set_an_indexed_value)
        TRY(Bindings::throw_dom_exception_if_needed(vm(), [&] { return m_on_set_an_indexed_value->function()(value); }));
    indexed_append(value);
    return {};
}

void ObservableArray::clear()
{
    // Removing the final entry reconciles ownership even for sparse arrays.
    auto indices = indexed_indices();
    for (auto index : indices) {
        auto value = indexed_get(index)->value;
        indexed_delete(index);
        did_remove(value);
    }
    VERIFY(set_indexed_array_like_size(0));
}
