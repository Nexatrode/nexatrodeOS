// SPDX-License-Identifier: BSD-2-Clause
#include "completion.h"
#include "parser_bridge.h"
#include "scripts.h"
#include <LibGC/Root.h>
#include <LibGC/Weak.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/Parser/HTMLParser.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/HTML/EventLoop/TaskQueue.h>
#include <stdio.h>
namespace NativeCompletion {
static GC::Weak<Web::DOM::Document> current;
void start(Web::DOM::Document& doc){
 VERIFY(NativeScripts::active(doc)&&!NativeHTML::pending(doc));
 if(auto state=doc.native_html_parser_end_state()){state->schedule_progress_check();return;}
 if(doc.is_completely_loaded())return;
 current=GC::Weak<Web::DOM::Document>{doc};
 printf("COMPLETE|START|parser=%u\n",bool(doc.parser()));
 Web::HTML::HTMLParser::the_end(GC::Ref{doc},doc.parser());
}
void cancel(Web::DOM::Document& doc){
 NativeHTML::cancel(doc);
 if(auto state=GC::Root<Web::HTML::HTMLParserEndState>{doc.native_html_parser_end_state()})state->native_cancel();
 if(auto parser=GC::Root<Web::HTML::HTMLParser>{doc.parser()}){
  if(!parser->aborted())parser->abort();doc.detach_parser();
 }
 Web::HTML::main_thread_event_loop().task_queue().remove_tasks_matching([&](auto const& task){return task.document()==&doc;});
 if(current.ptr()==&doc)current={};
}
bool pending(Web::DOM::Document const& doc){return bool(doc.native_html_parser_end_state())||bool(doc.parser());}
bool pending(){auto doc=current.ptr();return doc&&pending(*doc);}
}
