# SPDX-License-Identifier: BSD-2-Clause
import sys
def emit(root,base,stage):
 sys.path.append(str(root/'experiments/ladybird-native-layout'))
 from adapt import function
 from extend import patch
 web=root/'build/ladybird-native-sites/source/Libraries/LibWeb'
 text=(web/'HTML/Location.cpp').read_text()
 text=patch(text,'WebIDL::ExceptionOr<void> Location::navigate(',"""auto& owner=as<HTML::Window>(HTML::relevant_global_object(*this));
return NativeFragments::navigate(owner.associated_document(),url,history_handling==Bindings::NavigationHistoryBehavior::Replace || (!owner.associated_document().is_completely_loaded() && !owner.has_transient_activation()));""")
 # Single-origin native profile: preserve ordinary same-origin algorithms and
 # deny unprovided cross-origin forwarding rather than link a partial helper.
 a=text.index('    // 2. Let property be CrossOriginGetOwnPropertyHelper');b=text.index('\n}',a)
 text=text[:a]+'    return throw_completion(WebIDL::SecurityError::create(realm(),"Cross-origin Location unavailable"_utf16));'+text[b:]
 text=text.replace('return HTML::cross_origin_get(vm, static_cast<JS::Object const&>(*this), property_key, receiver);','return throw_completion(WebIDL::SecurityError::create(realm(),"Cross-origin Location unavailable"_utf16));')
 text=text.replace('return HTML::cross_origin_set(vm, static_cast<JS::Object&>(*this), property_key, value, receiver);','return throw_completion(WebIDL::SecurityError::create(realm(),"Cross-origin Location unavailable"_utf16));')
 text=text.replace('return HTML::cross_origin_own_property_keys(this);','return throw_completion(WebIDL::SecurityError::create(realm(),"Cross-origin Location unavailable"_utf16));')
 (stage/'Location.cpp').write_text('#include "fragment.h"\n'+text)
 text=(root/'build/ladybird-native-sites/profile/Window.cpp').read_text();text=text.replace(function(text,'GC::Ref<Location> Window::location()'),function((web/'HTML/Window.cpp').read_text(),'GC::Ref<Location> Window::location()'))
 text=text.replace(function(text,'bool Window::has_transient_activation()'),function((web/'HTML/Window.cpp').read_text(),'bool Window::has_transient_activation()'))
 (stage/'Window.cpp').write_text('#include <LibWeb/HTML/Location.h>\n'+text)
 text=(base/'profile/NativeScripts.cpp').read_text();marker='doc.realm().global_object().define_intrinsic_accessor("PageTransitionEvent"';assert text.count(marker)==1
 text=text.replace(marker,' doc.realm().global_object().define_intrinsic_accessor("HashChangeEvent"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::HashChangeEventPrototype>(realm,"HashChangeEvent"_fly_string);});\n doc.realm().global_object().define_intrinsic_accessor("PopStateEvent"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::PopStateEventPrototype>(realm,"PopStateEvent"_fly_string);});\n'+marker)
 (stage/'Scripts.cpp').write_text('#include <LibWeb/Bindings/HashChangeEvent.h>\n#include <LibWeb/Bindings/PopStateEvent.h>\n'+text)
 # The current native-sites parser already performs upstream initial-fragment
 # scrolling through Document::scroll_to_the_fragment(). Preserve that path.
 (stage/'HTMLParser.cpp').write_text((base/'HTMLParser.cpp').read_text())

 text=(base/'profile/Document.cpp').read_text()
 old=function(text,'void Document::set_target_element(')
 body=old.replace('CSS::Invalidation::invalidate_style_after_pseudo_class_state_change(CSS::PseudoClass::Target, old_target_element, element);','// Native bounded style reconstruction has no incremental invalidation graph.\n    if(old_target_element)old_target_element->set_needs_style_update(true);\n    if(element)element->set_needs_style_update(true);')
 text=text.replace(old,body)
 old='if (element.name() == fragment) {';assert text.count(old)==1
 text=text.replace(old,'if (is<HTML::HTMLAnchorElement>(element) && element.name() == fragment) {')
 (stage/'Document.cpp').write_text(text)

 text=(root/'build/ladybird-native-layout/profile/SelectorEngine.cpp').read_text()
 upstream=(web/'CSS/SelectorEngine.cpp').read_text();a=upstream.index('    case CSS::PseudoClass::Target:');b=upstream.index('    case CSS::PseudoClass::Dir:',a)
 marker='    default:printf("LIBWEB|DENY|CSS-pseudo-class-unprovided\\n");VERIFY_NOT_REACHED();';assert text.count(marker)==1
 text=text.replace(marker,upstream[a:b]+marker);(stage/'SelectorEngine.cpp').write_text(text)
