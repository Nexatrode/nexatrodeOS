# SPDX-License-Identifier: BSD-2-Clause
"""Keep upstream fragment-created scripts inert in the windowless native parser."""


def adapt(source):
    early_return = '    if(!document().window())return;\n'
    link_branch = '''    if (element.local_name() == HTML::TagNames::link && element.namespace_uri() == Namespace::HTML) {
        // AD-HOC: Let <link> elements know which document they were originally parsed for.
        //         This is used for the render-blocking logic.
        auto& link_element = as<HTMLLinkElement>(element);
        link_element.set_parser_document({}, document());
        link_element.set_was_enabled_when_created_by_parser({}, !element.has_attribute(HTML::AttributeNames::disabled));
        return;
    }
'''
    link_branch_windowless = '''    if (element.local_name() == HTML::TagNames::link && element.namespace_uri() == Namespace::HTML) {
        // Link parser metadata is specific to a live Window. Fragment documents
        // intentionally have none, and must still process inert script nodes.
        if (document().window()) {
            auto& link_element = as<HTMLLinkElement>(element);
            link_element.set_parser_document({}, document());
            link_element.set_was_enabled_when_created_by_parser({}, !element.has_attribute(HTML::AttributeNames::disabled));
        }
        return;
    }
'''
    assert source.count(early_return) == 1
    assert source.count(link_branch) == 1
    source = source.replace(early_return, '').replace(link_branch, link_branch_windowless)
    document_assignment = '''    if (m_scripting_mode != ParserScriptingMode::Fragment)
        script_element.set_parser_document(Badge<HTMLParser> {}, document());'''
    guarded_assignment = '''    if (m_scripting_mode != ParserScriptingMode::Fragment && document().window())
        script_element.set_parser_document(Badge<HTMLParser> {}, document());'''
    assert source.count(document_assignment) == 1
    source = source.replace(document_assignment, guarded_assignment)
    generic_script_guard = '''    if (element.local_name() != HTML::TagNames::script || element.namespace_uri() != Namespace::HTML)
        return;'''
    typed_script_guard = '''    if (element.local_name() != HTML::TagNames::script || element.namespace_uri() != Namespace::HTML || !is<HTMLScriptElement>(element))
        return;'''
    assert source.count(generic_script_guard) == 1
    source = source.replace(generic_script_guard, typed_script_guard)
    inert_mark = '''    if (m_scripting_mode == ParserScriptingMode::Inert)
        script_element.set_already_started(Badge<HTMLParser> {}, true);'''
    assert source.count(inert_mark) == 1
    # Keep the inert mark reachable for windowless fragment documents.
    assert source.index(guarded_assignment) < source.index(inert_mark)
    return source
