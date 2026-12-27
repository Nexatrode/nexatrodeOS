#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Keep the desktop site profile aligned with the complete inherited image suite."""
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class ImageTrialCoverage(unittest.TestCase):
    def test_native_sites_factory_creates_real_picture_and_source_elements(self):
        factory = (HERE / "element_factory.cpp").read_text()
        self.assertIn('#include <LibWeb/HTML/HTMLPictureElement.h>', factory)
        self.assertIn('#include <LibWeb/HTML/HTMLSourceElement.h>', factory)
        self.assertIn('local=="picture"sv)return document.realm().create<HTML::HTMLPictureElement>', factory)
        self.assertIn('local=="source"sv)return document.realm().create<HTML::HTMLSourceElement>', factory)

    def test_legacy_image_constructor_is_linked_into_sites_profile(self):
        build = (HERE / "build.py").read_text()
        self.assertIn("<LibWeb/Bindings/ImageConstructor.h>", build)
        self.assertNotIn("replace('    auto legacy_constructor = realm.create<ImageConstructor>", build)

    def test_every_inherited_image_trial_has_a_native_fixture(self):
        checks = (HERE / "image_checks.inc").read_text()
        cases = sorted({int(value) for value in re.findall(r"image_trial==(\d+)", checks)})
        self.assertEqual(cases, list(range(1, 29)))

    def test_extended_upstream_image_features_are_exercised(self):
        checks = (HERE / "image_checks.inc").read_text()
        for label in (
            "srcset-width-sizes-dpr-and-fallback",
            "picture-source-order-type-and-fallback",
            "picture-source-mutation-reselects-image",
            "picture-media-selects-first-matching-source",
            "source-interface",
            "legacy-image-constructor-load",
            "image-decode-promise-resolves",
            "image-decode-rejects-broken",
        ):
            self.assertIn(label, checks)

    def test_native_input_admits_the_full_suite(self):
        painter = (HERE / "painter.cpp").read_text()
        self.assertIn("VERIFY(image_trial<=28)", painter)
        self.assertNotIn("VERIFY(image_trial<=20)", painter)

    def test_focused_image_run_initializes_scanout_evidence(self):
        exercise = (HERE.parent / "ladybird-native-images" / "exercise.py").read_text()
        self.assertIn("if scripts_only:result={'checks':[],'scanout_sha256':{}}", exercise)

    def test_script_or_image_subset_run_returns_after_selected_suites(self):
        exercise = (HERE / "exercise.py").read_text()
        self.assertIn("if args and args[0] and not parser_blocking_only:", exercise)
        self.assertIn("selected_suite_only=True", exercise)
        self.assertIn("scripts_only=not bool(args[2])", exercise)
        self.assertIn("images_only=bool(args[2])", exercise)

    def test_gc_image_slot_stress_has_a_bounded_extended_wait(self):
        exercise = (HERE.parent / "ladybird-native-images" / "exercise.py").read_text()
        self.assertIn("def regression_wait_timeout(label):", exercise)
        self.assertIn("return 180 if label=='collected-element-slots-reused' else 65", exercise)
        self.assertIn("regression_wait_timeout(label)", exercise)

    def test_srcset_sequence_allows_slow_sequential_image_loads(self):
        checks = (HERE / "image_checks.inc").read_text()
        self.assertIn("if(loads<3)__imageRegression('srcset-width-sizes-dpr-and-fallback',false);},12000)", checks)

    def test_cache_quota_trial_has_a_bounded_extended_wait(self):
        exercise = (HERE.parent / "ladybird-native-images" / "exercise.py").read_text()
        self.assertIn("def image_check_timeout(trial):", exercise)
        self.assertIn("return 180 if trial==11 else 65", exercise)
        self.assertIn("image_check_timeout(trial)", exercise)

    def test_https_supersession_wait_allows_slow_disposable_guest_dispatch(self):
        exercise = (HERE / "exercise.py").read_text()
        self.assertIn("end=time.monotonic()+30", exercise)

    def test_inert_svg_is_checked_as_a_safe_page_not_a_parse_error(self):
        exercise = (HERE / "exercise.py").read_text()
        self.assertIn("origin+'/unsupported-svg.html'", exercise)
        self.assertIn("SITE|PAGE-ERROR' not in output()[start:]", exercise)


if __name__ == "__main__":
    unittest.main()
