from pathlib import Path
import tempfile
import unittest

from traversable_history_profile import emit


class TraversableHistoryProfileTest(unittest.TestCase):
    def test_keeps_upstream_traversal_and_native_viewport_factory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            upstream = root / "TraversableNavigable.cpp"
            viewport = root / "NativeViewport.cpp"
            upstream.write_text('''namespace Web::HTML {
void TraversableNavigable::traverse_the_history_by_delta(int delta, GC::Ptr<DOM::Document> document) {
    apply_the_traverse_history_step(delta, {}, {}, UserNavigationInvolvement::None, {});
}
}
''')
            viewport.write_text('''namespace Web::HTML {
GC::Ref<TraversableNavigable> TraversableNavigable::create_native_layout_viewport(GC::Ref<Page> page,GC::Ref<DOM::Document> document) {
    auto viewport=page->heap().allocate<TraversableNavigable>(page);
    auto entry=viewport->active_session_history_entry();VERIFY(entry);
    viewport->m_session_history_entries.append(*entry);
    return viewport;
}
}
''')

            generated = emit(upstream, viewport)

        self.assertIn("apply_the_traverse_history_step(delta", generated)
        self.assertIn("create_native_layout_viewport", generated)
        self.assertIn("m_session_history_entries.append(*entry)", generated)
        self.assertEqual(generated.count("void TraversableNavigable::traverse_the_history_by_delta"), 1)


if __name__ == "__main__":
    unittest.main()
