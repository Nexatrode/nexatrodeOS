"""Route the custom headless inline-script path through upstream CSP checks."""


def native_headless_inline_csp_profile(source: str) -> str:
    include = '#include <LibWeb/ContentSecurityPolicy/BlockingAlgorithms.h>'
    if include not in source:
        source = include + "\n" + source
    marker = '''auto source=script.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();
 auto parsed=JS::Script::parse(source,document.realm(),"native-inline.js"sv);'''
    replacement = '''auto source=script.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();
 if(document.window()&&Web::ContentSecurityPolicy::should_elements_inline_type_behavior_be_blocked_by_content_security_policy(
        document.realm(),script,Web::ContentSecurityPolicy::Directives::Directive::InlineType::Script,source)
    ==Web::ContentSecurityPolicy::Directives::Directive::Result::Blocked){
  printf("CSP|INLINE|BLOCKED\\n");return;
 }
 auto parsed=JS::Script::parse(source,document.realm(),"native-inline.js"sv);'''
    if "CSP|INLINE|BLOCKED" in source:
        assert replacement in source, "native CSP inline-script profile is incomplete"
        return source
    count = source.count(marker)
    assert count == 1, f"headless inline-script marker occurred {count} times"
    return source.replace(marker, replacement)
