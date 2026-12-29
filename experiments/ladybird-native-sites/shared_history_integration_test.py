#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAINTER = (Path(__file__).resolve().parent / 'painter.cpp').read_text()
MOBILE_INPUT = (ROOT / 'tests/mobile_ladybird_input.py').read_text()
DESKTOP_EXERCISE = (Path(__file__).resolve().parent / 'exercise.py').read_text()
HISTORY_FIXTURE = (ROOT / 'experiments/ladybird-native-history/fixture_server.py').read_text()
HISTORY_EXERCISE = (ROOT / 'experiments/ladybird-native-history/exercise.py').read_text()
WINDOW_HOST = (Path(__file__).resolve().parent / 'window_host.cpp').read_text()


class SharedHistoryIntegrationTests(unittest.TestCase):
    def test_shared_painter_uses_bounded_history_and_scroll_restore(self):
        self.assertIn('#include "../ladybird-native-history/history.h"', PAINTER)
        self.assertIn('NativeHistory::History history', PAINTER)
        self.assertIn('NativeHistory::ScrollRestore scroll_restore', PAINTER)
        self.assertIn('history.push(', PAINTER)
        self.assertIn('history.traverse(', PAINTER)

    def test_scroll_restore_settles_in_frame_after_pending_resources_and_layout(self):
        capture = PAINTER.split('if(scroll_restore.active()){', 1)[1].split('\n }', 1)[0]
        self.assertIn('scroll_restore.resolve(scroll_y,maximum_scroll,false)', capture)
        self.assertIn('begin_scroll_restore(float wanted)', PAINTER)
        frame = PAINTER.split('void native_browser_frame(){', 1)[1]
        settle = frame.index('if (scroll_restore.active() && !resources_pending)')
        self.assertLess(frame.index('active_document->update_layout('), settle)
        self.assertIn('HISTORY|SETTLED|scroll=', frame[settle:])

    def test_shared_toolbar_exposes_forward_on_desktop_and_mobile(self):
        self.assertIn('"Forward"sv', PAINTER)
        self.assertIn('forward();return;', PAINTER)
        self.assertIn('BROWSER|FORWARD', PAINTER)

    def test_desktop_utm_exercises_history_restore_and_forward_branch(self):
        self.assertIn('Shared desktop history restores the previous page scroll position after Back', DESKTOP_EXERCISE)
        self.assertIn(r'HISTORY\|COMMIT', DESKTOP_EXERCISE)
        self.assertIn(r'HISTORY\|SETTLED', DESKTOP_EXERCISE)

    def test_mobile_utm_exercises_history_and_forward(self):
        self.assertIn('mobile Back restores the first native page and its scroll position', MOBILE_INPUT)
        self.assertIn('mobile Forward restores the second native page', MOBILE_INPUT)
        self.assertIn('HISTORY|COMMIT|kind=traverse', MOBILE_INPUT)

    def test_upstream_history_api_is_default_with_explicit_opt_out(self):
        sites_build = (ROOT / 'experiments/ladybird-native-sites/build.py').read_text()
        sites_prepare = (ROOT / 'experiments/ladybird-native-sites/prepare.py').read_text()
        self.assertIn("NATIVE_HISTORY_API_ENABLED=os.getenv('LADYBIRD_NATIVE_HISTORY_API_CANDIDATE','1')!='0'", sites_build)
        self.assertIn("NATIVE_HISTORY_API_CANDIDATE=os.getenv('LADYBIRD_NATIVE_HISTORY_API_CANDIDATE','1')!='0'", sites_prepare)
        self.assertIn("('HistoryImplementation',STAGE/'source/Libraries/LibWeb/HTML/History.cpp')", sites_build)
        self.assertIn("('HistorySessionHistoryEntry',STAGE/'profile/HistorySessionHistoryEntry.cpp')", sites_build)
        self.assertIn("profile_SessionHistoryEntry.cpp.o')]=byname['HistorySessionHistoryEntry']", sites_build)
        self.assertIn("session_history_profile.write_text(session_history_source.read_text())", sites_prepare)
        self.assertIn('def prepare_history_named_character_references():', sites_build)
        self.assertIn("('HistoryNamedCharacterReferences',named_character_references)", sites_build)
        self.assertIn('generate_libweb_html_named_character_references.py', sites_build)
        self.assertIn("ap.add_argument('--reuse-rust'", sites_build)
        self.assertIn("assert a.only,'--reuse-rust requires --only", sites_build)
        self.assertIn('if NATIVE_HISTORY_API_ENABLED:', sites_build)
        self.assertIn("'GC::Ref<History> Window::history() const'", sites_prepare)
        self.assertIn('def enable_native_history_bindings():', sites_prepare)
        self.assertIn("interfaces['HTML/History']", sites_prepare)
        self.assertIn("ladybird_history_bindings_generator", sites_prepare)
        self.assertIn('generator.PROFILES=interfaces', sites_prepare)
        self.assertIn('generator.main()', sites_prepare)
        self.assertNotIn('upstream-history-state', HISTORY_FIXTURE)
        self.assertNotIn('upstream-history-state', HISTORY_EXERCISE)

    def test_upstream_traversal_routes_by_host_target_url(self):
        self.assertIn('NativeWindow::traverse_to_url(entry->url,delta)', PAINTER)
        self.assertIn('traverse_the_history_by_delta(delta,active_document.ptr())', WINDOW_HOST)
        self.assertIn('session_history_entries()', WINDOW_HOST)
        self.assertIn('get_all_used_history_steps()', WINDOW_HOST)
        self.assertIn('HISTORY|UPSTREAM-REQUEST', PAINTER)
        self.assertIn("name in ('WindowHost','painter') and NATIVE_HISTORY_API_ENABLED", (ROOT / 'experiments/ladybird-native-sites/build.py').read_text())

    def test_upstream_steps_map_to_bounded_native_scroll_entries(self):
        prepare = (ROOT / 'experiments/ladybird-native-sites/prepare.py').read_text()
        self.assertIn('int current_history_step();', prepare)
        self.assertIn('current_session_history_step()', WINDOW_HOST)
        self.assertIn('struct UpstreamHistoryPosition { int step; int index; int api_index; }', PAINTER)
        self.assertIn('upstream_history_positions.size()>64', PAINTER)
        self.assertIn('upstream_history_for_step(step,target)', PAINTER)
        self.assertIn('history.get(target)->scroll', PAINTER)
        self.assertIn('history.remember(scroll_y)', PAINTER)
        self.assertIn('current_history_auto_scroll_restoration()', PAINTER)

    def test_upstream_history_constructor_is_exposed_on_the_candidate_window_global(self):
        build = (ROOT / 'experiments/ladybird-native-sites/build.py').read_text()
        self.assertIn('if NATIVE_HISTORY_API_ENABLED:', build)
        self.assertIn('#include <LibWeb/Bindings/History.h>', build)
        self.assertIn('define_intrinsic_accessor("History"_utf16_fly_string', build)
        self.assertIn('ensure_web_constructor<Bindings::HistoryPrototype>', build)

    def test_history_candidate_commits_https_pages_through_upstream_navigation(self):
        sites_build = (ROOT / 'experiments/ladybird-native-sites/build.py').read_text()
        self.assertIn("name in ('HTTPS','painter') and NATIVE_HISTORY_API_ENABLED", sites_build)
        self.assertIn('#ifdef LADYBIRD_SITE_UPSTREAM_HISTORY', PAINTER)
        self.assertIn('navigable->navigate({.url=final,.source_document=*navigation_source,.response=response', PAINTER)
        self.assertIn('LADYBIRD_SITE_UPSTREAM_HISTORY=1', sites_build)
        self.assertIn("NATIVE_HISTORY_API_ENABLED=os.getenv('LADYBIRD_NATIVE_HISTORY_API_CANDIDATE','1')!='0'", sites_build)

    def test_event_loop_layout_roots_only_active_documents(self):
        prepare = (ROOT / 'experiments/ladybird-native-sites/prepare.py').read_text()
        self.assertIn('if(!document->navigable()){VERIFY(documents.size()<32);documents.append(*document);continue;}', prepare)
        self.assertIn('if(!document->is_active()||!document->is_fully_active())continue;', prepare)
        self.assertNotIn('latest_detached_document', prepare)
        self.assertIn('VERIFY(documents.size()<32);documents.append(*document);', prepare)

    def test_css_recovery_probe_pumps_until_its_task_runs(self):
        prepare = (ROOT / 'experiments/ladybird-native-sites/prepare.py').read_text()
        build = (ROOT / 'experiments/ladybird-native-sites/build.py').read_text()
        self.assertIn('for(unsigned pass=0;pass<32&&!mutation_applied;++pass)loop.process();', prepare)
        self.assertIn("('Probe',STAGE/'profile/Probe.cpp')", build)
        self.assertIn("replace[str(native_probe_object)]=byname['Probe']", build)

    def test_event_loop_css_flush_tracks_attribute_only_mutations(self):
        css = (ROOT / 'experiments/ladybird-native-sites/native_css.cpp').read_text()
        self.assertIn('static AttributeFingerprint attribute_fingerprint(', css)
        self.assertIn('bool attributes_changed=last_style_attribute_fingerprint!=current_attribute_fingerprint.value;', css)
        self.assertIn('&& !attributes_changed', css)
        self.assertIn('if (!current_attribute_fingerprint.within_limits)', css)
        self.assertNotIn('VERIFY(++elements <= 512)', css)

    def test_upstream_location_mirroring_does_not_clobber_address_entry(self):
        sync = PAINTER.split('static void sync_upstream_location(){', 1)[1].split('\n}', 1)[0]
        self.assertIn('if(address_focused||upstream_navigation_pending', sync)
        self.assertIn('address_focused=select_all=true', PAINTER)

    def test_history_candidate_uses_upstream_window_activation_algorithms(self):
        prepare = (ROOT / 'experiments/ladybird-native-sites/prepare.py').read_text()
        sites_build = (ROOT / 'experiments/ladybird-native-sites/build.py').read_text()
        self.assertIn("if NATIVE_HISTORY_API_CANDIDATE:\n  # The layout-only profile deliberately omits serialized session-history", prepare)
        self.assertIn("# Keep the bounded profile fail-closed", prepare)
        self.assertIn("('History','Storage','StorageEvent','Navigation','Location') if NATIVE_HISTORY_API_CANDIDATE", prepare)
        self.assertNotIn("names += ('History',)", sites_build)
        self.assertIn('__PRETTY_FUNCTION__', prepare)
        self.assertIn('unprovided-window-service', prepare)
        for signature in (
            'void Window::for_each_active(',
            'bool Window::has_sticky_activation() const',
            'bool Window::has_transient_activation() const',
            'bool Window::has_history_action_activation() const',
            'void Window::consume_history_action_user_activation()',
            'void Window::consume_user_activation()',
            'GC::Ref<Navigation> Window::navigation()',
            'GC::Ref<Location> Window::location()',
            'GC::Ref<CustomElementRegistry> Window::custom_elements()',
        ):
            self.assertIn(signature, prepare)
        self.assertIn('Window::for_each_active(', prepare)
        self.assertIn('upstream=extract_upstream_function(window_source,signature)', prepare)

    def test_history_candidate_uses_bounded_upstream_session_storage(self):
        prepare = (ROOT / 'experiments/ladybird-native-sites/prepare.py').read_text()
        build = (ROOT / 'experiments/ladybird-native-sites/build.py').read_text()
        self.assertIn("'WebIDL::ExceptionOr<GC::Ref<Storage>> Window::session_storage()'", prepare)
        self.assertIn('def enable_native_session_storage_binding():', prepare)
        self.assertIn('[SameObject] readonly attribute Storage sessionStorage;', prepare)
        self.assertIn('SESSION_STORAGE_QUOTA = 256 * 1024', prepare)
        for unit in ('Storage.cpp', 'StorageBottle.cpp', 'StorageEndpoint.cpp', 'StorageShelf.cpp', 'StorageEvent.cpp', 'Navigation.cpp', 'Location.cpp'):
            self.assertIn(unit, build)
        self.assertIn("('History','Storage','StorageEvent','Navigation','Location')", prepare)
        self.assertIn("if NATIVE_HISTORY_API_ENABLED:history_bindings=('History','Storage','StorageEvent','Navigation','Location')+history_bindings", build)
        self.assertIn('jobs += [(\'NavigationIntrinsics\',STAGE/\'profile/NavigationIntrinsics.cpp\')]', build)
        self.assertNotIn("names += ('History',)", build)

    def test_history_provider_objects_are_selected_only_when_enabled(self):
        sites_build = (ROOT / 'experiments/ladybird-native-sites/build.py').read_text()
        sites_prepare = (ROOT / 'experiments/ladybird-native-sites/prepare.py').read_text()
        self.assertIn("if NATIVE_HISTORY_API_ENABLED:\n  jobs.extend((('TraversableHistory'", sites_build)
        self.assertIn("if NATIVE_HISTORY_API_ENABLED:\n  replace[str(ROOT/'build/ladybird-native-layout/objects/profile_TraversableNavigable.cpp.o')]", sites_build)
        self.assertIn("names=(('History','Storage','StorageEvent','Navigation','Location') if NATIVE_HISTORY_API_CANDIDATE else ())+", sites_prepare)
        self.assertIn("if NATIVE_HISTORY_API_CANDIDATE:\n  signature='GC::Ref<History> Window::history() const'", sites_prepare)

    def test_history_candidate_retains_upstream_window_navigation_services(self):
        sites_build = (ROOT / 'experiments/ladybird-native-sites/build.py').read_text()
        for symbol in (
            '_ZN3Web4HTML6Window10navigationEv',
            '_ZN3Web4HTML6Window15custom_elementsEv',
            '_ZN3Web4HTML6Window23consume_user_activationEv',
            '_ZN3Web4HTML6Window38consume_history_action_user_activationEv',
            '_ZN3Web4HTML6Window8locationEv',
            '_ZNK3Web4HTML6Window21has_sticky_activationEv',
            '_ZNK3Web4HTML6Window24has_transient_activationEv',
            '_ZNK3Web4HTML6Window29has_history_action_activationEv',
        ):
            self.assertIn("'" + symbol + "'", sites_build)
        self.assertIn("for symbol in retained_history_symbols:", sites_build)


if __name__ == '__main__':
    unittest.main()
