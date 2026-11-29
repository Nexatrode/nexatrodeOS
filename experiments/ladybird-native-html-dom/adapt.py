#!/usr/bin/env python3
"""Preserve genuine upstream lifecycle algorithms; isolate native platform policy."""
from prepare import ROOT,HERE,STAGE
def function(text,signature):
    start=text.index(signature);opening=text.index('{',start);depth=1;end=opening+1
    while depth:
        if text[end]=='{':depth+=1
        if text[end]=='}':depth-=1
        end+=1
    return text[start:end]

def extract(name,namespace,signatures,includes):
    text=(STAGE/'source/Libraries'/name).read_text()
    return text[:text.index('#include')]+includes+'\nnamespace '+namespace+' {\n'+'\n'.join(function(text,s) if not s.endswith(';') else s for s in signatures)+'\n}\n'
def main():
    p=STAGE/'profile';p.mkdir(exist_ok=True)
    env=extract('LibWeb/HTML/Scripting/Environments.cpp','Web::HTML',[
      'Environment::~Environment() = default;',
      'void Environment::visit_edges(',
      'EnvironmentSettingsObject::EnvironmentSettingsObject(',
      'void EnvironmentSettingsObject::finalize(',
      'void EnvironmentSettingsObject::visit_edges(',
      'void EnvironmentSettingsObject::discard_environment(',
      'JS::ExecutionContext& EnvironmentSettingsObject::realm_execution_context()',
      'JS::ExecutionContext const& EnvironmentSettingsObject::realm_execution_context() const',
      'ModuleMap& EnvironmentSettingsObject::module_map()',
      'JS::Realm& EnvironmentSettingsObject::realm()',
      'JS::Object& EnvironmentSettingsObject::global_object()',
      'EventLoop& EnvironmentSettingsObject::responsible_event_loop()',
      'void prepare_to_run_script(', 'void clean_up_after_running_script(',
      'static JS::ExecutionContext* top_most_script_having_execution_context(',
      'void prepare_to_run_callback(', 'void clean_up_after_running_callback(',
      'EnvironmentSettingsObject& principal_realm_settings_object(',
      'EnvironmentSettingsObject& current_settings_object(',
      'JS::Object& current_global_object(',
      'JS::Realm& relevant_realm(',
      'EnvironmentSettingsObject& relevant_settings_object(JS::Object const&',
      'JS::Object& relevant_global_object(',
    ],'''#include <LibJS/Runtime/ExecutionContext.h>
#include <LibJS/Runtime/Realm.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/Bindings/MainThreadVM.h>
#include <LibWeb/Bindings/PrincipalHostDefined.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/Scripting/Agent.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/HTML/BrowsingContext.h>
#include <LibWeb/HTML/WorkerAgentParent.h>
#include <LibWeb/ServiceWorker/ServiceWorker.h>
#include <LibWeb/ServiceWorker/ServiceWorkerRegistration.h>
#include <LibWeb/StorageAPI/StorageManager.h>''')
    env+='''namespace Web::HTML {
void EnvironmentSettingsObject::initialize(JS::Realm& realm) {
    Base::initialize(realm);
    m_module_map=realm.heap().allocate<ModuleMap>();
    // Native headless global is a real JS Object, deliberately not a fake Window.
    m_universal_global_scope=nullptr;
}
UniversalGlobalScopeMixin& EnvironmentSettingsObject::universal_global_scope() {
    printf("LIBWEB|DENY|unprovided-global-scope\\n");VERIFY_NOT_REACHED();
}
}\n'''
    (p/'Environments.cpp').write_text(env)
    loop=extract('LibWeb/HTML/EventLoop/EventLoop.cpp','Web::HTML',[
      'GC_DEFINE_ALLOCATOR(EventLoop);','EventLoop::~EventLoop() = default;',
      'void EventLoop::visit_edges(', 'void EventLoop::schedule(',
      'EventLoop& main_thread_event_loop(', 'void EventLoop::spin_until(',
      'void EventLoop::register_document(', 'void EventLoop::unregister_document(',
      'void EventLoop::document_navigable_did_change(',
      'void EventLoop::register_environment_settings_object(',
      'void EventLoop::unregister_environment_settings_object(',
      'void EventLoop::push_onto_backup_incumbent_realm_stack(',
      'void EventLoop::pop_backup_incumbent_realm_stack(',
      'EnvironmentSettingsObject& EventLoop::top_of_backup_incumbent_realm_stack(',
    ],'''#include <AK/TemporaryChange.h>
#include <LibCore/EventLoop.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/Bindings/MainThreadVM.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/HTML/Scripting/Agent.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <LibWeb/Platform/Timer.h>''')
    loop+='''namespace Web::HTML {
EventLoop::EventLoop(Type type):m_type(type) { m_task_queue=heap().allocate<TaskQueue>(*this); }
void EventLoop::process() {
    auto tasks=move(m_reached_step_1_tasks);
    for(auto& task:tasks) task->function()();
    auto task=m_task_queue->take_first_runnable();
    if(task) { m_currently_running_task=task;task->execute();m_currently_running_task=nullptr; }
    perform_a_microtask_checkpoint();
    if(m_task_queue->has_runnable_tasks() || !m_microtask_queue.is_empty())schedule();
}
void EventLoop::perform_a_microtask_checkpoint() {
    if(m_performing_a_microtask_checkpoint)return;
    TemporaryChange guard(m_performing_a_microtask_checkpoint,true);
    unsigned turns=0;
    while(!m_microtask_queue.is_empty()) {
        VERIFY(++turns<=256);
        auto task=m_microtask_queue.dequeue();m_currently_running_task=task;task->execute();m_currently_running_task=nullptr;
    }
    vm().run_queued_promise_jobs();
    vm().finish_execution_generation();
}
void EventLoop::queue_task_to_update_the_rendering() {
    printf("LIBWEB|DENY|headless-rendering\\n");VERIFY_NOT_REACHED();
}
}\n'''
    (p/'HTMLLoop.cpp').write_text(loop)
    platform=(STAGE/'source/Libraries/LibWeb/Bindings/PlatformObject.cpp').read_text()
    platform=platform.replace('#include <LibWeb/Bindings/Window.h>\n','').replace('#include <LibWeb/HTML/Window.h>\n','')
    platform=platform.replace('if (!is<Bindings::WindowProperties>(prototype)) {','if (true) { // No WindowProperties objects exist in the headless profile.')
    (p/'PlatformObject.cpp').write_text(platform)
    css=extract('LibWeb/CSS/Parser/Helpers.cpp','Web', ['GC::Ref<CSS::CSSStyleSheet> parse_css_stylesheet('], '#include <LibWeb/CSS/Parser/Parser.h>\n#include <LibWeb/CSS/CSSStyleSheet.h>\n#include <LibWeb/CSS/CSSRuleList.h>\n#include <LibWeb/CSS/MediaList.h>')
    start=css.index('    auto style_sheet = CSS::Parser::Parser::create(context, css).parse_as_css_stylesheet(')
    end=css.index('\n}',start)
    css=css[:start]+'    printf("LIBWEB|DENY|nonempty-stylesheet-unported\\n");VERIFY_NOT_REACHED();'+css[end:]
    css+=extract('LibWeb/CSS/Parser/Parser.cpp','Web::CSS::Parser',['ParsingParams::ParsingParams(JS::Realm& realm, ParsingMode mode)'],'#include <LibWeb/CSS/Parser/Parser.h>')
    (p/'EmptyStyle.cpp').write_text(css)
    sheet=(STAGE/'source/Libraries/LibWeb/CSS/CSSStyleSheet.cpp').read_text()
    replacements={
      'void CSSStyleSheet::set_disabled(bool disabled)': 'if (m_rules->length()!=0 || !m_owning_documents_or_shadow_roots.is_empty()) { printf("LIBWEB|DENY|nonempty-or-owned-stylesheet\\n");VERIFY_NOT_REACHED(); } m_did_match={};StyleSheet::set_disabled(disabled);',
      'void CSSStyleSheet::invalidate_shared_style_cache()': 'if (owner_rule()) { printf("LIBWEB|DENY|stylesheet-imports-unported\\n");VERIFY_NOT_REACHED(); } m_selector_insights={};m_shared_single_constructed_sheet_style_cache=nullptr;',
      'void CSSStyleSheet::recalculate_rule_caches()': 'if (m_rules->length()!=0) { printf("LIBWEB|DENY|stylesheet-rules-unported\\n");VERIFY_NOT_REACHED(); } invalidate_shared_style_cache();m_default_namespace_rule=nullptr;m_namespace_rules.clear();m_import_rules.clear();',
    }
    for signature,body in replacements.items():sheet=sheet.replace(function(sheet,signature),signature+'\n{\n'+body+'\n}')
    (p/'CSSStyleSheet.cpp').write_text(sheet)
    doc=(STAGE/'source/Libraries/LibWeb/DOM/Document.cpp').read_text()
    signature='void Document::update_layout(UpdateLayoutReason reason)'
    doc=doc.replace(function(doc,signature),signature+'\n{\nif (!navigable()) return;printf("LIBWEB|DENY|headless-document-layout\\n");VERIFY_NOT_REACHED();\n}')
    for signature,body in {
        'void Document::set_needs_repaint(InvalidateDisplayList should_invalidate_display_list)':'if (navigable()) { printf("LIBWEB|DENY|headless-repaint\\n");VERIFY_NOT_REACHED(); }',
        'bool Document::is_fully_active() const':'if (navigable()) { printf("LIBWEB|DENY|headless-browsing-context\\n");VERIFY_NOT_REACHED(); } return false;',
        'JS::Value Document::named_item_value(FlyString const& name) const':'if (has_children()) { printf("LIBWEB|DENY|headless-named-elements\\n");VERIFY_NOT_REACHED(); } return JS::js_undefined();',
        'GC::Ptr<DOM::Position> Document::cursor_position() const':'if (focused_area()) { printf("LIBWEB|DENY|headless-cursor-position\\n");VERIFY_NOT_REACHED(); } return nullptr;',
    }.items():doc=doc.replace(function(doc,signature),signature+'\n{\n'+body+'\n}')
    assert 'if (!navigable || !navigable->is_focused())' in doc
    doc=doc.replace('if (!navigable || !navigable->is_focused())','if (navigable) { printf("LIBWEB|DENY|headless-cursor-navigable\\n");VERIFY_NOT_REACHED(); }\n        if (!navigable)')
    (p/'Document.cpp').write_text(doc)
    events=(STAGE/'source/Libraries/LibWeb/DOM/EventTarget.cpp').read_text()
    signature='bool EventTarget::dispatch_event(Event& event)'
    events=events.replace(function(events,signature),signature+'\n{\nprintf("LIBWEB|DENY|headless-event-dispatch\\n");VERIFY_NOT_REACHED();\n}')
    (p/'EventTarget.cpp').write_text(events)
    media=(STAGE/'source/Libraries/LibWeb/CSS/MediaList.cpp').read_text()
    signature='Optional<String> MediaList::item(u32 index) const'
    media=media.replace(function(media,signature),signature+'\n{\nif (!m_media.is_empty()) { printf("LIBWEB|DENY|nonempty-media-unported\\n");VERIFY_NOT_REACHED(); } return {};\n}')
    signature='Optional<JS::Value> MediaList::item_value(size_t index) const'
    media=media.replace(function(media,signature),signature+'\n{\nif (!m_media.is_empty()) { printf("LIBWEB|DENY|nonempty-media-unported\\n");VERIFY_NOT_REACHED(); } return {};\n}')
    # The empty stylesheet constructor cannot create a media query.
    media=media.replace('    , m_media(move(media))\n{','    , m_media(move(media))\n{\n    VERIFY(m_media.is_empty());')
    (p/'MediaList.cpp').write_text(media)
    editing=(STAGE/'source/Libraries/LibWeb/DOM/EditingHostManager.cpp').read_text()
    # Explicit native policy: this realm has no input surface or editable nodes.
    # Keep genuine constructor and tracing; reject each unsupported input entry.
    for method in ('handle_insert','handle_delete','handle_return_key','select_all','set_selection_anchor','set_selection_focus','move_cursor_to_start','move_cursor_to_end','increment_cursor_position_offset','decrement_cursor_position_offset','increment_cursor_position_to_next_word','decrement_cursor_position_to_previous_word','increment_cursor_position_to_next_line','decrement_cursor_position_to_previous_line'):
        import re
        m=re.search(r'(?:void|EventResult) EditingHostManager::'+method+r'\([^\n]*\)',editing);assert m,method
        signature=m.group()
        editing=editing.replace(function(editing,signature),signature+'\n{\nprintf("LIBWEB|DENY|headless-editing-'+method+'\\n");VERIFY_NOT_REACHED();\n}')
    (p/'EditingHostManager.cpp').write_text(editing)
    random=(ROOT/'build/ladybird-native-vm/random-native.cpp').read_text()
    random=random.replace('(void)buf; (void)size; return Error::from_errno(ENOTSUP);','extern void native_fixture_random(void*,size_t); native_fixture_random(buf,size);')
    (p/'Random.cpp').write_text(random)

if __name__=='__main__':main()
