import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class LadybirdFormInputContractTest(unittest.TestCase):
    def test_public_https_fixture_verifies_real_form_enter_submission(self):
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()

        self.assertIn('<form id="entry">', fixture)
        self.assertIn("e.submitter===button", fixture)
        self.assertIn("click_control('tap');wait(r'NHTTPS\\|CHECK\\|click\\|ok=1',start);wait(r'NHTTPS\\|CHECK\\|implicit-submit\\|ok=1',start)", exercise)
        self.assertIn("key('ret');wait(r'NHTTPS\\|CHECK\\|implicit-submit\\|ok=1'", exercise)

    def test_native_build_links_upstream_pointer_event_dependencies(self):
        source = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()

        self.assertIn("PointerEventImplementation", source)
        self.assertIn("UIEvents/PointerEvent.cpp", source)
        self.assertIn("binding_PointerEvent", source)
        self.assertIn("Bindings/PointerEvent.cpp", source)
        self.assertIn("'HTMLCollection','PointerEvent'", source)

    def test_native_pointer_events_follow_layout_targets_and_release_clicks(self):
        source = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()

        self.assertIn("struct PointerHit", source)
        self.assertIn("pointer_target_at", source)
        self.assertIn("PointerEvent::create", source)
        self.assertIn('"pointermove"_fly_string', source)
        self.assertIn('"pointerdown"_fly_string', source)
        self.assertIn('"pointerup"_fly_string', source)
        self.assertIn("mouse_down_href=hit->href", source)
        self.assertIn("finish_pointer_click", source)
        self.assertIn("MouseEvent::create", source)
        self.assertIn('"mousedown"_fly_string', source)
        self.assertIn('"mouseup"_fly_string', source)
        self.assertIn('"click"_fly_string', source)
        self.assertIn("pointer_buttons", source)
        self.assertNotIn("Page::handle_mousemove", source)

    def test_native_window_realm_uses_upstream_secure_context_algorithm(self):
        profile = (ROOT / "experiments/ladybird-native-sites/prepare.py").read_text()
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()

        self.assertIn("SecureContexts::is_url_potentially_trustworthy", profile)
        self.assertIn("SecureContexts/AbstractOperations.cpp", build)

    def test_enter_uses_upstream_implicit_form_submission(self):
        source = (ROOT / "experiments/ladybird-native-sites/forms.inc").read_text()
        enter_branch = source.split("if(code==28){", 1)[1].split("return true;}", 1)[0]

        self.assertIn("input->form()", enter_branch)
        self.assertIn("implicitly_submit_form()", enter_branch)
        self.assertIn("form->default_button()", enter_branch)
        self.assertIn('mouse_event(default_button_element,"click"_fly_string,false)', enter_branch)
        self.assertNotIn('control("save"sv)', enter_branch)
        self.assertIn("submitted.is_exception()", enter_branch)
        self.assertIn("exception_to_throw_completion(doc.vm(),submitted.release_error())", enter_branch)
        self.assertIn("report_an_exception(exception.release_value())", enter_branch)

if __name__ == "__main__":
    unittest.main()
