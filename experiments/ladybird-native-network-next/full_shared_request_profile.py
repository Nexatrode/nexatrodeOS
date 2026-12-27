#!/usr/bin/env python3
"""Adapt upstream shared-image requests for the isolated native link probe.

This does not change the normal browser profile or make upstream Fetch runnable.
"""
from pathlib import Path


def adapt(source: str) -> str:
    def once(old: str, new: str) -> None:
        nonlocal source
        if source.count(old) != 1:
            raise ValueError(f'upstream anchor missing or ambiguous: {old[:90]!r}')
        source = source.replace(old, new, 1)

    # Late network/decode completion must not touch a retired document.
    once('''        if (!self)
            return;

        // FIXME: If the response''', '''        if (!self || !self->m_document || self->m_state == State::Failed)
            return;

        // FIXME: If the response''')
    once('''            if (!self)
                return;

            auto extracted_mime_type''', '''            if (!self || !self->m_document || self->m_state == State::Failed)
                return;

            auto extracted_mime_type''')
    once('''            if (!self)
                return;

            self->handle_failed_fetch();''', '''            if (!self || !self->m_document || self->m_state == State::Failed)
                return;

            self->handle_failed_fetch();''')
    once('''    // AD-HOC: At this point, things gets very ad-hoc.''', '''    if (!m_document || m_state == State::Failed)
        return;
    // AD-HOC: At this point, things gets very ad-hoc.''')
    once('''        if (result.session_id != 0) {''', '''        if (!strong_this->m_document || strong_this->m_state == State::Failed)
            return {};
        if (result.session_id != 0) {''')
    # Listeners can retire the page while an event callback is being dispatched.
    once('''    for (auto& callback : m_callbacks) {
        if (callback.on_fail)
            callback.on_fail->function()();
    }
    m_callbacks.clear();''', '''    GC::RootVector<GC::Ptr<GC::Function<void()>>> callbacks;
    for (auto const& callback : m_callbacks)
        callbacks.append(callback.on_fail);
    m_callbacks.clear();
    for (auto& callback : callbacks) {
        if (!m_document)
            break;
        if (callback)
            callback->function()();
    }''')
    once('''    for (auto& callback : m_callbacks) {
        if (callback.on_finish)
            callback.on_finish->function()();
    }
    m_callbacks.clear();
    m_document->prune_image_resource_caches();''', '''    GC::RootVector<GC::Ptr<GC::Function<void()>>> callbacks;
    for (auto const& callback : m_callbacks)
        callbacks.append(callback.on_finish);
    m_callbacks.clear();
    for (auto& callback : callbacks) {
        if (!m_document)
            break;
        if (callback)
            callback->function()();
    }
    if (m_document)
        m_document->prune_image_resource_caches();''')
    once('''void SharedResourceRequest::handle_failed_fetch()
{
''', '''void SharedResourceRequest::handle_failed_fetch()
{
    if (!m_document || m_state == State::Failed)
        return;
''')
    once('''void SharedResourceRequest::handle_successful_resource_load()
{
''', '''void SharedResourceRequest::handle_successful_resource_load()
{
    if (!m_document || m_state == State::Failed)
        return;
''')
    once('''bool SharedResourceRequest::needs_fetching() const''', '''void SharedResourceRequest::native_retire()
{
    m_state = State::Failed;
    m_callbacks.clear();
    m_load_event_delayer.clear();
    m_image_data = nullptr;
    m_document = nullptr;
    if (m_fetch_controller)
        m_fetch_controller->terminate();
    m_fetch_controller = nullptr;
}

bool SharedResourceRequest::needs_fetching() const''')
    return '#include <LibGC/RootVector.h>\n' + source


def main():
    root = Path(__file__).resolve().parents[2]
    upstream = root/'build/ladybird-native-sites/source/Libraries/LibWeb/HTML/SharedResourceRequest.cpp'
    out = root/'build/ladybird-tokenizer-candidate/svg-dom-link/FullSharedResourceRequest.cpp'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(adapt(upstream.read_text()))
    print('prepared upstream SharedResourceRequest with isolated retirement guards')

if __name__ == '__main__':
    main()
