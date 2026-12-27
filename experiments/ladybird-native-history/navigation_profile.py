# SPDX-License-Identifier: BSD-2-Clause
"""Build a focused upstream Navigable lifecycle translation unit for probes."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'build/ladybird-native-sites'
SOURCE = BASE / 'source/Libraries/LibWeb/HTML/Navigable.cpp'
OUTPUT = BASE / 'profile/NavigableHistoryLifecycle.cpp'
TRAVERSABLE_SOURCE = BASE / 'source/Libraries/LibWeb/HTML/TraversableNavigable.cpp'
TRAVERSABLE_OUTPUT = BASE / 'profile/TraversableNavigableUpstream.cpp'
VIEWPORT_PROVIDER = BASE / 'profile/NativeViewportFactoryProvider.cpp'
PROVIDER_OUTPUTS = {
    'ByteSequenceOrderProvider.cpp': ('Infra/ByteSequences.cpp',
                                      ('bool is_byte_less_than(ReadonlyBytes a, ReadonlyBytes b)',
                                       'bool is_prefix_of(ReadonlyBytes potential_prefix, ReadonlyBytes input)'),
                                      'Web::Infra'),
    'CSSFontFaceRuleDisconnectProvider.cpp': ('CSS/CSSFontFaceRule.cpp',
                                              ('void CSSFontFaceRule::disconnect_font_face()',),
                                              'Web::CSS'),
    'EnvironmentURLProvider.cpp': ('HTML/Scripting/Environments.cpp',
                                  ('Optional<URL::URL> EnvironmentSettingsObject::parse_url(StringView url)',),
                                  'Web::HTML'),
    'UnknownElementProvider.cpp': ('DOM/ElementFactory.cpp',
                                   ('bool is_unknown_html_element(FlyString const& tag_name)',),
                                   'Web::DOM'),
    'FontFaceLifecycleProvider.cpp': ('CSS/FontFace.cpp',
                                      ('void FontFace::disconnect_from_css_rule()',
                                       'void FontFace::remove_from_set(FontFaceSet& set)'),
                                      'Web::CSS'),
    'RealmCreationProvider.cpp': ('Bindings/MainThreadVM.cpp',
                                  ('NonnullOwnPtr<JS::ExecutionContext> create_a_new_javascript_realm(JS::VM& vm, Function<JS::Object*(JS::Realm&)> create_global_object, Function<JS::Object*(JS::Realm&)> create_global_this_value)',),
                                  'Web::Bindings'),
    'NavigationEventInvalidationProvider.cpp': ('CSS/Invalidation/ElementStateInvalidator.cpp',
                                                ('void invalidate_style_after_modal_state_change(DOM::Element& element)',
                                                 'void invalidate_style_after_open_state_change(DOM::Element& element)'),
                                                'Web::CSS::Invalidation'),
    'IntersectionUnobserveProvider.cpp': ('IntersectionObserver/IntersectionObserver.cpp',
                                          ('void IntersectionObserver::unobserve(DOM::Element& target)',),
                                          'Web::IntersectionObserver'),
}


def _upstream_function(source, signature):
    spec = importlib.util.spec_from_file_location('ladybird_history_adapt', ROOT / 'experiments/ladybird-native-layout/adapt.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.function(source, signature)


def _upstream_struct(source, signature):
    start = source.index(signature)
    opening = source.index('{', start)
    mask = importlib.util.spec_from_file_location('ladybird_history_adapt', ROOT / 'experiments/ladybird-native-layout/adapt.py')
    module = importlib.util.module_from_spec(mask)
    mask.loader.exec_module(module)
    masked_source = module.masked(source)
    depth = 1
    end = opening + 1
    while depth:
        if masked_source[end] == '{':
            depth += 1
        elif masked_source[end] == '}':
            depth -= 1
        end += 1
    return source[start:end]


def _definition(source, signature):
    start = source.index(signature)
    opening = source.index('{', start)
    spec = importlib.util.spec_from_file_location('ladybird_history_adapt', ROOT / 'experiments/ladybird-native-layout/adapt.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    masked_source = module.masked(source)
    depth = 1
    end = opening + 1
    while depth:
        if masked_source[end] == '{':
            depth += 1
        elif masked_source[end] == '}':
            depth -= 1
        end += 1
    return start, end


def prepare_upstream_traversable():
    """Select upstream session-history traversal and preserve native viewport/focus hooks."""
    source = TRAVERSABLE_SOURCE.read_text()
    source = '#include <stdio.h>\n' + source
    # The native host currently has a single top-level browsing context. Keep
    # exact session-history step diagnostics in the opt-in candidate so a
    # failed Back/Forward run can distinguish bad queue ordering from lost
    # serialized History.state. These traces are only emitted by disposable
    # history-candidate builds.
    same_document_signature = 'void finalize_a_same_document_navigation('
    same_document_start = source.index(same_document_signature)
    same_document_open = source.index('{', same_document_start)
    same_document_probe = (
        '\n    printf("HISTORY|SAME-DOC|url=%s|current=%d|entries=%zu\\n", '
        'target_entry->url().serialize().to_byte_string().characters(), '
        'traversable->current_session_history_step(), target_navigable->get_session_history_entries().size());\n'
    )
    source = source[:same_document_open + 1] + same_document_probe + source[same_document_open + 1:]
    # This native browser profile has one foreground top-level navigable and
    # no platform task-loop thread. Run its post-activation document update in
    # the existing traversal task so freshly committed network documents can
    # start their upstream incremental parser before the next host frame.
    queued_document_update = 'queue_global_task(Task::Source::NavigationAndTraversal, relevant_global_object(*resolved_document), GC::create_function(heap(), move(update_document)));'
    assert source.count(queued_document_update) == 1
    source = source.replace(
        queued_document_update,
        'if (!navigable->parent()) {\n'
        '                printf("NAV|UPDATE-DOCUMENT|top-level-sync\\n");\n'
        '                update_document();\n'
        '            } else {\n'
        '                ' + queued_document_update + '\n'
        '            }',
        1,
    )
    source = source.replace(
        "    void start(Vector<GC::Root<Navigable>> const& navigables_that_need_before_unload, Optional<int> target_step)\n    {\n",
        "    void start(Vector<GC::Root<Navigable>> const& navigables_that_need_before_unload, Optional<int> target_step)\n    {\n        printf(\"NAV|UNLOAD-START|count=%zu\\n\", navigables_that_need_before_unload.size());\n",
        1,
    )
    source = source.replace(
        "    void start_phase2()\n    {\n",
        "    void start_phase2()\n    {\n        printf(\"NAV|UNLOAD-PHASE2|documents=%zu\\n\", m_phase2_documents.size());\n",
        1,
    )
    source = source.replace(
        "    void finish(Result final_result)\n    {\n",
        "    void finish(Result final_result)\n    {\n        printf(\"NAV|UNLOAD-FINISH|result=%u\\n\", static_cast<unsigned>(final_result));\n",
        1,
    )
    focus_signature = 'GC::Ptr<DOM::Node> TraversableNavigable::currently_focused_area()'
    focus_start, focus_end = _definition(source, focus_signature)
    source = source[:focus_start] + source[focus_end:]
    TRAVERSABLE_OUTPUT.write_text(source)

    native_profile = (BASE / 'profile/TraversableNavigable.cpp').read_text()
    viewport_signature = 'GC::Ref<TraversableNavigable> TraversableNavigable::create_native_layout_viewport('
    viewport_start, viewport_end = _definition(native_profile, viewport_signature)
    includes_end = native_profile.index('namespace Web::HTML {')
    VIEWPORT_PROVIDER.write_text(native_profile[:includes_end] + 'namespace Web::HTML {\n'
                                  + native_profile[viewport_start:viewport_end] + '\n}\n')
    return TRAVERSABLE_OUTPUT, VIEWPORT_PROVIDER


def prepare():
    source = SOURCE.read_text()
    namespace = 'namespace Web::HTML {'
    prefix = source[:source.index(namespace)] + namespace + '\n'
    structs = [_upstream_struct(source, 'struct NavigationParamsFetchStateHolder'),
               _upstream_struct(source, 'struct InternalNavigationResult')]
    signatures = (
        'static GC::Ref<PolicyContainer> determine_navigation_params_policy_container(',
        'static OpenerPolicy obtain_an_opener_policy(',
        'static GC::Ptr<DOM::Document> attempt_to_create_a_non_fetch_scheme_document(',
        'static GC::Ref<NavigationParams> create_navigation_params_from_a_srcdoc_resource(',
        'static void perform_navigation_params_fetch(',
        'static void create_navigation_params_by_fetching(',
        'void PopulateSessionHistoryEntryDocumentOutput::apply_to(',
        'void Navigable::activate_history_entry(',
        'void Navigable::populate_session_history_entry_document(',
        'void PopulateSessionHistoryEntryDocumentOutput::visit_edges(Cell::Visitor& visitor)',
        'void perform_url_and_history_update_steps(',
        'void Navigable::set_active_session_history_entry(',
        'void Navigable::inform_the_navigation_api_about_aborting_navigation(',
        'CSSPixelRect Navigable::snapshot_containing_block(',
        'CSSPixelSize Navigable::snapshot_containing_block_size(',
        'void Navigable::register_navigation_observer(',
        'void Navigable::unregister_navigation_observer(',
        'WebIDL::ExceptionOr<void> Navigable::navigate(NavigateParams params)',
        'void Navigable::begin_navigation(NavigateParams params)',
        'void Navigable::navigate_to_a_fragment(',
        'void Navigable::navigate_to_a_javascript_url(',
        'GC::Ptr<DOM::Document> Navigable::evaluate_javascript_url(',
        'void Navigable::set_navigation_load_event_guard(DOM::Document& parent_doc)',
        'bool navigation_must_be_a_replace(',
        'void Navigable::set_delaying_load_events(bool value)',
        'String Navigable::target_name() const',
        'void finalize_a_cross_document_navigation(',
        'void Navigable::reload(',
    )
    definitions = [_upstream_function(source, signature) for signature in signatures]
    # This native browser has no platform event-loop thread to drain the
    # session-history queue between statements in one JavaScript task. The
    # upstream push/replace implementation updates the current entry
    # synchronously, but defers inserting it into the traversable's entry list.
    # A page that does pushState twice and calls back() in the same task can
    # therefore traverse the old entry. Commit this single-top-level
    # same-document bookkeeping inline; cross-document loads and traversals
    # continue through upstream's normal queue.
    history_update_index = signatures.index('void perform_url_and_history_update_steps(')
    history_update = definitions[history_update_index]
    queue_call = '''    traversable->append_session_history_synchronous_navigation_steps(*navigable, GC::create_function(document.realm().heap(), [traversable, navigable, new_entry, entry_to_replace, history_handling](NonnullRefPtr<Core::Promise<Empty>> signal) {
        // 1. Finalize a same-document navigation given traversable, navigable, newEntry, entryToReplace, historyHandling, and "none".
        finalize_a_same_document_navigation(*traversable, *navigable, new_entry, entry_to_replace, history_handling, UserNavigationInvolvement::None,
            GC::create_function(traversable->heap(), [signal](HistoryStepResult) {
                signal->resolve({});
            }));
        // 2. FIXME: Invoke WebDriver BiDi history updated with navigable.
    }));'''
    synchronous_update = '''    // NexatrodeOS native profile: synchronously commit this push/replace entry.
    // This preserves multiple History API calls made in one JavaScript task.
    auto& target_entries = traversable->session_history_entries();
    int target_step;
    if (entry_to_replace) {
        auto it = target_entries.find(*entry_to_replace);
        VERIFY(it != target_entries.end());
        target_step = entry_to_replace->step().get<int>();
        new_entry->set_step(target_step);
        *it = new_entry;
    } else {
        traversable->clear_the_forward_session_history();
        target_step = traversable->current_session_history_step() + 1;
        new_entry->set_step(target_step);
        target_entries.append(new_entry);
    }
    traversable->set_current_session_history_step_for_native_history_api(target_step);
    navigable->set_current_session_history_entry(new_entry);
    navigable->set_active_session_history_entry(new_entry);
    auto back_enabled = target_step > 0;
    bool forward_enabled = false;
    for (auto const& entry : target_entries) {
        if (entry->step().has<int>() && entry->step().get<int>() > target_step) {
            forward_enabled = true;
            break;
        }
    }
    traversable->page().client().page_did_update_navigation_buttons_state(back_enabled, forward_enabled);
    traversable->page().client().page_did_change_url(new_entry->url());'''
    assert history_update.count(queue_call) == 1
    definitions[history_update_index] = history_update.replace(queue_call, synchronous_update, 1)
    begin_index = signatures.index('void Navigable::begin_navigation(NavigateParams params)')
    begin = definitions[begin_index]
    schedule = '    Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(heap(), [this,'
    assert begin.count(schedule) == 1
    begin = begin.replace(schedule, '    printf("NAV|DEFERRED|scheduled\\n");\n' + schedule, 1)
    callback = 'initiator_base_url_snapshot, user_involvement] {\n'
    assert begin.count(callback) == 1
    begin = begin.replace(callback, callback + '        printf("NAV|DEFERRED|running\\n");\n', 1)
    unload_callback = 'user_involvement](TraversableNavigable::CheckIfUnloadingIsCanceledResult unload_prompt_canceled) {\n'
    assert begin.count(unload_callback) == 1
    begin = begin.replace(unload_callback, unload_callback + '                printf("NAV|UNLOAD-CHECK|result=%u\\n", static_cast<unsigned>(unload_prompt_canceled));\n                printf("NAV|AFTER-UNLOAD|active=%u|same-id=%u|destroyed=%u\\n", active_window() ? 1u : 0u, ongoing_navigation() == navigation_id ? 1u : 0u, has_been_destroyed() ? 1u : 0u);\n', 1)
    populate_call = '                populate_session_history_entry_document(\n                    history_entry->url()'
    assert begin.count(populate_call) == 1
    begin = begin.replace(populate_call, '                printf("NAV|POPULATE|started\\n");\n' + populate_call, 1)
    populate_result = '                        if (output)\n                            output->apply_to(*history_entry);'
    assert begin.count(populate_result) == 1
    begin = begin.replace(populate_result, '                        printf("NAV|POPULATE|completed|document=%u\\n", output && output->document ? 1u : 0u);\n' + populate_result, 1)
    append_step = '                        traversable_navigable()->append_session_history_traversal_steps('
    assert begin.count(append_step) == 1
    begin = begin.replace(append_step, '                        printf("NAV|TRAVERSAL|append\\n");\n' + append_step, 1)
    traversal_step = '[this, history_entry, history_handling, navigation_id, user_involvement, pending_document](NonnullRefPtr<Core::Promise<Empty>> signal) {\n'
    assert begin.count(traversal_step) == 1
    begin = begin.replace(traversal_step, traversal_step + '                            printf("NAV|TRAVERSAL|run|destroyed=%u|same-id=%u|document=%u\\n", this->has_been_destroyed() ? 1u : 0u, this->ongoing_navigation() == navigation_id ? 1u : 0u, pending_document ? 1u : 0u);\n', 1)
    finalize_call = '                            finalize_a_cross_document_navigation(*this, to_history_handling_behavior(history_handling), user_involvement, history_entry, pending_document, GC::create_function(heap(), [signal](HistoryStepResult) {\n                                signal->resolve({});\n'
    assert begin.count(finalize_call) == 1
    begin = begin.replace(finalize_call, '                            printf("NAV|TRAVERSAL|finalize-start\\n");\n' + finalize_call.replace('                                signal->resolve({});\n', '                                printf("NAV|TRAVERSAL|finalize-complete\\n");\n                                signal->resolve({});\n'), 1)
    definitions[begin_index] = begin
    prefix = prefix.replace(namespace, '#include <stdio.h>\n' + namespace, 1)
    output = (prefix + '\n'.join(struct + ';' for struct in structs) + '\n'
              + 'GC_DEFINE_ALLOCATOR(NavigationParamsFetchStateHolder);\n'
              + 'GC_DEFINE_ALLOCATOR(InternalNavigationResult);\n'
              + 'GC_DEFINE_ALLOCATOR(PopulateSessionHistoryEntryDocumentOutput);\n'
              + '\n'.join(definitions) + '\n}\n')
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(output)
    return OUTPUT


def prepare_providers():
    generated = []
    source_root = BASE / 'source/Libraries/LibWeb'
    for output_name, (relative_source, signatures, namespace) in PROVIDER_OUTPUTS.items():
        source = (source_root / relative_source).read_text()
        includes = []
        for line in source.splitlines():
            if line.startswith('#include '):
                includes.append(line)
            elif line.startswith('namespace '):
                break
        definitions = [_upstream_function(source, signature) for signature in signatures]
        output = BASE / 'profile' / output_name
        if output_name == 'EnvironmentURLProvider.cpp':
            includes = ['#include <LibGC/Heap.h>', '#include <LibWeb/HTML/Scripting/Environments.h>', *includes]
            definitions.insert(0, 'GC_DEFINE_ALLOCATOR(Environment);')
        output.write_text('\n'.join(dict.fromkeys(includes)) + f'\nnamespace {namespace} {{\n'
                          + '\n'.join(definitions) + '\n}\n')
        generated.append(output)
    return generated


if __name__ == '__main__':
    print(prepare())
    for provider in prepare_providers():
        print(provider)
