/* SPDX-License-Identifier: BSD-2-Clause
 * View-only caches keyed by rooted DOM identity. The actual value and selection
 * remain exclusively in HTMLInputElement. No IDs/indexes identify owners.
 */
struct EditingView {
 GC::Root<Web::DOM::Element> target;
 Vector<u32> bounds;Vector<float> positions;RefPtr<Gfx::GlyphRun> run;RefPtr<Gfx::Font const> geometry_font;float geometry_width=0;
 NativeEditing::Window window{false,0,0};float offset=0;bool follow=false,bounds_ready=false;
};
static Vector<EditingView> editing_views;
static void prune_editing_views(){
 editing_views.remove_all_matching([](auto const& view){
  if(!active_document||&view.target->document()!=active_document.ptr()||!view.target->is_connected())return true;
  for(auto const& hit:controls)if(hit.target.ptr()==view.target.ptr())return false;return true;
 });
}
static EditingView& editing_view(Web::HTML::HTMLInputElement& input){
 prune_editing_views();
 for(auto& view:editing_views)if(view.target.ptr()==&input)return view;
 VERIFY(editing_views.size()<16);editing_views.append({GC::make_root<Web::DOM::Element>(input)});return editing_views.last();
}
static NativeEditing::Range input_range(Web::HTML::HTMLInputElement& input){
 return NativeEditing::dom_range(input.value().length_in_code_units(),input.selection_start(),input.selection_end(),input.selection_direction_state()==Web::HTML::SelectionDirection::Backward);
}
static void set_input_range(Web::HTML::HTMLInputElement& input,NativeEditing::Range range,bool follow=true){
 input.set_the_selection_range(range.start,range.end,range.start==range.end?Web::HTML::SelectionDirection::None:range.backward?Web::HTML::SelectionDirection::Backward:Web::HTML::SelectionDirection::Forward,Web::HTML::SelectionSource::UI);
 editing_view(input).follow=follow;input.set_needs_style_update(true);
}
static bool editing_boundaries(EditingView& view,Web::HTML::HTMLInputElement& input){
 if(view.bounds_ready)return true;
 auto value=input.value();auto bounds=NativeEditing::boundaries(value.utf16_view());
 if(!bounds.has_value()){NativePage::fail("Text exceeds native editing limits");return false;}
 view.bounds=bounds.release_value();view.bounds_ready=true;return true;
}
static bool shape_input(ControlHit const& hit,Web::HTML::HTMLInputElement& input,EditingView& view){
 auto value=input.value();auto length=value.length_in_code_units();bool active=active_document->active_element()==&input;
 // An active field must keep its caret visible when style changes without a
 // focus transition. Preserve geometry identity across value invalidations.
 if(active&&view.geometry_font&&(view.geometry_font.ptr()!=hit.font.ptr()||view.geometry_width!=hit.cw))view.follow=true;
 view.geometry_font=hit.font;view.geometry_width=hit.cw;

 if(active&&!editing_boundaries(view,input))return false;
 auto window=view.window;

 if(active&&view.follow){
  auto range=input_range(input);auto focus=range.backward?range.start:range.end;
  // Keep the already shaped window while the caret remains inside. Moving
  // through short fields therefore does not reshape or resegment the value.
  if(!window.valid||focus<window.start||focus>window.end)window=NativeEditing::shape_window(view.bounds,length,focus);
  if(!window.valid){NativePage::fail("Text cluster exceeds native shaping limit");return false;}
 }else if(!window.valid)window={true,0,NativeEditing::shaped_prefix_units(value.utf16_view())};
 if(active){
  window.start=NativeEditing::ceil_boundary(view.bounds,window.start);window.end=NativeEditing::floor_boundary(view.bounds,window.end);
  auto range=input_range(input);auto focus=range.backward?range.start:range.end;
  if(view.follow&&(focus<window.start||focus>window.end))window=NativeEditing::shape_window(view.bounds,length,focus);
  if(!window.valid||(length&&window.start>=window.end)){NativePage::fail("Text cluster exceeds native shaping limit");return false;}
 }

 if(!view.run||window.start!=view.window.start||window.end!=view.window.end||&view.run->font()!=hit.font.ptr()){
  view.window=window;view.run=Gfx::shape_text({},0,value.utf16_view().substring_view(window.start,window.end-window.start),*hit.font,Gfx::GlyphRun::TextType::Ltr);
  view.positions.resize(window.end-window.start+1);
  if(!NativeEditing::cluster_positions(view.run->glyphs(),window.end-window.start,view.positions.data(),view.positions.size())){NativePage::fail("Native text geometry is not supported");return false;}
  view.offset=0;
 }
 auto range=input_range(input);auto focus=range.backward?range.start:range.end;
 if(active&&view.follow&&focus>=view.window.start&&focus<=view.window.end)view.offset=NativeEditing::follow_caret(view.offset,view.positions[focus-view.window.start],view.positions.last(),hit.cw);
 else {auto maximum=max(0.f,view.positions.last()+1-hit.cw);view.offset=clamp(view.offset,0.f,maximum);}
 view.follow=false;return true;
}
static void point_input(Web::HTML::HTMLInputElement& input,float x){
 for(auto const& hit:controls)if(hit.target.ptr()==&input){
  auto& view=editing_view(input);if(!editing_boundaries(view,input)||!shape_input(hit,input,view))return;
  auto offset=NativeEditing::hit_boundary(view.bounds,view.positions,view.window,x-hit.cx+view.offset);
  set_input_range(input,{offset,offset,false});return;
 }
}
static void input_value_changed(Web::HTML::HTMLElement& element){
 for(auto& view:editing_views)if(view.target.ptr()==&element){view.bounds.clear();view.bounds_ready=false;view.run=nullptr;view.window={false,0,0};return;}
}
