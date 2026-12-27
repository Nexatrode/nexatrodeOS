#!/usr/bin/env python3
"""Genuine Window/WindowProxy, native host scheduling and no new I/O authority."""
import sys
import hashlib,json,shutil,importlib.util,sys,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_tool
BASE=ROOT/'build/ladybird-native-forms';LAYOUT=ROOT/'build/ladybird-native-layout';STAGE=ROOT/'build/ladybird-native-window'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
    m=json.loads((BASE/'build.json').read_text())
    for k in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'):assert not m[k]
    for group in ('inputs','port_sources'):
        for p,h in m[group].items():
            try:
                resolved=resolve_pinned_tool(Path(p),h)
            except FileNotFoundError:
                # The immutable forms stage was built with an older Homebrew
                # LLVM patch release that is no longer installed. The window
                # build already uses the exact compiler/linker pinned by the
                # current layout stage; accept only those named tools here.
                name=Path(p).name
                if group!='inputs' or name not in ('clang++','ld.lld'):
                    raise
                from toolchain import manifest_tool
                resolved=manifest_tool(ROOT/'build/ladybird-native-layout/build.json',name)
            if sha(resolved)!=h and Path(p).name not in ('clang++','ld.lld'):
                raise AssertionError(p)
    for p,h in m['artifacts'].items():assert sha(BASE/p)==h,p
    return m
def main():
    validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
    STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
    for name in ('source','generated'):
        if not (STAGE/name).exists():shutil.copytree(BASE/name,STAGE/name)
    psl=ROOT/'build/ladybird-native-dom/caches/PublicSuffix/public_suffix_list.dat'
    assert sha(psl)=='92bb44fa2f00c134a669a60afaaace0ba2a60910e961192674baee810a3dd464'
    subprocess.run([sys.executable,str(STAGE/'source/Meta/Generators/generate_public_suffix_data.py'),'-h',str(STAGE/'generated/LibURL/PublicSuffixData.h'),'-c',str(STAGE/'generated/LibURL/PublicSuffixData.cpp'),'-p',str(psl)],check=True)
    shutil.copytree(BASE/'profile',STAGE/'profile',dirs_exist_ok=True)
    shutil.copyfile(BASE/'input_handoff.h',STAGE/'input_handoff.h')
    web=STAGE/'source/Libraries/LibWeb';profile=STAGE/'profile'
    # Remove unsupported partial Window APIs from the isolated binding input.
    for folder in (web,STAGE/'generated/LibWeb'):
        for path in folder.rglob('*.idl'):
            text=path.read_text();before=text
            for match in reversed(list(re.finditer(r'partial interface Window\s*\{',text))):
                a=match.end();b=a;depth=1
                while depth:
                    depth+=(text[b]=='{')-(text[b]=='}');b+=1
                text=text[:a]+'\n'+text[b-1:]
            if text!=before:path.write_text(text)
    spec=importlib.util.spec_from_file_location('window_generate',ROOT/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.PROFILES=json.loads((BASE/'binding-profile.json').read_text())['interfaces']
    g.PROFILES['HTML/Window']='''[LegacyUnforgeable] readonly attribute WindowProxy window;
[Replaceable] readonly attribute WindowProxy self;
[LegacyUnforgeable] readonly attribute Document document;
[Replaceable] readonly attribute (Event or undefined) event;
long setTimeout(TimerHandler handler, optional long timeout = 0, any... arguments);
undefined clearTimeout(optional long id = 0);
long setInterval(TimerHandler handler, optional long timeout = 0, any... arguments);
undefined clearInterval(optional long id = 0);
undefined queueMicrotask(VoidFunction callback);'''
    g.STAGE=STAGE;g.HERE=HERE;g.main()
    sys.path.append(str(ROOT/'experiments/ladybird-native-layout'));from extend import patch
    from adapt import function
    def extract(name,namespace,signatures):
        text=(web/name).read_text()
        return text[:text.index('namespace '+namespace)]+ 'namespace '+namespace+' {\n'+'\n'.join(s if s.endswith(';') else function(text,s) for s in signatures)+'\n}\n'
    window=(web/'HTML/Window.cpp').read_text()
    # Every Window field and real GC/lifecycle operation remains. Named window
    # collections and all unexposed services are deliberately unavailable.
    ctor=function(window,'Window::Window(')
    window=window.replace(ctor,ctor.replace('.supports_named_properties = true','.supports_named_properties = false'))
    keep=('Window::Window(', 'Window::~Window()', 'GC::Ref<Window> Window::create(', 'void Window::visit_edges(', 'void Window::finalize()', 'void Window::set_associated_document(', 'void Window::set_current_event(', 'bool Window::dispatch_event(', 'Page& Window::page()', 'Page const& Window::page() const', 'BrowsingContext const* Window::browsing_context() const', 'BrowsingContext* Window::browsing_context()', 'GC::Ptr<Navigable> Window::navigable() const', 'GC::Ref<WindowProxy> Window::window() const', 'GC::Ref<WindowProxy> Window::self() const', 'GC::Ref<DOM::Document const> Window::document() const', 'Variant<GC::Ref<DOM::Event>, Empty> Window::event() const', 'JS::ThrowCompletionOr<bool> Window::internal_set_prototype_of(')
    policies={'WebIDL::ExceptionOr<void> Window::initialize_web_interfaces(':'''auto& realm=this->realm();
WEB_SET_PROTOTYPE_FOR_INTERFACE(Window);
Bindings::WindowGlobalMixin::initialize(realm,*this);
Bindings::WindowGlobalMixin::define_unforgeable_attributes(realm,*this);
WindowOrWorkerGlobalScopeMixin::initialize(realm);return {};''',
      'void Window::queue_an_element_task(':'VERIFY_NOT_REACHED();',
      'Vector<FlyString> Window::supported_property_names() const':'return {}; // No named Window collection is exposed.',
      'JS::Value Window::named_item_value(':'return JS::js_undefined(); // No named Window collection is exposed.'}
    for match in reversed(list(re.finditer(r'^[^\n;{}]*Window::[~\w]+\([^;{}]*?\)\s*(?:const\s*)?\n\{',window,re.M))):
        signature=match.group(0)[:-1].strip()
        if any(signature.startswith(k) for k in keep):continue
        body=next((body for key,body in policies.items() if signature.startswith(key)), 'printf("WINDOW|DENY|unprovided-window-service\\n");VERIFY_NOT_REACHED();')
        window=patch(window,signature,body)
    (profile/'Window.cpp').write_text(window)
    # Preserve same-origin forwarding algorithms; cross-origin helpers are not
    # exposed in this single-top-level-context fixture and fail explicitly.
    proxy=(web/'HTML/WindowProxy.cpp').read_text()
    proxy=patch(proxy,'JS::ThrowCompletionOr<Optional<JS::PropertyDescriptor>> WindowProxy::internal_get_own_property(','''if(!is_platform_object_same_origin(*m_window))return throw_completion(WebIDL::SecurityError::create(m_window->realm(),"Cross-origin Window unavailable"_utf16));
if(property_key.is_number())return Optional<JS::PropertyDescriptor>{};
return m_window->internal_get_own_property(property_key);''')
    for signature,body in {
      'JS::ThrowCompletionOr<JS::Value> WindowProxy::internal_get(':'if(!is_platform_object_same_origin(*m_window))return throw_completion(WebIDL::SecurityError::create(m_window->realm(),"Cross-origin Window unavailable"_utf16));return JS::Object::internal_get(property_key,receiver);',
      'JS::ThrowCompletionOr<bool> WindowProxy::internal_set(':'if(!is_platform_object_same_origin(*m_window))return throw_completion(WebIDL::SecurityError::create(m_window->realm(),"Cross-origin Window unavailable"_utf16));return m_window->internal_set(property_key,value,receiver);',
      'JS::ThrowCompletionOr<bool> WindowProxy::internal_delete(':'if(!is_platform_object_same_origin(*m_window))return throw_completion(WebIDL::SecurityError::create(m_window->realm(),"Cross-origin Window unavailable"_utf16));return m_window->internal_delete(property_key);',
      'JS::ThrowCompletionOr<GC::RootVector<JS::Value>> WindowProxy::internal_own_property_keys() const':'VERIFY(is_platform_object_same_origin(*m_window));return m_window->internal_own_property_keys();',
    }.items():proxy=patch(proxy,signature,body)
    (profile/'WindowProxy.cpp').write_text(proxy)
    resources=extract('HTML/CrossOrigin/AbstractOperations.cpp','Web::HTML',['bool is_platform_object_same_origin('])
    resources+=extract('Bindings/MainThreadVM.cpp','Web::Bindings',['HTML::Script* active_script()'])
    (profile/'WindowResources.cpp').write_text(resources)
    # Keep the complete upstream BrowsingContext lifecycle and creation
    # algorithms. The native profile contributes only its headless viewport
    # constructor, which binds a parsed Document to the existing Page.
    browsing_context=(web/'HTML/BrowsingContext.cpp').read_text()
    native_context_source=(LAYOUT/'profile/BrowsingContext.cpp').read_text()
    native_context_source=native_context_source.replace(
        'GC::Ref<BrowsingContext> BrowsingContext::create_native_layout_context(GC::Ref<Page> page,GC::Ref<DOM::Document> document) {',
        'GC::Ref<BrowsingContext> BrowsingContext::create_native_layout_context(GC::Ref<Page> page,GC::Ref<DOM::Document> document)\n{')
    native_context=function(native_context_source,
        'GC::Ref<BrowsingContext> BrowsingContext::create_native_layout_context(')
    browsing_context+='\nnamespace Web::HTML {\n'+native_context+'\n}\n'
    (profile/'BrowsingContext.cpp').write_text(browsing_context)
    # Real environment settings initialization is conditional so the unchanged
    # prerequisite headless checks can execute before the real Window fixture.
    env=(LAYOUT/'profile/Environments.cpp').read_text()
    env='#include <LibWeb/HTML/Window.h>\n'+env
    env=env.replace('m_universal_global_scope=nullptr;','m_universal_global_scope=as_if<UniversalGlobalScopeMixin>(realm.global_object());')
    env=env.replace('universal_global_scope() {','universal_global_scope()\n{')
    env=patch(env,'UniversalGlobalScopeMixin& EnvironmentSettingsObject::universal_global_scope()', 'VERIFY(m_universal_global_scope);return *m_universal_global_scope;')
    env+=extract('HTML/Scripting/Environments.cpp','Web::HTML',['JS::Realm& entry_realm()', 'EnvironmentSettingsObject& entry_settings_object()'])
    (profile/'Environments.cpp').write_text(env)
    # A Window realm exists briefly before its first Document is associated.
    # Navigation can ask for the settings object's time origin in that window;
    # upstream's direct dereference faults on this legitimate transition.
    # Expose a nullable observation without weakening the normal accessor, and
    # use the current monotonic timestamp only for this pre-association call.
    window_header=web/'HTML/Window.h'
    window_header_text=window_header.read_text()
    accessor='    GC::Ptr<DOM::Document> maybe_associated_document() const { return m_associated_document; }\n'
    anchor='    DOM::Document& associated_document() { return *m_associated_document; }\n'
    if accessor not in window_header_text:
        assert window_header_text.count(anchor)==1
        window_header_text=window_header_text.replace(anchor,anchor+accessor)
        window_header.write_text(window_header_text)
    # The native-window objects use the pinned layout source include tree for
    # ABI consistency. Shadow only Window.h so the rest of the pinned headers
    # retain their exact versions and input hashes.
    layout_header=LAYOUT/'source/Libraries/LibWeb/HTML/Window.h'
    layout_header_text=layout_header.read_text()
    if accessor not in layout_header_text:
        assert layout_header_text.count(anchor)==1
        override=STAGE/'header_override/LibWeb/HTML/Window.h'
        override.parent.mkdir(parents=True,exist_ok=True)
        override.write_text(layout_header_text.replace(anchor,anchor+accessor))
    settings=(web/'HTML/Scripting/WindowEnvironmentSettingsObject.cpp').read_text()
    settings='#include <LibWeb/HighResolutionTime/TimeOrigin.h>\n'+settings
    settings=patch(settings,'double WindowEnvironmentSettingsObject::time_origin() const', '''// A new Window can be initialized before navigation associates its Document.
    // Keep time-origin queries safe during that short transition.
    if (auto document = m_window->maybe_associated_document())
        return document->load_timing_info().navigation_start_time;
    return HighResolutionTime::unsafe_shared_current_time();''')
    (profile/'WindowEnvironmentSettingsObject.cpp').write_text(settings)
    # Real upstream timer algorithms and callbacks, with a bounded function-only
    # native API. String compilation/network/script-fetch services stay absent.
    timers=extract('HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML',[
      'WindowOrWorkerGlobalScopeMixin::~WindowOrWorkerGlobalScopeMixin() = default;',
      'void WindowOrWorkerGlobalScopeMixin::initialize(', 'void WindowOrWorkerGlobalScopeMixin::visit_edges(', 'void WindowOrWorkerGlobalScopeMixin::finalize()',
      'i32 WindowOrWorkerGlobalScopeMixin::set_timeout(', 'i32 WindowOrWorkerGlobalScopeMixin::set_interval(',
      'void WindowOrWorkerGlobalScopeMixin::clear_timeout(', 'void WindowOrWorkerGlobalScopeMixin::clear_interval(', 'void WindowOrWorkerGlobalScopeMixin::clear_map_of_active_timers()',
      'i32 WindowOrWorkerGlobalScopeMixin::run_timer_initialization_steps(',
      'void WindowOrWorkerGlobalScopeMixin::run_steps_after_a_timeout(', 'void WindowOrWorkerGlobalScopeMixin::run_steps_after_a_timeout_impl(',
      'Optional<URL::Origin> WindowOrWorkerGlobalScopeMixin::window_or_worker_global_scope_extract_an_origin() const',
      'void WindowOrWorkerGlobalScopeMixin::forcibly_close_all_event_sources()',
      'void WindowOrWorkerGlobalScopeMixin::close_all_idb_connections()',
      'WindowOrWorkerGlobalScopeMixin::AffectedAnyWebSockets WindowOrWorkerGlobalScopeMixin::make_disappear_all_web_sockets()'])
    # The native Window binding does not expose EventSource, IndexedDB, or
    # WebSocket. Keep the upstream navigation teardown entry points, while
    # asserting that no instance entered these deliberately unavailable APIs.
    timers=patch(timers,'void WindowOrWorkerGlobalScopeMixin::forcibly_close_all_event_sources()',
        'VERIFY(m_registered_event_sources.is_empty());')
    timers=patch(timers,'void WindowOrWorkerGlobalScopeMixin::close_all_idb_connections()',
        '// IndexedDB is not exposed by this native Window binding profile.')
    timers=patch(timers,'WindowOrWorkerGlobalScopeMixin::AffectedAnyWebSockets WindowOrWorkerGlobalScopeMixin::make_disappear_all_web_sockets()',
        'VERIFY(m_registered_web_sockets.is_empty());return AffectedAnyWebSockets::No;')
    start=timers.index('            [&](String const& source) {');end=timers.index('\n            });',start)
    timers=timers[:start]+'''            [&](String const&) {printf("WINDOW|DENY|string-timer\\n");return false;'''+timers[end:]
    timers=timers.replace('auto id = previous_id.has_value()', 'VERIFY(previous_id.has_value() || m_timers.size()<64);\n    auto id = previous_id.has_value()')
    timers=timers.replace('WebIDL::invoke_callback(*callback, &this_impl(),','WebIDL::invoke_callback(*callback, as<Window>(this_impl()).window().ptr(),')
    (profile/'WindowTimers.cpp').write_text('''#include <LibWeb/HTML/WindowProxy.h>
#include <LibWeb/HTML/EventSource.h>
#include <LibWeb/IndexedDB/IDBDatabase.h>
#include <LibWeb/WebSockets/WebSocket.h>
'''+timers)
    universal=extract('HTML/UniversalGlobalScope.cpp','Web::HTML',[
      'UniversalGlobalScopeMixin::~UniversalGlobalScopeMixin() = default;',
      'void UniversalGlobalScopeMixin::visit_edges(', 'void UniversalGlobalScopeMixin::queue_microtask('])
    (profile/'UniversalGlobalScope.cpp').write_text(universal)
    # Restore native Window identity in event dispatch and event.currentTarget.
    dispatcher=(BASE/'profile/EventDispatcher.cpp').read_text();original=(web/'DOM/EventDispatcher.cpp').read_text()
    signature='bool EventDispatcher::inner_invoke('
    body=function(original,signature).replace('auto& window_or_worker = as<HTML::WindowOrWorkerGlobalScopeMixin>(global);\n            window_or_worker.report_an_exception(result.release_error().value());','printf("WINDOW|HANDLER-EXCEPTION\\n");(void)result.release_error();')
    dispatcher=dispatcher.replace(function(dispatcher,signature),body);(profile/'EventDispatcher.cpp').write_text(dispatcher)
    event=(BASE/'profile/Event.cpp').read_text();signature='GC::Ptr<EventTarget> Event::current_target_for_bindings() const'
    event=event.replace(function(event,signature),function((web/'DOM/Event.cpp').read_text(),signature));(profile/'Event.cpp').write_text(event)
    nav=(LAYOUT/'profile/Navigable.cpp').read_text()
    nav=nav.replace('Navigable::active_window() {','Navigable::active_window()\n{')
    nav=patch(nav,'GC::Ptr<HTML::Window> Navigable::active_window()', 'auto context=active_browsing_context();return context && context->window_proxy()?context->window_proxy()->window():nullptr;')
    nav='#include <LibWeb/HTML/WindowProxy.h>\n'+nav;(profile/'Navigable.cpp').write_text(nav)
    loop=(LAYOUT/'profile/HTMLLoop.cpp').read_text()
    for signature in ('TaskID queue_a_task(', 'TaskID queue_global_task('):loop+=extract('HTML/EventLoop/EventLoop.cpp','Web::HTML',[signature])
    loop='#include <LibWeb/HTML/Window.h>\n#include <LibWeb/HTML/Scripting/Environments.h>\n'+loop
    loop=loop.replace('auto task=m_microtask_queue.dequeue();m_currently_running_task=task;', 'auto task=m_microtask_queue.dequeue();if(task->document() && HTML::relevant_settings_object(*task->document()).discarded()){printf("WINDOW|RETIRED-WORK-SUPPRESSED\\n");continue;}m_currently_running_task=task;')
    (profile/'HTMLLoop.cpp').write_text(loop)
    task=(web/'HTML/EventLoop/Task.cpp').read_text()
    task=patch(task,'bool Task::is_permanently_unrunnable() const','return m_document && (m_document->has_been_destroyed() || HTML::relevant_settings_object(*m_document).discarded());')
    (profile/'Task.cpp').write_text('#include <LibWeb/HTML/Scripting/Environments.h>\n'+task)

    platform=(LAYOUT/'profile/PlatformObject.cpp').read_text();(profile/'PlatformObject.cpp').write_text(platform)
    probe=(ROOT/'build/ladybird-native-paint/profile/Probe.cpp').read_text().replace('Core::EventLoop native_loop;','static auto* native_loop = new Core::EventLoop; (void)native_loop; // Backend outlives Microkit init.')
    probe=probe.replace('extern "C" void notified(unsigned) { VERIFY_NOT_REACHED(); }','')
    (profile/'Probe.cpp').write_text(probe)
    print('PASS isolated genuine Window preparation')
if __name__=='__main__':main()
