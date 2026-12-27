#!/usr/bin/env python3
"""Regression test for rooting an image observer's layout owner."""

import unittest

from layout_image_observer_profile import adapt_image_observer_method


METHOD = """void NodeWithStyle::ImageObserver::image_style_value_did_update(CSS::ImageStyleValue&)
{
    VERIFY(m_owner);
    for (auto& paintable : m_owner->paintables())
        paintable->set_needs_repaint();
    if (m_owner->is_body()) {
        auto* html = m_owner->document().html_element();
        if (html)
            html->set_needs_repaint();
    }
}
"""


class LayoutImageObserverProfile(unittest.TestCase):
    def test_callback_roots_owner_before_any_reentrant_repaint(self):
        adapted = adapt_image_observer_method(METHOD)
        self.assertLess(adapted.index("GC::Ref<NodeWithStyle> owner"), adapted.index("owner->paintables()"))
        self.assertIn("owner->is_body()", adapted)
        self.assertNotIn("m_owner->", adapted)

    def test_fails_closed_if_upstream_callback_changes(self):
        with self.assertRaises(AssertionError):
            adapt_image_observer_method("void callback() {}")


if __name__ == "__main__":
    unittest.main()
