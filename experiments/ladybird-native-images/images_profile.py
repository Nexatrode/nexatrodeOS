"""Real upstream image cells; explicit native package/codec/presentation boundary."""
import importlib.util,json,sys

def prepare_images(stage,root,here,base,layout):
 sys.path.insert(0,str(root/'experiments/ladybird-native-layout'))
 from adapt import function
 from extend import patch
 web=stage/'source/Libraries/LibWeb';profile=stage/'profile'
 def extract(path,namespace,sigs):
  original=(web/path).read_text()
  return original[:original.index('namespace '+namespace)]+ 'namespace '+namespace+' {\n'+'\n'.join(s+' = default;' if s+' = default;' in original else function(original,s) for s in sigs)+'\n}\n'
 for name,anchor,methods in (
  ('HTMLImageElement','    void update_the_image_data(bool', '    void native_retire();\n    void native_limit();\n'),
  ('SharedResourceRequest','    void fetch_resource(', '    void native_fetch(JS::Realm&);\n    void native_retire();\n')):
  p=web/'HTML'/(name+'.h');s=(base/'source/Libraries/LibWeb/HTML'/(name+'.h')).read_text();i=s.index(anchor);p.write_text(s[:i]+methods+s[i:])
 spec=importlib.util.spec_from_file_location('images_generate',root/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 g.PROFILES=json.loads((base/'binding-profile.json').read_text())['interfaces'];g.PROFILES['HTML/HTMLImageElement']='[Reflect] attribute USVString src; readonly attribute unsigned long naturalWidth; readonly attribute unsigned long naturalHeight; readonly attribute boolean complete; readonly attribute USVString currentSrc;'
 g.STAGE=stage;g.HERE=here;g.main()
 factory=(base/'profile/ElementFactory.cpp').read_text();factory='#include <LibWeb/HTML/HTMLImageElement.h>\n'+factory
 factory=factory.replace('    if(NativeLayout::real_elements_enabled()) {','    if(NativeLayout::real_elements_enabled()) {\n        if(local=="img"sv)return document.realm().create<HTML::HTMLImageElement>(document,move(name));')
 (profile/'ElementFactory.cpp').write_text(factory)
 sigs=['HTMLImageElement::HTMLImageElement(', 'HTMLImageElement::~HTMLImageElement()', 'void HTMLImageElement::finalize()', 'void HTMLImageElement::initialize(', 'void HTMLImageElement::adopted_from(', 'void HTMLImageElement::visit_edges(', 'DOM::Element const& HTMLImageElement::dimension_attribute_source()', 'void HTMLImageElement::set_dimension_attribute_source(', 'bool HTMLImageElement::is_presentational_hint(', 'void HTMLImageElement::apply_presentational_hints(', 'void HTMLImageElement::form_associated_element_attribute_changed(', 'GC::Ptr<Layout::Node> HTMLImageElement::create_layout_node(', 'void HTMLImageElement::adjust_computed_style(', 'Optional<Gfx::DecodedImageFrame> HTMLImageElement::default_image_frame_sized(', 'bool HTMLImageElement::is_image_available()', 'Optional<CSSPixels> HTMLImageElement::intrinsic_width()', 'Optional<CSSPixels> HTMLImageElement::intrinsic_height()', 'Optional<CSSPixelFraction> HTMLImageElement::intrinsic_aspect_ratio()', 'Optional<Gfx::DecodedImageFrame> HTMLImageElement::current_image_frame_sized(', 'void HTMLImageElement::set_visible_in_viewport(', 'unsigned HTMLImageElement::natural_width()', 'unsigned HTMLImageElement::natural_height()', 'bool HTMLImageElement::complete()', 'String HTMLImageElement::current_src()', 'Optional<ARIA::Role> HTMLImageElement::default_role()', 'bool HTMLImageElement::uses_srcset_or_picture()', 'void HTMLImageElement::update_the_image_data(', 'void HTMLImageElement::update_the_image_data_impl(', 'void HTMLImageElement::add_callbacks_to_image_request(', 'void HTMLImageElement::did_set_viewport_rect(', 'void HTMLImageElement::upgrade_pending_request_to_current_request()', 'void HTMLImageElement::restart_the_animation()', 'bool HTMLImageElement::current_request_has_running_animation()', 'void HTMLImageElement::start_animation_timer_if_visible()', 'Optional<ImageSourceAndPixelDensity> HTMLImageElement::select_an_image_source()', 'GC::Ptr<DecodedImageData> HTMLImageElement::decoded_image_data()']
 s=extract('HTML/HTMLImageElement.cpp','Web::HTML',sigs)
 s=s.replace('namespace Web::HTML {','namespace Web::HTML {\nGC_DEFINE_ALLOCATOR(HTMLImageElement);\nstatic void set_needs_layout_update_or_repaint_after_image_data_change(HTMLImageElement& el,DOM::SetNeedsLayoutReason){el.document().set_needs_full_layout_tree_update(true);}\n',1)
 s=patch(s,'void HTMLImageElement::form_associated_element_attribute_changed(', 'if(name==AttributeNames::src)update_the_image_data(true);')
 s=patch(s,'bool HTMLImageElement::is_presentational_hint(', 'return Base::is_presentational_hint(name);')
 s=patch(s,'void HTMLImageElement::apply_presentational_hints(', 'Base::apply_presentational_hints(properties);')
 s=patch(s,'GC::Ptr<Layout::Node> HTMLImageElement::create_layout_node(', 'return Element::create_layout_node_for_display_type(document(),style->display(),style,this);')
 s=patch(s,'void HTMLImageElement::adjust_computed_style(', """auto iw=intrinsic_width(),ih=intrinsic_height();if(!iw.has_value()||!ih.has_value()||ih->to_float()<=0)return;
auto w=style.size_value(CSS::PropertyID::Width),h=style.size_value(CSS::PropertyID::Height);
float width=iw->to_float(),height=ih->to_float();
if(w.is_auto() && h.is_length() && h.length().is_absolute())width=h.length().absolute_length_to_px().to_float()*iw->to_float()/ih->to_float();
if(h.is_auto() && w.is_length() && w.length().is_absolute())height=w.length().absolute_length_to_px().to_float()*ih->to_float()/iw->to_float();
if(w.is_auto() && (h.is_auto()||h.is_length()))style.set_property(CSS::PropertyID::Width,CSS::LengthStyleValue::create(CSS::Length::make_px(width)));
if(h.is_auto() && (w.is_auto()||w.is_length()))style.set_property(CSS::PropertyID::Height,CSS::LengthStyleValue::create(CSS::Length::make_px(height)));
if(style.property(CSS::PropertyID::AspectRatio).to_keyword()==CSS::Keyword::Auto)style.set_property(CSS::PropertyID::AspectRatio,CSS::RatioStyleValue::create(CSS::NumberStyleValue::create(iw->to_float()),CSS::NumberStyleValue::create(ih->to_float())));""")
 for dim in ('width','height'):s=patch(s,'unsigned HTMLImageElement::natural_'+dim+'()',f'if(auto size=intrinsic_{dim}();size.has_value())return unsigned(size->to_int());return 0;')
 s=patch(s,'bool HTMLImageElement::uses_srcset_or_picture()', 'return has_attribute(AttributeNames::srcset) || (parent_element() && parent_element()->local_name()=="picture"sv);')
 s=patch(s,'void HTMLImageElement::did_set_viewport_rect(', '(void)viewport_rect; // No responsive srcset in the package-only profile.')
 s=patch(s,'void HTMLImageElement::start_animation_timer_if_visible()', 'VERIFY(!current_request_has_running_animation()); // Static PNG/JPEG only.')
 s=patch(s,'Optional<ImageSourceAndPixelDensity> HTMLImageElement::select_an_image_source()', 'if(uses_srcset_or_picture())return {};auto src=attribute(AttributeNames::src);if(!src.has_value() || src->is_empty())return {};return ImageSourceAndPixelDensity{ImageSource{*src,Empty{}},1.0};')
 # Native document identity complements upstream fully-active and generation checks.
 s=s.replace('document().is_fully_active()', 'NativeImages::active(document())')
 s=patch(s,'void HTMLImageElement::update_the_image_data(', '''if(!NativeImages::active(document()))return;
if(!NativeImages::admit(*this))return;
m_load_event_delayer.clear(); // Release the superseded generation before selecting cache/empty/error paths.
update_the_image_data_impl(restart_animations,maybe_omit_events,++m_update_the_image_data_count);''')
 a=s.index('        // 19. Let request be');b=s.index('\n    }));',a)
 s=s[:a]+'''        NativeImages::fetch(*image_request,document().realm());
'''+s[b:]
 s=s.replace('auto delay_load_event = lazy_loading_attribute() == LazyLoading::Eager;', 'auto delay_load_event = true; // No lazy loading in this profile.')
 s=s.replace('batching_dispatcher().enqueue(', 'Platform::EventLoopPlugin::the().deferred_invoke(')
 s=s.replace('dispatch_event(DOM::Event::create(realm(), HTML::EventNames::load))', 'NativeImages::dispatch(*this,DOM::Event::create(realm(), HTML::EventNames::load))')
 s=s.replace('dispatch_event(DOM::Event::create(realm(), HTML::EventNames::error))', 'NativeImages::dispatch(*this,DOM::Event::create(realm(), HTML::EventNames::error))')
 # Stale callbacks must not clear a newer request's load guard.
 s=s.replace('''if (update_the_image_data_count != m_update_the_image_data_count) {
                    m_load_event_delayer.clear();
                    return;
                }''','''if (update_the_image_data_count != m_update_the_image_data_count)return;''')
 s=s.replace('''if (update_the_image_data_count != m_update_the_image_data_count) {
                m_load_event_delayer.clear();
                return;
            }''','''if (update_the_image_data_count != m_update_the_image_data_count)return;''')
 s=s.replace('''                m_current_frame_index = 0;
                m_animation_timer->stop();''','''                if(!NativeImages::active(document()) || update_the_image_data_count!=m_update_the_image_data_count)return;
                m_current_frame_index = 0;
                m_animation_timer->stop();''')
 s=s.replace('''            m_load_event_delayer.clear();
        });''','''            if(NativeImages::active(document()) && update_the_image_data_count==m_update_the_image_data_count)m_load_event_delayer.clear();
        });''')
 s=s.replace('[this, restart_animations, maybe_omit_events, url_string, previous_url]', '[this, restart_animations, maybe_omit_events, url_string, previous_url, update_the_image_data_count]')
 s=s.replace("""// 1. If restart animation is set, then restart the animation.""", """if(update_the_image_data_count!=m_update_the_image_data_count)return;
                // 1. If restart animation is set, then restart the animation.""")
 # Queued empty/invalid/cache tasks must not mutate a replacement generation.
 s=s.replace('[this, maybe_omit_events, previous_url]', '[this, maybe_omit_events, previous_url, update_the_image_data_count]')
 s=s.replace('[this, selected_source, maybe_omit_events, previous_url]', '[this, selected_source, maybe_omit_events, previous_url, update_the_image_data_count]')
 s=s.replace('if (!NativeImages::active(document())) {', 'if(update_the_image_data_count!=m_update_the_image_data_count)return;\n        if (!NativeImages::active(document())) {')
 s=s.replace("""if (m_pending_request && url_string == m_pending_request->current_url())
            return;""", """if (m_pending_request && url_string == m_pending_request->current_url()) {
            m_load_event_delayer.emplace(document());
            add_callbacks_to_image_request(*m_pending_request,maybe_omit_events,*url_string,previous_url,update_the_image_data_count);
            return;
        }""")
 s=s.replace('add_callbacks_to_image_request(*image_request, maybe_omit_events, *url_string, previous_url, update_the_image_data_count);', 'add_callbacks_to_image_request(*image_request, maybe_omit_events, *url_string, previous_url, update_the_image_data_count);\n        if(!NativeImages::active(document()) || update_the_image_data_count!=m_update_the_image_data_count)return;')
 # Inactive observer and timer retain actual fields/visitor but native retirement is explicit.
 s += '\nnamespace Web::HTML {\nvoid HTMLImageElement::native_limit(){auto count=++m_update_the_image_data_count;queue_a_microtask(&document(),GC::create_function(heap(),[self=GC::Ref{*this},count]{if(!NativeImages::active(self->document()) || count!=self->m_update_the_image_data_count)return;abort_the_image_request(self->realm(),self->m_current_request);abort_the_image_request(self->realm(),self->m_pending_request);self->m_pending_request=nullptr;self->m_current_request->set_state(ImageRequest::State::Broken);self->m_load_event_delayer.clear();NativeImages::dispatch(self,DOM::Event::create(self->realm(),HTML::EventNames::error));}));}\nvoid HTMLImageElement::native_retire(){++m_update_the_image_data_count;m_load_event_delayer.clear();m_animation_timer->stop();abort_the_image_request(realm(),m_current_request);abort_the_image_request(realm(),m_pending_request);m_pending_request=nullptr;}\nvoid HTMLImageElement::animate(){VERIFY_NOT_REACHED();}\n}\n'
 (profile/'HTMLImageElement.cpp').write_text('#include "images.h"\n#include <LibWeb/Platform/EventLoopPlugin.h>\n#include <LibWeb/CSS/StyleValues/LengthStyleValue.h>\n#include <LibWeb/CSS/StyleValues/RatioStyleValue.h>\n#include <LibWeb/CSS/StyleValues/NumberStyleValue.h>\n'+s)
 s=(web/'HTML/ImageRequest.cpp').read_text();s=patch(s,'void ImageRequest::set_current_url(', 'm_current_url=move(url);if(auto parsed=URL::Parser::basic_parse(m_current_url.bytes_as_string_view());parsed.has_value())m_shared_resource_request=SharedResourceRequest::get_or_create(realm,m_page,*parsed);')
 s=patch(s,'void ImageRequest::fetch_image(', 'VERIFY(m_shared_resource_request);m_shared_resource_request->native_fetch(realm);')
 (profile/'ImageRequest.cpp').write_text('#include <LibURL/Parser.h>\n'+s)
 sigs=['GC::Ref<SharedResourceRequest> SharedResourceRequest::get_or_create(', 'SharedResourceRequest::SharedResourceRequest(', 'SharedResourceRequest::~SharedResourceRequest()', 'void SharedResourceRequest::finalize()', 'void SharedResourceRequest::visit_edges(', 'GC::Ptr<DecodedImageData> SharedResourceRequest::image_data()', 'void SharedResourceRequest::touch_memory_cache_entry()', 'void SharedResourceRequest::add_callbacks(', 'bool SharedResourceRequest::needs_fetching()', 'bool SharedResourceRequest::is_fetching()']
 s=extract('HTML/SharedResourceRequest.cpp','Web::HTML',sigs).replace('namespace Web::HTML {','namespace Web::HTML {\nGC_DEFINE_ALLOCATOR(SharedResourceRequest);\nstatic u64 s_next_memory_cache_touch_serial;\n',1)
 s=s.replace('    shared_resource_requests.set(url, request);','    if(shared_resource_requests.size()<32)shared_resource_requests.set(url, request);else printf("IMAGE|LIMIT|cache\\n");')
 # Completion callbacks are moved before invoking; listeners may retire all caches.
 s+='''
namespace Web::HTML {
void SharedResourceRequest::native_retire(){m_callbacks.clear();m_load_event_delayer.clear();m_image_data=nullptr;m_document=nullptr;m_state=State::Failed;}
void SharedResourceRequest::handle_failed_fetch(){m_state=State::Failed;m_load_event_delayer.clear();GC::RootVector<GC::Ptr<GC::Function<void()>>> callbacks;for(auto const& c:m_callbacks)callbacks.append(c.on_fail);m_callbacks.clear();for(auto& c:callbacks){if(!m_document || !NativeImages::active(*m_document))break;if(c)c->function()();}}
void SharedResourceRequest::handle_successful_resource_load(){m_state=State::Finished;m_load_event_delayer.clear();GC::RootVector<GC::Ptr<GC::Function<void()>>> callbacks;for(auto const& c:m_callbacks)callbacks.append(c.on_finish);m_callbacks.clear();for(auto& c:callbacks){if(!m_document || !NativeImages::active(*m_document))break;if(c)c->function()();}}
void SharedResourceRequest::handle_successful_fetch(URL::URL const&,StringView mime,ByteBuffer bytes){if(!m_document || !NativeImages::active(*m_document))return;m_image_data=NativeImages::decode(m_document->realm(),mime,bytes.bytes());if(m_image_data)handle_successful_resource_load();else handle_failed_fetch();}
}
'''
 (profile/'SharedResourceRequest.cpp').write_text('#include "images.h"\n#include <LibGC/RootVector.h>\n'+s)
 (profile/'DocumentObserver.cpp').write_text((web/'DOM/DocumentObserver.cpp').read_text())
 (profile/'DecodedImageData.cpp').write_text((web/'HTML/DecodedImageData.cpp').read_text())
 (profile/'SourceSet.cpp').write_text(extract('HTML/SourceSet.cpp','Web::HTML',['SourceSet::SourceSet()']))
 # The preceding Document.cpp's resource pruning now reaches genuine classes.
