import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class ResponsiveImageProfileTests(unittest.TestCase):
    def test_image_profile_uses_upstream_source_set_for_srcset_and_sizes(self):
        profile = (HERE / "images_profile.py").read_text()
        self.assertIn("update_the_source_set(*this)", profile)
        self.assertIn("m_source_set", profile)
        self.assertIn("TagNames::picture", profile)
        self.assertIn("TagNames::source", profile)
        self.assertIn("client().device_pixel_ratio()", profile)
        self.assertIn("density>=target_density", profile)
        self.assertIn("m_current_request->current_pixel_density()", profile)
        self.assertIn("deferred_invoke", profile)
        self.assertNotIn("if(uses_srcset_or_picture())return {};", profile)

    def test_image_profile_links_upstream_sizes_media_and_sizing_algorithms(self):
        build = (HERE / "build.py").read_text()
        for source in ("FeatureQuery", "MediaQuery", "BooleanExpression", "Sizing"):
            self.assertIn(source, build)
        self.assertIn("allows_auto_sizes", (HERE / "images_profile.py").read_text())

    def test_srcset_and_sizes_attribute_mutations_restart_image_selection(self):
        profile = (HERE / "images_profile.py").read_text()
        self.assertIn("name==AttributeNames::srcset||name==AttributeNames::sizes", profile)

    def test_shared_image_requests_are_not_reused_across_cors_modes(self):
        profile = (HERE / "images_profile.py").read_text()
        self.assertIn("native_request_mode_matches(bool cors,bool credentialed) const", profile)
        self.assertIn("m_native_cors_mode==cors&&m_native_credentials==credentialed", profile)
        self.assertIn("&& it->value->native_request_mode_matches(cors,credentialed)", profile)
        self.assertIn("request->m_native_cors_mode=cors;request->m_native_credentials=credentialed", profile)

    def test_webidl_exposes_responsive_image_attributes(self):
        profile = (HERE / "images_profile.py").read_text()
        self.assertIn("attribute USVString srcset", profile)
        self.assertIn("attribute USVString sizes", profile)

    def test_vm_trial_checks_candidate_selection_and_srcset_mutation(self):
        checks = (HERE / "image_checks.inc").read_text()
        exercise = (HERE / "exercise.py").read_text()
        self.assertIn("image_trial==21", checks)
        self.assertIn("'srcset-width-sizes-dpr-and-fallback'", exercise)
        self.assertIn("assets/photo.jpg 96w, assets/alpha.png 192w", checks)

    def test_vm_trial_checks_picture_source_order_type_and_img_fallback(self):
        checks = (HERE / "image_checks.inc").read_text()
        exercise = (HERE / "exercise.py").read_text()
        self.assertIn("image_trial==22", checks)
        self.assertIn("'picture-source-order-type-and-fallback'", exercise)
        self.assertIn("createElement('picture')", checks)
        self.assertIn("createElement('source')", checks)
        self.assertIn("'image/unsupported'", checks)
        self.assertIn("fallback.src='assets/photo.jpg'", checks)

    def test_vm_trial_checks_live_source_attribute_updates(self):
        checks = (HERE / "image_checks.inc").read_text()
        exercise = (HERE / "exercise.py").read_text()
        self.assertIn("image_trial==23", checks)
        self.assertIn("'picture-source-mutation-reselects-image'", exercise)
        self.assertIn("first.srcset='assets/photo.jpg 1x'", checks)

    def test_source_elements_are_live_and_refresh_following_images(self):
        profile = (HERE / "images_profile.py").read_text()
        build = (HERE / "build.py").read_text()
        self.assertIn("create<HTML::HTMLSourceElement>", profile)
        self.assertIn("void HTMLSourceElement::attribute_changed", profile)
        self.assertIn("update_following_picture_images(*this)", profile)
        self.assertIn("'HTMLSourceElement'", profile)
        self.assertIn("'HTMLSourceElement'", build)

    def test_picture_elements_use_upstream_interface(self):
        profile = (HERE / "images_profile.py").read_text()
        images = (HERE / "images.cpp").read_text()
        checks = (HERE / "image_checks.inc").read_text()
        self.assertIn("create<HTML::HTMLPictureElement>", profile)
        self.assertIn("HTML/HTMLPictureElement", profile)
        self.assertIn("define_intrinsic_accessor(\"HTMLPictureElement\"", images)
        self.assertIn("define_intrinsic_accessor(\"HTMLSourceElement\"", images)
        self.assertIn("picture instanceof HTMLPictureElement", checks)
        self.assertIn("first instanceof HTMLSourceElement", checks)

    def test_vm_trial_checks_picture_media_matching(self):
        checks = (HERE / "image_checks.inc").read_text()
        exercise = (HERE / "exercise.py").read_text()
        self.assertIn("image_trial==24", checks)
        self.assertIn("'picture-media-selects-first-matching-source'", exercise)
        self.assertIn("tooWide.media='(min-width: 99999px)'", checks)

    def test_image_trial_hotkey_accepts_all_profiled_trials(self):
        painter = (HERE / "painter.cpp").read_text()
        self.assertIn("VERIFY(image_trial<=27)", painter)

    def test_image_inserted_after_picture_sources_reselects_candidate(self):
        profile = (HERE / "images_profile.py").read_text()
        self.assertIn("void HTMLImageElement::inserted()", profile)
        self.assertIn("Base::inserted();", profile)
        self.assertIn("update_the_image_data(true)", profile)

    def test_window_media_query_reports_real_viewport_dimensions(self):
        profile = (HERE / "images_profile.py").read_text()
        self.assertIn("Window::query_media_feature", profile)
        self.assertIn("CSS::MediaFeatureID::Width", profile)
        self.assertIn("CSS::FeatureValue::Type::Length", profile)

    def test_image_build_links_the_window_media_profile(self):
        build = (HERE / "build.py").read_text()
        self.assertIn("'MediaList','MediaQuery','Window','ElementFactory'", build)

    def test_image_build_replaces_stale_media_and_form_services(self):
        build = (HERE / "build.py").read_text()
        self.assertIn("NativeHeadlessServicesNoForms", build)
        self.assertIn("replace[str(media_query_object)]=byname['MediaQuery']", build)
        self.assertIn("replace[str(headless_services_object)]=byname['NativeHeadlessServicesNoForms']", build)

    def test_srcset_guest_regression_waits_for_async_candidates_to_settle(self):
        checks = (HERE / "image_checks.inc").read_text()
        self.assertIn("srcset-width-sizes-dpr-and-fallback", checks)
        self.assertIn("},12000);},120);return true;})())JS", checks)

    def test_callback_exceptions_use_upstream_global_reporting(self):
        profile = (HERE / "images_profile.py").read_text()
        build = (HERE / "build.py").read_text()
        self.assertIn("report_an_exception(completion.release_value())", profile)
        self.assertIn("abstract.replace(stub,replacement)", profile)
        self.assertIn("'ExceptionReport'", build)
        self.assertIn("'ErrorEvent','AbstractOperations','Environments'", build)
        self.assertIn("profile_AbstractOperations.cpp.o", build)
        self.assertIn("byname['AbstractOperations']", build)

    def test_legacy_image_constructor_is_linked_and_kept_in_intrinsics(self):
        build = (HERE / "build.py").read_text()
        self.assertIn("'ImageConstructor'", build)
        self.assertIn("Bindings/ImageConstructor.h", build)
        self.assertNotIn("blocks+=[found[0].replace(", build)

    def test_legacy_image_constructor_is_exposed_as_window_global(self):
        images = (HERE / "images.cpp").read_text()
        self.assertIn('define_intrinsic_accessor("Image"', images)
        self.assertIn('ensure_web_constructor<Bindings::HTMLImageElementPrototype>(realm,"Image"_fly_string)', images)

    def test_vm_trial_covers_upstream_image_constructor(self):
        checks = (HERE / "image_checks.inc").read_text()
        exercise = (HERE / "exercise.py").read_text()
        painter = (HERE / "painter.cpp").read_text()
        build = (HERE / "build.py").read_text()
        self.assertIn("image_trial==25", checks)
        self.assertIn("'legacy-image-constructor-load'", exercise)
        self.assertIn("getAttribute('width')==='192'", checks)
        self.assertIn("getAttribute('height')==='96'", checks)
        self.assertIn("VERIFY(image_trial<=27)", painter)
        self.assertIn("build/ladybird-native-window/Window.o", build)

    def test_upstream_image_decode_api_is_exposed_and_extracted(self):
        profile = (HERE / "images_profile.py").read_text()
        self.assertIn("Promise<undefined> decode()", profile)
        self.assertIn("HTMLImageElement::decode() const", profile)

    def test_vm_trial_covers_image_decode_promise(self):
        checks = (HERE / "image_checks.inc").read_text()
        exercise = (HERE / "exercise.py").read_text()
        painter = (HERE / "painter.cpp").read_text()
        self.assertIn("image_trial==26", checks)
        self.assertIn("'image-decode-promise-resolves'", exercise)
        self.assertIn("VERIFY(image_trial<=27)", painter)

    def test_vm_trial_covers_decode_rejection_for_broken_image(self):
        checks = (HERE / "image_checks.inc").read_text()
        exercise = (HERE / "exercise.py").read_text()
        painter = (HERE / "painter.cpp").read_text()
        self.assertIn("image_trial==27", checks)
        self.assertIn("'image-decode-rejects-broken'", exercise)
        self.assertIn("VERIFY(image_trial<=27)", painter)

    def test_promise_jobs_without_a_handler_realm_use_the_active_document_context(self):
        build = (HERE / "build.py").read_text()
        self.assertIn("window_host.replace('VERIFY(realm);GC::Ptr", build)
        self.assertIn("if(realm)settings=", build)
        self.assertIn("active_document=GC::Weak<DOM::Document>{*document}", build)

    def test_picture_error_diagnostic_uses_supported_single_parameter_arrow(self):
        checks = (HERE / "image_checks.inc").read_text()
        self.assertIn("'error',(e)=>__imageRegression", checks)
        self.assertNotIn("'error',e=>__imageRegression", checks)

    def test_full_acceptance_records_all_extended_image_regressions(self):
        record = (HERE / "record.py").read_text()
        for label in (
            "srcset-width-sizes-dpr-and-fallback",
            "picture-source-order-type-and-fallback",
            "picture-source-mutation-reselects-image",
            "picture-media-selects-first-matching-source",
            "legacy-image-constructor-load",
            "image-decode-promise-resolves",
            "image-decode-rejects-broken",
        ):
            self.assertIn(label, record)
        self.assertNotIn("no responsive srcset/picture or Image() legacy constructor", record)


if __name__ == "__main__":
    unittest.main()
