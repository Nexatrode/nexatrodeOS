# SPDX-License-Identifier: BSD-2-Clause
import tempfile
import unittest
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inner_html_candidate import adapt_element_fragment_parser, prepare_accumulated_visual_context_candidate, prepare_csp_report_broker, prepare_intrinsics_extension_candidate, prepare_navigable_methods_candidate, prepare_trusted_types_candidate, should_compile_target


ROOT = Path(__file__).resolve().parents[2]


class CSPReportBrokerCandidateTest(unittest.TestCase):
    def test_partial_candidate_build_recompiles_element_inner_html_binding(self):
        self.assertTrue(should_compile_target("binding_Element", {"binding_Window"}, True))
        self.assertFalse(should_compile_target("binding_Element", {"binding_Window"}, False))
        self.assertTrue(should_compile_target("binding_Window", {"binding_Window"}, True))

    def test_candidate_navigable_adapter_exports_only_missing_upstream_methods(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            source = stage / "Navigable.cpp"
            source.write_text("""#include <LibWeb/HTML/Navigable.h>
namespace Web::HTML {
void Navigable::set_has_session_history_entry_and_ready_for_navigation() { }
bool Navigable::is_focused() const { return false; }
void Navigable::clear_navigation_load_event_guard() { m_navigation_load_event_guard.clear(); }
bool Navigable::has_inclusive_ancestor_with_visibility_hidden() const { return false; }
void Navigable::scroll_offset_did_change() { }
void Navigable::perform_scroll_of_viewport_scrolling_box(CSSPixelPoint) { }
GC::Ref<WebIDL::Promise> Navigable::perform_a_scroll_of_the_viewport(CSSPixelPoint) { return {}; }
void Navigable::unneeded_upstream_method() { }
}
""")
            candidate = prepare_navigable_methods_candidate(stage, source).read_text()

        self.assertIn("Navigable::is_focused() const", candidate)
        self.assertIn("Navigable::clear_navigation_load_event_guard", candidate)
        self.assertIn("Navigable::perform_scroll_of_viewport_scrolling_box", candidate)
        self.assertIn("Navigable::perform_a_scroll_of_the_viewport", candidate)
        self.assertNotIn("unneeded_upstream_method", candidate)

    def test_candidate_fragment_parser_calls_upstream_html_parser(self):
        source = """WebIDL::ExceptionOr<GC::Ref<DOM::DocumentFragment>> Element::parse_fragment(StringView markup, HTML::ParserScriptingMode scripting_mode)
{
    VERIFY(scripting_mode == HTML::ParserScriptingMode::Inert || scripting_mode == HTML::ParserScriptingMode::Fragment);
    if (document().is_xml_document())
        return WebIDL::NotSupportedError::create(realm(), \"XML fragment parsing is not supported by this profile\"_utf16);
    return NativeHTML::parse_fragment(*this, markup);
}
"""
        adapted = adapt_element_fragment_parser(source)
        self.assertIn("HTML::HTMLParser::parse_html_fragment(\n        *this, markup", adapted)
        self.assertIn("return fragment;", adapted)
        self.assertNotIn("NativeHTML::parse_fragment", adapted)

    def test_candidate_visual_context_preserves_resolved_filters_for_bounded_raster(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            source = stage / "AccumulatedVisualContext.cpp"
            source.write_text("""#include <LibWeb/Painting/AccumulatedVisualContext.h>
namespace Web::Painting {
AccumulatedVisualContextTree build_accumulated_visual_context_tree(ViewportPaintable& viewport_paintable)
{
    auto make_effects_data = [&](PaintableBox const& box) -> Optional<EffectsData> {
        auto const& computed_values = box.computed_values();
        auto gfx_filter = to_gfx_filter(box.filter(), pixel_ratio);
        EffectsData effects { computed_values.opacity(), mix_blend_mode_to_compositing_and_blending_operator(computed_values.mix_blend_mode()), move(gfx_filter) };
        return effects;
    };
    viewport_paintable.for_each_in_subtree_of_type<PaintableBox>([&](auto& paintable_box) {
        // Resolve filters before make_effects_data reads them.
        auto const& paintable_box_computed_values = paintable_box.computed_values();
        if (paintable_box_computed_values.filter().has_filters())
            paintable_box.set_filter(resolve_css_filter(paintable_box_computed_values.filter(), paintable_box));
        else
            paintable_box.set_filter({});
        // FIXME: Support other geometry boxes. See: https://drafts.fxtf.org/css-masking/#typedef-geometry-box
        if (auto const& clip_path = computed_values.clip_path(); clip_path.has_value() && clip_path->is_basic_shape()) {
            auto path = clip_path->basic_shape().to_path({}, paintable_box.layout_node());
            own_state = append_node(own_state, ClipPathData { move(path), {}, Gfx::WindingRule::Nonzero });
        }
        paintable_box.set_accumulated_visual_context(own_state);
    });
}
}
""")
            adapted = prepare_accumulated_visual_context_candidate(stage, source).read_text()

        self.assertIn("move(gfx_filter)", adapted)
        self.assertIn("auto gfx_filter = to_gfx_filter(box.filter(), pixel_ratio);", adapted)
        self.assertIn("resolve_css_filter(paintable_box_computed_values.filter(), paintable_box)", adapted)
        self.assertNotIn("basic_shape.to_path", adapted)

    def test_intrinsics_extension_does_not_duplicate_upstream_layer_prototypes(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            source = stage / "StyleIntrinsics.cpp"
            source.write_text("#include <LibWeb/Bindings/Intrinsics.h>\nnamespace Web::Bindings {\n}\n")
            adapted = prepare_intrinsics_extension_candidate(stage, source).read_text()

        self.assertIn("create_web_prototype_and_constructor<VisualViewportPrototype>", adapted)
        self.assertIn("#include <LibWeb/Bindings/VisualViewport.h>", adapted)
        for name in ("CSSLayerBlockRule", "CSSLayerStatementRule"):
            self.assertNotIn(f"create_web_prototype_and_constructor<{name}Prototype>", adapted)
            self.assertNotIn(f"#include <LibWeb/Bindings/{name}.h>", adapted)

    def test_report_broker_adapter_preserves_native_queue_cancel_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            (stage / "profile").mkdir()
            source, _ = prepare_csp_report_broker(stage, HERE / "broker.cpp", HERE / "broker.h")
            adapted = source.read_text()

        self.assertIn('printf("NHTTPS|CANCEL|queued|ticket=%u\\n",ticket);', adapted)
        self.assertIn("queue.remove(i);wipe_request_body(*job);", adapted)
        self.assertIn("r->command=(command==1&&job&&job->csp_report)?3:command;", adapted)
        self.assertIn('if(url.scheme()!="https"sv||body.is_empty()||body.size()>16384||!allowed(url)||!can_queue_resource())', adapted)
        self.assertIn('if(job->csp_report&&HTTPSPolicy::redirect(r->status))', adapted)
        self.assertIn('if(command==1&&!job->request_body.is_empty())', adapted)

    def test_trusted_types_adapter_leaves_mutation_observer_service_to_its_upstream_unit(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            (stage / "profile").mkdir()
            scope = stage / "source/Libraries/LibWeb/HTML/WindowOrWorkerGlobalScope.cpp"
            scope.parent.mkdir(parents=True)
            scope.write_text(
                "GC::Ref<TrustedTypes::TrustedTypePolicyFactory> "
                "WindowOrWorkerGlobalScopeMixin::trusted_types() { return {}; }\n"
            )
            services = stage / "headless_services.cpp"
            services.write_text(
                "WebIDL::ExceptionOr<Utf16String> "
                "get_trusted_types_compliant_attribute_value() { return {}; }\n"
                "void queue_mutation_observer_microtask() { }\n"
                "void invalidate_style_after_custom_element_state_change(Element&) { }\n"
                "void HTMLFormElement::add_associated_element(Badge<FormAssociatedElement>, HTMLElement&) { }\n"
                "void HTMLFormElement::remove_associated_element(Badge<FormAssociatedElement>, HTMLElement&) { }\n"
                "void keep_other_headless_service() { }\n"
            )
            _, adapted_services, _ = prepare_trusted_types_candidate(stage, services)
            adapted = adapted_services.read_text()

        self.assertNotIn("get_trusted_types_compliant_attribute_value", adapted)
        self.assertNotIn("queue_mutation_observer_microtask", adapted)
        self.assertNotIn("invalidate_style_after_custom_element_state_change", adapted)
        self.assertNotIn("HTMLFormElement::add_associated_element", adapted)
        self.assertNotIn("HTMLFormElement::remove_associated_element", adapted)
        self.assertIn("keep_other_headless_service", adapted)


if __name__ == "__main__":
    unittest.main()
