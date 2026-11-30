# SPDX-License-Identifier: BSD-2-Clause
def emit(root,stage):
 import re,sys
 sys.path.append(str(root/'experiments/ladybird-native-layout'))
 from adapt import function
 upstream=(root/'build/ladybird-native-sites/source/Libraries/LibWeb/HTML/Window.cpp').read_text()
 text=(root/'build/ladybird-native-window/profile/Window.cpp').read_text()
 old=function(text,'void Window::fire_a_page_transition_event(')
 text=text.replace(old,function(upstream,'void Window::fire_a_page_transition_event('))
 (stage/'Window.cpp').write_text('#include <LibWeb/Bindings/PageTransitionEvent.h>\n#include <LibWeb/HTML/PageTransitionEvent.h>\n'+text)
 generated=root/'build/ladybird-native-scripts/generated/LibWeb/Bindings'
 text=(generated/'IntrinsicDefinitions.cpp').read_text()
 found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<PageTransitionEventPrototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1
 (stage/'CompletionIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/PageTransitionEvent.h>\n#include <LibWeb/Bindings/Event.h>\nnamespace Web::Bindings {\n'+found[0]+'\n}\n')
 text=(root/'build/ladybird-native-window/profile/Task.cpp').read_text()
 from extend import patch
 text=patch(text,'bool Task::is_permanently_unrunnable() const','return m_document&&(m_document->has_been_destroyed()||HTML::relevant_settings_object(*m_document).discarded());')
 (stage/'Task.cpp').write_text('#include <LibWeb/HTML/Scripting/Environments.h>\n'+text)

 # Actual optional-guard release; native top-level contexts do not create a parent guard.
 upstream=(root/'build/ladybird-native-sites/source/Libraries/LibWeb/HTML/Navigable.cpp').read_text()
 (stage/'NavigableCompletion.cpp').write_text('#include <LibWeb/HTML/Navigable.h>\nnamespace Web::HTML {\n'+function(upstream,'void Navigable::clear_navigation_load_event_guard()')+'\n}\n')
