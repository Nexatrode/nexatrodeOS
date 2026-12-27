"""Restore upstream CSP inline checks in the native classic-script adapter."""


def native_inline_script_csp_profile(source: str) -> str:
    include = "#include <LibWeb/ContentSecurityPolicy/BlockingAlgorithms.h>"
    if include not in source:
        source = include + "\n" + source
    marker = '''auto source_text_utf8=m_script_text.to_utf8_but_should_be_ported_to_utf16();
        if(source_text_utf8.bytes_as_string_view().length()>16384){NativePage::fail("Inline script exceeds the native source limit");return;}
        auto classic=ClassicScript::create'''
    replacement = '''auto source_text_utf8=m_script_text.to_utf8_but_should_be_ported_to_utf16();
        if(source_text_utf8.bytes_as_string_view().length()>16384){NativePage::fail("Inline script exceeds the native source limit");return;}
        if(ContentSecurityPolicy::should_elements_inline_type_behavior_be_blocked_by_content_security_policy(
                realm(),*this,ContentSecurityPolicy::Directives::Directive::InlineType::Script,source_text_utf8)
            ==ContentSecurityPolicy::Directives::Directive::Result::Blocked){
            printf("CSP|INLINE|BLOCKED\\n");return;
        }
        auto classic=ClassicScript::create'''
    if "CSP|INLINE|BLOCKED" in source:
        assert replacement in source, "native inline CSP script profile is incomplete"
        return source
    count = source.count(marker)
    assert count == 1, f"native inline-script preparation marker occurred {count} times"
    return source.replace(marker, replacement)
