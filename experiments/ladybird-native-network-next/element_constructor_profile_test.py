import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ElementConstructorProfileTest(unittest.TestCase):
    def test_dom_interface_intrinsics_and_global_accessors_are_in_candidate(self):
        candidate = (ROOT / "experiments/ladybird-native-network-next/build_tokenizer_candidate.py").read_text()
        runtime = (ROOT / "experiments/ladybird-native-network-next/runtime_smoke.py").read_text()
        fixtures = (ROOT / "experiments/ladybird-native-network-next/net_fixture_server.py").read_text()
        layout_intrinsics = (ROOT / "build/ladybird-native-layout/profile/Intrinsics.cpp").read_text()
        self.assertIn("create_web_prototype_and_constructor<EventTargetPrototype>", layout_intrinsics)
        self.assertIn("create_web_prototype_and_constructor<NodePrototype>", layout_intrinsics)
        self.assertIn("create_web_prototype_and_constructor<ElementPrototype>", layout_intrinsics)
        self.assertIn("EventTargetPrototype", candidate)
        self.assertIn("NodePrototype", candidate)
        self.assertIn("ElementPrototype", candidate)
        self.assertIn('"Node"_utf16_fly_string', candidate)
        self.assertIn('"Element"_utf16_fly_string', candidate)
        self.assertIn("LADYBIRD_ELEMENT_GLOBAL_TEST", runtime)
        self.assertIn("/element-global.html", fixtures)


if __name__ == "__main__":
    unittest.main()
