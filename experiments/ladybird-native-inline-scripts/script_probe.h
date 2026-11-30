/* SPDX-License-Identifier: BSD-2-Clause */
// Fixture-only Boolean observation of actual upstream script identity. No I/O.
#pragma once
#include <LibJS/Script.h>
#include <LibJS/Runtime/NativeFunction.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/Window.h>
#include <LibWeb/HTML/HTMLScriptElement.h>
#include <LibWeb/HTML/Scripting/ClassicScript.h>
#include <LibWeb/HTML/Scripting/Environments.h>
namespace NativeInlineTests {
class Records final:public JS::Cell {
 GC_CELL(Records,JS::Cell);GC_DECLARE_ALLOCATOR(Records);
public:
 Records()=default;
 GC::Ptr<JS::Script> slots[16];
private:
 void visit_edges(Visitor& visitor)override{Base::visit_edges(visitor);for(auto& record:slots)visitor.visit(record);}
};
GC_DEFINE_ALLOCATOR(Records);
inline GC::Ptr<JS::Script> active_record(JS::VM& vm){
 auto active=vm.get_active_script_or_module();auto* entry=active.get_pointer<GC::Ref<JS::Script>>();return entry?entry->ptr():nullptr;
}
inline int slot(JS::Value value){return value.is_int32()&&value.as_i32()>=0&&value.as_i32()<16?value.as_i32():-1;}
inline void install(Web::DOM::Document& document){
 auto records=document.heap().allocate<Records>();
 auto capture=JS::NativeFunction::create(document.realm(),"__fixtureCaptureScriptRecord"_utf16_fly_string,[records](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  int index=slot(vm.argument(0));auto active=active_record(vm);auto doc=as<Web::HTML::Window>(vm.realm().global_object()).document();
  if(index<0||!active||!doc->current_script()||records->slots[index])return JS::Value(false);
  records->slots[index]=active;return JS::Value(true);
 });
 auto different=JS::NativeFunction::create(document.realm(),"__fixtureScriptRecordsDiffer"_utf16_fly_string,[records](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  int a=slot(vm.argument(0)),b=slot(vm.argument(1));return JS::Value(a>=0&&b>=0&&records->slots[a]&&records->slots[b]&&records->slots[a]!=records->slots[b]);
 });
 document.realm().global_object().define_direct_property("__fixtureCaptureScriptRecord"_utf16_fly_string,capture,0);
 document.realm().global_object().define_direct_property("__fixtureScriptRecordsDiffer"_utf16_fly_string,different,0);
 auto probe=JS::NativeFunction::create(document.realm(),"__fixtureScriptRecord"_utf16_fly_string,[records](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto active=vm.get_active_script_or_module();auto* entry=active.get_pointer<GC::Ref<JS::Script>>();
  if(!entry || !(*entry)->host_defined())return JS::Value(false);
  int expected=slot(vm.argument(1));if(expected<0||records->slots[expected].ptr()!=entry->ptr())return JS::Value(false);
  auto* classic=as<Web::HTML::ClassicScript>((*entry)->host_defined());
  auto doc=as<Web::HTML::Window>(vm.realm().global_object()).document();
  return JS::Value(classic->script_record()==entry->ptr() && &classic->settings_object().realm()==&vm.realm() && &(*entry)->realm()==&vm.realm() && bool(doc->current_script())==vm.argument(0).to_boolean());
 });
 document.realm().global_object().define_direct_property("__fixtureScriptRecord"_utf16_fly_string,probe,0);
}
}
