"""Real upstream image cells; explicit native package/codec/presentation boundary."""
import importlib.util,json,sys

def prepare_images(stage,root,here,base,layout):
 sys.path.insert(0,str(root/'experiments/ladybird-native-layout'))
 from adapt import function
 from extend import patch
 web=stage/'source/Libraries/LibWeb';profile=stage/'profile'
 # The layout-only prerequisite supplies a fail-closed image_data() stub.
 # This image stage now links Ladybird's real SharedResourceRequest pipeline,
 # so retain the CSS external-image guard while removing the obsolete stub.
 native_css_fetch=(layout/'profile/NativeCSSFetch.cpp').read_text()
 image_data=function(native_css_fetch,'GC::Ptr<DecodedImageData> SharedResourceRequest::image_data() const')
 assert native_css_fetch.count(image_data)==1
 (profile/'NativeCSSFetch.cpp').write_text(native_css_fetch.replace(image_data,'',1))
 def extract(path,namespace,sigs):
  original=(web/path).read_text()
  return original[:original.index('namespace '+namespace)]+ 'namespace '+namespace+' {\n'+'\n'.join(s+' = default;' if s+' = default;' in original else function(original,s) for s in sigs)+'\n}\n'
 for name,anchor,methods in (
  ('HTMLImageElement','    void update_the_image_data(bool', '    void native_retire();\n    void native_limit();\n'),
  ('SharedResourceRequest','    void fetch_resource(', '    void native_fetch(JS::Realm&);\n    void native_retire();\n    void native_complete(GC::Ptr<DecodedImageData>);\n    GC::Ptr<JS::Cell> native_load_state() const { return m_native_load_state; }\n    GC::Ptr<DOM::Document> native_document() const { return m_document; }\n    void set_native_load_state(GC::Ptr<JS::Cell> state) { m_native_load_state=state; }\n')):
  p=web/'HTML'/(name+'.h');s=(base/'source/Libraries/LibWeb/HTML'/(name+'.h')).read_text();i=s.index(anchor);p.write_text(s[:i]+methods+s[i:])
 p=web/'HTML/HTMLImageElement.h';s=p.read_text();anchor='    virtual ~HTMLImageElement() override;';assert s.count(anchor)==1
 p.write_text(s.replace(anchor,anchor+'\n    virtual void inserted() override;'))
 p=web/'HTML/ImageRequest.h';s=p.read_text();s=s.replace('void set_current_url(JS::Realm&, String);','void set_current_url(JS::Realm&, String,CORSSettingAttribute);');s=s.replace('#include <LibWeb/Forward.h>','#include <LibWeb/Forward.h>\n#include <LibWeb/HTML/CORSSettingAttribute.h>');assert 'void set_current_url(JS::Realm&, String,CORSSettingAttribute);' in s;p.write_text(s)
 p=web/'HTML/SharedResourceRequest.h';s=p.read_text();s=s.replace('get_or_create(JS::Realm&, GC::Ref<Page>, URL::URL const&);','get_or_create(JS::Realm&, GC::Ref<Page>, URL::URL const&,bool cors=false,bool credentialed=true);');assert 'get_or_create(JS::Realm&, GC::Ref<Page>, URL::URL const&,bool cors=false,bool credentialed=true);' in s;p.write_text(s)
 # The shared request map is URL-keyed upstream. Keep its bounded cache, but
 # never reuse one shared image request across distinct CORS/credentials modes.
 p=web/'HTML/SharedResourceRequest.h';s=p.read_text();anchor='    GC::Ptr<DOM::Document> m_document;';assert s.count(anchor)==1
 p.write_text(s.replace(anchor, '    bool m_native_cors_mode { false };\n    bool m_native_credentials { true };\n    GC::Ptr<JS::Cell> m_native_load_state;\n'+anchor))
 p=web/'HTML/SharedResourceRequest.h';s=p.read_text();anchor='    URL::URL const& url() const { return m_url; }';assert s.count(anchor)==1
 p.write_text(s.replace(anchor,anchor+'\n    bool native_request_mode_matches(bool cors,bool credentialed) const { return m_native_cors_mode==cors&&m_native_credentials==credentialed; }'))
 spec=importlib.util.spec_from_file_location('images_generate',root/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 g.PROFILES=json.loads((base/'binding-profile.json').read_text())['interfaces'];g.PROFILES['HTML/HTMLImageElement']='[Reflect] attribute USVString src; [Reflect] attribute USVString srcset; [Reflect] attribute USVString sizes; readonly attribute unsigned long naturalWidth; readonly attribute unsigned long naturalHeight; readonly attribute boolean complete; readonly attribute USVString currentSrc; Promise<undefined> decode();'
 g.PROFILES['HTML/HTMLPictureElement']=''
 g.PROFILES['HTML/HTMLSourceElement']='[Reflect] attribute USVString src; [Reflect] attribute USVString type; [Reflect] attribute USVString srcset; [Reflect] attribute USVString sizes; [Reflect] attribute USVString media; [Reflect] attribute unsigned long width; [Reflect] attribute unsigned long height;'
 g.STAGE=stage;g.HERE=here;g.main()
 factory=(base/'profile/ElementFactory.cpp').read_text();factory='#include <LibWeb/HTML/HTMLImageElement.h>\n#include <LibWeb/HTML/HTMLPictureElement.h>\n#include <LibWeb/HTML/HTMLSourceElement.h>\n'+factory
 factory=factory.replace('    if(NativeLayout::real_elements_enabled()) {','    if(NativeLayout::real_elements_enabled()) {\n        if(local=="img"sv)return document.realm().create<HTML::HTMLImageElement>(document,move(name));\n        if(local=="source"sv)return document.realm().create<HTML::HTMLSourceElement>(document,move(name));\n        if(local=="picture"sv)return document.realm().create<HTML::HTMLPictureElement>(document,move(name));')
 (profile/'ElementFactory.cpp').write_text(factory)
 sigs=['HTMLImageElement::HTMLImageElement(', 'HTMLImageElement::~HTMLImageElement()', 'void HTMLImageElement::finalize()', 'void HTMLImageElement::initialize(', 'void HTMLImageElement::adopted_from(', 'void HTMLImageElement::visit_edges(', 'DOM::Element const& HTMLImageElement::dimension_attribute_source()', 'void HTMLImageElement::set_dimension_attribute_source(', 'void HTMLImageElement::set_source_set(', 'bool HTMLImageElement::is_presentational_hint(', 'void HTMLImageElement::apply_presentational_hints(', 'void HTMLImageElement::form_associated_element_attribute_changed(', 'GC::Ptr<Layout::Node> HTMLImageElement::create_layout_node(', 'void HTMLImageElement::adjust_computed_style(', 'Optional<Gfx::DecodedImageFrame> HTMLImageElement::default_image_frame_sized(', 'bool HTMLImageElement::is_image_available()', 'Optional<CSSPixels> HTMLImageElement::intrinsic_width()', 'Optional<CSSPixels> HTMLImageElement::intrinsic_height()', 'Optional<CSSPixelFraction> HTMLImageElement::intrinsic_aspect_ratio()', 'Optional<Gfx::DecodedImageFrame> HTMLImageElement::current_image_frame_sized(', 'void HTMLImageElement::set_visible_in_viewport(', 'WebIDL::UnsignedLong HTMLImageElement::width() const', 'void HTMLImageElement::set_width(', 'WebIDL::UnsignedLong HTMLImageElement::height() const', 'void HTMLImageElement::set_height(', 'unsigned HTMLImageElement::natural_width()', 'unsigned HTMLImageElement::natural_height()', 'bool HTMLImageElement::complete()', 'String HTMLImageElement::current_src()', 'Optional<ARIA::Role> HTMLImageElement::default_role()', 'bool HTMLImageElement::uses_srcset_or_picture()', 'void HTMLImageElement::update_the_image_data(', 'void HTMLImageElement::update_the_image_data_impl(', 'void HTMLImageElement::add_callbacks_to_image_request(', 'void HTMLImageElement::did_set_viewport_rect(', 'void HTMLImageElement::upgrade_pending_request_to_current_request()', 'void HTMLImageElement::restart_the_animation()', 'bool HTMLImageElement::current_request_has_running_animation()', 'void HTMLImageElement::start_animation_timer_if_visible()', 'Optional<ImageSourceAndPixelDensity> HTMLImageElement::select_an_image_source()', 'bool HTMLImageElement::allows_auto_sizes() const', 'GC::Ptr<DecodedImageData> HTMLImageElement::decoded_image_data()']
 s=extract('HTML/HTMLImageElement.cpp','Web::HTML',sigs)
 s+='\nnamespace Web::HTML {\nvoid HTMLImageElement::inserted(){Base::inserted();if(parent_element()&&parent_element()->local_name()==TagNames::picture)update_the_image_data(true);}\n}\n'
 source_set_helper=function((web/'HTML/HTMLImageElement.cpp').read_text(),'static void update_the_source_set(')
 source_set_helper=source_set_helper.replace('VERIFY(is<HTMLImageElement>(element) || is<HTMLLinkElement>(element));','VERIFY(is<HTMLImageElement>(element));')
 source_set_helper=source_set_helper.replace('is<HTMLPictureElement>(*element.parent())','element.parent_element()->local_name() == TagNames::picture')
 source_set_helper=source_set_helper.replace('if (!is<HTMLSourceElement>(child))','if (child->local_name() != TagNames::source)')
 assert 'HTMLPictureElement' not in source_set_helper and 'HTMLSourceElement' not in source_set_helper
 s=s.replace('namespace Web::HTML {','namespace Web::HTML {\n'+source_set_helper+'\n',1)
 s=s.replace('m_current_request->set_current_url(document().realm(), *url_string);','m_current_request->set_current_url(document().realm(), *url_string,m_cors_setting);')
 s=s.replace('m_current_request->set_current_url(document().realm(), String {});','m_current_request->set_current_url(document().realm(), String {},CORSSettingAttribute::NoCORS);')
 s=s.replace('m_current_request->set_current_url(document().realm(), selected_source.value().url);','m_current_request->set_current_url(document().realm(), selected_source.value().url,m_cors_setting);')
 s=s.replace('image_request->set_current_url(document().realm(), *url_string);','image_request->set_current_url(document().realm(), *url_string,m_cors_setting);')
 s=s.replace('namespace Web::HTML {','namespace Web::HTML {\nGC_DEFINE_ALLOCATOR(HTMLImageElement);\nstatic void set_needs_layout_update_or_repaint_after_image_data_change(HTMLImageElement& el,DOM::SetNeedsLayoutReason){el.document().set_needs_full_layout_tree_update(true);}\n',1)
 s=patch(s,'void HTMLImageElement::form_associated_element_attribute_changed(', 'if(name==AttributeNames::crossorigin){auto updated=cors_setting_attribute_from_keyword(attribute(AttributeNames::crossorigin));if(updated!=m_cors_setting){m_cors_setting=updated;update_the_image_data(true);}}else if(name==AttributeNames::src||name==AttributeNames::srcset||name==AttributeNames::sizes)update_the_image_data(true);')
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
 s=patch(s,'bool HTMLImageElement::uses_srcset_or_picture()', 'return has_attribute(AttributeNames::srcset)||(parent_element()&&parent_element()->local_name()==TagNames::picture);')
 s=patch(s,'void HTMLImageElement::did_set_viewport_rect(', '''if(viewport_rect.size()==m_last_seen_viewport_size)return;m_last_seen_viewport_size=viewport_rect.size();
if(!uses_srcset_or_picture()||!NativeImages::active(document())||m_pending_request)return;
auto selected=select_an_image_source();if(!selected.has_value())return;
auto selected_url=document().encoding_parse_and_serialize_url(selected->source.url);if(!selected_url.has_value())return;
if(*selected_url==m_current_request->current_url()&&selected->pixel_density==m_current_request->current_pixel_density())return;
auto generation=m_update_the_image_data_count;Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(heap(),[self=GC::Ref{*this},generation]{if(!NativeImages::active(self->document())||generation!=self->m_update_the_image_data_count||self->m_pending_request)return;self->update_the_image_data();}));''')
 s=patch(s,'void HTMLImageElement::start_animation_timer_if_visible()', 'VERIFY(!current_request_has_running_animation()); // Static PNG/JPEG only.')
 s=patch(s,'Optional<ImageSourceAndPixelDensity> HTMLImageElement::select_an_image_source()', '''update_the_source_set(*this);auto const& source_set=m_source_set;if(source_set.is_empty())return {};
auto target_density=document().page().client().device_pixel_ratio();if(!(target_density>0.0))target_density=1.0;
Vector<ImageSource> unique_sources;HashMap<double,ImageSource> seen_densities;
for(auto const& candidate:source_set.m_sources){auto density=candidate.descriptor.get<ImageSource::PixelDensityDescriptorValue>().value;if(!seen_densities.contains(density)){unique_sources.append(candidate);seen_densities.set(density,candidate);}}
quick_sort(unique_sources,[](ImageSource const& left,ImageSource const& right){return left.descriptor.get<ImageSource::PixelDensityDescriptorValue>().value<right.descriptor.get<ImageSource::PixelDensityDescriptorValue>().value;});
for(auto const& candidate:unique_sources){auto density=candidate.descriptor.get<ImageSource::PixelDensityDescriptorValue>().value;if(density>=target_density)return ImageSourceAndPixelDensity{candidate,density};}
auto const& candidate=unique_sources.last();return ImageSourceAndPixelDensity{candidate,candidate.descriptor.get<ImageSource::PixelDensityDescriptorValue>().value};''')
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
 s=s.replace('''auto image_request = ImageRequest::create(document().realm(), document().page());
        image_request->set_current_url(document().realm(), *url_string,m_cors_setting);''','''auto image_request = ImageRequest::create(document().realm(), document().page());
        image_request->set_current_pixel_density(pixel_density.value_or(1.0f));
        image_request->set_current_url(document().realm(), *url_string,m_cors_setting);''')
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
 decode=function((web/'HTML/HTMLImageElement.cpp').read_text(),'WebIDL::ExceptionOr<GC::Ref<WebIDL::Promise>> HTMLImageElement::decode() const')
 decode=decode.replace('batching_dispatcher().enqueue(', 'Platform::EventLoopPlugin::the().deferred_invoke(')
 decode=decode.replace('!document().is_fully_active()', '!NativeImages::active(document())')
 decode=decode.replace('!image.document().is_fully_active()', '!NativeImages::active(image.document())')
 s+='\nnamespace Web::HTML {\n'+decode+'\n}\n'
 # Inactive observer and timer retain actual fields/visitor but native retirement is explicit.
 s += '\nnamespace Web::HTML {\nvoid HTMLImageElement::native_limit(){auto count=++m_update_the_image_data_count;queue_a_microtask(&document(),GC::create_function(heap(),[self=GC::Ref{*this},count]{if(!NativeImages::active(self->document()) || count!=self->m_update_the_image_data_count)return;abort_the_image_request(self->realm(),self->m_current_request);abort_the_image_request(self->realm(),self->m_pending_request);self->m_pending_request=nullptr;self->m_current_request->set_state(ImageRequest::State::Broken);self->m_load_event_delayer.clear();NativeImages::dispatch(self,DOM::Event::create(self->realm(),HTML::EventNames::error));}));}\nvoid HTMLImageElement::native_retire(){++m_update_the_image_data_count;m_load_event_delayer.clear();m_animation_timer->stop();abort_the_image_request(realm(),m_current_request);abort_the_image_request(realm(),m_pending_request);m_pending_request=nullptr;}\nvoid HTMLImageElement::animate(){VERIFY_NOT_REACHED();}\n}\n'
 (profile/'HTMLImageElement.cpp').write_text('#include "images.h"\n#include <AK/HashMap.h>\n#include <AK/QuickSort.h>\n#include <LibWeb/HTML/SourceSet.h>\n#include <LibWeb/HTML/TagNames.h>\n#include <LibWeb/HTML/SupportedImageTypes.h>\n#include <LibWeb/CSS/Parser/Parser.h>\n#include <LibWeb/Page/Page.h>\n#include <LibWeb/Platform/EventLoopPlugin.h>\n#include <LibWeb/CSS/StyleValues/LengthStyleValue.h>\n#include <LibWeb/CSS/StyleValues/RatioStyleValue.h>\n#include <LibWeb/CSS/StyleValues/NumberStyleValue.h>\n#include <LibWeb/Painting/PaintableBox.h>\n'+s)
 (profile/'HTMLSourceElement.cpp').write_text('''#include <LibWeb/Bindings/HTMLSourceElement.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/HTML/AttributeNames.h>
#include <LibWeb/HTML/HTMLImageElement.h>
#include <LibWeb/HTML/HTMLSourceElement.h>
#include <LibWeb/HTML/TagNames.h>

namespace Web::HTML {
GC_DEFINE_ALLOCATOR(HTMLSourceElement);
HTMLSourceElement::HTMLSourceElement(DOM::Document& document, DOM::QualifiedName name)
    : HTMLElement(document, move(name))
{
}
HTMLSourceElement::~HTMLSourceElement() = default;
void HTMLSourceElement::initialize(JS::Realm& realm)
{
    WEB_SET_PROTOTYPE_FOR_INTERFACE(HTMLSourceElement);
    Base::initialize(realm);
}
static void update_picture_images(DOM::Element& picture)
{
    picture.for_each_child_of_type<HTMLImageElement>([](auto& image) {
        image.update_the_image_data(true);
        return IterationDecision::Continue;
    });
}
static void update_following_picture_images(HTMLSourceElement& source)
{
    auto picture = source.parent_element();
    if (!picture || picture->local_name() != TagNames::picture)
        return;
    for (auto* sibling = source.next_sibling(); sibling; sibling = sibling->next_sibling()) {
        if (auto* image = as_if<HTMLImageElement>(sibling))
            image->update_the_image_data(true);
    }
}
void HTMLSourceElement::inserted()
{
    Base::inserted();
    if (auto picture = parent_element(); picture && picture->local_name() == TagNames::picture)
        update_picture_images(*picture);
}
void HTMLSourceElement::removed_from(IsSubtreeRoot is_subtree_root, DOM::Node* old_ancestor, DOM::Node& old_root)
{
    Base::removed_from(is_subtree_root, old_ancestor, old_root);
    if (is_subtree_root == IsSubtreeRoot::Yes && old_ancestor && is<DOM::Element>(*old_ancestor)) {
        auto& old_parent = static_cast<DOM::Element&>(*old_ancestor);
        if (old_parent.local_name() == TagNames::picture)
            update_picture_images(old_parent);
    }
}
void HTMLSourceElement::moved_from(IsSubtreeRoot is_subtree_root, GC::Ptr<Node> old_ancestor)
{
    Base::moved_from(is_subtree_root, old_ancestor);
    if (is_subtree_root == IsSubtreeRoot::Yes && old_ancestor && is<DOM::Element>(*old_ancestor)) {
        auto& old_parent = static_cast<DOM::Element&>(*old_ancestor);
        if (old_parent.local_name() == TagNames::picture)
            update_picture_images(old_parent);
    }
    if (auto picture = parent_element(); picture && picture->local_name() == TagNames::picture)
        update_picture_images(*picture);
}
void HTMLSourceElement::attribute_changed(FlyString const& name, Optional<String> const& old_value, Optional<String> const& value, Optional<FlyString> const& namespace_)
{
    Base::attribute_changed(name, old_value, value, namespace_);
    if (name.is_one_of(HTML::AttributeNames::srcset, HTML::AttributeNames::sizes, HTML::AttributeNames::media, HTML::AttributeNames::type, HTML::AttributeNames::width, HTML::AttributeNames::height))
        update_following_picture_images(*this);
}
}
'''.replace('\n+','\n'))
 s=(web/'HTML/ImageRequest.cpp').read_text();s=s.replace('void ImageRequest::set_current_url(JS::Realm& realm, String url)','void ImageRequest::set_current_url(JS::Realm& realm, String url,CORSSettingAttribute cors_setting)')
 s=patch(s,'void ImageRequest::set_current_url(', 'm_current_url=move(url);if(auto parsed=URL::Parser::basic_parse(m_current_url.bytes_as_string_view());parsed.has_value())m_shared_resource_request=SharedResourceRequest::get_or_create(realm,m_page,*parsed,cors_setting!=CORSSettingAttribute::NoCORS,cors_setting==CORSSettingAttribute::UseCredentials);')
 s=s.replace('#include <LibURL/Parser.h>','#include <LibURL/Parser.h>\n#include <LibWeb/HTML/CORSSettingAttribute.h>')
 s=patch(s,'void ImageRequest::fetch_image(', 'VERIFY(m_shared_resource_request);m_shared_resource_request->native_fetch(realm);')
 (profile/'ImageRequest.cpp').write_text('#include <LibURL/Parser.h>\n'+s)
 sigs=['GC::Ref<SharedResourceRequest> SharedResourceRequest::get_or_create(', 'SharedResourceRequest::SharedResourceRequest(', 'SharedResourceRequest::~SharedResourceRequest()', 'void SharedResourceRequest::finalize()', 'void SharedResourceRequest::visit_edges(', 'GC::Ptr<DecodedImageData> SharedResourceRequest::image_data()', 'void SharedResourceRequest::touch_memory_cache_entry()', 'void SharedResourceRequest::add_callbacks(', 'bool SharedResourceRequest::needs_fetching()', 'bool SharedResourceRequest::is_fetching()']
 s=extract('HTML/SharedResourceRequest.cpp','Web::HTML',sigs).replace('namespace Web::HTML {','namespace Web::HTML {\nGC_DEFINE_ALLOCATOR(SharedResourceRequest);\nstatic u64 s_next_memory_cache_touch_serial;\n',1)
 old='GC::Ref<SharedResourceRequest> SharedResourceRequest::get_or_create(JS::Realm& realm, GC::Ref<Page> page, URL::URL const& url)'
 new='GC::Ref<SharedResourceRequest> SharedResourceRequest::get_or_create(JS::Realm& realm, GC::Ref<Page> page, URL::URL const& url,bool cors,bool credentialed)'
 assert s.count(old)==1;s=s.replace(old,new)
 s=s.replace('if (auto it = shared_resource_requests.find(url); it != shared_resource_requests.end()) {\n        it->value->touch_memory_cache_entry();\n        return *it->value;\n    }','if (auto it = shared_resource_requests.find(url); it != shared_resource_requests.end() && it->value->native_request_mode_matches(cors,credentialed)) {\n        it->value->touch_memory_cache_entry();\n        return *it->value;\n    }')
 s=s.replace('auto request = realm.create<SharedResourceRequest>(page, url, *document);','auto request = realm.create<SharedResourceRequest>(page, url, *document);request->m_native_cors_mode=cors;request->m_native_credentials=credentialed;')
 s=s.replace('    shared_resource_requests.set(url, request);','    if(shared_resource_requests.size()<32)shared_resource_requests.set(url, request);else printf("IMAGE|LIMIT|cache\\n");')
 # Completion callbacks are moved before invoking; listeners may retire all caches.
 s+='''
namespace Web::HTML {
void SharedResourceRequest::native_retire(){NativeImages::cancel_request(*this);m_native_load_state=nullptr;m_callbacks.clear();m_load_event_delayer.clear();m_image_data=nullptr;m_document=nullptr;m_state=State::Failed;}
void SharedResourceRequest::native_complete(GC::Ptr<DecodedImageData> data){if(!m_document||!NativeImages::active(*m_document))return;m_native_load_state=nullptr;m_image_data=data;if(data)handle_successful_resource_load();else handle_failed_fetch();}
void SharedResourceRequest::handle_failed_fetch(){m_state=State::Failed;m_load_event_delayer.clear();GC::RootVector<GC::Ptr<GC::Function<void()>>> callbacks;for(auto const& c:m_callbacks)callbacks.append(c.on_fail);m_callbacks.clear();for(auto& c:callbacks){if(!m_document || !NativeImages::active(*m_document))break;if(c)c->function()();}}
void SharedResourceRequest::handle_successful_resource_load(){m_state=State::Finished;m_load_event_delayer.clear();GC::RootVector<GC::Ptr<GC::Function<void()>>> callbacks;for(auto const& c:m_callbacks)callbacks.append(c.on_finish);m_callbacks.clear();for(auto& c:callbacks){if(!m_document || !NativeImages::active(*m_document))break;if(c)c->function()();}}
void SharedResourceRequest::handle_successful_fetch(URL::URL const&,StringView mime,ByteBuffer bytes){if(!m_document || !NativeImages::active(*m_document))return;m_image_data=NativeImages::decode(m_document->realm(),mime,bytes.bytes());if(m_image_data)handle_successful_resource_load();else handle_failed_fetch();}
}
'''
 visit='void SharedResourceRequest::visit_edges('
 if visit in s:
  i=s.index(visit);b=s.index('{',i);s=s[:b+1]+'\n    visitor.visit(m_native_load_state);'+s[b+1:]
 (profile/'SharedResourceRequest.cpp').write_text('#include "images.h"\n#include <LibGC/RootVector.h>\n'+s)
 (profile/'DocumentObserver.cpp').write_text((web/'DOM/DocumentObserver.cpp').read_text())
 (profile/'DecodedImageData.cpp').write_text((web/'HTML/DecodedImageData.cpp').read_text())
 (profile/'SourceSet.cpp').write_text((web/'HTML/SourceSet.cpp').read_text())
 # The inherited profile intentionally simplified media queries. Restore upstream
 # condition evaluation and MediaFeature methods so sizes-list conditions use
 # the real document viewport and media-feature implementation.
 media_upstream=(web/'CSS/MediaQuery.cpp').read_text();media_native=(profile/'MediaQuery.cpp').read_text()
 evaluate=function(media_upstream,'bool MediaQuery::evaluate(DOM::Document const& document)');evaluate_body=evaluate[evaluate.index('{')+1:evaluate.rindex('}')]
 media_native=patch(media_native,'bool MediaQuery::evaluate(DOM::Document const& document)',evaluate_body)
 media_methods=['Optional<MediaQuery::KnownMediaType> media_type_from_string(', 'StringView MediaFeature::serialize_feature_id(', 'bool MediaFeature::keyword_is_falsey(', 'MatchResult MediaFeature::evaluate(', 'void MediaFeature::dump(']
 media_native+='\nnamespace Web::CSS {\n'+'\n'.join(function(media_upstream,sig) for sig in media_methods)+'\n}\n';(profile/'MediaQuery.cpp').write_text(media_native)
 window=(profile/'Window.cpp').read_text();window=window.replace('#include <LibWeb/HTML/Window.h>','#include <LibWeb/HTML/Window.h>\n#include <LibWeb/CSS/FeatureQuery.h>\n#include <LibWeb/CSS/MediaQuery.h>\n#include <LibWeb/CSS/StyleValues/LengthStyleValue.h>')
 window=patch(window,'Optional<CSS::FeatureValue> Window::query_media_feature(CSS::MediaFeatureID media_feature) const','''auto rect=associated_document().viewport_rect();switch(media_feature){case CSS::MediaFeatureID::Width:return CSS::FeatureValue(CSS::FeatureValue::Type::Length,CSS::LengthStyleValue::create(CSS::Length::make_px(rect.width().to_int())));case CSS::MediaFeatureID::Height:return CSS::FeatureValue(CSS::FeatureValue::Type::Length,CSS::LengthStyleValue::create(CSS::Length::make_px(rect.height().to_int())));default:return {}; }''')
 (profile/'Window.cpp').write_text(window)
 # Match upstream WebIDL's report behavior so callback exceptions become
 # Window error events instead of aborting the native guest process.
 abstract=(profile/'AbstractOperations.cpp').read_text()
 stub='printf("LIBWEB|DENY|callback-reporting-unprovided\\n");VERIFY_NOT_REACHED();'
 replacement='auto& window_or_worker = as<HTML::WindowOrWorkerGlobalScopeMixin>(relevant_realm.global_object()); window_or_worker.report_an_exception(completion.release_value());'
 if abstract.count(stub)==1:
  abstract=abstract.replace(stub,replacement)
 else:
  assert abstract.count(replacement)==1, 'unexpected callback-reporting implementation'
 (profile/'AbstractOperations.cpp').write_text(abstract)
 # The preceding Document.cpp's resource pruning now reaches genuine classes.
