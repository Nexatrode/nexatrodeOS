# SPDX-License-Identifier: BSD-2-Clause
from adapt import function


def expose_window_history(text):
    original = function(text, 'GC::Ref<History> Window::history() const')
    declaration = original[:original.index('{')].rstrip()
    replacement = declaration + '\n{\n    return associated_document().history();\n}'
    text = text.replace(original, replacement)
    include = '#include <LibWeb/HTML/History.h>\n'
    if include not in text:
        text = include + text
    return text


def emit(root,base,stage):
 window=(stage/'Window.cpp').read_text()
 (stage/'Window.cpp').write_text(expose_window_history(window))
 text=(root/'experiments/ladybird-native-sites/painter.cpp').read_text()
 # This profile extends the bounded native history record with document IDs
 # and same-document History.state values; compile against its own header.
 text=text.replace('#include "../ladybird-native-history/history.h"','#include <history.h>')
 def change(old,new,count=1):
  nonlocal text
  assert text.count(old)==count,old[:100];text=text.replace(old,new)
 change('static unsigned restore_quiet_turns;','static unsigned restore_quiet_turns;\nstatic uint64_t fragment_document_id;\nstatic bool fragment_auto_scroll_pending;\nstatic void begin_history_restore();')
 change('static void finish_navigation(char const*,NavKind,int,float);','static void finish_navigation(char const*,NavKind,int,float,bool=false);')
 change('static void finish_navigation(char const* url,NavKind mode,int target,float leaving){','static void finish_navigation(char const* url,NavKind mode,int target,float leaving,bool same_document_transition){')
 change('static void cancel_scroll_restore(){scroll_restore.cancel();restore_quiet_turns=0;}','static void cancel_scroll_restore(){scroll_restore.cancel();restore_quiet_turns=0;fragment_auto_scroll_pending=false;}')
 change('NativeScripts::begin(doc);','VERIFY(++fragment_document_id);fragment_auto_scroll_pending=doc.url().fragment().has_value();\n NativeScripts::begin(doc);',2)
 change('VERIFY(ok);pending_kind=NavKind::None;', 'VERIFY(ok);history.stamp(fragment_document_id);if(mode==NavKind::Traverse)history_states.traverse(target);else if(same_document_transition&&mode==NavKind::Push){auto current=history_states.current();if(current&&current->has_value())history_states.push(current->value());else history_states.push_empty();}else if(!same_document_transition&&mode==NavKind::Replace)history_states.replace_empty();else if(!same_document_transition&&mode==NavKind::Push)history_states.push_empty();pending_kind=NavKind::None;')
 # The parent loader now accepts bounded method/header/body parameters for
 # native form submission. Anchor this overlay to the stable prefix instead of
 # its complete parameter list so the same-document adapter stays compatible
 # with the current shared HTTPS loader signature.
 open_https='static void open_https(URL::URL url,NavKind mode=NavKind::Push,int target=-1,'
 assert text.count(open_https)==1
 text=text.replace(open_https,'#include "fragment.inc"\n'+open_https,1)
 change('auto parsed=URL::Parser::basic_parse(StringView{location,__builtin_strlen(location)});','auto parsed=URL::Parser::basic_parse(StringView{location,__builtin_strlen(location)},active_document->url());if(mode!=NavKind::Replace&&parsed.has_value()&&same_document(*parsed,mode,target))return;')
 # Geometry comes from the same real layout capture as painted boxes/text.
 change(''' if(!enabled)return;commands.clear();hits.clear();controls.clear();control_tab_order.clear();pointer_hits.clear();unsigned boxes=0,glyphs=0;''',''' if(!enabled)return;commands.clear();hits.clear();controls.clear();control_tab_order.clear();pointer_hits.clear();unsigned boxes=0,glyphs=0;
 auto indicated=active_document->determine_the_indicated_part();
 auto* fragment_target=indicated.has<Web::DOM::Element*>()?indicated.get<Web::DOM::Element*>():nullptr;
 bool fragment_found=false;float fragment_y=0;''')
 change('  bottom=max(bottom,by+bh);','''  bottom=max(bottom,by+bh);
  if(fragment_target&&box.dom_node()==fragment_target&&style.visibility()==Web::CSS::Visibility::Visible){fragment_found=true;fragment_y=by;}''')
 change('hits.append({x+off.x().to_float(),y+off.y().to_float(),fragment.width().to_float(),fragment.height().to_float(),anchor->href()});break;',"""hits.append({x+off.x().to_float(),y+off.y().to_float(),fragment.width().to_float(),fragment.height().to_float(),anchor->href()});
     auto link_id=anchor->id().value_or(FlyString{}).bytes_as_string_view();
     if(link_id.starts_with("fragment-link-"sv))printf("FRAGMENT|LINK|id=%.*s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\\n",int(min(link_id.length(),size_t(64))),link_id.characters_without_null_termination(),hits.last().x,hits.last().y,hits.last().w,hits.last().h);
     break;""")
 # Inline targets use their first captured text fragment when no box exists.
 change('   auto* dom=fragment.layout_node().dom_node();','''   auto* dom=fragment.layout_node().dom_node();
   if(fragment_target&&!fragment_found&&dom&&fragment.layout_node().computed_values().visibility()==Web::CSS::Visibility::Visible){for(auto n=dom;n;n=n->parent())if(n==fragment_target){fragment_found=true;fragment_y=y+off.y().to_float();break;}}''')
 change(''' if(scroll_restore.active()){scroll_y=scroll_restore.resolve''',''' if(fragment_auto_scroll_pending){
  if(indicated.has<Web::DOM::Document::TopOfTheDocument>())scroll_y=0;
  else if(fragment_found)scroll_y=NativeHistory::clamp_scroll(fragment_y,maximum_scroll);
  else scroll_y=NativeHistory::clamp_scroll(scroll_y,maximum_scroll);
  printf("FRAGMENT|VIEWPORT|found=%u|y=%.0f|scroll=%.0f|max=%.0f\\n",fragment_found,fragment_y,scroll_y,maximum_scroll);
 }else if(scroll_restore.active()){scroll_y=scroll_restore.resolve''')
 text='#include "fragment.h"\n#include <LibJS/Runtime/JSONObject.h>\n#include <LibWeb/HTML/HashChangeEvent.h>\n#include <LibWeb/Bindings/HashChangeEvent.h>\n#include <LibWeb/HTML/PopStateEvent.h>\n#include <LibWeb/Bindings/PopStateEvent.h>\n#include <LibWeb/WebIDL/DOMException.h>\n'+text
 change('static bool showing_error,resources_loading;','static bool showing_error,resources_loading;\nstatic bool navigation_settling;\nstatic bool history_auto_scroll_restoration=true;\nstatic NativeHistory::StateStack<Web::HTML::SerializationRecord> history_states;')
 text+='''
namespace NativeFragments {
Web::WebIDL::ExceptionOr<void> navigate(Web::DOM::Document& document,URL::URL const& url,bool replace){
 if(NativePaint::active_document.ptr()!=&document||!NativeScripts::active(document))
  return Web::WebIDL::InvalidStateError::create(document.realm(),"Retired Location is unavailable"_utf16);
 auto serialized=url.serialize();
 if(serialized.bytes_as_string_view().length()>=2048)
  return Web::WebIDL::NotSupportedError::create(document.realm(),"Native URL limit exceeded"_utf16);
 if(!NativePaint::same_document(url,replace?NativePaint::NavKind::Replace:NativePaint::NavKind::Push,-1))
  return Web::WebIDL::NotSupportedError::create(document.realm(),"Only same-document Location navigation is available"_utf16);
 return {};
}
size_t history_length(){return NativePaint::history.size();}
Web::WebIDL::ExceptionOr<JS::Value> history_state(JS::Realm& realm){
 auto state=NativePaint::history_states.current();
 if(!state||!state->has_value())return JS::js_null();
 auto const& record=state->value();
 if(record.is_empty())return Web::WebIDL::DataCloneError::create(realm,"Corrupt native history state"_utf16);
 if(record[0]==0){if(record.size()!=1)return Web::WebIDL::DataCloneError::create(realm,"Corrupt native history state"_utf16);return JS::js_undefined();}
 if(record[0]!=1)return Web::WebIDL::DataCloneError::create(realm,"Corrupt native history state"_utf16);
 return TRY(JS::JSONObject::parse_json(realm.vm(),AK::StringView{reinterpret_cast<char const*>(record.data()+1),record.size()-1}));
}
Web::WebIDL::ExceptionOr<Web::HTML::SerializationRecord> serialize_history_state(JS::VM& vm,JS::Value value){
 Web::HTML::SerializationRecord record;
 if(value.is_undefined()){record.append(static_cast<u8>(0));return record;}
 auto json=TRY(JS::JSONObject::stringify_impl(vm,value,{},{}));
 if(!json.has_value())return Web::WebIDL::DataCloneError::create(*vm.current_realm(),"History state is not JSON-serializable in this native build"_utf16);
 auto bytes=json->to_byte_string();
 if(bytes.length()>=65536)return Web::WebIDL::NotSupportedError::create(*vm.current_realm(),"Native history state exceeds 64 KiB"_utf16);
 record.append(static_cast<u8>(1));
 for(size_t i=0;i<bytes.length();++i)record.append(static_cast<u8>(bytes.characters()[i]));
 return record;
}
Web::WebIDL::ExceptionOr<void> history_push_replace(Web::DOM::Document& document,URL::URL const& url,Web::HTML::SerializationRecord&& serialized_state,bool replace){
 if(NativePaint::active_document.ptr()!=&document||!NativeScripts::active(document))
  return Web::WebIDL::InvalidStateError::create(document.realm(),"Retired History is unavailable"_utf16);
 auto serialized=url.serialize();auto bytes=serialized.to_byte_string();
 if(bytes.length()>=2048)return Web::WebIDL::NotSupportedError::create(document.realm(),"Native URL limit exceeded"_utf16);
 bool ok=replace?NativePaint::history.replace(bytes.characters(),NativePaint::scroll_y):NativePaint::history.push(bytes.characters(),NativePaint::scroll_y);
 if(!ok)return Web::WebIDL::NotSupportedError::create(document.realm(),"Native history capacity exceeded"_utf16);
 // pushState does not move the viewport. Preserve its current position for a
 // later Forward traversal to this newly created entry.
 if(!replace)NativePaint::history.remember(NativePaint::scroll_y);
 if(replace)NativePaint::history_states.replace(move(serialized_state));else NativePaint::history_states.push(move(serialized_state));
 NativePaint::history.stamp(NativePaint::fragment_document_id);
 document.set_url(url);
 __builtin_strcpy(NativePaint::committed_url,bytes.characters());__builtin_strcpy(NativePaint::retry_url,bytes.characters());__builtin_strcpy(NativePaint::address_text,bytes.characters());
 NativePaint::navigation_settling=true;NativePaint::render(100,NativePaint::scroll_y);
 printf("HISTORY|API-COMMIT|kind=%s|index=%d|count=%zu|url=%s\\n",replace?"replace":"push",NativePaint::history.index(),NativePaint::history.size(),bytes.characters());
 return {};
}
void history_go(Web::DOM::Document& document,int delta){
 if(NativePaint::active_document.ptr()!=&document||!NativeScripts::active(document))return;
 if(delta==0){NativePaint::reload();return;}
 int origin=NativePaint::pending_kind==NativePaint::NavKind::Traverse?NativePaint::pending_target:NativePaint::history.index();
 int target=origin+delta;auto entry=NativePaint::history.get(target);
 if(!entry){printf("HISTORY|BOUNDARY|delta=%d\\n",delta);return;}
 char location[2048];__builtin_strcpy(location,entry->url);
 printf("HISTORY|REQUEST|target=%d|delta=%d\\n",target,delta);
 NativePaint::open_location(location,NativePaint::NavKind::Traverse,target);
}
bool history_auto_scroll_restoration(){return NativePaint::history_auto_scroll_restoration;}
void set_history_auto_scroll_restoration(bool enabled){NativePaint::history_auto_scroll_restoration=enabled;}
}
'''
 from fragment_profile_fixes import apply
 text=apply(base,stage,text)
 (stage/'painter.cpp').write_text(text)
