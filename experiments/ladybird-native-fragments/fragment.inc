// SPDX-License-Identifier: BSD-2-Clause
// Native platform boundary: history/viewport storage, real DOM and queued event.
static void begin_history_restore(){
 if(!history_auto_scroll_restoration){scroll_restore.cancel();restore_quiet_turns=0;navigation_settling=false;return;}
 auto entry=history.current();if(!entry||entry->document_id!=fragment_document_id)return;
 if(fragment_auto_scroll_pending||fragment_scroll_canceled)scroll_restore.cancel();else scroll_restore.begin(entry->scroll);
 restore_quiet_turns=0;navigation_settling=true;
 scroll_y=scroll_restore.resolve(scroll_y,maximum_scroll,false);render(100,scroll_y);
}
static bool same_document(URL::URL const& url,NavKind mode,int target){
 if(!active_document||!NativeScripts::active(*active_document)||showing_error)return false;
 auto document=active_document;auto old=document->url();
 if(!url.equals(old,URL::ExcludeFragment::Yes))return false;
 if(mode==NavKind::Traverse){auto entry=history.get(target);if(!entry||entry->document_id!=fragment_document_id)return false;}
 else if(!url.fragment().has_value())return false;
 auto encoded=url.serialize().to_byte_string();if(encoded.length()>=sizeof(address_text))return false;
 // Retire only the pending main-page request. Its cancellation callback may
 // run synchronously; invalidate its token first, preserving this Document's
 // parser and admitted subresource callbacks when there is no replacement job.
 if(auto ticket=navigation_job){++navigation_request;navigation_job=0;pending_kind=NavKind::None;pending_target=-1;NativeHTTPS::cancel(ticket);}
 cancel_scroll_restore();fragment_scroll_canceled=false;fragment_auto_scroll_pending=mode!=NavKind::Traverse;
 // Explicit anchor reactivation can require scrolling even with clean style
 // and layout. Rebuild bounded real geometry; Location's same-hash setter has
 // already returned without reaching this platform boundary.
 document->set_needs_full_layout_tree_update(true);
 if(url==old&&mode!=NavKind::Traverse){navigation_settling=true;render(100,scroll_y);return true;}
 auto old_url=old.serialize();auto new_url=url.serialize();auto leaving=scroll_y;
 document->set_url(url);
 auto indicated=document->determine_the_indicated_part();
 document->set_target_element(indicated.has<Web::DOM::Element*>()?indicated.get<Web::DOM::Element*>():nullptr);
 finish_navigation(encoded.characters(),mode,target,leaving,mode==NavKind::Traverse);
 printf("FRAGMENT|NAVIGATED|document=%llu|kind=%u|url=%s\n",static_cast<unsigned long long>(fragment_document_id),unsigned(mode),encoded.characters());
 // The upstream traversal algorithm fires popstate synchronously after it
 // installs the destination entry state, then queues hashchange if needed.
 // pushState/replaceState never pass through this branch.
 if(mode==NavKind::Traverse){
  auto state=NativeFragments::history_state(document->realm());
  if(state.is_error()){
   printf("HISTORY|POPSTATE-ERROR|state-deserialization-failed\n");
  }else{
   Web::Bindings::PopStateEventInit init;init.state=state.release_value();
   auto event=Web::HTML::PopStateEvent::create(document->realm(),"popstate"_fly_string,init);
   event->set_is_trusted(true);document->window()->dispatch_event(*event);
  }
 }
 // Hashchange is queued after the synchronous URL/history update. The task is
 // document-bound so normal retirement removes its roots and pending callback.
 if(old.fragment()!=url.fragment()){
  Web::HTML::queue_global_task(Web::HTML::Task::Source::NavigationAndTraversal,*document->window(),GC::create_function(document->heap(),[document=GC::Ref{*document},old_url=move(old_url),new_url=move(new_url)]{
   if(!NativeScripts::active(*document))return;
   Web::Bindings::HashChangeEventInit init;init.old_url=old_url;init.new_url=new_url;
   auto event=Web::HTML::HashChangeEvent::create(document->realm(),"hashchange"_fly_string,init);
   event->set_is_trusted(true);document->window()->dispatch_event(*event);
   // No document/status/viewport access after a callback: it can replace us.
  }));
 }
 return true;
}
