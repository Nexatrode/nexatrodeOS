#!/usr/bin/env python3
import unittest
from tag_bindings import configure_domtokenlist_bindings, configure_location_bindings, configure_query_selector_bindings

class QuerySelectorBindingTests(unittest.TestCase):
    def test_element_exposes_domtokenlist_class_list(self):
        profiles = {'DOM/Element': ''}
        configure_domtokenlist_bindings(profiles)
        self.assertIn('[SameObject] readonly attribute DOMTokenList classList;', profiles['DOM/Element'])

    def test_location_exposes_read_only_path_and_query(self):
        profiles = {}
        configure_location_bindings(profiles)
        self.assertIn('[LegacyUnforgeable] readonly attribute USVString pathname;', profiles['HTML/Location'])
        self.assertIn('[LegacyUnforgeable] readonly attribute USVString search;', profiles['HTML/Location'])

    def test_uses_upstream_parent_node_and_node_list_webidl(self):
        profiles = {'DOM/Document': '', 'DOM/Element': ''}
        configure_query_selector_bindings(profiles)
        for interface in ('DOM/Document', 'DOM/Element'):
            self.assertIn('[NewObject] NodeList querySelectorAll(DOMString selectors);', profiles[interface])
            self.assertIn('Element? querySelector(DOMString selectors);', profiles[interface])
        self.assertIn('getter Node? item(unsigned long index);', profiles['DOM/NodeList'])
        self.assertIn('readonly attribute unsigned long length;', profiles['DOM/NodeList'])

if __name__ == '__main__':
    unittest.main()
