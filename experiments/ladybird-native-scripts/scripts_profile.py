"""Explicit source profile: genuine classic-script cells, bounded native platform."""
import json,importlib.util

def disable_unimplemented_import_map_registration(source):
 registration='m_result.get<GC::Ref<ImportMapParseResult>>()->register_import_map(as<Window>(relevant_global_object(*this)));'
 assert source.count(registration)==1, 'upstream import-map execution shape changed'
 return source.replace(registration, 'NativeScripts::error(*this);')

def ensure_current_script_binding(document_profile):
 current_script='[ImplementedAs=current_script] readonly attribute HTMLScriptElement? currentScript;'
 if current_script not in document_profile:
  return document_profile+' '+current_script
 return document_profile

def prepare_scripts(stage,root,here,base,layout):
 import sys
 sys.path.insert(0,str(root/'experiments/ladybird-native-layout'))
 from adapt import function
 from extend import patch
 web=stage/'source/Libraries/LibWeb';profile=stage/'profile'
 def extract(path,namespace,signatures):
  s=(web/path).read_text();return s[:s.index('namespace '+namespace)]+ 'namespace '+namespace+' {\n'+'\n'.join((k if k.endswith(';') and k in s else function(s,k)) for k in signatures)+'\n}\n'
 # Always restore before adding native APIs: repeatable prepare, no class fields added.
 h=(base/'source/Libraries/LibWeb/HTML/HTMLScriptElement.h').read_text()
 h=h.replace('    void execute_script();','''    // Native Rust parser host entry points. No fabricated HTMLParser/Badge.
    void native_parser_created() { m_parser_document=&document();m_force_async=false; }
    bool native_parser_prepare();
    void native_fail();
    bool native_is_module() const { return m_script_type==ScriptType::Module; }
    void native_mark_parser_started() { m_already_started=true; }
    void native_retire() { m_steps_to_run_when_the_result_is_ready=nullptr;m_document_load_event_delayer.clear();unblock_rendering(); }
    void execute_script();''')
 (web/'HTML/HTMLScriptElement.h').write_text(h)
 spec=importlib.util.spec_from_file_location('scripts_generate',root/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 g.PROFILES=json.loads((stage/'binding-profile.json').read_text())['interfaces']
 g.PROFILES['HTML/HTMLScriptElement']='attribute boolean async; [Reflect] attribute boolean defer;'
 g.PROFILES['DOM/Document']=ensure_current_script_binding(g.PROFILES['DOM/Document'])
 g.STAGE=stage;g.HERE=here;g.main()
 factory=(profile/'ElementFactory.cpp').read_text().replace('#include <LibWeb/HTML/HTMLLinkElement.h>','#include <LibWeb/HTML/HTMLScriptElement.h>\n#include <LibWeb/HTML/HTMLLinkElement.h>')
 factory=factory.replace('    if(NativeLayout::real_elements_enabled()) {','    if(NativeLayout::real_elements_enabled()) {\n        if(local=="script"sv)return document.realm().create<HTML::HTMLScriptElement>(document,move(name));')
 (profile/'ElementFactory.cpp').write_text(factory)
 script=(web/'HTML/HTMLScriptElement.cpp').read_text()
 # Preserve actual cell, visitors, async/reflection and ordering algorithms.
 script=patch(script,'WebIDL::ExceptionOr<void> HTMLScriptElement::prepare_script_text()', 'm_script_text=child_text_content();return {}; // Trusted synthetic packages only; no Trusted Types claim.')
 script=patch(script,'void HTMLScriptElement::attribute_changed(','''Base::attribute_changed(name,old_value,value,namespace_);
if(name==AttributeNames::src && !namespace_.has_value() && value.has_value() && is_connected())post_connection();
else if(name==AttributeNames::async)m_force_async=false; // Other network/policy attributes are not exposed by this profile.''')
 # No policy/string setter services are exposed. Vtable implementations still
 # operate on real cell data, for trusted package DOM mutations only.
 script=patch(script,'WebIDL::ExceptionOr<void> HTMLScriptElement::set_text_content(','''if(!text.has<Utf16String>() && !text.has<Empty>())VERIFY_NOT_REACHED();auto value=text.has<Empty>()?Utf16String{}:text.get<Utf16String>();m_script_text=value;string_replace_all(value);return {};''')
 script=patch(script,'WebIDL::ExceptionOr<void> HTMLScriptElement::set_inner_text(', 'VERIFY_NOT_REACHED(); // Not admitted by the native WebIDL surface.')
 # Drop unreachable property methods which import Trusted Types services.
 for sig in ('WebIDL::ExceptionOr<void> HTMLScriptElement::set_src(', 'WebIDL::ExceptionOr<void> HTMLScriptElement::set_text('):script=patch(script,sig,'VERIFY_NOT_REACHED();')
 # This profile reports import maps as unsupported. Do not retain an upstream
 # registration call whose parsing/merging runtime is not linked into the port.
 script=disable_unimplemented_import_map_registration(script)
 # Retain upstream preparation up to policy boundary; unavailable execution types
 # fail explicitly. Empty sources remain inert, as upstream requires.
 a=script.index('    // FIXME: 21. Let cspType');b=script.index('    // 34. If el has a src content attribute',a)
 script=script[:a]+'''
    if(m_script_type==ScriptType::ImportMap){printf("SCRIPT|UNSUPPORTED|importmap\\n");NativeScripts::error(*this);return;}
    if(m_script_type==ScriptType::Module && has_attribute(AttributeNames::src)){printf("SCRIPT|UNSUPPORTED|external-module\\n");NativeScripts::error(*this);return;}
    if(m_script_type==ScriptType::Classic && !has_attribute(AttributeNames::src)){if(!is_parser_inserted())printf("SCRIPT|UNSUPPORTED|dynamic-inline\\n");return;}
    if(parser_document && !has_attribute(AttributeNames::async) && !has_attribute(AttributeNames::defer)){printf("SCRIPT|UNSUPPORTED|parser-blocking\\n");NativeScripts::error(*this);return;}
    if(!NativeScripts::admit(*this)){NativeScripts::error(*this);return;}
    auto& settings_object=document().relevant_settings_object();
'''+script[b:]
 # Inline modules use upstream ModuleScript/SourceTextModule records and the
 # existing upstream deferred-script queue. Their graph imports and external
 # module fetches remain outside this bounded native profile.
 module_marker='''            fetch_inline_module_script_graph(realm(), m_document->url().to_byte_string(), source_text.to_byte_string(), base_url, document().relevant_settings_object(), steps);'''
 module_replacement='''            auto module = ModuleScript::create_a_javascript_module_script(m_document->url().to_byte_string(), source_text_utf8.bytes_as_string_view(), settings_object, base_url);
            if (module.is_error()) { NativeScripts::error(*this); return; }
            mark_as_ready(Result { GC::Ref<Script> { *module.release_value() } });'''
 assert module_marker in script
 script=script.replace(module_marker,module_replacement)
 a=script.index('        // 10. Let onComplete');b=script.index('    // 36. If el\'s type',a)
 script=script[:a]+'''        NativeScripts::fetch(*this,*url,GC::create_function(heap(),[self=GC::Ref{*this}](GC::Ptr<Script> result){
            if(!NativeScripts::active(self->document())){self->native_retire();printf("SCRIPT|STALE-COMPLETION-SUPPRESSED\\n");return;}
            if(result)self->mark_as_ready(Result{GC::Ref<Script>{*result}});else self->mark_as_ready(ResultState::Null{});
        }));
    }

'''+script[b:]
 # Unsupported import maps dispatch a real script error instead of registering
 # a partial map in a profile without the full import-map runtime.
 # Early errors use real document-bound tasks and suppress retired documents.
 script=script.replace('''queue_an_element_task(HTML::Task::Source::DOMManipulation, [this] {
                dispatch_event(DOM::Event::create(realm(), HTML::EventNames::error));
            });''','NativeScripts::error(*this);')
 # Ordered completion can synchronously navigate and clear the old queue.
 script=script.replace('''                    scripts[0]->execute_script();

                    // 2.''','''                    scripts[0]->execute_script();
                    if(!NativeScripts::active(*m_preparation_time_document))return;

                    // 2.''')
 # Move the callback off the element before invoking: retirement may clear it.
 script=script.replace('''    if (m_steps_to_run_when_the_result_is_ready)
        m_steps_to_run_when_the_result_is_ready();''','''    auto native_ready_steps=move(m_steps_to_run_when_the_result_is_ready);
    if(native_ready_steps)native_ready_steps();''')
 script=script.replace('''    VERIFY(document->ready_to_run_scripts());''','''    if(!NativeScripts::active(*document))return;
    VERIFY(document->ready_to_run_scripts());''')
 script+='''\nnamespace Web::HTML {
void HTMLScriptElement::native_fail(){mark_as_ready(ResultState::Null{});}
// One native parser disposition, backed by the actual upstream preparation
// fields. Import maps execute/register inside prepare_script(); returning false
// keeps their JSON out of the generic inline-JavaScript bridge.
bool HTMLScriptElement::native_parser_prepare(){
 auto was_started=m_already_started;prepare_script();
 return !was_started && m_already_started && m_script_type!=ScriptType::ImportMap
  && !has_attribute(AttributeNames::src) && !has_attribute(AttributeNames::nomodule)
  && !is_scripting_disabled() && m_preparation_time_document.ptr()==&document();
}
}\n'''
 (profile/'HTMLScriptElement.cpp').write_text('#include "scripts.h"\n#include <LibWeb/HTML/Scripting/ModuleScript.h>\n#include <stdio.h>\n'+script)
 # Real classic records: omit unexposed precompiled cache entry points only.
 classic=extract('HTML/Scripting/ClassicScript.cpp','Web::HTML',['GC::Ref<ClassicScript> ClassicScript::create(', 'JS::Completion ClassicScript::run(', 'ClassicScript::ClassicScript(', 'ClassicScript::~ClassicScript() = default;', 'void ClassicScript::visit_edges('])
 classic=classic.replace('namespace Web::HTML {','namespace Web::HTML {\nGC_DEFINE_ALLOCATOR(ClassicScript);',1)
 (profile/'ClassicScript.cpp').write_text(classic)
 module=extract('HTML/Scripting/ModuleScript.cpp','Web::HTML',['ModuleScript::~ModuleScript() = default;', 'ModuleScript::ModuleScript(', 'WebIDL::ExceptionOr<GC::Ptr<ModuleScript>> ModuleScript::create_a_javascript_module_script(', 'WebIDL::Promise* ModuleScript::run(', 'void ModuleScript::visit_edges('])
 module=module.replace('namespace Web::HTML {','namespace Web::HTML {\nGC_DEFINE_ALLOCATOR(ModuleScript);',1)
 module=module.replace('WebIDL::QuotaExceededError::create(realm, "Failed to evaluate module script"_utf16).ptr()', 'JS::js_undefined()')
 module='#include <LibJS/Runtime/ModuleRequest.h>\n#include <LibWeb/Bindings/ExceptionOrUtils.h>\n#include <LibWeb/HTML/Scripting/Environments.h>\n#include <LibWeb/HTML/Scripting/ModuleScript.h>\n#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>\n#include <LibWeb/HTML/WindowOrWorkerGlobalScope.h>\n#include <LibWeb/WebIDL/Promise.h>\n#include <LibWeb/WebIDL/DOMException.h>\n#include <stdio.h>\n'+module
 (profile/'ModuleScript.cpp').write_text(module)
 (profile/'Script.cpp').write_text((web/'HTML/Scripting/Script.cpp').read_text())
 doc=(profile/'Document.cpp').read_text()
 doc=patch(doc,'void Document::update_readiness(','''if(m_readiness==readiness_value)return;m_readiness=readiness_value;
dispatch_event(Event::create(realm(),HTML::EventNames::readystatechange)); // Native parser host: no full HTMLParserEndState/page loading client.''')
 (profile/'Document.cpp').write_text(doc)
 # The Rust bridge marks specialized parser cells before insertion and prepares
 # closed scripts at the Rust yield; EOF already-started markers remain authoritative.
 parser=(root/'build/ladybird-native-resources/profile/ParserBridge.cpp').read_text()
 parser='#include "scripts.h"\n#include <LibWeb/HTML/HTMLScriptElement.h>\n'+parser
 parser=parser.replace('auto id=keep(e);','auto id=keep(e);if(auto* s=as_if<HTML::HTMLScriptElement>(e.ptr()))NativeScripts::parser_created(*s);')
 a=parser.index('if(script.has_attribute("src"_fly_string))');b=parser.index('    }\n    VERIFY(state.stopped)',a)
 parser=parser[:a]+'''if(state.started[id-1])continue;state.started[id-1]=true;
        if(auto* native=as_if<HTML::HTMLScriptElement>(script)){
            if(!native->native_parser_prepare())continue;
        }else{
            // The unchanged headless baseline has generic Elements; keep its
            // ordinary inline driver but apply the same JavaScript MIME filter.
            auto type=script.attribute("type"_fly_string).value_or("text/javascript"_string);
            type=MUST(type.trim(Infra::ASCII_WHITESPACE));
            if(type.is_empty())type="text/javascript"_string;
            if(!MimeSniff::is_javascript_mime_type_essence_match(type)){if(type.is_one_of("module"sv,"importmap"sv))printf("SCRIPT|UNSUPPORTED|headless-parser-script-type\\n");continue;}
            if(script.has_attribute("src"_fly_string))continue;
        }
        if(auto* native=as_if<HTML::HTMLScriptElement>(script);native && native->native_is_module())continue;
        ++state.scripts;auto source=script.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();
        document.vm().heap().collect_garbage();auto parsed=JS::Script::parse(source,document.realm(),"native-inline.js"sv);if(parsed.is_error())deny("inline-script-syntax");auto inline_result=document.vm().run(*parsed.release_value());if(inline_result.is_error())deny("inline-script-exception");
'''+parser[b:]
 parser=parser.replace('owner(p);(void)node(id);state.started[id-1]=true;', 'owner(p);if(auto* script=as_if<HTML::HTMLScriptElement>(node(id)))script->native_mark_parser_started();state.started[id-1]=true;')
 parser='#include <LibWeb/Infra/CharacterTypes.h>\n#include <LibWeb/MimeSniff/MimeType.h>\n#include <LibWeb/Infra/Strings.h>\n'+parser
 (profile/'ParserBridge.cpp').write_text(parser)
 # Genuine exception event, retaining the upstream recursion guard. Native
 # diagnostics replace developer-console/worker forwarding (not available).
 reporter=extract('HTML/WindowOrWorkerGlobalScope.cpp','Web::HTML',['void WindowOrWorkerGlobalScopeMixin::report_an_exception('])
 a=reporter.index('    // 3. Let script');b=reporter.index('    // 5. If omitError',a)
 reporter=reporter[:a]+reporter[b:]
 a=reporter.index('        // 2. If global implements DedicatedWorkerGlobalScope');b=reporter.index('\n    }\n}',a)
 reporter=reporter[:a]+'''        printf("SCRIPT|UNHANDLED-EXCEPTION\\n");'''+reporter[b:]
 # extract_error_information is genuine upstream diagnostic extraction.
 (profile/'ExceptionReport.cpp').write_text('#include <stdio.h>\n'+reporter)
 original=(web/'DOM/EventDispatcher.cpp').read_text();dispatcher=(profile/'EventDispatcher.cpp').read_text()
 inner=function(original,'bool EventDispatcher::inner_invoke(')
 inner=inner.replace('        auto& global = realm.global_object();','        auto& global = realm.global_object();\n        if(HTML::principal_realm_settings_object(realm).discarded()){printf("SCRIPT|RETIRED-LISTENER-SUPPRESSED\\n");continue;}')
 dispatcher=dispatcher.replace(function(dispatcher,'bool EventDispatcher::inner_invoke('),inner);(profile/'EventDispatcher.cpp').write_text(dispatcher)
 (profile/'ErrorEvent.cpp').write_text((web/'HTML/ErrorEvent.cpp').read_text())
 (profile/'ExceptionReporter.cpp').write_text((web/'HTML/ErrorInformation.cpp').read_text())
 # can_run_script and scripting predicate are native policy, no browsing-frame
 # traversal or Workers. Realm retirement is enforced before execution.
 env=(root/'build/ladybird-native-window/profile/Environments.cpp').read_text()
 env+='\nnamespace Web::HTML {\nRunScriptDecision can_run_script(EnvironmentSettingsObject const& settings){return settings.discarded()?RunScriptDecision::DoNotRun:RunScriptDecision::Run;}\nbool is_scripting_disabled(EnvironmentSettingsObject const& settings){return settings.discarded();}\n}\n'
 (profile/'Environments.cpp').write_text(env)

 # Native script-enabled documents retain the headless baseline's disabled policy.
 node=(profile/'Node.cpp').read_text()
 node=patch(node,'bool Node::is_scripting_disabled() const','return !NativeScripts::active(document());')
 (profile/'Node.cpp').write_text('#include "scripts.h"\n'+node)

 (profile/'MimeType.cpp').write_text((web/'MimeSniff/MimeType.cpp').read_text())

 loader=(root/'build/ladybird-native-resources/profile/ResourceLoader.cpp').read_text()
 loader=loader.replace('VERIFY(m_pending_loads<32);++m_pending_loads;','''if(m_pending_loads>=32){
 printf("SCRIPT|LIMIT|aggregate-requests\\n");
 Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(m_heap,[on_complete=move(on_complete)]{on_complete->function()(false,{},"Native package request budget exhausted"sv);}));return nullptr;
 }++m_pending_loads;''')
 (profile/'ResourceLoader.cpp').write_text(loader)
