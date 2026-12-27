#!/usr/bin/env python3
"""Regression test for mutation-safe CSS image observer dispatch."""

import unittest

from image_observer_profile import adapt_image_observer_dispatch


UPSTREAM = """void load()
{
                for (auto* client : self.m_clients)
                    client->image_style_value_did_update(self);
                    for (auto* client : self.m_clients) {
                        if (auto document = client->document()) {
                            start_animation_timer_if_needed(*document);
                            break;
                        }
                    }
}
"""


class ImageObserverProfile(unittest.TestCase):
    def test_callbacks_use_snapshots_and_skip_unregistered_clients(self):
        adapted = adapt_image_observer_dispatch(UPSTREAM)
        self.assertIn("auto clients_to_update = self.m_clients;", adapted)
        self.assertIn("if (self.m_clients.contains(client))", adapted)
        self.assertIn("auto clients_to_animate = self.m_clients;", adapted)
        self.assertIn("if (!self.m_clients.contains(client))", adapted)
        self.assertNotIn("for (auto* client : self.m_clients)", adapted)

    def test_fails_closed_if_upstream_loop_shape_changes(self):
        with self.assertRaises(AssertionError):
            adapt_image_observer_dispatch("void load() {}")


if __name__ == "__main__":
    unittest.main()
