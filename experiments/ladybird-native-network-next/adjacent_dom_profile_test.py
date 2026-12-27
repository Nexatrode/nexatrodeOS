import unittest

from adjacent_dom_profile import html_only_parse_fragment


class HTMLOnlyFragmentProfileTests(unittest.TestCase):
    def test_rejects_xml_and_keeps_upstream_html_fragment_parser(self):
        source = '''WebIDL::ExceptionOr<GC::Ref<DOM::DocumentFragment>> Element::parse_fragment(StringView markup, HTML::ParserScriptingMode scripting_mode)
{
    Vector<GC::Root<Node>> new_children;
    // 3. If context's node document is an XML document, then set newChildren to the result of invoking the XML fragment parsing algorithm given context and markup.
    if (document().is_xml_document()) {
        new_children = TRY(XMLFragmentParser::parse_xml_fragment(*this, markup));
    }
    // 4. Otherwise, set newChildren to the result of invoking the HTML fragment parsing algorithm given context, markup, false, and scriptingMode.
    else {
        new_children = TRY(HTML::HTMLParser::parse_html_fragment(*this, markup, HTML::HTMLParser::AllowDeclarativeShadowRoots::No, scripting_mode));
    }
    return realm().create<DOM::DocumentFragment>(document());
}'''

        candidate = html_only_parse_fragment(source)

        self.assertIn('document().is_xml_document()', candidate)
        self.assertIn('WebIDL::NotSupportedError::create', candidate)
        self.assertNotIn('XMLFragmentParser::parse_xml_fragment', candidate)
        self.assertIn('HTML::HTMLParser::parse_html_fragment', candidate)

    def test_fails_closed_if_upstream_fragment_branch_changes(self):
        with self.assertRaisesRegex(AssertionError, 'upstream parse_fragment'):
            html_only_parse_fragment('void Element::parse_fragment() {}')


if __name__ == '__main__':
    unittest.main()
