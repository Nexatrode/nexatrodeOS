# SPDX-License-Identifier: BSD-2-Clause
"""Defer frontend EOF work without preventing partial-page input/rendering."""
def emit(root,stage):
 text=(root/'build/ladybird-native-inline-scripts/painter.cpp').read_text()
 def change(old,new):
  nonlocal text
  assert text.count(old)==1,old[:100];text=text.replace(old,new)
 change('void capture(Web::Layout::LayoutState const& state,Web::Layout::Viewport const& viewport){','''static unsigned last_capture_boxes,last_capture_glyphs;
void capture(Web::Layout::LayoutState const& state,Web::Layout::Viewport const& viewport){''')
 # Sparse DOM is valid before EOF and after Stop. Keep the known packaged-page
 # content proof in successful local setup, not in the generic painter.
 change('VERIFY(https_document || (boxes>3 && glyphs>40));','last_capture_boxes=boxes;last_capture_glyphs=glyphs;')
 change('static void load_page(unsigned id,bool remember,NavKind mode,int target){', '''static bool native_packaged_blocking_armed;
static void load_page(unsigned id,bool remember,NavKind mode,int target){
 bool packaged_blocking=native_packaged_blocking_armed;native_packaged_blocking_armed=false;''')
 marker=' NativeCSS::install_ua(doc,"html,body,div,p,h1,h2,form,input,button{display:block;}'
 assert text.count(marker)==1
 text=text.replace(marker,''' if(packaged_blocking){
  static String package_html;package_html=MUST(String::from_utf8(StringView{html,__builtin_strlen(html)}));
  package_html=MUST(package_html.replace("<body>"sv,R"BLOCK(<body><script>globalThis.parserOrder=[];</script><script src="assets/defer-fast.js"></script><script>globalThis.blockingPackagedOK=parserOrder.join(',')==='defer-fast'&&document.getElementById('entry')===null;</script>)BLOCK"sv,ReplaceMode::All));
  html=package_html.bytes_as_string_view().characters_without_null_termination();
 }
'''+marker)
 change('NativeHTML::parse(doc,StringView{html,__builtin_strlen(html)},false);if(!NativeScripts::active(doc))return;', '''auto parse_error=NativeHTML::try_parse(doc,StringView{html,__builtin_strlen(html)},false);
 if(!NativeScripts::active(doc))return;
 if(parse_error){show_page_error(doc.url(),parse_error);return;}''')
 start=text.index(' doc.navigable()->set_viewport_size({696,346});doc.update_layout',text.index('static void load_page(unsigned id,'))
 end=text.index('\n}\nstatic void install_https(',start)
 body=text[start:end]
 body=body.replace('finish_navigation(page_url(id),mode,target,leaving);','if(!deferred)finish_navigation(page_url(id),mode,target,leaving);')
 marker='printf("BROWSER|PAGE|id=%u|generation=%u|links=%zu\\n",page_id,generation,hits.size());render(100,scroll_y);'
 assert body.count(marker)==1
 body=body.replace(marker,marker+'VERIFY(last_capture_boxes>3&&last_capture_glyphs>40);')
 marker=' script(doc,"document.createElement(\'script\') instanceof HTMLScriptElement"sv);'
 assert body.count(marker)==1
 body=body.replace(marker,marker+'''
 if(packaged_blocking){script(doc,"globalThis.blockingPackagedOK===true"sv);printf("BLOCK|PACKAGED|complete\\n");}''')
 text=text[:start]+''' auto request=navigation_request;
 bool deferred=NativeHTML::pending(doc);
 if(deferred){
  commands.clear();hits.clear();controls.clear();status_text="Parsing local page - waiting for script";
  doc.navigable()->set_viewport_size({696,346});doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);render(100,scroll_y);
  finish_navigation(page_url(id),mode,target,leaving);
 }
 NativeHTML::after_parse(doc,[d=GC::Ref{doc},id,mode,target,leaving,request,deferred,packaged_blocking](char const* error){
  if(request!=navigation_request||!NativeScripts::active(*d))return;
  auto& doc=*d;if(error){show_page_error(doc.url(),error);return;}
'''+body+'''
 });'''+text[end:]
 # Style tags can appear after a blocker. Collect all of them at actual EOF,
 # before readiness/deferred script completion, exactly once for this document.
 start=text.index(' StringBuilder inline_css;',text.index('static void install_https('))
 end=text.index('\n status_text="HTTPS page ready',start)
 body=text[start:end]
 body=body.replace('show_page_error(url,error)','show_page_error(doc.url(),error)')
 text=text[:start]+''' auto request=navigation_request;
 NativeHTML::after_parse(doc,[d=GC::Ref{doc},request](char const* error){
  if(request!=navigation_request||!NativeScripts::active(*d))return;
  auto& doc=*d;if(error){show_page_error(doc.url(),error);return;}
'''+body+'''
  if(request==navigation_request&&NativeScripts::active(doc)){
   doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);render(101,scroll_y);
   printf("BLOCK|FRONTEND-EOF|url=%s\\n",committed_url);
  }
 });
 if(!NativeScripts::active(doc))return;'''+text[end:]
 change('status_text="HTTPS page ready - loading external resources";', 'status_text=NativeHTML::pending(doc)?"Parsing HTTPS - waiting for script":"HTTPS page ready - loading external resources";')
 old='static void stop_loading(){cancel_scroll_restore();pending_kind=NavKind::None;pending_target=-1;resources_loading=false;++navigation_request;navigation_job=0;NativeHTTPS::cancel_all();status_text="Stopped - current page kept";printf("NHTTPS|STOPPED\\n");render(100,scroll_y);}'
 new='''static void stop_loading(){
 cancel_scroll_restore();pending_kind=NavKind::None;pending_target=-1;resources_loading=false;
 auto request=++navigation_request;navigation_job=0;auto doc=active_document;
 bool parsing=doc&&NativeHTML::pending(*doc);if(parsing)NativeScripts::stop_parser();
 NativeHTTPS::cancel_all();if(request!=navigation_request||!doc||!NativeScripts::active(*doc))return;
 if(parsing)NativeScripts::parser_finished(*doc);
 if(request!=navigation_request||!NativeScripts::active(*doc))return;
 status_text="Stopped - current page kept";printf("NHTTPS|STOPPED\\n");render(100,scroll_y);
}'''
 change(old,new)
 # A replacement navigation must stop the old parser's script request too,
 # otherwise the single bounded native transport can be held by the old page.
 old='auto request=++navigation_request;auto previous=navigation_job;navigation_job=0;NativeHTTPS::cancel(previous);status_text="Loading HTTPS - current page remains usable";'
 new='''auto request=++navigation_request;auto previous=navigation_job;navigation_job=0;
 auto previous_document=active_document;
 if(previous_document&&NativeHTML::pending(*previous_document)){
  NativeScripts::stop_parser();NativeHTTPS::cancel_all();
  if(request!=navigation_request||!NativeScripts::active(*previous_document))return;
  NativeScripts::parser_finished(*previous_document);
  if(request!=navigation_request||!NativeScripts::active(*previous_document))return;
 }else NativeHTTPS::cancel(previous);
 status_text="Loading HTTPS - current page remains usable";'''
 change(old,new)
 # Both idle readiness and scroll restoration must wait for parser completion.
 text=text.replace('!NativePaint::navigation_job && !NativeHTTPS::pending()', '!NativePaint::navigation_job && !NativeHTML::pending() && !NativeHTTPS::pending()')
 marker=' if(b && a==63){script('
 assert text.count(marker)==1
 text=text.replace(marker,''' if(b&&a==63&&(flags&4)){
  active_document->vm().heap().collect_garbage();active_document->vm().heap().collect_garbage();
  printf("BLOCK|GC|pending=%u|attached=%u\\n",NativeHTML::pending(*active_document),bool(active_document->parser()));render(100,scroll_y);return;
 }
'''+marker)
 marker=' if(b && a==64){run_link_checks(*active_document);return;}'
 change(marker,''' if(b&&a==64&&(flags&4)){native_packaged_blocking_armed=true;script_trial=0;load_page(0,false);return;}
'''+marker)
 marker=' if(b && a==65){script('
 assert text.count(marker)==1
 text=text.replace(marker,''' if(b&&a==65&&(flags&4)){
  native_packaged_blocking_armed=true;script_trial=0;load_page(0,false);VERIFY(NativeHTML::pending(*active_document));
  stop_loading();VERIFY(!NativeHTML::pending(*active_document));
  active_document->vm().heap().collect_garbage();
  active_document->navigable()->set_viewport_size({695,346});
  active_document->update_layout(Web::DOM::UpdateLayoutReason::Debugging);render(100,scroll_y);
  printf("BLOCK|LOCAL-STOP|relayout-complete\\n");return;
 }
'''+marker)
 (stage/'painter.cpp').write_text(text)
