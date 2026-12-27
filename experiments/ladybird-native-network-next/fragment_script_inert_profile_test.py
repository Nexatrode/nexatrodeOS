# SPDX-License-Identifier: BSD-2-Clause
import unittest
from pathlib import Path

from fragment_script_inert_profile import adapt


class FragmentScriptInertProfileTest(unittest.TestCase):
    def test_windowless_fragment_marks_typed_scripts_without_casting_generic_nodes(self):
        root = Path(__file__).resolve().parents[2]
        source = (root / 'build/ladybird-native-fragments/HTMLParser.cpp').read_text()
        adapted = adapt(source)
        self.assertNotIn('    if(!document().window())return;', adapted)
        self.assertIn('if (document().window()) {\n            auto& link_element', adapted)
        self.assertIn('element.namespace_uri() != Namespace::HTML || !is<HTMLScriptElement>(element)', adapted)
        self.assertIn('m_scripting_mode == ParserScriptingMode::Inert)\n        script_element.set_already_started', adapted)
        self.assertIn('m_scripting_mode != ParserScriptingMode::Fragment && document().window()', adapted)


if __name__ == '__main__':
    unittest.main()
