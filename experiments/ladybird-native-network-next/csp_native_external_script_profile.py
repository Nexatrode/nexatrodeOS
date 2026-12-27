"""Apply upstream CSP request checks to the native classic-script loader."""


def native_external_script_csp_profile(source: str) -> str:
    includes = (
        "#include <LibWeb/ContentSecurityPolicy/BlockingAlgorithms.h>\n"
        "#include <LibWeb/Fetch/Infrastructure/HTTP/Requests.h>\n"
        "#include <LibWeb/HTML/PolicyContainers.h>\n"
    )
    for include in includes.rstrip().splitlines():
        if include not in source:
            source = include + "\n" + source

    marker = """ VERIFY(active(el.document()));auto session=GC::Ref{*current};auto epoch=session->epoch;
 if(outstanding==16"""
    replacement = """ VERIFY(active(el.document()));auto session=GC::Ref{*current};auto epoch=session->epoch;
 auto csp_request=Fetch::Infrastructure::Request::create(el.vm());
 csp_request->set_url(url);
 csp_request->set_client(&el.document().relevant_settings_object());
 csp_request->set_policy_container(el.document().policy_container()->clone(el.heap()));
 csp_request->set_destination(Fetch::Infrastructure::Request::Destination::Script);
 csp_request->set_initiator_type(Fetch::Infrastructure::Request::InitiatorType::Script);
 csp_request->set_parser_metadata(el.is_parser_inserted()?Fetch::Infrastructure::Request::ParserMetadata::ParserInserted:Fetch::Infrastructure::Request::ParserMetadata::NotParserInserted);
 csp_request->set_cryptographic_nonce_metadata(el.nonce());
 auto csp_integrity=el.attribute(HTML::AttributeNames::integrity);
 if(csp_integrity.has_value())csp_request->set_integrity_metadata(*csp_integrity);
 auto csp_crossorigin=el.attribute(HTML::AttributeNames::crossorigin);
 if(!csp_crossorigin.has_value()){
  csp_request->set_mode(Fetch::Infrastructure::Request::Mode::NoCORS);
  csp_request->set_credentials_mode(Fetch::Infrastructure::Request::CredentialsMode::Include);
 }else{
  csp_request->set_mode(Fetch::Infrastructure::Request::Mode::CORS);
  csp_request->set_credentials_mode(csp_crossorigin->bytes_as_string_view().equals_ignoring_ascii_case("use-credentials"sv)?Fetch::Infrastructure::Request::CredentialsMode::Include:Fetch::Infrastructure::Request::CredentialsMode::SameOrigin);
 }
 ContentSecurityPolicy::report_content_security_policy_violations_for_request(el.realm(),csp_request);
 if(ContentSecurityPolicy::should_request_be_blocked_by_content_security_policy(el.realm(),csp_request)==ContentSecurityPolicy::Directives::Directive::Result::Blocked){
  printf("CSP|REQUEST|SCRIPT|BLOCKED\\n");
  Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(el.heap(),[done]{done->function()(nullptr);}));
  return;
 }
 if(outstanding==16"""
    if "CSP|REQUEST|SCRIPT|BLOCKED" in source:
        assert replacement in source, "native external-script CSP profile is incomplete"
        return source
    count = source.count(marker)
    assert count == 1, f"native external-script fetch marker occurred {count} times"
    return source.replace(marker, replacement)


def native_stylesheet_csp_profile(source: str) -> str:
    """Check external stylesheet requests before the native ResourceLoader."""
    for include in (
        "#include <LibWeb/ContentSecurityPolicy/BlockingAlgorithms.h>",
        "#include <LibWeb/Fetch/Infrastructure/HTTP/Requests.h>",
        "#include <LibWeb/HTML/PolicyContainers.h>",
        "#include <LibWeb/Platform/EventLoopPlugin.h>",
    ):
        if include not in source:
            source = include + "\n" + source

    marker = """void fetch_with_cors(Web::DOM::Document& doc,URL::URL url,GC::Ref<Completion> done,bool script_request,bool cors,bool credentialed){
 if(!script_request && outstanding>=16)"""
    replacement = """void fetch_with_cors(Web::DOM::Document& doc,URL::URL url,GC::Ref<Completion> done,bool script_request,bool cors,bool credentialed){
 if(!script_request){
  auto csp_request=Web::Fetch::Infrastructure::Request::create(doc.vm());
  csp_request->set_url(url);
  csp_request->set_client(&doc.relevant_settings_object());
  csp_request->set_policy_container(doc.policy_container()->clone(doc.heap()));
  csp_request->set_destination(Web::Fetch::Infrastructure::Request::Destination::Style);
  csp_request->set_initiator_type(Web::Fetch::Infrastructure::Request::InitiatorType::Link);
  csp_request->set_mode(cors?Web::Fetch::Infrastructure::Request::Mode::CORS:Web::Fetch::Infrastructure::Request::Mode::NoCORS);
  csp_request->set_credentials_mode(credentialed?Web::Fetch::Infrastructure::Request::CredentialsMode::Include:Web::Fetch::Infrastructure::Request::CredentialsMode::SameOrigin);
  Web::ContentSecurityPolicy::report_content_security_policy_violations_for_request(doc.realm(),csp_request);
  if(Web::ContentSecurityPolicy::should_request_be_blocked_by_content_security_policy(doc.realm(),csp_request)==Web::ContentSecurityPolicy::Directives::Directive::Result::Blocked){
   auto response=Web::Fetch::Infrastructure::Response::create(doc.vm());response->set_url_list({url});response->set_status(403);
   Web::Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(doc.heap(),[done,response]{done->function()(false,*response,{});}));
   printf("CSP|REQUEST|STYLE|BLOCKED\\n");return;
  }
 }
 if(!script_request && outstanding>=16)"""
    if "CSP|REQUEST|STYLE|BLOCKED" in source:
        assert replacement in source, "native stylesheet CSP profile is incomplete"
        return source
    count = source.count(marker)
    assert count == 1, f"native stylesheet request marker occurred {count} times"
    return source.replace(marker, replacement)


def native_image_csp_profile(source: str) -> str:
    """Check image requests before the native ResourceLoader."""
    for include in (
        "#include <LibWeb/ContentSecurityPolicy/BlockingAlgorithms.h>",
        "#include <LibWeb/Fetch/Infrastructure/HTTP/Requests.h>",
        "#include <LibWeb/HTML/PolicyContainers.h>",
    ):
        if include not in source:
            source = include + "\n" + source

    marker = """void SharedResourceRequest::native_fetch(JS::Realm& realm){
 if(m_state!=State::New)return;
 m_state=State::Fetching;"""
    replacement = """void SharedResourceRequest::native_fetch(JS::Realm& realm){
 if(m_state!=State::New)return;
 m_state=State::Fetching;
 auto csp_request=Web::Fetch::Infrastructure::Request::create(realm.vm());
 csp_request->set_url(m_url);
 csp_request->set_client(&m_document->relevant_settings_object());
 csp_request->set_policy_container(m_document->policy_container()->clone(m_document->heap()));
 csp_request->set_destination(Web::Fetch::Infrastructure::Request::Destination::Image);
 csp_request->set_initiator_type(Web::Fetch::Infrastructure::Request::InitiatorType::IMG);
 csp_request->set_mode(m_native_cors_mode?Web::Fetch::Infrastructure::Request::Mode::CORS:Web::Fetch::Infrastructure::Request::Mode::NoCORS);
 csp_request->set_credentials_mode(!m_native_cors_mode?Web::Fetch::Infrastructure::Request::CredentialsMode::Include:(m_native_credentials?Web::Fetch::Infrastructure::Request::CredentialsMode::Include:Web::Fetch::Infrastructure::Request::CredentialsMode::SameOrigin));
 Web::ContentSecurityPolicy::report_content_security_policy_violations_for_request(realm,csp_request);
 if(Web::ContentSecurityPolicy::should_request_be_blocked_by_content_security_policy(realm,csp_request)==Web::ContentSecurityPolicy::Directives::Directive::Result::Blocked){
  auto self=GC::Ref{*this};
  Web::Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(heap(),[self]{if(self->m_document && NativeImages::active(*self->m_document))self->handle_failed_fetch();}));
  printf("CSP|REQUEST|IMAGE|BLOCKED\\n");return;
 }"""
    if "CSP|REQUEST|IMAGE|BLOCKED" in source:
        assert replacement in source, "native image CSP profile is incomplete"
        return source
    count = source.count(marker)
    assert count == 1, f"native image request marker occurred {count} times"
    return source.replace(marker, replacement)
