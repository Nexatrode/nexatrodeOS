# SPDX-License-Identifier: BSD-2-Clause
"""Accepted native-boundary fixes; immutable predecessor inputs only."""
def apply(base,stage,text):
 root=stage.parents[1]
 def change(old,new,count=1):
  nonlocal text
  assert text.count(old)==count,old[:120]
  text=text.replace(old,new)
 change('static bool fragment_auto_scroll_pending;','static bool fragment_auto_scroll_pending;\nstatic bool fragment_scroll_canceled;\nstatic size_t address_excess;\nstatic GC::Root<Web::HTML::HTMLAnchorElement> mouse_down_anchor;')
 change('static void cancel_scroll_restore(){scroll_restore.cancel();restore_quiet_turns=0;fragment_auto_scroll_pending=false;}','static void cancel_scroll_restore(){scroll_restore.cancel();restore_quiet_turns=0;fragment_auto_scroll_pending=false;fragment_scroll_canceled=true;}')
 change('fragment_auto_scroll_pending=doc.url().fragment().has_value();','fragment_scroll_canceled=false;fragment_auto_scroll_pending=doc.url().fragment().has_value();',2)
 change('struct Hit {float x,y,w,h;String href;};','struct Hit {float x,y,w,h;String href;GC::Root<Web::HTML::HTMLAnchorElement> target;};')
 change('fragment.height().to_float(),anchor->href()});','fragment.height().to_float(),anchor->href(),GC::make_root(*const_cast<Web::HTML::HTMLAnchorElement*>(anchor))});')
 change('auto link_id=anchor->id().value_or(FlyString{}).bytes_as_string_view();','auto link_name=anchor->id().value_or(FlyString{});auto link_id=link_name.bytes_as_string_view();')
 # Every existing replacement/blur/control press also releases an anchor root.
 text=text.replace('mouse_down_target=nullptr;','mouse_down_target=nullptr;mouse_down_anchor=nullptr;')
 change('static void load_page(unsigned,bool,NavKind=NavKind::Replace,int=-1);','static void load_page(unsigned,bool,NavKind=NavKind::Replace,int=-1,char const* =nullptr);')
 change('static void load_page(unsigned id,bool remember,NavKind mode,int target){','static void load_page(unsigned id,bool remember,NavKind mode,int target,char const* logical_url){\n if(!logical_url)logical_url=page_url(id);\n commands.clear();hits.clear();controls.clear();')
 change('NativeWindow::replace(*previous,page_url(id))','NativeWindow::replace(*previous,logical_url)')
 change('__builtin_strcpy(address_text,page_url(id));','__builtin_strcpy(address_text,logical_url);')
 change('finish_navigation(page_url(id),mode,target,leaving);','finish_navigation(logical_url,mode,target,leaving,false);')
 change('__builtin_strcpy(retry_url,url);__builtin_strcpy(committed_url,url);','address_excess=0;__builtin_strcpy(retry_url,url);__builtin_strcpy(committed_url,url);')
 change('if(mode!=NavKind::Replace&&parsed.has_value()&&same_document(*parsed,mode,target))return;','if(mode!=NavKind::Replace&&parsed.has_value()&&same_document(*parsed,mode,target)){address_focused=select_all=false;address_excess=0;return;}')
 change('if(parsed.has_value()&&NativeHTTPS::allowed(*parsed)){open_https(parsed.release_value(),mode,target);return;}','if(parsed.has_value()&&NativeHTTPS::allowed(*parsed)){address_focused=select_all=false;address_excess=0;open_https(parsed.release_value(),mode,target);return;}')
 change(''' if(!__builtin_strcmp(location,page_url(0)))load_page(0,mode==NavKind::Push,mode,target);
 else if(!__builtin_strcmp(location,page_url(1)))load_page(1,mode==NavKind::Push,mode,target);''',''' auto resource=parsed.has_value()?parsed->serialize(URL::ExcludeFragment::Yes):String{};
 auto logical=parsed.has_value()?parsed->serialize().to_byte_string():ByteString{};
 if(parsed.has_value()&&logical.length()<sizeof(address_text)&&(resource==StringView{page_url(0),__builtin_strlen(page_url(0))}||resource==StringView{page_url(1),__builtin_strlen(page_url(1))})){
  load_page(resource==StringView{page_url(1),__builtin_strlen(page_url(1))}?1:0,false,mode,target,logical.characters());
 }''')
 change('static void navigate(){char location[2048];','static void navigate(){if(address_excess){status_text="Address exceeds the navigation limit";printf("BROWSER|ADDRESS-REJECTED|too-long\\n");render(100,scroll_y);return;}char location[2048];')
 change('__builtin_strcpy(address_text,https_document?committed_url:page_url(page_id));','address_excess=0;__builtin_strcpy(address_text,committed_url);')
 change('if(select_all){address_text[0]=0;select_all=false;}else if(n)address_text[n-1]=0;','if(select_all){address_text[0]=0;address_excess=0;select_all=false;}else if(address_excess)--address_excess;else if(n)address_text[n-1]=0;')
 change('if(select_all){address_text[0]=0;select_all=false;}auto n=','if(select_all){address_text[0]=0;address_excess=0;select_all=false;}auto n=')
 change('address_text[n]=c;address_text[n+1]=0;changed=true;}','address_text[n]=c;address_text[n+1]=0;changed=true;}else if(address_excess<SIZE_MAX)++address_excess;')
 change('__builtin_strcpy(address_text,HTTPS_HOME);','address_excess=0;__builtin_strcpy(address_text,HTTPS_HOME);')
 # Trusted activation belongs to the actual Window and expires via the real
 # upstream five-second algorithm. Fresh/replaced Windows start unactivated.
 marker='void input(unsigned kind,int a,int b,int flags){'
 helpers=r'''
static Web::HTML::HTMLAnchorElement* frontmost_anchor(float x,float y){
#ifdef LADYBIRD_MOBILE_WINDOW
 if(x<0||x>=360||y<mobile_toolbar_height||y>=mobile_height)return nullptr;
 auto page_x=x,page_y=y-mobile_toolbar_height+scroll_y;
#else
 if(x<52||x>=748||y<92||y>=438)return nullptr;
 auto page_x=x-52,page_y=y-92+scroll_y;
#endif
 for(auto const& hit:hits)if(page_x>=hit.x&&page_x<hit.x+hit.w&&page_y>=hit.y&&page_y<hit.y+hit.h)return hit.target.ptr();
 return nullptr;
}
static void activate_window(){auto window=active_document->window();window->set_last_activation_timestamp(Web::HighResolutionTime::current_high_resolution_time(*window));}
static void press_anchor(Web::HTML::HTMLAnchorElement& target){
 auto document=active_document;GC::Root<Web::HTML::HTMLAnchorElement> keep=&target;
 mouse_down_target=nullptr;mouse_down_anchor=&target;
 mouse_event(target,"mousedown"_fly_string,true);
 if(active_document==document&&!NativePage::failure)render(100,scroll_y);
}
static void release_anchor(Web::HTML::HTMLAnchorElement* target){
 auto down=mouse_down_anchor;mouse_down_anchor=nullptr;auto document=active_document;
 auto current=[&]{return down&&document&&active_document==document&&NativeScripts::active(*document)&&&down->document()==document.ptr()&&down->is_connected()&&!NativePage::failure;};
 if(!current())return;
 mouse_event(*down,"mouseup"_fly_string,false);
 if(!current())return;
 if(down.ptr()==target)mouse_event(*down,"click"_fly_string,false);
 if(active_document==document&&!NativePage::failure)refresh_forms();
}
'''
 change(marker,helpers+r"""
#ifdef NATIVE_FRAGMENTS_TEST_INPUT_ACK
static uint64_t test_input_sequence;
struct TestInputAck {
 bool keyboard;
 ~TestInputAck(){if(keyboard){VERIFY(++test_input_sequence);printf("INPUT|ACK|sequence=%llu\n",static_cast<unsigned long long>(test_input_sequence));}}
};
#endif
"""+'\n'+marker)
 change(marker,marker+"\n#ifdef NATIVE_FRAGMENTS_TEST_INPUT_ACK\n TestInputAck completed{kind==3};\n#endif")
 change('if(!a){if(y>=mobile_toolbar_height){','if(!a){if(mouse_down_anchor){release_anchor(frontmost_anchor(x,y));return;}if(y>=mobile_toolbar_height){')
 change('if(!a){if(x>=52&&x<748&&y>=92&&y<438){','if(!a){if(mouse_down_anchor){release_anchor(frontmost_anchor(x,y));return;}if(x>=52&&x<748&&y>=92&&y<438){')
 mobile_link='if(auto const* hit=link_at(x,page_y))mouse_down_href=hit->href;'
 change(mobile_link,'if(auto* anchor=frontmost_anchor(x,y)){press_anchor(*anchor);return;}')
 desktop_link='if(auto const* hit=link_at(cx,page_y))mouse_down_href=hit->href;'
 change(desktop_link,'if(auto* anchor=frontmost_anchor(x,y)){press_anchor(*anchor);return;}')
 change('address_focused=select_all=false;mouse_down_href={};mouse_down_element=nullptr;','address_focused=select_all=false;activate_window();mouse_down_href={};mouse_down_element=nullptr;',2)
 change('if(kind!=3)return;','if(kind!=3)return;\n if(b&&!address_focused&&!(flags&(2|4))&&a!=1)activate_window();')
 text='#include <LibWeb/HighResolutionTime/TimeOrigin.h>\n'+text
 text+=r'''
namespace NativeFragments {
void activate_anchor(Web::HTML::HTMLAnchorElement& anchor){
 auto document=NativePaint::active_document;
 if(!document||&anchor.document()!=document.ptr()||!NativeScripts::active(*document)||!anchor.is_connected()||!anchor.has_attribute(Web::HTML::AttributeNames::href))return;
 auto href=anchor.href();auto bytes=href.bytes_as_string_view();
 if(bytes.length()>=sizeof(NativePaint::address_text)){
  NativePaint::status_text="Link address exceeds the navigation limit";printf("NHTTPS|LINK-REJECTED|too-long\n");NativePaint::render(100,NativePaint::scroll_y);return;
 }
 auto location=href.to_byte_string();printf("BROWSER|LINK-CLICK\n");NativePaint::open_location(location.characters(),NativePaint::NavKind::Push);
}
}
'''
 # Real upstream EventDispatcher invokes this only for a surviving default
 # action. preventDefault and callback-driven replacement run before it.
 from extend import patch
 anchor=(root/'build/ladybird-native-forms/profile/HTMLAnchorElement.cpp').read_text()
 anchor=patch(anchor,'void HTMLAnchorElement::activation_behavior(', 'NativeFragments::activate_anchor(*this);')
 (stage/'Anchor.cpp').write_text('#include "fragment.h"\n'+anchor)
 # Preserve the current CSP-report-enabled native loader implementation while
 # applying fragment-free transport URLs and fragment inheritance to redirects.
 broker=(root/'build/ladybird-native-sites/profile/CSPReportBroker.cpp').read_text()
 old='bool allowed(URL::URL const& u){auto s=u.serialize().to_byte_string();return HTTPSPolicy::allowed(s.characters(),HTTPS_GOOD_PORT,HTTPS_BAD_PORT,HTTPS_CORS_PORT);}'
 new='bool allowed(URL::URL const& u){auto logical=u.serialize();if(logical.bytes_as_string_view().length()>=2048)return false;auto s=u.serialize(URL::ExcludeFragment::Yes).to_byte_string();return HTTPSPolicy::allowed(s.characters(),HTTPS_GOOD_PORT,HTTPS_BAD_PORT,HTTPS_CORS_PORT);}'
 assert broker.count(old)==1;broker=broker.replace(old,new)
 old='auto s=job->url.serialize().to_byte_string();auto origin='
 assert broker.count(old)==1;broker=broker.replace(old,'auto s=job->url.serialize(URL::ExcludeFragment::Yes).to_byte_string();auto origin=')
 old='   if(!target.has_value()||!allowed(*target)'
 assert broker.count(old)==1;broker=broker.replace(old,'   if(target.has_value()&&!target->fragment().has_value())target->set_fragment(job->url.fragment());\n'+old)
 (stage/'HTTPS.cpp').write_text(broker)
 (stage/'policy.h').write_text((root/'experiments/ladybird-native-sites/policy.h').read_text())
 return text
