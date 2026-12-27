#!/usr/bin/env python3
"""Experimental label-text hit testing over the native browser painter."""

def adapt(source):
    def once(old, new):
        nonlocal source
        assert source.count(old)==1, old
        source=source.replace(old,new,1)
    source='#include <LibWeb/HTML/HTMLLabelElement.h>\n'+source
    once('static Vector<Hit> hits;', '''static Vector<Hit> hits;
struct LabelHit {float x,y,w,h;GC::Root<Web::HTML::HTMLLabelElement> target;};
static Vector<LabelHit> label_hits;
static GC::Root<Web::HTML::HTMLLabelElement> mouse_down_label;''')
    source=source.replace('commands.clear();hits.clear();controls.clear();','commands.clear();hits.clear();label_hits.clear();controls.clear();')
    source=source.replace('mouse_down_anchor=nullptr;', 'mouse_down_anchor=nullptr;mouse_down_label=nullptr;')
    marker='  bottom=max(bottom,by+bh);'
    once(marker,marker+'''
  if(auto* label=as_if<Web::HTML::HTMLLabelElement>(box.dom_node());label && style.visibility()==Web::CSS::Visibility::Visible && bw>0 && bh>0){
   if(label_hits.size()>=128){NativePage::fail("Too many label fragments for this browser profile");return Web::TraversalDecision::Break;}
   label_hits.append({bx,by,bw,bh,GC::make_root(*const_cast<Web::HTML::HTMLLabelElement*>(label))});
  }''')
    marker='   for(auto element=dom ? dom->parent_element() : nullptr;element;element=element->parent_element()){\n    if(auto* anchor='
    once(marker,'''   for(auto element=dom && fragment.layout_node().computed_values().visibility()==Web::CSS::Visibility::Visible ? dom->parent_element() : nullptr;element;element=element->parent_element()){
    if(auto* label=as_if<Web::HTML::HTMLLabelElement>(*element)){
     if(label_hits.size()>=128){NativePage::fail("Too many label fragments for this browser profile");return Web::TraversalDecision::Break;}
     label_hits.append({x+off.x().to_float(),y+off.y().to_float(),fragment.width().to_float(),fragment.height().to_float(),GC::make_root(*const_cast<Web::HTML::HTMLLabelElement*>(label))});break;
    }
   }
   for(auto element=dom ? dom->parent_element() : nullptr;element;element=element->parent_element()){
    if(auto* anchor=''' )
    marker='static void activate_window(){'
    helper='''static Web::HTML::HTMLLabelElement* frontmost_label(float x,float y){
 if(x<52||x>=748||y<92||y>=438)return nullptr;
 for(size_t i=label_hits.size();i>0;--i){auto const& hit=label_hits[i-1];if(x-52>=hit.x&&x-52<hit.x+hit.w&&y-92+scroll_y>=hit.y&&y-92+scroll_y<hit.y+hit.h)return hit.target.ptr();}
 return nullptr;
}
static void press_label(Web::HTML::HTMLLabelElement& target){
 auto document=active_document;GC::Root<Web::HTML::HTMLLabelElement> keep=&target;
 mouse_down_target=nullptr;mouse_down_anchor=nullptr;mouse_down_label=&target;mouse_event(target,"mousedown"_fly_string,true);
 if(active_document==document&&!NativePage::failure)render(100,scroll_y);
}
static void release_label(Web::HTML::HTMLLabelElement* target){
 auto down=mouse_down_label;mouse_down_label=nullptr;auto document=active_document;
 auto current=[&]{return down&&document&&active_document==document&&NativeScripts::active(*document)&&&down->document()==document.ptr()&&down->is_connected()&&!NativePage::failure;};
 if(!current())return;mouse_event(*down,"mouseup"_fly_string,false);if(!current())return;
 if(down.ptr()==target)mouse_event(*down,"click"_fly_string,false);
 if(active_document==document&&!NativePage::failure)refresh_forms();
}
'''
    once(marker,helper+marker)
    once('if(!a){if(mouse_down_anchor){release_anchor(frontmost_anchor(x,y));return;}release_control(frontmost_control(x,y));return;}', 'if(!a){if(mouse_down_anchor){release_anchor(frontmost_anchor(x,y));return;}if(mouse_down_label){release_label(frontmost_label(x,y));return;}release_control(frontmost_control(x,y));return;}')
    once('  if(auto* anchor=frontmost_anchor(x,y)){press_anchor(*anchor);return;}','  if(auto* anchor=frontmost_anchor(x,y)){press_anchor(*anchor);return;}\n  if(auto* label=frontmost_label(x,y)){press_label(*label);return;}')
    return source
