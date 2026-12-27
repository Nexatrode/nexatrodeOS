import re


def html_only_parse_fragment(source: str) -> str:
    pattern = re.compile(
        r"    // 3\. If context's node document is an XML document, then set newChildren to the result of invoking the XML fragment parsing algorithm given context and markup\.\n"
        r"    if \(document\(\)\.is_xml_document\(\)\) \{\n"
        r"        new_children = TRY\(XMLFragmentParser::parse_xml_fragment\(\*this, markup\)\);\n"
        r"    \}\n"
        r"    // 4\. Otherwise, set newChildren to the result of invoking the HTML fragment parsing algorithm given context, markup, false, and scriptingMode\.\n"
        r"    else \{\n"
        r"        (new_children = TRY\(HTML::HTMLParser::parse_html_fragment\(\*this, markup, HTML::HTMLParser::AllowDeclarativeShadowRoots::No, scripting_mode\)\);)\n"
        r"    \}\n"
    )
    matches = list(pattern.finditer(source))
    assert len(matches) == 1, 'upstream parse_fragment branch changed'
    html_parser_call = matches[0].group(1)
    replacement = (
        "    // The native browser profile only creates HTML documents. Reject XML fragment parsing explicitly; "
        "the XML builder currently depends on host file/time services.\n"
        "    if (document().is_xml_document())\n"
        "        return WebIDL::NotSupportedError::create(realm(), \"XML fragment parsing is not supported by this profile\"_utf16);\n"
        f"    {html_parser_call}\n"
    )
    source = source[:matches[0].start()] + replacement + source[matches[0].end():]
    source = '#include <LibWeb/HTMLTokenizerRustFFI.h>\n' + source
    parser_call = "new_children = TRY(HTML::HTMLParser::parse_html_fragment(*this, markup, HTML::HTMLParser::AllowDeclarativeShadowRoots::No, scripting_mode));"
    assert source.count(parser_call) == 1, 'upstream HTML fragment parser call changed'
    diagnostic = '''auto* diagnostic_tokenizer = rust_html_tokenizer_create_from_utf8(reinterpret_cast<uint8_t const*>(markup.characters_without_null_termination()), markup.length());
    RustFfiToken diagnostic_first_token {};
    auto has_diagnostic_token = rust_html_tokenizer_next_token(diagnostic_tokenizer, &diagnostic_first_token, false, false);
    dbgln("ADJ|TOKEN|has={} type={}", has_diagnostic_token, diagnostic_first_token.token_type);
    rust_html_tokenizer_destroy(diagnostic_tokenizer);
    '''
    source = source.replace(parser_call, diagnostic + parser_call + '\n    dbgln("ADJ|PARSE|markup-bytes={} nodes={}", markup.length(), new_children.size());')
    return source
