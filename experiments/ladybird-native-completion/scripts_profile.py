# SPDX-License-Identifier: BSD-2-Clause
def emit(root,base,stage):
 import sys
 sys.path.append(str(root/'experiments/ladybird-native-layout'))
 from extend import patch
 text=(base/'Scripts.cpp').read_text()
 for signature in ('void parser_finished(DOM::Document& doc)','void pump()'):
  old=signature+'{';assert text.count(old)==1;text=text.replace(old,signature+'\n{')
 text=patch(text,'void parser_finished(DOM::Document& doc)', '''VERIFY(active(doc));
 if(NativeHTML::pending(doc)){printf("BLOCK|WAITING-FOR-EOF\\n");return;}
 current->parsed=true;NativeCompletion::start(doc);''')
 text=patch(text,'void pump()', '''if(!current||!current->parsed||current->loaded)return;
 auto session=GC::Root<Session>{current};auto doc=GC::Root<DOM::Document>{session->document};
 if(!doc->is_completely_loaded()||NativeCompletion::pending(*doc)||pending()||NativeResources::pending()||NativeLinks::pending()||doc->anything_is_delaying_the_load_event())return;
 session->loaded=true;
 printf("SCRIPT|DOCUMENT-COMPLETE|admitted=%u|pending=0|guards=0\\n",session->admitted);''')
 old='NativeHTML::cancel(*doc);';assert text.count(old)==1
 text=text.replace(old,'bool completing=bool(doc->native_html_parser_end_state());'+old+'if(!completing&&doc->parser())NativeCompletion::cancel(*doc);')
 old='current->parsed=false;';assert text.count(old)==1;text=text.replace(old,'if(!completing)current->parsed=false;')
 old='s->retired=true;NativeHTML::cancel(*s->document);';assert text.count(old)==1
 text=text.replace(old,old+'NativeCompletion::cancel(*s->document);')
 marker=' doc.realm().global_object().define_intrinsic_accessor("ErrorEvent"';assert text.count(marker)==1
 text=text.replace(marker,''' doc.realm().global_object().define_intrinsic_accessor("PageTransitionEvent"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::PageTransitionEventPrototype>(realm,"PageTransitionEvent"_fly_string);});
'''+marker)
 (stage/'Scripts.cpp').write_text('#include "completion.h"\n#include <LibWeb/Bindings/PageTransitionEvent.h>\n'+text)
