import unittest

import svg_image_candidate


class SvgImageCandidateTest(unittest.TestCase):
    def candidate_source(self):
        return '''GC::Ptr<HTML::DecodedImageData> decode(JS::Realm& realm,StringView mime,ReadonlyBytes bytes){
 if(mime!="image/png"sv && mime!="image/jpeg"sv){printf("IMAGE|ERROR|mime\\n");return nullptr;}
}
void fetch(HTML::ImageRequest& request,JS::Realm& realm){const_cast<HTML::SharedResourceRequest*>(request.shared_resource_request().ptr())->native_fetch(realm);}
'''

    def test_rasterizer_is_bounded_and_rejects_active_or_external_content(self):
        source = svg_image_candidate.image_source(self.candidate_source())
        for token in (
            "bytes.size()>65536",
            "min(128u,source_width.value())",
            "min(128u,source_height.value())",
            "<!DOCTYPE",
            "<script",
            "href=",
            "onload",
            "url("
        ):
            self.assertIn(token, source)

    def test_only_supported_rectangles_are_rasterized(self):
        source = svg_image_candidate.image_source(self.candidate_source())
        self.assertIn("<rect", source)
        self.assertIn("IMAGE|ERROR|svg-unsupported", source)
        self.assertIn("image/svg+xml", source)

    def test_local_linear_gradient_paint_is_supported_without_opening_external_urls(self):
        source = svg_image_candidate.image_source(self.candidate_source())
        for token in (
            "<linearGradient",
            "<stop",
            "stop-color",
            "url(#",
            "svg_gradient_color",
            "IMAGE|GRADIENT|count=",
        ):
            self.assertIn(token, source)
        self.assertIn("svg_local_paint_id", source)
        self.assertIn("svg_has_url_paint", source)
        self.assertIn("svg-external-or-unknown-paint-reference", source)

    def test_image_fetch_diagnostics_include_the_requested_resource_url(self):
        source = svg_image_candidate.image_source(self.candidate_source())
        self.assertIn("IMAGE|FETCH|url=%s", source)

    def test_bounded_svg_subset_supports_multiple_user_space_gradients_and_local_symbol_use(self):
        source = svg_image_candidate.image_source(self.candidate_source())
        for token in (
            "SvgLinearGradient gradients[8]",
            "userSpaceOnUse",
            "<symbol",
            "<use",
            "xlink:href",
            "svg-symbol-path-limit",
            "svg-gradient-count-limit",
            "gradient.user_space",
            "if(user_space)return {};",
            "gradient.user_space&&(!svg_attribute(tag,\"x1\"sv).has_value()",
            "svg-symbol-use-reference",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
