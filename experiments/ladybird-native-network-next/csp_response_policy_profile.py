"""Install upstream response CSP policies during native HTTPS navigation."""


def install_response_policy_profile(source: str) -> str:
    marker = '  NativeWeb::cookie_store_response(final,headers);\n  auto leaving=scroll_y;auto encoded=final.serialize().to_byte_string();'
    profile_marker = 'parse_a_responses_content_security_policies'
    if profile_marker in source:
        assert 'response_csp_list=move(response_csp_list)' in source
        assert 'doc.policy_container()->csp_list=response_csp_list' in source
        return source
    assert source.count(marker) == 1, 'native HTTPS response callback shape changed'
    replacement = '''  NativeWeb::cookie_store_response(final,headers);
  auto response=Web::Fetch::Infrastructure::Response::create(active_document->realm().vm());
  response->url_list().append(final);
  response->set_header_list(HTTP::HeaderList::create(headers.headers()));
  auto response_csp_list=Web::ContentSecurityPolicy::Policy::parse_a_responses_content_security_policies(active_document->heap(),response);
  printf("CSP|RESPONSE|header=%u|policies=%zu\\n",headers.get("Content-Security-Policy"sv).has_value(),response_csp_list->policies().size());
  auto leaving=scroll_y;auto encoded=final.serialize().to_byte_string();'''
    source = source.replace(marker, replacement)
    activation = '[request,mode,target,leaving,encoded=move(encoded)](Web::DOM::Document& doc){'
    assert source.count(activation) == 1, 'native HTTPS document activation shape changed'
    source = source.replace(activation, '[request,mode,target,leaving,encoded=move(encoded),response_csp_list=move(response_csp_list)](Web::DOM::Document& doc){')
    before = '   finish_navigation(encoded.characters(),mode,target,leaving,false);'
    assert source.count(before) == 1, 'navigation history activation point changed'
    source = source.replace(before, '   doc.policy_container()->csp_list=response_csp_list;\n   printf("CSP|INSTALLED|policies=%zu\\n",doc.policy_container()->csp_list->policies().size());\n' + before)
    includes = '''#include <LibWeb/Fetch/Infrastructure/HTTP/Responses.h>
#include <LibWeb/ContentSecurityPolicy/Policy.h>
#include <LibWeb/ContentSecurityPolicy/PolicyList.h>
'''
    return includes + source
