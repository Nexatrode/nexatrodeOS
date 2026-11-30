# SPDX-License-Identifier: BSD-2-Clause
def emit(base,stage):
 text=(base/'painter.cpp').read_text()
 def change(old,new,count=1):
  nonlocal text
  assert text.count(old)==count,old[:100];text=text.replace(old,new)
 change('static void load_page(unsigned,bool,NavKind=NavKind::Replace,int=-1);','static void stop_loading();\nstatic void load_page(unsigned,bool,NavKind=NavKind::Replace,int=-1);')
 change('!NativeHTML::pending() && !NativeHTTPS::pending()', '!NativeHTML::pending() && !NativeCompletion::pending() && !NativeHTTPS::pending()',2)
 change('showing_error=false;resources_loading=false;retry_url[0]=0;', 'showing_error=false;resources_loading=true;retry_url[0]=0;')
 change('status_text="Local page ready - mouse and keyboard connected";', 'status_text=NativeCompletion::pending(doc)?"Finishing local page events":"Local page ready - mouse and keyboard connected";')
 change('NativePaint::https_document && !NativePaint::showing_error && NativePaint::resources_loading', '!NativePaint::showing_error && NativePaint::resources_loading')
 change('NativePaint::status_text="HTTPS page ready";', 'NativePaint::status_text=NativePaint::https_document?"HTTPS page ready":"Local page ready - mouse and keyboard connected";')
 change('status_text=NativeHTML::pending(doc)?"Parsing HTTPS - waiting for script":"HTTPS page ready - loading external resources";', 'status_text=NativeHTML::pending(doc)?"Parsing HTTPS - waiting for script":NativeCompletion::pending(doc)?"Finishing HTTPS page events":"HTTPS page ready - loading external resources";')
 change(''' bool parsing=doc&&NativeHTML::pending(*doc);if(parsing)NativeScripts::stop_parser();''',''' bool parsing=doc&&NativeHTML::pending(*doc);
 bool completing=doc&&NativeCompletion::pending(*doc);
 bool needs_finish=parsing||(completing&&!doc->native_html_parser_end_state());
 if(parsing||completing)NativeScripts::stop_parser();''')
 change('if(parsing)NativeScripts::parser_finished(*doc);','if(needs_finish)NativeScripts::parser_finished(*doc);else if(completing)doc->schedule_html_parser_end_check();')
 change(''' if(previous_document&&NativeHTML::pending(*previous_document)){
  NativeScripts::stop_parser();NativeHTTPS::cancel_all();
  if(request!=navigation_request||!NativeScripts::active(*previous_document))return;
  NativeScripts::parser_finished(*previous_document);
  if(request!=navigation_request||!NativeScripts::active(*previous_document))return;
 }''',''' if(previous_document&&(NativeHTML::pending(*previous_document)||NativeCompletion::pending(*previous_document))){
  NativeScripts::stop_parser();NativeCompletion::cancel(*previous_document);NativeHTTPS::cancel_all();
  if(request!=navigation_request||!NativeScripts::active(*previous_document))return;
 }''')
 change('if(!NativeScripts::active(doc))return;NativeScripts::parser_finished(doc);if(!NativeScripts::active(doc))return;', 'if(request!=navigation_request||!NativeScripts::active(doc))return;NativeScripts::parser_finished(doc);if(request!=navigation_request||!NativeScripts::active(doc))return;')
 change(''' if(!NativeScripts::active(doc))return;
 status_text=NativeHTML::pending(doc)?''',''' if(request!=navigation_request||!NativeScripts::active(doc))return;
 status_text=NativeHTML::pending(doc)?''')
 marker=' NativeInlineTests::install(doc);';assert text.count(marker)==1
 text=text.replace(marker,marker+'''
 auto fixture_prefix=MUST(String::formatted("https://10.0.2.2:{}/completion-",HTTPS_GOOD_PORT));
 if(url.serialize().starts_with_bytes(fixture_prefix.bytes_as_string_view())){
 auto completion_snapshot=JS::NativeFunction::create(doc.realm(),"__completionState"_utf16_fly_string,[d=GC::Ref{doc}](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  VERIFY(NativeScripts::active(*d));auto& realm=*vm.current_realm();auto value=JS::Object::create(realm,realm.intrinsics().object_prototype());
  value->define_direct_property("loaded"_utf16_fly_string,JS::Value(d->is_completely_loaded()),0);
  value->define_direct_property("showing"_utf16_fly_string,JS::Value(d->page_showing()),0);
  value->define_direct_property("parser"_utf16_fly_string,JS::Value(bool(d->parser())),0);
  value->define_direct_property("pending"_utf16_fly_string,JS::Value(NativeCompletion::pending(*d)),0);
  auto const& t=d->load_timing_info();
  value->define_direct_property("interactive"_utf16_fly_string,JS::Value(t.dom_interactive_time),0);
  value->define_direct_property("dclStart"_utf16_fly_string,JS::Value(t.dom_content_loaded_event_start_time),0);
  value->define_direct_property("dclEnd"_utf16_fly_string,JS::Value(t.dom_content_loaded_event_end_time),0);
  value->define_direct_property("complete"_utf16_fly_string,JS::Value(t.dom_complete_time),0);
  value->define_direct_property("loadStart"_utf16_fly_string,JS::Value(t.load_event_start_time),0);
  value->define_direct_property("loadEnd"_utf16_fly_string,JS::Value(t.load_event_end_time),0);return value;
 });doc.realm().global_object().define_direct_property("__completionState"_utf16_fly_string,completion_snapshot,0);
 // Fixture-only control invokes the same native actions as real chrome input,
 // synchronously inside genuine upstream readiness/script/event callbacks.
 auto completion_action=JS::NativeFunction::create(doc.realm(),"__completionAction"_utf16_fly_string,[d=GC::Ref{doc}](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  if(!NativeScripts::active(*d))return vm.throw_completion<JS::TypeError>("Retired fixture document"sv);
  auto action=vm.argument(0).to_string_without_side_effects().to_byte_string();
  printf("COMPLETE|ACTION|name=%s|parser=%u|endstate=%u\\n",action.characters(),bool(d->parser()),bool(d->native_html_parser_end_state()));
  if(action=="stop"sv)stop_loading();
  else if(action=="navigate"sv)load_page(0,false,NavKind::Push);
  else return vm.throw_completion<JS::TypeError>("Unknown fixture action"sv);
  return JS::js_undefined();
 });doc.realm().global_object().define_direct_property("__completionAction"_utf16_fly_string,completion_action,0);
 }
''')
 # Readiness belongs to the installed navigation, not to optional viewport
 # restoration. Focus/scroll may cancel the latter while loading still finishes.
 change('static unsigned restore_quiet_turns;','static unsigned restore_quiet_turns;\nstatic bool navigation_settling;')
 change('auto leaving=scroll_y;cancel_scroll_restore();if(remember)mode=NavKind::Push;', 'auto leaving=scroll_y;cancel_scroll_restore();navigation_settling=false;if(remember)mode=NavKind::Push;')
 change('cancel_scroll_restore();pending_kind=mode;pending_target=target;retry_kind=mode;retry_target=target;', 'cancel_scroll_restore();navigation_settling=false;pending_kind=mode;pending_target=target;retry_kind=mode;retry_target=target;')
 change('cancel_scroll_restore();pending_kind=NavKind::None;pending_target=-1;resources_loading=false;', 'cancel_scroll_restore();navigation_settling=false;pending_kind=NavKind::None;pending_target=-1;resources_loading=false;')
 change('VERIFY(ok);pending_kind=NavKind::None;', 'VERIFY(ok);navigation_settling=true;pending_kind=NavKind::None;')
 change('if(NativePaint::scroll_restore.active() && !NativePaint::navigation_job', 'if(NativePaint::navigation_settling && !NativePaint::navigation_job')
 change('if(++NativePaint::restore_quiet_turns>=2){NativePaint::scroll_y=', 'if(++NativePaint::restore_quiet_turns>=2){NativePaint::navigation_settling=false;NativePaint::scroll_y=')
 # History identity must exist before page JS; viewport restoration must start
 # after initial parsing/focus and any recoverable error-page replacement.
 change('static void finish_navigation(char const*,NavKind,int,float);','static void finish_navigation(char const*,NavKind,int,float,bool=true);')
 change('static void finish_navigation(char const* url,NavKind mode,int target,float leaving){','static void finish_navigation(char const* url,NavKind mode,int target,float leaving,bool restore){')
 change('scroll_restore.begin(wanted);restore_quiet_turns=0;scroll_y=scroll_restore.resolve(0,maximum_scroll,false);','if(restore){scroll_restore.begin(wanted);restore_quiet_turns=0;scroll_y=scroll_restore.resolve(0,maximum_scroll,false);}')
 change('static void install_https(StringView html,URL::URL const& url){','static void install_https(StringView html,URL::URL const& url,Function<void(Web::DOM::Document&)> did_activate={}){')
 change('https_document=true;page_id=0;script_trial=image_trial=0;scroll_y=0;address_focused=select_all=false;','https_document=true;page_id=0;script_trial=image_trial=0;scroll_y=0;maximum_scroll=0;address_focused=select_all=false;')
 change('NativeScripts::begin(doc);install_inline_parser_navigation_probe(doc);auto parse_error=NativeHTML::try_parse(doc,html,false);','''auto request=navigation_request;
 NativeScripts::begin(doc);
 // Install the final URL/history identity before any parser or readiness JS.
 // Stop cancels work on this document, not its already-installed identity.
 if(did_activate)did_activate(doc);
 if(request!=navigation_request||!NativeScripts::active(doc))return;
 install_inline_parser_navigation_probe(doc);auto parse_error=NativeHTML::try_parse(doc,html,false);''')
 change(''' if(!NativeScripts::active(doc))return;
 if(parse_error){show_page_error(url,parse_error);return;}
 auto request=navigation_request;''',''' if(request!=navigation_request||!NativeScripts::active(doc))return;
 if(parse_error){show_page_error(url,parse_error);return;}''')
 change('''  auto leaving=scroll_y;install_https(html.release_value(),final);if(request!=navigation_request)return;
  auto encoded=final.serialize().to_byte_string();finish_navigation(encoded.characters(),mode,target,leaving);''','''  auto leaving=scroll_y;auto encoded=final.serialize().to_byte_string();
  install_https(html.release_value(),final,[request,mode,target,leaving,encoded=move(encoded)](Web::DOM::Document& doc){
   if(request!=navigation_request||active_document.ptr()!=&doc||!NativeScripts::active(doc))return;
   finish_navigation(encoded.characters(),mode,target,leaving,false);
  });
  // A synchronous Stop/replacement owns the viewport now. Otherwise restore
  // only after inline focus/error recovery, matching ordinary installation.
  if(request!=navigation_request)return;
  auto entry=history.current();VERIFY(entry);
  scroll_restore.begin(entry->scroll);restore_quiet_turns=0;
  scroll_y=scroll_restore.resolve(0,maximum_scroll,false);render(100,scroll_y);''')
 (stage/'painter.cpp').write_text('#include "completion.h"\n#include "fixture_config.h"\n#include <AK/Function.h>\n#include <LibJS/Runtime/Intrinsics.h>\n#include <LibJS/Runtime/Error.h>\n'+text)
