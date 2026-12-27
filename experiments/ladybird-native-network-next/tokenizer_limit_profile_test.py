#!/usr/bin/env python3
import unittest
from build_tokenizer_candidate import css_rule_target, display_failure_diagnostic, flex_as_block_fallback, link_hit_limit_target, widen_link_hit_source, node_limit_target, widen_page_limit_source

class TokenizerLimitProfileTests(unittest.TestCase):
    def test_widens_explicit_network_and_display_limits(self):
        self.assertEqual(widen_page_limit_source('HTTPS', 'cap>(navigation?262144:65536)'), 'cap>(navigation?1048576:65536)')
        self.assertEqual(widen_page_limit_source('painter', 'fetch_navigation(url,262144,callback)'), 'fetch_navigation(url,1048576,callback)')

    def test_parser_boundary_uses_candidate_page_limit_header(self):
        source='state().bytes>PageLimits::bytes; html.length()>PageLimits::bytes;'
        self.assertEqual(widen_page_limit_source('ParserBoundary', source), source)

    def test_node_limit_candidate_stays_bounded_at_selected_size(self):
        self.assertEqual(node_limit_target(False), 1024)
        self.assertEqual(node_limit_target(True), 2048)

    def test_link_hit_candidate_raises_only_the_bounded_hit_box_cap(self):
        source='if(hits.size()>=128){NativePage::fail("Too many links for this browser profile");return Web::TraversalDecision::Break;}'
        self.assertEqual(link_hit_limit_target(False), 128)
        self.assertEqual(link_hit_limit_target(True), 512)
        self.assertEqual(widen_link_hit_source(source, False), source)
        self.assertEqual(widen_link_hit_source(source, True), source.replace('>=128', '>=512'))

    def test_css_rule_candidate_has_explicit_bounded_profile(self):
        self.assertEqual(css_rule_target(False, False), 64)
        self.assertEqual(css_rule_target(True, False), 256)
        self.assertEqual(css_rule_target(True, True), 1024)

    def test_display_failure_diagnostic_reports_the_specific_computed_value(self):
        source='printf("LIBWEB|DENY|layout-display-unprovided\\n");VERIFY_NOT_REACHED();'
        self.assertIn('unsupported_display.bytes_as_string_view().characters_without_null_termination()', display_failure_diagnostic(source))
        self.assertIn('fflush(stdout)', display_failure_diagnostic(source))

    def test_flex_fallback_is_explicitly_block_container_only(self):
        source='if(display.is_flow_inside() || display.is_flow_root_inside() || display.is_contents())return document.heap().allocate<Layout::BlockContainer>(document,element,move(style));'
        candidate=flex_as_block_fallback(source)
        self.assertIn('if(display.is_flex_inside())return document.heap().allocate<Layout::BlockContainer>', candidate)
        self.assertNotIn('is_grid_inside', candidate)

if __name__ == '__main__':
    unittest.main()
