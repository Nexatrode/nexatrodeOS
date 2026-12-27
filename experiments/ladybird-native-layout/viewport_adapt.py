#!/usr/bin/env python3
"""Native local-only viewport entry points on genuine upstream context cells."""
from prepare import STAGE
from adapt import function
from extend import patch

def extract(name,namespace,signatures):
    source=(STAGE/'source/Libraries/LibWeb'/name).read_text()
    prefix=source[:source.index('namespace '+namespace+' {')]
    body=[]
    for signature in signatures:
        if signature.endswith(';'):body.append(signature)
        else:body.append(function(source,signature))
    return prefix+'namespace '+namespace+' {\n'+'\n'.join(body)+'\n}\n'

def main():
    web=STAGE/'source/Libraries/LibWeb';p=STAGE/'profile'
    for name,declaration in {
        'HTML/BrowsingContext.h':'static GC::Ref<BrowsingContext> create_native_layout_context(GC::Ref<Page>, GC::Ref<DOM::Document>);',
        'HTML/TraversableNavigable.h':'static GC::Ref<TraversableNavigable> create_native_layout_viewport(GC::Ref<Page>, GC::Ref<DOM::Document>);',
    }.items():
        path=web/name;source=path.read_text()
        if declaration not in source:source=source.replace('public:\n','public:\n    '+declaration+'\n',1)
        path.write_text(source)
    bc=extract('HTML/BrowsingContext.cpp','Web::HTML',[
        'GC_DEFINE_ALLOCATOR(BrowsingContext);',
        'BrowsingContext::BrowsingContext(GC::Ref<Page> page)',
        'BrowsingContext::~BrowsingContext() = default;',
        'void BrowsingContext::visit_edges(',
        'void BrowsingContext::set_active_document(',
        'DOM::Document* BrowsingContext::active_document()',
        'DOM::Document const* BrowsingContext::active_document() const',
        'bool BrowsingContext::is_top_level() const',
        'GC::Ref<TraversableNavigable> BrowsingContext::top_level_traversable() const',
        'bool url_matches_about_blank(', 'bool url_matches_about_srcdoc(',
        'SandboxingFlagSet determine_the_creation_sandboxing_flags(',
    ])
    bc+='''namespace Web::HTML {
GC::Ref<BrowsingContext> BrowsingContext::create_native_layout_context(GC::Ref<Page> page,GC::Ref<DOM::Document> document) {
    auto context=page->heap().allocate<BrowsingContext>(page);
    context->set_active_document(document);document->set_browsing_context(context);
    return context;
}
}\n'''
    (p/'BrowsingContext.cpp').write_text(bc)
    nav=extract('HTML/Navigable.cpp','Web::HTML',[
        'GC_DEFINE_ALLOCATOR(Navigable);',
        'HashTable<GC::RawRef<Navigable>>& all_navigables()',
        'Navigable::Navigable(', 'Navigable::~Navigable() = default;',
        'void Navigable::visit_edges(', 'void Navigable::NavigateParams::visit_edges(',
        'GC::Ptr<TraversableNavigable> Navigable::traversable_navigable() const',
        'GC::Ptr<TraversableNavigable> Navigable::top_level_traversable()',
        'void Navigable::initialize_navigable(',
        'GC::Ptr<BrowsingContext> Navigable::active_browsing_context()',
        'GC::Ptr<DOM::Document> Navigable::active_document() const',
        'Vector<GC::Root<Navigable>> Navigable::child_navigables() const',
        'void Navigable::remove_from_all_navigables()',
        'RefPtr<SessionHistoryEntry> Navigable::active_session_history_entry() const',
        'RefPtr<SessionHistoryEntry> Navigable::current_session_history_entry() const',
        'void Navigable::set_current_session_history_entry(',
        'RefPtr<SessionHistoryEntry> Navigable::get_the_target_history_entry(',
        'bool Navigable::allowed_by_sandboxing_to_navigate(',
        'TargetSnapshotParams Navigable::snapshot_target_snapshot_params()',
        'Optional<UniqueNodeID> Navigable::active_document_id() const',
        'void Navigable::set_active_document(',
        'void Navigable::set_ongoing_navigation(',
        'Vector<NonnullRefPtr<SessionHistoryEntry>>& Navigable::get_session_history_entries() const',
        'static void queue_async_scroll_operation_promise_resolution(',
        'void Navigable::resolve_all_pending_async_scroll_operations()',
        'void Navigable::clear_compositor_surface()',
        'void Navigable::destroy_compositor_context()',
        'GC::Ptr<DOM::Document> Navigable::container_document() const',
        'bool Navigable::is_focused() const',
        'void Navigable::perform_scroll_of_viewport_scrolling_box(CSSPixelPoint new_position)',
        'void Navigable::scroll_offset_did_change()',
    ])
    # No compositor service exists in this geometry-only fixture. Real cell
    # construction and all edge tracing remain; an unexpected service fails.
    sig='Navigable::Navigable('
    original=function(nav,sig)
    a=original.index('    if (!m_is_svg_page && page->has_compositor_host())')
    nav=nav.replace(original,original[:a]+'    VERIFY(!page->has_compositor_host());\n}')
    sig='void Navigable::initialize_navigable('
    original=function(nav,sig)
    a=original.index('    if (parent && !m_is_svg_page');b=original.index('    // 6.',a)
    nav=nav.replace(original,original[:a]+'    VERIFY(!parent && !has_compositor_context());\n\n'+original[b:])
    nav=nav.replace('Navigable::~Navigable() = default;', '''Navigable::~Navigable() {
    VERIFY(!m_compositor_context);
    (void)m_compositor_context.leak_ptr();
}''')
    nav+='''namespace Web::HTML {
GC::Ptr<NavigableContainer> Navigable::container() const {
    VERIFY(!parent()); // This local-only fixture admits no nested browsing contexts.
    return nullptr;
}
GC::Ptr<HTML::Window> Navigable::active_window() {
    auto context=active_browsing_context();
    VERIFY(!context || !context->window_proxy());
    return nullptr; // No Window/global is attached to the native geometry context.
}
void Navigable::finalize() {
    VERIFY(!has_compositor_context() && !m_async_scroll_hover_update_timer);
    all_navigables().remove(*this);Base::finalize();
}
void Navigable::set_viewport_size(CSSPixelSize size,InvalidateDisplayList) {
    VERIFY(!has_compositor_context() && size.width()>0 && size.height()>0);
    m_viewport_size=size;
    if(auto document=active_document()) {
        document->set_needs_style_update(true);
        document->set_needs_full_layout_tree_update(true);
        document->set_needs_layout_update(DOM::SetNeedsLayoutReason::NavigableSetViewportSize);
    }
}
}\n'''
    (p/'Navigable.cpp').write_text(nav)
    tr=extract('HTML/TraversableNavigable.cpp','Web::HTML',[
        'GC_DEFINE_ALLOCATOR(TraversableNavigable);',
        'TraversableNavigable::TraversableNavigable(',
        'TraversableNavigable::~TraversableNavigable() = default;',
        'void TraversableNavigable::visit_edges(',
        'bool TraversableNavigable::is_top_level_traversable() const',
        # This is Ladybird's upstream HTML algorithm. Keep it in the native
        # profile so browser UI code can reason about the real session-history
        # entries even while the async traversal queue is being ported.
        'Vector<int> TraversableNavigable::get_all_used_history_steps() const',
        'TraversableNavigable::HistoryObjectLengthAndIndex TraversableNavigable::get_the_history_object_length_and_index(',
        'int TraversableNavigable::get_the_used_step(',
    ])
    tr=tr.replace('visitor.visit(m_apply_history_step_state);','VERIFY(!m_apply_history_step_state);').replace('visitor.visit(m_paused_apply_history_step_state);','VERIFY(!m_paused_apply_history_step_state);')
    tr+='''namespace Web::HTML {
GC::Ref<TraversableNavigable> TraversableNavigable::create_native_layout_viewport(GC::Ref<Page> page,GC::Ref<DOM::Document> document) {
    VERIFY(!page->has_compositor_host() && document->browsing_context());
    auto viewport=page->heap().allocate<TraversableNavigable>(page);
    auto state=DocumentState::create();state->set_origin(document->origin());
    state->set_about_base_url(document->about_base_url());
    viewport->initialize_navigable(state,nullptr,document);
    auto entry=viewport->active_session_history_entry();VERIFY(entry);entry->set_step(0);
    viewport->m_session_history_entries.append(*entry);
    page->set_top_level_traversable(viewport);
    return viewport;
}
}\n'''
    (p/'TraversableNavigable.cpp').write_text(tr)
    glyph=(STAGE/'source/Libraries/LibGfx/TextLayout.cpp').read_text()
    prefix=glyph[:glyph.index('namespace Gfx {')]
    blob=glyph[glyph.index('struct GlyphRun::CachedTextBlob {'):glyph.index('GlyphRun::GlyphRun(')]
    body=[function(glyph,'GlyphRun::GlyphRun('),'GlyphRun::~GlyphRun() { VERIFY(!m_cached_text_blob); (void)m_cached_text_blob.leak_ptr(); }',function(glyph,'NonnullRefPtr<GlyphRun> GlyphRun::slice(')]
    (p/'GlyphRun.cpp').write_text(prefix+'namespace Gfx {\n'+blob+'\n'.join(body)+'\n}\n')
if __name__=='__main__':main()
