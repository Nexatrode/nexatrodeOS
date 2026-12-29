#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
import hashlib,http.client,importlib.util,json,os,ssl,subprocess,sys,tempfile,unittest,xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
import prepare
from prepare import ROOT,HERE,BASE,STAGE,sha,validate_base
from contract import SYSTEM,POLL_SYSTEM,validate
from fixture_server import serving,routes
class Contracts(unittest.TestCase):
 def test_intersection_observer_is_linked_and_bounded_in_the_shared_profile(self):
  build=(HERE/'build.py').read_text();profile_path=HERE/'intersection_observer_profile.py'
  spec=importlib.util.spec_from_file_location('intersection_observer_profile_for_verify',profile_path)
  profile=importlib.util.module_from_spec(spec);spec.loader.exec_module(profile)
  source=STAGE/'source/Libraries/LibWeb/IntersectionObserver/IntersectionObserver.cpp'
  adapted=profile.adapt(source.read_text())
  self.assertIn('prepare_intersection_observer(intersection_observer_source,intersection_observer_profile)',build)
  self.assertIn("('IntersectionObserverImplementation',intersection_observer_profile)",build)
  self.assertIn("('binding_IntersectionObserver',STAGE/'generated/LibWeb/Bindings/IntersectionObserver.cpp')",build)
  self.assertNotIn("('NavigationIntersectionUnobserve',",build)
  self.assertIn('native_max_observers = 256',adapted)
  self.assertIn('size() > 64',adapted)
  self.assertIn('m_observation_targets.size() >= 4096',adapted)
  self.assertIn('m_queued_entries.size() >= 4096',adapted)
  self.assertLess(adapted.index('threshold limit exceeded'),adapted.index('Vector<double> thresholds;'))
  fixture=(HERE/'fixture_server.py').read_text();exercise=(HERE/'exercise.py').read_text()
  self.assertIn("content['/intersection-observer.html']",fixture)
  for marker in ('intersection-observer-visible','intersection-observer-hidden','intersection-observer-disconnect'):
   self.assertIn(marker,fixture)
   self.assertIn(marker,exercise)
  self.assertIn("'LADYBIRD_SITE_INTERSECTION_OBSERVER_ONLY'",exercise.split('FOCUSED_ONLY_ENV=(',1)[1].split(')',1)[0])

 def test_recursive_source_collector_ignores_finder_metadata(self):
  spec=importlib.util.spec_from_file_location('native_sites_compose_for_metadata_test',HERE/'compose.py')
  module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'source.cpp').write_text('source')
   (root/'.DS_Store').write_bytes(b'finder metadata')
   (root/'__pycache__').mkdir();(root/'__pycache__'/'ignored.pyc').write_bytes(b'cache')
   self.assertEqual(module.files(root),{str(root/'source.cpp'):sha(root/'source.cpp')})

 def test_select_tags_use_upstream_html_element_types(self):
  factory=(HERE/'element_factory.cpp').read_text();fixture=(HERE/'fixture_server.py').read_text();exercise=(HERE/'exercise.py').read_text();build=(HERE/'build.py').read_text()
  for header in ('HTMLSelectElement.h','HTMLOptionElement.h','HTMLOptGroupElement.h'):
   self.assertIn(header,factory)
  for tag,element in (('select','HTMLSelectElement'),('option','HTMLOptionElement'),('optgroup','HTMLOptGroupElement')):
   self.assertIn(f'local=="{tag}"sv',factory)
   self.assertIn(f'create<HTML::{element}>',factory)
  self.assertLess(factory.index('local=="select"sv'),factory.index('if(NativeLayout::real_elements_enabled())'))
  self.assertIn("'HTMLOptionsCollection',STAGE/'source/Libraries/LibWeb/HTML/HTMLOptionsCollection.cpp'",build)
  self.assertIn("'HTMLOptGroupElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLOptGroupElement.cpp'",build)
  self.assertIn("'OptionConstructor',STAGE/'source/Libraries/LibWeb/Bindings/OptionConstructor.cpp'",build)
  self.assertIn("'HTMLOptionsCollection','HTMLOptionElement','HTMLOptGroupElement'",build)
  self.assertIn("void HTMLSelectElement::show_the_picker_if_applicable()",build)
  self.assertIn('is<HTML::HTMLSelectElement>(focused_area().ptr())',build)
  self.assertIn('multiple.options.length===10',fixture)
  self.assertIn('select-controls-ready',exercise)
  parser_profile=(HERE/'upstream_parser_profile.py').read_text()
  self.assertNotIn('VERIFY(!is<HTML::HTMLOptionElement>(popped_node))',parser_profile)
  self.assertIn('Option and optgroup nodes use their upstream HTML element classes',parser_profile)

 def test_window_realm_exposes_upstream_url_api_with_blob_support(self):
  build=(HERE/'build.py').read_text()
  nav_provider=(ROOT/'experiments/ladybird-native-history/navigation_profile.py').read_text()
  self.assertIn('bool is_prefix_of(ReadonlyBytes potential_prefix, ReadonlyBytes input)',nav_provider)
  self.assertIn("(('DOMURL',) if FETCH_API_ENABLED else ())",build)
  self.assertIn("native_domurl_binding.write_text(domurl_binding_text.replace(media_source_branch,'',1))",build)
  self.assertIn("jobs += [('binding_DOMURL',native_domurl_binding)]",build)
  self.assertIn("jobs += [('URLParseWithBlobStore',native_url_parse)]",build)
  self.assertIn("replace[str(original_url_parse)]=byname['URLParseWithBlobStore']",build)
  self.assertIn('define_intrinsic_accessor("URL"_utf16_fly_string',build)
  self.assertIn('define_intrinsic_accessor("Blob"_utf16_fly_string',build)
  self.assertIn("'Blob','File','FileList'",build)
  fixture=(HERE/'fixture_server.py').read_text()
  self.assertIn("url-blob-revoke-denied",fixture)
  self.assertIn("wait(r'NHTTPS\\|CHECK\\|url-blob-revoke-denied\\|ok=1',start)",(HERE/'exercise.py').read_text())

 def test_desktop_and_mobile_links_retain_blob_url_bindings_and_store(self):
  required_objects=('binding_DOMURL.o','FileAPI_Blob.o','FetchBlobURLStore.o','NativeBlobURLResolver.o','URLParseWithBlobStore.o')
  for command_name,elf_name in (('desktop-link-command.json','ladybird_desktop.elf'),('mobile-link-command.json','ladybird_mobile.elf')):
   command=json.loads((STAGE/command_name).read_text())
   linked={Path(item).name for item in command if item.endswith('.o')}
   self.assertTrue(set(required_objects)<=linked,(command_name,sorted(set(required_objects)-linked)))
   symbols=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--defined-only','-C',str(STAGE/elf_name)],text=True)
   self.assertIn('DOMURL::create_object_url(',symbols,elf_name)
   self.assertIn('DOMURL::revoke_object_url(',symbols,elf_name)

 def sites_record_module(self):
  spec=importlib.util.spec_from_file_location('ladybird_native_sites_record_for_verify',HERE/'record.py')
  record=importlib.util.module_from_spec(spec);spec.loader.exec_module(record);return record
 def test_upstream_conic_gradient_is_bounded_and_clockwise(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text();pixel_test=(HERE/'raster_gradient_test.c').read_text();exercise=(HERE/'exercise.py').read_text()
  self.assertIn('DisplayListCommandType::PaintConicGradient',host)
  self.assertIn('native_display_list_add_conic_gradient(',host)
  self.assertIn('native_conic_gradient_color_at(',raster)
  self.assertIn('native_display_list_add_conic_gradient(',header)
  self.assertIn('conic_colors',pixel_test)
  self.assertIn('conic_top=at(184,720)',exercise)

 def test_upstream_display_list_is_default_with_clean_legacy_fallback(self):
  build=(HERE/'build.py').read_text();painter=(HERE/'painter.cpp').read_text()
  self.assertIn("LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE','1')!='0'",build)
  self.assertEqual(painter.count('Restore the page surface before replaying the complete legacy'),1)
  self.assertIn('Keep fallback transactional if the bounded upstream raster aborts after',painter)
  self.assertEqual(painter.count('paint_rect(0,oy,360,content_height(),0xfff7f9fd);'),2)
  self.assertEqual(painter.count('paint_rect(ox,oy,viewport_width,346,0xfff7f9fd);'),2)
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();fixture=(HERE/'fixture_server.py').read_text();exercise=(HERE/'exercise.py').read_text();pixel_test=(HERE/'raster_gradient_test.c').read_text()
  self.assertIn('DisplayListCommandType::ApplyBackdropFilter',host)
  self.assertIn('native_display_list_begin_backdrop_filter(',host)
  self.assertIn('native_display_list_add_filter_color_matrix(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_BACKDROP_BLUR',raster)
  self.assertIn('native_display_list_add_backdrop_blur(',pixel_test)
  self.assertIn('native_display_list_add_rounded_clip(22, 10, 16, 24, 8',pixel_test)
  self.assertIn('border-radius:12px;backdrop-filter:blur(8px) drop-shadow(2px 2px 3px #ff00ff) invert(1)',fixture)
  self.assertIn('backdrop_blur_pixels>100',exercise)

 def test_visual_effects_are_admitted_by_the_upstream_css_parser_profile(self):
  import sys
  if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
  import grid_profile
  supported=set(grid_profile.properties().values())
  expected={'opacity','transform','mix-blend-mode','filter','backdrop-filter'}
  self.assertTrue(expected<=supported)
  generated=(STAGE/'inline_properties.inc').read_text()
  for name in ('Opacity','Transform','MixBlendMode','Filter','BackdropFilter'):
   self.assertIn(f'NATIVE_INLINE_PROPERTY({name},',generated)

 def test_svg_layout_uses_the_upstream_formatting_context(self):
  formatting=(STAGE/'profile/NativeGridFormattingContext.cpp').read_text()
  self.assertIn('Type::SVG)return make<SVGFormattingContext>(state,layout_mode,child_box,this);',formatting)
  self.assertIn("('NativeSVGFormattingContext',layout/'SVGFormattingContext.cpp')",(HERE/'build.py').read_text())

 def test_normal_opacity_contexts_use_bounded_group_layers(self):
  import flex_profile
  host=(HERE/'layout_host.cpp').read_text()
  self.assertIn('header.context_index',host)
  self.assertIn('context.template has<Painting::EffectsData>()',host)
  self.assertIn('native_display_list_save_effect_layer(effects.opacity',host)
  self.assertIn('rejected=unplayed-visual-context-type-or-filter',host)
  raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text();pixel_test=(HERE/'raster_gradient_test.c').read_text()
  self.assertIn('NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET 5000000u',raster)
  self.assertIn('native_display_list_save_layer(float opacity)',header)
  self.assertIn('opacity_blend',pixel_test)
  fixture=(HERE/'fixture_server.py').read_text();exercise=(HERE/'exercise.py').read_text()
  self.assertIn('LADYBIRD_SITE_DISPLAYLIST_CONTEXT_CANDIDATE',fixture)
  self.assertIn('opacity:.5',fixture)
  self.assertIn('LADYBIRD_SITE_DISPLAYLIST_CONTEXT_ONLY',exercise)
  self.assertIn('opacity-contexts=accepted',exercise)
  self.assertIn('half_opacity_red',exercise)
  self.assertIn('EFFECT_PROPERTIES = "opacity transform mix-blend-mode".split()', (HERE/'flex_profile.py').read_text())
  self.assertIn('EFFECT_PROPERTIES = "opacity transform mix-blend-mode filter backdrop-filter".split()', (HERE/'inline_style_profile.py').read_text())
  self.assertEqual(flex_profile._supported_properties()['Filter'], 'filter')
  self.assertEqual(flex_profile._supported_properties()['MixBlendMode'], 'mix-blend-mode')
  self.assertRegex((ROOT/'experiments/ladybird-native-flex/flex_profile.py').read_text(), r"EXTRA=.*\bopacity\b.*\btransform\b")
  self.assertIn('affine_for_context', host)
  self.assertIn('native_display_list_save_transform(', host)
  self.assertIn('matrix[row, column] - expected', host)
  self.assertIn('native_display_list_composite_transform(', raster)
  self.assertIn('native_display_list_save_transform(', header)
  self.assertIn('transform:translate(10px,5px)', fixture)
  self.assertIn('native_display_list_save_transform(2, 0, 0, 1', pixel_test)
  self.assertIn('native_display_list_save_transform(0, 1, -1, 0', pixel_test)
  self.assertIn('native_display_list_save_blur_layer(float x, float y, float width, float height, float blur_radius);', header)
  self.assertIn('native_display_list_save_blur_layer(100, 100, 40, 40, 4)', pixel_test)
  self.assertIn('shadow_center', pixel_test)
  self.assertIn('DisplayListCommandType::PaintTextShadow', host)
  self.assertIn('native_display_list_save_blur_layer(', host)
  self.assertIn('text-shadows=accepted', host)
  self.assertIn("extra+='    case PropertyID::TextShadow:", (ROOT/'experiments/ladybird-native-paint/prepare.py').read_text())
  self.assertIn('DisplayListCommandType::PaintScrollBar', host)
  self.assertIn('DisplayListCommandType::CompositorScrollNode', host)
  self.assertIn('assign_scroll_frames()', host)
  self.assertIn('scroll-contexts=accepted', host)
  self.assertIn('scrollbars=accepted', host)
  self.assertIn('scrollbar=accepted', (HERE/'exercise.py').read_text())
  css_adapter=(ROOT/'experiments/ladybird-native-inline-style/inline_properties.inc').read_text()
  for property_name in ('OverflowX','OverflowY'):
   self.assertIn(f'NATIVE_INLINE_PROPERTY({property_name},', css_adapter)

 def test_upstream_inner_box_shadow_is_bounded_and_clipped(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text();pixel_test=(HERE/'raster_gradient_test.c').read_text();exercise=(HERE/'exercise.py').read_text()
  self.assertIn('DisplayListCommandType::PaintInnerBoxShadow',host)
  self.assertIn('native_display_list_add_inner_box_shadow(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_INNER_BOX_SHADOW',raster)
  self.assertIn('native_display_list_add_inner_box_shadow(',header)
  self.assertIn('inner_center',pixel_test)
  self.assertIn('inset_shadow_orange>100',exercise)

 def test_css_image_observer_dispatch_survives_style_rebuilds(self):
  adapter=(HERE/'image_observer_profile.py').read_text()
  self.assertIn('auto clients_to_update = self.m_clients;',adapter)
  self.assertIn('auto clients_to_animate = self.m_clients;',adapter)
  self.assertIn('self.m_clients.contains(client)',adapter)
  self.assertIn('adapt_image_observer_dispatch(upstream_image_style)',(HERE/'build.py').read_text())

 def test_layout_image_observer_roots_its_owner_during_repaint(self):
  adapter=(HERE/'layout_image_observer_profile.py').read_text();build=(HERE/'build.py').read_text()
  self.assertIn('GC::Ref<NodeWithStyle> owner { *m_owner };',adapter)
  self.assertIn("('NativeLayoutNode',native_layout_node_source)",build)
  self.assertIn("replace[str(original_layout_node)]=byname['NativeLayoutNode']",build)

 def test_cookie_composition_does_not_restore_stale_site_manifest_inputs(self):
  compose=(HERE/'compose.py').read_text()
  self.assertIn('base_stage_manifest=dict(m)',compose)
  self.assertIn("site_artifact_names=json.loads((STAGE/'build.json').read_text()).get('artifacts',{})",compose)
  self.assertIn("base_stage_manifest['artifacts']={",compose)
  self.assertNotIn("base_stage_manifest=json.loads((STAGE/'build.json').read_text())",compose)

 def test_upstream_display_list_images_are_copied_clipped_and_bounded(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::DrawScaledDecodedImageFrame',host)
  self.assertIn('display_list_resources.image_frame(command.frame_id)',host)
  self.assertIn('bitmap.alpha_type() == Gfx::AlphaType::Premultiplied',host)
  self.assertIn('native_display_list_add_image(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_IMAGE_CAPACITY 64u',raster)
  self.assertIn('NATIVE_DISPLAY_LIST_IMAGE_PIXEL_BUDGET 1048576u',raster)
  self.assertIn('image_width>512||image_height>512',raster)
  self.assertIn('native_display_list_image_pixels>NATIVE_DISPLAY_LIST_IMAGE_PIXEL_BUDGET-count',raster)
  self.assertIn('free(native_display_list_images[i].pixels)',raster)
  self.assertIn('clip_left',raster)
  self.assertIn('paint_rgba(x,y,op->w,op->h,image->pixels,image->width,image->height)',raster)

 def test_upstream_display_list_solid_paths_are_rasterized_under_budget(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::FillPath',host)
  self.assertIn('bool solid_fill = command.paint_kind == Painting::PathPaintKind::Color',host)
  self.assertIn('Gfx::Path path;',host)
  self.assertIn('path.contains(',host)
  self.assertIn('native_display_list_add_mask(',host)
  self.assertIn('native_display_list_path_samples > 524288 - sample_count',host)
  self.assertIn('int native_display_list_add_mask(',header)
  self.assertIn('const uint8_t* coverage',header)
  self.assertIn('mask_width>1024||mask_height>1024',raster)
  self.assertIn('uint32_t base_alpha=argb>>24',raster)
  self.assertIn('coverage[i]',raster)

 def test_upstream_display_list_strokes_distinguish_caps_and_joins(self):
  host=(HERE/'layout_host.cpp').read_text()
  geometry=(HERE/'path_stroke_geometry.h').read_text()
  self.assertIn('NativePathStroke::segment_contains(',host)
  self.assertIn('NativePathStroke::join_contains(',host)
  self.assertIn('miter_ratio > miter_limit',geometry)
  source=HERE/'path_stroke_geometry_test.cpp'
  with tempfile.TemporaryDirectory() as directory:
   binary=Path(directory)/'path-stroke-geometry-test'
   subprocess.run([os.environ.get('CXX','clang++'),'-std=c++20','-Wall','-Wextra','-Werror','-I',str(HERE),str(source),'-o',str(binary)],check=True)
   subprocess.run([str(binary)],check=True)

 def test_upstream_display_list_linear_gradient_paths_are_rasterized_under_budget(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();gradient=(HERE/'path_gradient.h').read_text();fixture=(HERE/'fixture_server.py').read_text();exercise=(HERE/'exercise.py').read_text();build=(HERE/'build.py').read_text();factory=(HERE/'element_factory.cpp').read_text()
  self.assertIn('style.type == Painting::DisplayListPaintStyleType::LinearGradient',host)
  self.assertIn('style.type == Painting::DisplayListPaintStyleType::RadialGradient',host)
  self.assertIn('style.gradient.color_space == Gfx::InterpolationColorSpace::SRGB',host)
  self.assertIn('color_count <= 32',host)
  self.assertIn('width > 512 || height > 512',host)
  self.assertIn('gradient_image_pixels.data()',host)
  self.assertIn('if (image_fill) {\n                painted = native_display_list_add_image(',host)
  self.assertIn('native_display_list_radial_gradient_paths += radial_gradient_fill',host)
  self.assertIn('bool linear_gradient_stroke = command.paint_kind == Painting::PathPaintKind::PaintStyle',host)
  self.assertIn('bool radial_gradient_stroke = command.paint_kind == Painting::PathPaintKind::PaintStyle',host)
  self.assertIn('native_display_list_linear_gradient_paths += linear_gradient_stroke',host)
  self.assertIn('DISPLAY-LIST-STROKE-PATH|accepted=gradient|kind=linear',host)
  self.assertIn('DISPLAY-LIST-STROKE-PATH|accepted=gradient|kind=radial',host)
  self.assertIn('native_radial_gradient_parameter(',host)
  self.assertIn('double discriminant = b * b - 4.0 * a * c',gradient)
  self.assertIn('id="path-fill-gradient" gradientUnits="userSpaceOnUse"',fixture)
  self.assertIn('path_fill_red>100 and path_fill_blue>100',exercise)
  self.assertIn("stroke_gradient=path_wait(r'LADYBIRD\\|DISPLAY-LIST-STROKE-PATH\\|accepted=gradient\\|kind=linear'",exercise)
  self.assertIn("radial_stroke_gradient=path_wait(r'LADYBIRD\\|DISPLAY-LIST-STROKE-PATH\\|accepted=gradient\\|kind=radial'",exercise)
  self.assertIn("content['/path-fill-gradient.svg']=('image/svg+xml'",fixture)
  self.assertIn("content['/path-fill-gradient.html']=('text/html'",fixture)
  self.assertIn('stroke="url(#fill)" stroke-width="4"',fixture)
  self.assertIn('stroke="url(#stroke-radial)" stroke-width="2"',fixture)
  self.assertIn("svg-path-class",fixture)
  self.assertIn("svg-path-instance",fixture)
  self.assertIn("svg-path-factory",fixture)
  for tag, cls in (('svg','SVGSVGElement'),('path','SVGPathElement'),('defs','SVGDefsElement'),('linearGradient','SVGLinearGradientElement'),('stop','SVGStopElement')):
   self.assertIn('if(local=="'+tag+'"sv)return document.realm().create<SVG::'+cls+'>',factory)
  self.assertNotIn('if(ns==Namespace::SVG)\n        return document.realm().create<Element>',factory)
  self.assertNotIn('return document.realm().create<Element>(document,move(name));\n    // The HTML parser stores template children',factory)
  self.assertIn("elif os.getenv('LADYBIRD_SITE_PATH_GRADIENT_ONLY')",exercise)
  self.assertIn(r"LADYBIRD\|DISPLAY-LIST-TYPE\|id=18",exercise)
  for name, source, stem in (('SVGMaskable','painting','SVGMaskable'),('SVGGraphicsBox','layout','SVGGraphicsBox'),('SVGGeometryBox','layout','SVGGeometryBox'),('SVGSVGBox','layout','SVGSVGBox'),('SVGFormattingContext','layout','SVGFormattingContext'),('SVGGraphicsPaintable','painting','SVGGraphicsPaintable'),('SVGBasePaintable','painting','SVGPaintable'),('SVGPathPaintable','painting','SVGPathPaintable'),('SVGGraphicsElement','svg','SVGGraphicsElement'),('SVGGeometryElement','svg','SVGGeometryElement'),('SVGPathElement','svg','SVGPathElement'),('SVGSVGElementImpl','svg','SVGSVGElement'),('SVGDefsElement','svg','SVGDefsElement'),('SVGGradientElement','svg','SVGGradientElement'),('SVGLinearGradientElement','svg','SVGLinearGradientElement'),('SVGStopElement','svg','SVGStopElement'),('SVGFitToViewBox','svg','SVGFitToViewBox'),('SVGPatternElement','svg','SVGPatternElement'),('SVGClipPathElement','svg','SVGClipPathElement'),('SVGMaskElement','svg','SVGMaskElement'),('SVGTransform','svg','SVGTransform'),('SVGTransformList','svg','SVGTransformList'),('SVGAnimatedTransformList','svg','SVGAnimatedTransformList'),('SVGAnimatedRect','svg','SVGAnimatedRect')):
   self.assertIn("('Native"+name+"',"+source+"/'"+stem+".cpp')",build)
  self.assertIn("svg_bindings=('SVGGraphicsElement','SVGGeometryElement','SVGSVGElement','SVGPathElement'",build)
  self.assertIn("'SVGAnimatedRect','SVGAnimatedTransformList','SVGTransform','SVGTransformList'",build)
  self.assertIn("('NativeSVGPaintableCreate',HERE/'svg_root_paintable.cpp')",build)
  root_paintable=(HERE/'svg_root_paintable.cpp').read_text()
  self.assertIn('SVGSVGPaintable::create(',root_paintable)
  self.assertIn('native_display_list_add_image(',host)
  self.assertIn('image_width>512||image_height>512',raster)
  self.assertIn('count>65536',raster)
  with tempfile.TemporaryDirectory() as d:
   binary=Path(d)/'path-gradient-test'
   subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror',str(HERE/'path_gradient_test.c'),'-lm','-o',str(binary)],check=True)
   subprocess.run([binary],check=True,timeout=5)

 def test_upstream_svg_pattern_tiles_are_bounded_and_masked_by_path_coverage(self):
  host=(HERE/'layout_host.cpp').read_text()
  self.assertIn('DisplayListPaintStyleType::Pattern',host)
  self.assertIn('NativeLayout::native_pattern_tile_pixels(display_list_resources, style, tile_width, tile_height)',host)
  tile_helper=host[host.index('native_pattern_tile_pixels'):host.index('static Optional<AK::Array<float, 20>>')]
  self.assertIn('width > 256 || height > 256',tile_helper)
  self.assertIn('command_count > 1024',host)
  self.assertIn('FillPath',tile_helper)
  self.assertIn('pattern_transform.has_value()',host)
  self.assertIn('float tile_x = (center_x - tile_rect.x()) * tile_width / tile_rect.width()',host)
  self.assertIn('(covered / 4.0f) * command.opacity',host)
  fixture=(HERE/'fixture_server.py').read_text();exercise=(HERE/'exercise.py').read_text()
  self.assertIn('<pattern id="tiles"',fixture)
  self.assertIn('fill="url(#tiles)"',fixture)
  self.assertIn('DISPLAY-LIST-PATTERN\\|accepted=bounded-tile',exercise)
  self.assertIn('pattern_red>100 and pattern_blue>100',exercise)

 def test_upstream_nested_display_lists_are_bounded_and_replayed_inline(self):
  host=(HERE/'layout_host.cpp').read_text()
  self.assertIn('DisplayListCommandType::PaintNestedDisplayList',host)
  self.assertIn('nested_depth >= 4',host)
  self.assertIn('command.command_bytes.size > 128 * 1024',host)
  self.assertIn('replay_display_list_commands(nested_bytes, nested_depth + 1, true)',host)
  self.assertIn('native_display_list_total_commands > 32768',host)
  self.assertIn('display_list_resources.display_list_resource(command.display_list_id)',host)

 def test_upstream_display_list_repeated_images_keep_clip_and_axis_modes(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::DrawRepeatedDecodedImageFrame',host)
  self.assertIn('command.repeat.x ? 1u : 0u',host)
  self.assertIn('command.repeat.y ? 2u : 0u',host)
  self.assertIn('native_display_list_add_repeated_image(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_REPEATED_IMAGE',raster)
  self.assertIn('paint_rgba_repeated(',raster)
  self.assertIn('if(repeat_x)u-=floorf(u);else if(u<0||u>=1)continue;',raster)
  self.assertIn('if(repeat_y)v-=floorf(v);else if(v<0||v>=1)continue;',raster)
  self.assertIn('native_display_list_add_repeated_image(',header)
  self.assertIn('const uint32_t* argb_pixels',header)
  prepare=(HERE/'prepare.py').read_text();painter=(HERE/'painter.cpp').read_text()
  self.assertIn('background-repeat:repeat-x',prepare)
  self.assertIn('<div id="tiled"></div>',painter)

 def test_upstream_display_list_linear_and_radial_gradients_are_srgb_and_bounded(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::PaintLinearGradient',host)
  self.assertIn('RectangularColorSpace::Srgb',host)
  self.assertIn('color_count > 32',host)
  self.assertIn('native_display_list_add_linear_gradient(',host)
  self.assertIn('DisplayListCommandType::PaintRadialGradient',host)
  self.assertIn('native_display_list_add_radial_gradient(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY 1024u',raster)
  self.assertIn('native_display_list_add_linear_gradient(',raster)
  self.assertIn('native_gradient_color_at(',raster)
  self.assertIn('native_radial_gradient_color_at(',raster)
  self.assertIn('native_display_list_add_radial_gradient(',header)
  self.assertIn('const float* stop_positions',header)
  self.assertIn('native_display_list_gradient_stop_count>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY-count',raster)
  self.assertIn('stops.repeating',host)
  self.assertIn('native_display_list_save()',host)
  self.assertIn('native_display_list_restore()',host)
  self.assertIn('native_display_list_add_clip_rect(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_SCOPE_CAPACITY 64u',raster)
  pixel_test=(HERE/'raster_gradient_test.c').read_text()
  self.assertIn('middle >> 16',pixel_test)
  self.assertIn('0.5f, repeating_colors',pixel_test)
  self.assertIn('native_display_list_add_radial_gradient(180, 20, 40, 40',pixel_test)
  self.assertIn('native_display_list_add_radial_gradient(240, 20, 60, 40',pixel_test)
  self.assertIn('radial-gradient(ellipse at center', (HERE/'fixture_server.py').read_text())
  self.assertIn('Upstream PaintRadialGradient renders a yellow center', (HERE/'exercise.py').read_text())
  self.assertIn('invalid_positions',pixel_test)
  self.assertIn('pixel(frame, 15, 15) == 0xffff0000u',pixel_test)
  self.assertIn('pixel(frame, 35, 15) == 0xff000000u',pixel_test)

 def test_path_gradient_samples_use_the_path_bounds_origin(self):
  host=(HERE/'layout_host.cpp').read_text()
  self.assertIn('sample_x -= bounds.x();',host)
  self.assertIn('sample_y -= bounds.y();',host)

 def test_path_gradient_scanout_checks_the_right_endpoint(self):
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn('for x in range(1264,1268)',exercise)

 def test_upstream_display_list_rounded_backgrounds_use_bounded_native_coverage(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::FillRectWithRoundedCorners',host)
  self.assertIn('native_display_list_add_rounded_rect(',host)
  self.assertIn('native_display_list_add_rounded_rect(',header)
  self.assertIn('NATIVE_DISPLAY_LIST_ROUNDED_RECT',raster)
  self.assertIn('native_rounded_rect_contains_sample(',raster)
  self.assertIn('covered*255u/4u',raster)
  pixel_test=(HERE/'raster_gradient_test.c').read_text()
  self.assertIn('native_display_list_add_rounded_rect(100, 100, 20, 20',pixel_test)
  self.assertIn('pixel(frame, 100, 100) == 0xff000000u',pixel_test)
  self.assertIn('pixel(frame, 110, 110) == 0xff00ff00u',pixel_test)

 def test_upstream_rounded_clip_is_bounded_nested_and_antialiased(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::AddRoundedRectClip',host)
  self.assertIn('command.border_rect',host)
  self.assertIn('command.corner_clip == Gfx::CornerClip::Inside',host)
  self.assertIn('radii.bottom_left.vertical_radius * scale, 0u)',host)
  self.assertIn('native_display_list_add_rounded_clip(',header)
  self.assertIn('NATIVE_DISPLAY_LIST_ROUNDED_CLIP_CAPACITY 64u',raster)
  self.assertIn('native_rounded_clip_coverage(',raster)
  self.assertIn('native_display_list_rounded_clip_count=saved.clip.rounded_clip_count',raster)
  self.assertIn('rounded_clip_cyan>500', (HERE/'exercise.py').read_text())
  pixel_test=(HERE/'raster_gradient_test.c').read_text()
  self.assertIn('native_display_list_add_rounded_clip(100, 100, 40, 40',pixel_test)
  self.assertIn('pixel(frame, 100, 100) == 0xff000000u',pixel_test)
  self.assertIn('pixel(frame, 120, 120) == 0xffff0000u',pixel_test)
  fixture=(HERE/'fixture_server.py').read_text();exercise=(HERE/'exercise.py').read_text()
  self.assertIn('border-top-left-radius:18px',fixture)
  self.assertIn('Upstream FillRectWithRoundedCorners carries nonzero corner radii',exercise)
  self.assertIn("corner!=(0,255,0) and center==(0,255,0)",exercise)

 def test_outer_box_shadow_uses_bounded_native_blur(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text();fixture=(HERE/'fixture_server.py').read_text();exercise=(HERE/'exercise.py').read_text()
  self.assertIn('DisplayListCommandType::PaintOuterBoxShadow',host)
  self.assertIn('native_display_list_add_blurred_rounded_rect(',host)
  self.assertIn('native_display_list_add_blurred_rounded_rect(',header)
  self.assertIn('blur_radius>64',raster)
  self.assertIn('NATIVE_DISPLAY_LIST_BLURRED_ROUNDED_RECT',raster)
  self.assertIn('box-shadow:0 0 12px 6px #ff8000',fixture)
  self.assertIn('outer_shadow_orange>20',exercise)
  self.assertIn("rounded_clip_center=at(184,532)",exercise)
  self.assertIn('native_display_list_add_blurred_rounded_rect(100, 100, 40, 40', (HERE/'raster_gradient_test.c').read_text())
  sys.path.insert(0,str(ROOT/'experiments/ladybird-native-inline-style'))
  from inline_parser_profile import active_properties,safe_shorthands
  supported=active_properties();shorthands=safe_shorthands(supported)
  for name in ('border-top-left-radius','border-top-right-radius','border-bottom-right-radius','border-bottom-left-radius'):
   self.assertIn(name,supported.values())
  self.assertEqual(shorthands.get('BorderRadius'),'border-radius')

 def test_upstream_display_list_filled_ellipses_use_bounded_antialiased_rasterization(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::FillEllipse',host)
  self.assertIn('read_display_list_object<Painting::FillEllipse>',host)
  self.assertIn('native_display_list_add_ellipse(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_ELLIPSE',raster)
  self.assertIn('dx*dx+dy*dy)<=1.0f',raster)
  self.assertIn('covered*255u/4u',raster)
  self.assertIn('int native_display_list_add_ellipse(',header)
  pixel_test=(HERE/'raster_gradient_test.c').read_text()
  self.assertIn('native_display_list_add_ellipse(150, 100, 20, 20',pixel_test)

 def test_upstream_display_list_stroked_ellipses_preserve_the_open_center(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::DrawEllipse',host)
  self.assertIn('read_display_list_object<Painting::DrawEllipse>',host)
  self.assertIn('native_display_list_add_stroked_ellipse(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_STROKED_ELLIPSE',raster)
  self.assertIn('int native_display_list_add_stroked_ellipse(',header)
  pixel_test=(HERE/'raster_gradient_test.c').read_text()
  self.assertIn('native_display_list_add_stroked_ellipse(100, 100, 20, 20, 4',pixel_test)
  self.assertIn('pixel(frame, 110, 110) == 0xff000000u',pixel_test)

 def test_upstream_display_list_solid_lines_use_bounded_coverage(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::DrawLine',host)
  self.assertIn('read_display_list_object<Painting::DrawLine>',host)
  self.assertIn('static_cast<u32>(command.style)',host)
  self.assertIn('native_display_list_add_line(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_LINE',raster)
  self.assertIn('int native_display_list_add_line(',header)
  pixel_test=(HERE/'raster_gradient_test.c').read_text()
  self.assertIn('native_display_list_add_line(100, 100, 120, 100, 4',pixel_test)
  self.assertIn('pixel(frame, 99, 100) == 0xff000000u',pixel_test)
  self.assertIn('native_display_list_add_line(100, 100, 120, 100, 4, 0xffff0000u, 1)',pixel_test)
  self.assertIn('native_display_list_add_line(100, 100, 132, 100, 4, 0xff0000ffu, 2)',pixel_test)
  self.assertIn('style==1&&(!isfinite(length)||floorf(length/(thickness*2))<1)',raster)

 def test_upstream_display_list_draw_rect_is_unfilled_one_pixel_outline(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::DrawRect',host)
  self.assertIn('read_display_list_object<Painting::DrawRect>',host)
  self.assertIn('native_display_list_add_outline_rect(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_OUTLINE_RECT',raster)
  self.assertIn('int native_display_list_add_outline_rect(',header)
  pixel_test=(HERE/'raster_gradient_test.c').read_text()
  self.assertIn('native_display_list_add_outline_rect(100, 100, 20, 20, 1',pixel_test)
  self.assertIn('pixel(frame, 110, 110) == 0xff000000u',pixel_test)

 def test_upstream_display_list_translate_preserves_saved_canvas_state(self):
  host=(HERE/'layout_host.cpp').read_text();raster=(HERE/'raster.c').read_text();header=(HERE/'display_list_surface.h').read_text()
  self.assertIn('DisplayListCommandType::Translate',host)
  self.assertIn('read_display_list_object<Painting::Translate>',host)
  self.assertIn('native_display_list_translate(',host)
  self.assertIn('NATIVE_DISPLAY_LIST_TRANSLATE',raster)
  self.assertIn('translate_x=saved.clip.translate_x;translate_y=saved.clip.translate_y',raster)
  self.assertIn('int native_display_list_translate(float delta_x, float delta_y);',header)
  pixel_test=(HERE/'raster_gradient_test.c').read_text()
  self.assertIn('native_display_list_translate(30, 20)',pixel_test)
  self.assertIn('pixel(frame, 45, 35) == 0xffffff00u',pixel_test)

 def test_upstream_display_list_raster_pixel_contract(self):
  subprocess.run([sys.executable,str(HERE/'raster_displaylist_test.py')],check=True,timeout=60)

 def test_packaged_background_images_are_admitted_by_native_css_profiles(self):
  flex=(HERE/'flex_profile.py').read_text();inline=(HERE/'inline_style_profile.py').read_text()
  self.assertIn('IMAGE_PROPERTIES = "background-image background-repeat".split()',flex)
  self.assertIn('FLEX_PROPERTIES + TYPOGRAPHY_PROPERTIES + IMAGE_PROPERTIES',flex)
  self.assertIn('IMAGE_PROPERTIES = "background-image background-repeat".split()',inline)
  self.assertIn('inline_profile.NAMED[camel] = name.replace("-", "_")',inline)

 def test_incremental_body_close_and_error_tasks_retain_gc_callbacks(self):
  adapter=(HERE/'prepare.py').read_text()
  self.assertIn('def retain_incremental_read_callbacks():',adapter)
  self.assertIn('retain_incremental_read_callbacks()',adapter)
  source=(STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/IncrementalReadLoopReadRequest.cpp').read_text()
  close=source.split('void IncrementalReadLoopReadRequest::on_close()',1)[1].split('\n}',1)[0]
  error=source.split('void IncrementalReadLoopReadRequest::on_error(JS::Value error)',1)[1].split('\n}',1)[0]
  self.assertIn('auto process_end_of_body = m_process_end_of_body;',close)
  self.assertIn('[process_end_of_body]',close)
  self.assertNotIn('[this]',close)
  self.assertIn('auto process_body_error = m_process_body_error;',error)
  self.assertIn('[process_body_error, error = move(error)]',error)
  self.assertNotIn('[this',error)

 def test_native_html_templates_use_upstream_inert_fragments_and_boundaries(self):
  bridge=(HERE/'parser_bridge.cpp').read_text()
  profile=(HERE/'parser_profile.py').read_text()
  self.assertIn('#include <LibWeb/HTML/HTMLTemplateElement.h>',bridge)
  self.assertIn('if(!template_element)deny("template-content-on-non-template")',bridge)
  self.assertIn('return keep(template_element->content())',bridge)
  self.assertNotIn('template-elements-unported',bridge)
  self.assertNotIn('tag=="template"&&token.has_attribute("shadowrootmode")',profile)
  self.assertNotIn('else if(tag=="template"{2}',profile)
  upstream=(HERE/'upstream_parser_profile.py').read_text()
  self.assertNotIn('VERIFY_NOT_REACHED();',upstream.split('DeclarativeShadowRoot',1)[-1])
  window_host=(HERE/'window_host.cpp').read_text()
  self.assertIn('set_allow_declarative_shadow_roots(true)',window_host)
  self.assertIn("content['/declarative-shadow.html']",(HERE/'fixture_server.py').read_text())
  fixture=routes()['/template.html'][1]
  for marker in (b'template-interface-global',b'template-element',b'template-fragment-global',b'template-fragment',b'template-fragment-text',b'template-visible-children',b'template-exception'):
   self.assertIn(marker,fixture)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn('origin+\'/template.html\'',exercise)
  for marker in ('template-interface-global','template-fragment-global','template-content'):
   self.assertIn("'"+marker+"'",exercise)

 def test_autonomous_custom_elements_are_admitted_by_the_upstream_parser(self):
  profile=(HERE/'parser_profile.py').read_text()
  self.assertIn('let unsupported=if tag=="math"{1}else{0};',profile)
  self.assertNotIn('tag.contains(\'-\')',profile)
  fixture=routes()['/custom-elements.html'][1]
  for marker in (b'customElements.define',b'custom-element-upgrade',b'custom-element-connected',b'custom-element-dynamic-create',b'custom-element-attribute-change'):
   self.assertIn(marker,fixture)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn("if os.getenv('LADYBIRD_SITE_CUSTOM_ELEMENTS_ONLY')",exercise)
  for marker in ('custom-element-upgrade','custom-element-connected','custom-element-attribute-change'):
   self.assertIn("'"+marker+"'",exercise)

 def test_document_write_fixture_checks_upstream_parser_insertion_point(self):
  page=routes()['/document-write.html'][1]
  for marker in (b'document.write(',b'document.writeln(',b'write-inserted',b'writeln-inserted',b'write-after'):
   self.assertIn(marker,page)
  exercise=(HERE/'exercise.py').read_text()
  for marker in ('document-write-content','document-writeln-content','document-write-body-present','document-write-order'):
   self.assertIn("'"+marker+"'",exercise)
  self.assertIn('LADYBIRD_SITE_DOCUMENT_WRITE_ONLY',exercise)
  limit_page=routes()['/document-write-limit.html'][1]
  self.assertIn(b'oversized += oversized',limit_page)
  profile=(HERE/'prepare.py').read_text()
  self.assertIn('undefined write((TrustedHTML or Utf16DOMString)... text)',profile)
  parser=(HERE/'upstream_parser_profile.py').read_text()
  self.assertIn('string.length() > PageLimits::bytes',parser)
  self.assertIn('document.write requires the active parser insertion point',parser)

 def test_cookie_link_preserves_default_document_dom_bindings(self):
  cookie_profile=(HERE/'cookie_profile.py').read_text()
  self.assertIn('BASE / "profile/DocumentBodyBinding.cpp"',cookie_profile)
  self.assertNotIn('binding = (generated / "Document.cpp").read_text()',cookie_profile)

 def test_domtokenlist_is_exposed_with_upstream_element_class_list(self):
  layout=(ROOT/'experiments/ladybird-native-layout/generate.py').read_text()
  build=(HERE/'build.py').read_text()
  page=routes()['/document-factories.html'][1]
  exercise=(HERE/'exercise.py').read_text()
  mobile_utm=(ROOT/'tests/mobile_browser_utm.py').read_text()
  mobile_input=(ROOT/'tests/mobile_ladybird_input.py').read_text()
  self.assertIn('readonly attribute DOMTokenList classList;',layout)
  self.assertIn('#include <LibWeb/Bindings/DOMTokenList.h>',build)
  self.assertIn('ensure_web_constructor<Bindings::DOMTokenListPrototype>',build)
  self.assertIn('#include <LibWeb/Bindings/PointerEvent.h>',build)
  self.assertIn('ensure_web_constructor<Bindings::PointerEventPrototype>',build)
  for marker in (b"factoryTokens instanceof DOMTokenList",b"factoryTokens.add('selected','visible')",b"factoryTokens.toggle('selected',false)",b"factoryTokens.replace('visible','active')",b"InvalidCharacterError"):
   self.assertIn(marker,page)
  self.assertIn(b"new PointerEvent('pointermove'",page)
  self.assertIn(b"factoryEvent.getCoalescedEvents().length===0",page)
  self.assertIn(b"factoryPath.dispatchEvent(factoryEvent)",page)
  self.assertIn("NHTTPS\\|CHECK\\|element-class-list\\|ok=1",exercise)
  self.assertIn("NHTTPS\\|CHECK\\|pointer-event-constructor\\|ok=1",exercise)
  self.assertIn('LADYBIRD_MOBILE_DOCUMENT_FACTORIES_ONLY',mobile_utm)
  self.assertIn('pointer-event-constructor',mobile_input)

 def test_element_geometry_api_is_exposed_through_upstream_bindings(self):
  generator=(ROOT/'experiments/ladybird-native-layout/generate.py').read_text()
  prepare=(HERE/'prepare.py').read_text()
  # The layout-only profile has no paintable tree, so the Element geometry
  # methods are added by the desktop/mobile Sites profile after paint support.
  self.assertIn('enable_native_element_geometry_bindings()',prepare)
  self.assertIn('[ImplementedAs=get_bounding_client_rect_for_bindings] DOMRect getBoundingClientRect();',prepare)
  self.assertIn('[ImplementedAs=get_client_rects_for_bindings] DOMRectList getClientRects();',prepare)
  self.assertIn("'Geometry/DOMRectReadOnly'",generator)
  self.assertIn("'Geometry/DOMRect'",generator)

 def test_domrect_fixture_checks_layout_edges_hidden_boxes_and_reflow(self):
  page=routes()['/geometry.html'][1]
  for marker in (b'domrect-initial',b'domrect-client-rects',b'domrect-inline-text',b'domrect-inline-display',b'domrect-inline-fragments',b'domrect-hidden-zero',b'domrect-hidden-client-rects',b'domrect-after-style-reflow'):
   self.assertIn(marker,page)
  painter=(HERE/'painter.cpp').read_text()
  self.assertIn('NativePaint::for_each_client_rect(element, append_rect, &rects)',(HERE/'element.cpp').read_text())
  self.assertIn('bool inline_fragment;',painter)
  self.assertIn('!hit.inline_fragment',painter)
  self.assertIn('hit.inline_fragment||',painter)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn('LADYBIRD_SITE_GEOMETRY_ONLY',exercise)

 def test_native_style_flush_recovers_missing_computed_properties(self):
  native_css=(HERE/'native_css.cpp').read_text()
  element=(HERE/'element.cpp').read_text()
  self.assertIn('element.computed_properties()',native_css)
  self.assertIn('missing_computed_properties',native_css)
  self.assertIn('if(!needs_style_update && !dom_tree_changed && !attributes_changed)',native_css)
  self.assertIn('last_style_attribute_fingerprint!=current_attribute_fingerprint.value',native_css)
  self.assertIn('static AttributeFingerprint attribute_fingerprint(',native_css)
  self.assertIn('if (!fingerprint.within_limits)',native_css)
  self.assertIn('if (!current_attribute_fingerprint.within_limits)',native_css)
  self.assertNotIn('VERIFY(++elements <= 512)',native_css)
  self.assertIn('if(!missing_computed_properties)return;',native_css)
  self.assertIn('last_style_dom_tree_version!=document.dom_tree_version()',native_css)
  attribute_changed=element[element.index('void Element::attribute_changed('):element.index('auto Element::ensure_custom_element_reaction_queue',element.index('void Element::attribute_changed('))]
  self.assertIn('set_needs_style_update(true);',attribute_changed)
  self.assertIn('document().set_needs_style_update(true);',attribute_changed)

 def test_pointer_host_owns_anchor_default_navigation_without_crashing(self):
  build_source=(HERE/'build.py').read_text()
  anchor=(STAGE/'profile/HTMLAnchorElement.cpp').read_text()
  self.assertIn('Native pointer input owns cancelable link dispatch and destination policy.',anchor)
  self.assertNotIn('Window-navigation-unprovided',anchor)
  self.assertIn("('NativeAnchor',STAGE/'profile/HTMLAnchorElement.cpp')",build_source)
  self.assertIn("replace[str(anchor_object)]=byname['NativeAnchor']",build_source)
  self.assertIn('finish_pointer_click', (HERE/'painter.cpp').read_text())

 def test_navigation_releases_stylesheet_roots_from_retired_document(self):
  native_css=(HERE/'native_css.cpp').read_text()
  selector=native_css.index('static void select_document(')
  next_document=native_css.index('void for_each_sheet(',selector)
  boundary=native_css[selector:next_document]
  self.assertIn('if (owner.ptr() == &document)',boundary)
  self.assertIn('sheet = nullptr;',boundary)
  self.assertIn('ua_sheet = nullptr;',boundary)
  self.assertIn('owner = &document;',boundary)
  self.assertIn('select_document(document);',native_css[native_css.index('void install('):])
  self.assertIn('select_document(document);',native_css[native_css.index('void install_ua('):])
  fixture=routes()['/image-retire-empty.html'][1]
  self.assertIn(b'Replacement document has no stylesheet or image elements',fixture)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn('LADYBIRD_SITE_IMAGE_RETIREMENT_ONLY',exercise)
  self.assertIn('retired-elements-requests-collected',exercise)
  self.assertIn('live-bytes=(\\d+)',exercise)
  self.assertIn('2*1024*1024',exercise)


 def test_native_tree_builder_reports_missing_computed_style_without_faulting(self):
  profile=(HERE/'table_profile.py').read_text()
  self.assertIn('NativePage::fail("Missing computed style during native layout")',profile)
  self.assertIn('SITE|TREE-STYLE-MISSING|tag=%s',profile)
  self.assertIn('if "SITE|TREE-STYLE-MISSING" not in update_layout_body:',profile)

 def test_targeted_style_recovery_uses_upstream_ancestor_seeded_computation(self):
  adapter=(HERE/'prepare.py').read_text()
  self.assertIn('compute_style_with_seeded_ancestors(abstract_element)',adapter)
  self.assertIn('element.set_computed_properties({},move(style))',adapter)
  self.assertIn('element.computed_properties()',adapter)

 def test_browser_tick_uses_the_timer_driver_ppcall_endpoint(self):
  root=ET.fromstring(SYSTEM)
  channel=next(c for c in root.findall('channel') if c.find("end[@pd='browser_tick'][@id='1']") is not None)
  ends={(e.get('pd'),e.get('id')) for e in channel.findall('end')}
  self.assertEqual(ends,{('browser_tick','1'),('timer_driver','9')})
  self.assertEqual(channel.find("end[@pd='browser_tick']").get('pp'),'true')
  self.assertEqual(channel.find("end[@pd='timer_driver']").get('notify'),'true')

 def test_flex_css_parser_admits_layout_properties_and_gap_shorthand(self):
  from flex_profile import flex_parser
  source=(STAGE/'profile/CSSParser.cpp').read_text()
  generated=flex_parser(source)
  self.assertIn('#include "inline_properties.inc"',generated)
  self.assertIn('#include "safe_shorthands.inc"',generated)
  from flex_profile import _safe_shorthands_text, _supported_properties
  self.assertIn('NATIVE_INLINE_PROPERTY(RowGap,"row-gap")', ''.join(f'NATIVE_INLINE_PROPERTY({key},"{value}")\n' for key,value in _supported_properties().items()))
  self.assertIn('NATIVE_INLINE_PROPERTY(Gap,"gap")',_safe_shorthands_text())

 def test_default_profile_builds_upstream_inline_cssom_and_parser_objects(self):
  build=(HERE/'build.py').read_text();prepare=(HERE/'prepare.py').read_text();profile=(HERE/'inline_style_profile.py').read_text()
  for source in ('inline_style_profile','CSSStyleProperties','CSSStyleDeclaration','InlineStyleNamedStyles','CSSParserInline'):
   self.assertIn(source,build)
  self.assertIn('prepare_inline_style_profile',prepare);self.assertIn('inline_profile.prepare',profile)
  self.assertIn('NativeGridElement.cpp',profile);self.assertIn('grid_parser',profile)

 def test_inline_cssom_fixture_exercises_style_attribute_and_mutation(self):
  routes=__import__('fixture_server').routes()
  self.assertIn('/inline-style-layout.html',routes);self.assertIn('/style-attribute.html',routes);self.assertIn('/inline-style-limit.html',routes)
  page=routes['/inline-style-layout.html'][1]
  self.assertIn(b'style=',page)
  self.assertIn(b'setProperty',page)
  self.assertIn(b'getPropertyValue',page)
  custom=routes['/inline-cssom-candidate.html'][1]
  self.assertIn(b'--native-box-width:120px',custom)
  self.assertIn(b'width:var(--native-box-width)',custom)
  self.assertIn(b'color:var(--native-ink)',custom)
  self.assertIn(b'inline-cssom-custom-inheritance',custom)
  self.assertIn(b'inline-cssom-custom-live',custom)
  self.assertIn(b'style=',routes['/style-attribute.html'][1]);self.assertGreater(len(routes['/inline-style-limit.html'][1]),4096)

 def test_external_stylesheet_flex_fixture_has_a_hand_checked_gap(self):
  routes=__import__('fixture_server').routes()
  self.assertIn('/stylesheet-flex-layout.html',routes)
  self.assertIn('/flex-layout.css',routes)
  page=routes['/stylesheet-flex-layout.html'][1]
  css=routes['/flex-layout.css'][1]
  self.assertIn(b'rel="stylesheet"',page)
  self.assertIn(b'href="/flex-layout.css"',page)
  self.assertIn(b'display:flex',css)
  self.assertIn(b'--native-flex-gap:12px',css)
  self.assertIn(b'gap:var(--native-flex-gap)',css)
  self.assertIn(b'mobile-flex-custom-property',page)
  self.assertIn('/calc-layout.html',routes)
  self.assertIn('/calc-layout.css',routes)
  self.assertIn(b'width:calc(100% - 40px)',routes['/calc-layout.css'][1])
  self.assertIn(b'width:min(80%,240px)',routes['/calc-layout.css'][1])
  self.assertIn(b'width:clamp(100px,80%,220px)',routes['/calc-layout.css'][1])
  self.assertIn('cascade_custom_properties(abstract_element,author_matches,custom_properties);',(HERE/'style_computer.cpp').read_text())
  self.assertIn('compute_value_of_custom_property(abstract_element,name)',(HERE/'style_computer.cpp').read_text())
  parser=(ROOT/'experiments/ladybird-native-sites/grid_profile.py').read_text()
  self.assertIn('contains_arbitrary_substitution_function()',parser)
  flex_parser_source=(HERE/'flex_profile.py').read_text()
  self.assertIn('!property->is_custom_property()',flex_parser_source)
  self.assertIn('UnresolvedStyleValue.h',parser)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn("origin+'/stylesheet-flex-layout.html'",exercise)
  self.assertIn('Stylesheet Flexbox places items 12px apart',exercise)

 def test_fetch_api_fixture_stays_within_native_text_run_limit(self):
  page=routes()['/fetch-api.html'][1]
  scripts=__import__('re').findall(rb'<script(?:\s[^>]*)?>(.*?)</script>',page,__import__('re').S)
  self.assertGreaterEqual(len(scripts),2)
  self.assertTrue(all(len(script)<=4096 for script in scripts),[len(script) for script in scripts])
 def test_upstream_xhr_fixture_checks_real_get_post_and_response_metadata(self):
  content=routes();page=content['/xhr-native.html'][1].decode();server=(HERE/'fixture_server.py').read_text();desktop=(ROOT/'tests/desktop_ladybird_storage_input.py').read_text();mobile=(ROOT/'tests/mobile_ladybird_input.py').read_text();mobile_runner=(ROOT/'tests/mobile_browser_utm.py').read_text()
  for token in ("typeof XMLHttpRequest==='function'&&typeof ProgressEvent==='function'", "get.open('GET','/xhr-native-response.txt')", "get.readyState===4", "get.getResponseHeader('X-Nexa-Test')==='xhr-header-ok'", "post.open('POST','/xhr-native-post.txt')", "post.send('xhr post body')", "json.responseType='json'", "json.response.count===7", "cancelled.abort()", "cancelEvents.join(',')==='abort,loadend'", "recovery.open('GET','/xhr-native-response.txt')", "timed.timeout=1000", "timed.open('GET','/xhr-native-slow.txt')", "timeoutEvents.join(',')==='timeout,loadend'"):
   self.assertIn(token,page)
  self.assertEqual(content['/xhr-native-json.json'],('application/json',b'{"ok":true,"count":7}'))
  self.assertEqual(content['/xhr-native-response.txt'][1],b'XHR GET response')
  self.assertEqual(content['/xhr-native-slow.txt'][1],b'XHR timeout fixture response')
  self.assertIn("if path=='/xhr-native-response.txt':headers['X-Nexa-Test']='xhr-header-ok'",server)
  self.assertIn("if path=='/xhr-native-post.txt':",server)
  self.assertIn('XHR_CHECKS = ("xhr-global", "xhr-get", "xhr-event-order", "xhr-post", "xhr-response-type-json", "xhr-abort", "xhr-after-abort", "xhr-timeout", "xhr-timeout-event-order")',desktop)
  self.assertIn('navigate_checked(browser, "/xhr-native.html", XHR_CHECKS)',desktop)
  for marker in ("xhr-event-order", "xhr-response-type-json", "xhr-abort", "xhr-after-abort", "xhr-timeout", "xhr-timeout-event-order"):
   self.assertIn(marker,mobile)
  self.assertIn("'/xhr-native-slow.txt'",mobile_runner)
  encoding=content['/text-encoding.html'][1].decode();build=(HERE/'build.py').read_text()
  for token in ("typeof TextEncoder==='function'&&typeof TextDecoder==='function", "new TextEncoder().encode('café 💙')", "encodeInto('A💙Z',destination)", "text-decoder-fatal", "ignoreBOM:true"):
   self.assertIn(token,encoding)
  for token in ("'TextEncoder','TextDecoder'", "('TextEncoderCommon','TextEncoder','TextDecoderCommon','TextDecoder')"):
   self.assertIn(token,build)
  self.assertIn("navigate_checked(browser, \"/text-encoding.html\", TEXT_ENCODING_CHECKS)",desktop)
  for marker in ("text-encoding-global","text-encoder-utf8","text-encoder-encodeinto","text-decoder-utf8","text-decoder-label","text-decoder-fatal","text-decoder-bom"):
   self.assertIn(marker,mobile)
  self.assertIn("'/text-encoding.html'",mobile_runner)

 def test_flex_fixture_runs_after_controls_on_their_own_page(self):
  exercise=(HERE/'exercise.py').read_text()
  normal=exercise.split("start=len(output());key('f12');wait(r'NHTTPS\\|PAGE\\|url='+re.escape(origin+'/index.html'),start)",1)[1]
  controls=normal.index("click_control('tap')")
  scanout=normal.index("original=b''.join")
  flex=normal.index("start=address(origin+'/flex-layout.html')")
  self.assertLess(controls,scanout)
  self.assertLess(scanout,flex)

 def test_position_fixture_checks_fixed_insets_against_the_viewport(self):
  page=__import__('fixture_server').routes()['/position-layout.html'][1]
  self.assertIn(b'position:fixed;top:10px;left:20px',page)
  self.assertIn(b'position:sticky;top:0',page)
  self.assertIn(b'position-fixed-viewport',page)
  self.assertIn(b'position-sticky-in-flow',page)
  self.assertIn(b'position-sticky-scroll',page)
  self.assertIn(b'position-fixed-button',page)
  self.assertIn(b'position-scroll-spacer',page)
  self.assertIn(b'position-fixed-scroll-click',page)
  self.assertIn(b'fixedButton.addEventListener("click"',page)
  self.assertIn(b'getBoundingClientRect()',page)
  exercise=(HERE/'exercise.py').read_text()
  mobile=(ROOT/'tests/mobile_ladybird_input.py').read_text()
  for source in (exercise,mobile):
   self.assertIn('position-fixed-viewport',source)
   self.assertIn('position-fixed',source)
   self.assertIn('fixed[0]',source)
   self.assertIn('fixed[1]',source)
  self.assertIn('position-fixed-scroll-click',exercise)
  self.assertIn('position-fixed-scroll-click',mobile)
  self.assertIn('position-sticky-scroll',exercise)
  self.assertIn('position-sticky-scroll',mobile)
  host=(HERE/'layout_host.cpp').read_text()
  self.assertIn('if (!unsafe_paintable())',host)
  self.assertIn('DISPLAY-LIST|deferred=no-paintable',host)
  self.assertNotIn('VERIFY(unsafe_paintable())',host)
  self.assertIn('DISPLAY-LIST|deferred=no-display-list',host)
  self.assertIn('sticky frames publish their',host)
  self.assertNotIn('if (scroll.is_sticky)',host)
  self.assertIn('DisplayListCommandType::CompositorStickyArea',host)
  painter=(HERE/'painter.cpp').read_text()
  self.assertIn('synchronize_upstream_viewport_scroll(scroll_y)',painter)
  self.assertIn('perform_scroll_of_viewport_scrolling_box',painter)
  self.assertIn('native_display_list_render(0,oy,https_document?0:scroll,360,content_height())',painter)
  self.assertIn('native_display_list_render(ox,oy,https_document?0:scroll,viewport_width,346)',painter)
  self.assertEqual(painter.count('((hit.viewport_fixed||(https_document&&upstream_display_list_used))?0:scroll)'),2)
  self.assertEqual(painter.count('The display-list player restores its own clip stack before returning.'),2)
  forms=(HERE/'forms.inc').read_text()
  self.assertIn('if(box.viewport_fixed)return;',forms)

 def test_table_fixture_covers_spans_and_external_stylesheet_geometry(self):
  self.assertIn("('NativeCSS',STAGE/'profile/NativeTableCSS.cpp')",(HERE/'build.py').read_text())
  self.assertIn('!display.is_internal_table()', (STAGE/'profile/NativeTableCSS.cpp').read_text())
  routes=__import__('fixture_server').routes()
  for path in ('/table-layout.html','/stylesheet-table-layout.html','/table-layout.css'):
   self.assertIn(path,routes)
  inline=routes['/table-layout.html'][1]
  page=routes['/stylesheet-table-layout.html'][1]
  css=routes['/table-layout.css'][1]
  self.assertIn(b'<table',inline)
  self.assertIn(b'colspan="2"',inline)
  self.assertIn(b'rowspan="2"',inline)
  self.assertIn(b'href="/table-layout.css"',page)
  self.assertIn(b'width:300px',css)
  self.assertIn(b'colspan="2"',page)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn('LADYBIRD_SITE_TABLE_ONLY',exercise)
  self.assertIn("origin+'/stylesheet-table-layout.html'",exercise)
  self.assertIn('TABLE|BOX', (HERE/'painter.cpp').read_text())
  mobile=(ROOT/'tests/mobile_ladybird_input.py').read_text()
  self.assertIn('LADYBIRD_MOBILE_TABLE_ONLY',mobile)
  self.assertIn('table_geometry_from_trace',mobile)
  maps=(ROOT/'tests/mobile_maps_input.py').read_text()
  self.assertIn('fetch_fixture_origin=fetch_fixture_origin',maps)

 def test_table_only_profile_is_declared_in_focused_suite(self):
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn("'LADYBIRD_SITE_TABLE_ONLY'",exercise.split('FOCUSED_ONLY_ENV=(',1)[1].split(')',1)[0])

 def test_table_grid_caps_implicit_column_growth_before_increment(self):
  profile=(HERE/'table_profile.py').read_text()
  self.assertIn('x_width < max_table_columns',profile)
  self.assertIn('max_table_columns - x_current',profile)
  self.assertIn('max_cell_area / colspan',profile)

 def test_bounded_grid_fixtures_measure_inline_and_external_track_geometry(self):
  routes=__import__('fixture_server').routes()
  for path in ('/grid-layout.html','/stylesheet-grid-layout.html','/grid-layout.css'):
   self.assertIn(path,routes)
  inline=routes['/grid-layout.html'][1]
  page=routes['/stylesheet-grid-layout.html'][1]
  css=routes['/grid-layout.css'][1]
  self.assertIn(b'display:grid',inline)
  self.assertIn(b'grid-template-columns:80px 120px',inline)
  self.assertIn(b'column-gap:10px',inline)
  self.assertIn(b'href="/grid-layout.css"',page)
  self.assertIn(b'display:grid',css)
  self.assertIn(b'grid-template-columns:80px 120px',css)
  self.assertIn('LADYBIRD_SITE_GRID_ONLY', (HERE/'exercise.py').read_text())
  exercise_source=(HERE/'exercise.py').read_text()
  self.assertIn("'LADYBIRD_SITE_GRID_ONLY'", exercise_source.split('FOCUSED_ONLY_ENV=(',1)[1].split(')',1)[0])
  self.assertIn('abs(b[0]-(row[0]+90))<=1', exercise_source)
  self.assertIn('abs(a[2]-80)<=1 and abs(b[2]-120)<=1', exercise_source)
  self.assertIn('NativeGrid::admit(depth)', (HERE/'grid_profile.py').read_text())

 def test_grid_fixtures_cover_fractional_tracks_on_inline_and_stylesheet_paths(self):
  routes=__import__('fixture_server').routes()
  for path in ('/grid-fr-layout.html','/stylesheet-grid-fr-layout.html','/grid-fr-layout.css'):
   self.assertIn(path,routes)
  inline=routes['/grid-fr-layout.html'][1]
  page=routes['/stylesheet-grid-fr-layout.html'][1]
  css=routes['/grid-fr-layout.css'][1]
  self.assertIn(b'grid-template-columns:1fr 2fr',inline)
  self.assertIn(b'width:300px',inline)
  self.assertIn(b'href="/grid-fr-layout.css"',page)
  self.assertIn(b'grid-template-columns:1fr 2fr',css)
  self.assertIn('grid_fr_geometry', (HERE/'exercise.py').read_text())
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn("origin+'/grid-fr-layout.html'",exercise)
  self.assertIn("origin+'/stylesheet-grid-fr-layout.html'",exercise)
  self.assertIn('(300-20)/3',exercise)

 def test_grid_intrinsic_track_fixture_uses_upstream_keywords_inline_and_external_css(self):
  routes=__import__('fixture_server').routes()
  inline=routes['/grid-intrinsic.html'][1]
  page=routes['/stylesheet-grid-intrinsic.html'][1]
  css=routes['/grid-intrinsic.css'][1]
  self.assertIn(b'grid-template-columns:min-content max-content minmax(min-content,max-content) fit-content(80px)',inline)
  self.assertIn(b'alpha beta gamma',inline)
  self.assertIn(b'href="/grid-intrinsic.css"',page)
  self.assertIn(b'grid-template-columns:min-content max-content minmax(min-content,max-content) fit-content(80px)',css)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn('grid_intrinsic_geometry',exercise)
  self.assertIn("origin+'/grid-intrinsic.html'",exercise)
  self.assertIn("origin+'/stylesheet-grid-intrinsic.html'",exercise)
  self.assertIn('maximum[2]>minimum[2]+20',exercise)
  self.assertIn('abs(fit_track[2]-80)<=2',exercise)
  self.assertIn("content['/grid-auto-flow-dense.html']",(HERE/'fixture_server.py').read_text())
  self.assertIn('dense row auto-placement backfills',exercise)

 def test_grid_area_fixtures_cover_spanning_and_named_placements(self):
  routes=__import__('fixture_server').routes()
  for path in ('/grid-areas-layout.html','/stylesheet-grid-areas-layout.html','/grid-areas-layout.css'):
   self.assertIn(path,routes)
  inline=routes['/grid-areas-layout.html'][1]
  page=routes['/stylesheet-grid-areas-layout.html'][1]
  css=routes['/grid-areas-layout.css'][1]
  self.assertIn(b"grid-template-areas:'hero hero' 'side main'",inline)
  self.assertIn(b'grid-area:hero',inline)
  self.assertIn(b'href="/grid-areas-layout.css"',page)
  self.assertIn(b"grid-template-areas:'hero hero' 'side main'",css)
  self.assertIn(b'grid-area:side',css)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn('grid_areas_geometry',exercise)
  self.assertIn("origin+'/stylesheet-grid-areas-layout.html'",exercise)

 def test_upstream_history_snapshot_support_is_compiled_into_browser(self):
  command=json.loads((BASE/'link-command.json').read_text())
  self.assertTrue(any('LibWeb_HTML_SourceSnapshotParams.cpp.o' in item for item in command))
  self.assertIn('GC_DEFINE_ALLOCATOR(SourceSnapshotParams);',(STAGE/'source/Libraries/LibWeb/HTML/SourceSnapshotParams.cpp').read_text())
 def test_upstream_get_form_navigation_profile(self):
  subprocess.run([sys.executable,str(HERE/'form_navigation_profile_test.py')],check=True)
  form=(STAGE/'profile/HTMLFormElement.cpp').read_text()
  self.assertIn('construct_entry_list(realm, *this, submitter, encoding)',form)
  self.assertIn('mutate_action_url',form)
  self.assertIn('FORM-NAVIGATION-BLOCKED|unsupported-post',form)
  self.assertNotIn('SUBMISSION-BLOCKED|no-network',form)
  link=json.loads((STAGE/'link-command.json').read_text())
  self.assertIn(str(STAGE/'HTMLFormElement.o'),link,'default profile must link upstream GET form navigation')
  self.assertFalse(any('ladybird-native-forms/HTMLFormElement.o' in item for item in link),'default profile must replace the no-network form implementation')
  self.assertFalse(any('ladybird-native-forms/HTMLInputElement.o' in item for item in link),'default profile must include the tested upstream text-input validation methods')
  build=(HERE/'build.py').read_text()
  self.assertIn("('HTMLFormEventHandler',STAGE/'source/Libraries/LibWeb/HTML/EventHandler.cpp')",build,'the upstream HTML EventHandler needed by the GET form candidate must be part of the reproducible object build')
 def test_native_number_controls_use_upstream_step_semantics_and_trusted_input(self):
  page=routes()['/number-controls.html'][1]
  for marker in (b'type="number"',b'number-controls-ready',b'number-arrow-up',b'number-arrow-down',b'number-min-bound',b'getAttribute(\'step\')',b'event.isTrusted'):
   self.assertIn(marker,page)
  forms=(HERE/'forms.inc').read_text()
  self.assertIn('input->step_up()',forms)
  self.assertIn('input->step_down()',forms)
  self.assertIn('FORMS|NUMBER-STEP',forms)
  self.assertIn('beforeinput',forms)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn('LADYBIRD_SITE_NUMBER_CONTROLS_ONLY',exercise)
  self.assertIn('number-arrow-up',exercise)
  self.assertIn('number-min-bound',exercise)
  mobile=(ROOT/'tests/mobile_ladybird_input.py').read_text()
  self.assertIn('LADYBIRD_MOBILE_NUMBER_CONTROLS_ONLY',mobile)
  self.assertIn('number-arrow-up',mobile)
 def test_native_range_controls_have_pointer_painting_and_step_aligned_events(self):
  page=routes()['/range-controls.html'][1]
  for marker in (b'type="range"',b'range-controls-ready',b'range-validation-api',b'pattern-validation-api',b'email-url-validation-api',b'range-keyboard-step',b'range-pointer-step',b'range-pointer-commit'):
   self.assertIn(marker,page)
  profile=(HERE/'form_navigation_profile.py').read_text()
  self.assertIn('TypeAttributeState::Range',profile)
  self.assertIn('minimum+(maximum-minimum)/2.0',profile)
  forms=(HERE/'forms.inc').read_text()
  self.assertIn('update_range_from_pointer',forms)
  self.assertIn('FORMS|RANGE-STEP',forms)
  painter=(HERE/'painter.cpp').read_text()
  self.assertIn('paint_range_control',painter)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn('LADYBIRD_SITE_RANGE_CONTROLS_ONLY',exercise)
  mobile=(ROOT/'tests/mobile_ladybird_input.py').read_text()
  self.assertIn('LADYBIRD_MOBILE_RANGE_CONTROLS_ONLY',mobile)
 def test_native_select_control_runtime_fixture_covers_pointer_and_keyboard_paths(self):
  page=routes()['/select-controls.html'][1]
  for marker in (b'select-disabled-option-skipped',b'select-typeahead',b'select-pointer-choice',b'multiple-select-toggle',b"value==='beta'",b"event.isTrusted"):
   self.assertIn(marker,page)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn('LADYBIRD_SITE_SELECT_CONTROLS_ONLY',exercise)
  for marker in ('FORMS\\|SELECT-KEYBOARD\\|index=2','FORMS\\|SELECT-TYPEAHEAD\\|index=3','FORMS\\|SELECT-POINTER\\|index=4','select-pointer-choice','key(\'spc\')'):
   self.assertIn(marker,exercise)
  forms=(HERE/'forms.inc').read_text()
  self.assertIn('dispatch_select_input_change',forms)
  self.assertIn('options[candidate]->disabled()',forms)
  self.assertIn('select_popup_active',forms)
  painter=(HERE/'painter.cpp').read_text()
  self.assertIn('select_popup_rows=min(min(size_t(8),options.size())',painter)
  self.assertIn('static void paint_select_picker(',painter)
 def test_form_navigation_bridge_uses_the_restricted_https_loader(self):
  painter=(HERE/'painter.cpp').read_text()
  self.assertIn('native_browser_form_navigate(char const* address)',painter)
  self.assertIn('NativeHTTPS::allowed(*target)',painter)
  self.assertIn('open_https(target.release_value(),NavKind::Push)',painter)
  self.assertIn('FORM-NAVIGATION-BLOCKED|destination',painter)
 def test_shared_history_integration_contract(self):
  subprocess.run([sys.executable,str(HERE/'shared_history_integration_test.py')],check=True)
 def test_inherited_image_trials_are_all_implemented(self):
  subprocess.run([sys.executable,str(HERE/'image_trials_test.py')],check=True)
 def test_upstream_parser_profile_contract(self):
  subprocess.run([sys.executable,str(HERE/'upstream_parser_profile_test.py')],check=True)
 def test_parent_node_selector_bindings(self):
  subprocess.run([sys.executable,str(HERE/'parent_node_bindings_test.py')],check=True)
  selector=(STAGE/'profile/NativeSelectorEngine.cpp').read_text()
  self.assertIn('case CSS::PseudoClass::Is:',selector)
  self.assertIn('case CSS::PseudoClass::Where:',selector)
  self.assertNotIn('CSS-pseudo-class-unprovided',selector)
  self.assertNotIn('CSS-pseudo-elements-unprovided',selector)
  self.assertIn('part_element_map()',selector)
  for name in ('desktop-link-command.json','mobile-link-command.json'):
   command=json.loads((STAGE/name).read_text())
   self.assertIn(str(STAGE/'NativeSelectorEngine.o'),command)
   self.assertFalse(any(arg.endswith('/profile_SelectorEngine.cpp.o') for arg in command))
 def test_stage_tree_sync_replaces_stale_sources(self):
  sync_tree=getattr(prepare,'sync_tree',None)
  self.assertTrue(callable(sync_tree),'prepare must expose the stage tree synchronizer')
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);source=root/'upstream';stage=root/'stage'
   (source/'nested').mkdir(parents=True);stage.mkdir()
   (source/'current.cpp').write_text('refreshed source')
   (source/'nested/new.cpp').write_text('new source')
   (stage/'current.cpp').write_text('stale source')
   (stage/'removed.cpp').write_text('source no longer upstream')
   sync_tree(source,stage)
   self.assertEqual((stage/'current.cpp').read_text(),'refreshed source')
   self.assertEqual((stage/'nested/new.cpp').read_text(),'new source')
   self.assertFalse((stage/'removed.cpp').exists())

 def test_compiled_policy(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'policy';subprocess.run(['c++','-std=c++20','-include','initializer_list','-I',str(HERE),str(HERE/'policy_test.cpp'),'-o',str(p)],check=True);subprocess.run([p],check=True)
 def test_public_worker_authority(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'authority';driver=Path(d)/'driver.rs';driver.write_text('#[path="'+str(HERE/'https-worker/src/authority.rs')+'"] mod authority; fn main(){for host in ["example.com","example.net","docs.example.org","93.184.216.34"]{assert!(authority::allowed(host,443));assert!(!authority::allowed(host,444));}for host in ["","-invalid.example","example..org","name:443","example.org@evil"]{assert!(!authority::allowed(host,443));}assert!(!authority::allowed("10.0.2.2",443));assert!(authority::allowed("10.0.2.2",18443));assert!(authority::allowed("10.0.2.2",18445));assert!(!authority::allowed("10.0.2.2",18446));}')
   subprocess.run(['rustc',str(driver),'-o',str(p)],env=dict(os.environ,LADYBIRD_GOOD_PORT='18443',LADYBIRD_BAD_PORT='18444',LADYBIRD_CORS_PORT='18445'),check=True);subprocess.run([p],check=True)
 def test_parser_admission(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'limits';subprocess.run(['c++','-std=c++20','-I',str(HERE),str(HERE/'limits_test.cpp'),'-o',str(p)],check=True);subprocess.run([p],check=True)
 def test_desktop_surface_bridge(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'desktop-surface';subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror',str(ROOT/'tests/ladybird_desktop_surface_bridge_test.c'),'-o',str(p)],check=True);subprocess.run([p],check=True)
 def test_desktop_input_bridge(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'desktop-input';subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror',str(ROOT/'tests/ladybird_desktop_input_bridge_test.c'),'-o',str(p)],check=True);subprocess.run([p],check=True)

 def test_mobile_wheel_preserves_touch_coordinates(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'mobile-input';subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror',str(ROOT/'tests/ladybird_mobile_input_bridge_test.c'),'-o',str(p)],check=True);subprocess.run([p],check=True)
  raster=(HERE/'raster.c').read_text()
  self.assertIn('case LADYBIRD_MOBILE_SCROLL:',raster)
  self.assertIn('native_browser_event(4,(int32_t)event->value,event->x,event->y)',raster)

 def test_mobile_app_switch_updates_upstream_document_visibility(self):
  painter=(HERE/'painter.cpp').read_text();window=(HERE/'window_host.cpp').read_text();mobile_input=(ROOT/'tests/mobile_ladybird_input.py').read_text();runner=(ROOT/'tests/mobile_browser_utm.py').read_text()
  self.assertIn('native_browser_set_system_visibility(active);',painter)
  self.assertIn('traversable->set_system_visibility_state(system_visibility_state);',window)
  self.assertIn('static Web::HTML::VisibilityState system_visibility_state',window)
  self.assertIn('system_visibility_state=visible?Web::HTML::VisibilityState::Visible:Web::HTML::VisibilityState::Hidden;',window)
  self.assertIn('source=mobile-app-switch',window)
  self.assertIn('WINDOW|SYSTEM-VISIBILITY|hidden|source=mobile-app-switch',mobile_input)
  self.assertIn('WINDOW|SYSTEM-VISIBILITY|visible|source=mobile-app-switch',mobile_input)
  self.assertIn('state.update(interaction_checks=report.get',runner)

 def test_single_window_wheel_routes_last_pointer_coordinates(self):
  router=(ROOT/'experiments/ladybird-native-window/router.c').read_text()
  self.assertIn('ladybird_native_window_scroll_route(e.type,e.code,(int32_t)e.value,x,y',router)
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'desktop-input';subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror',str(ROOT/'tests/ladybird_desktop_input_bridge_test.c'),'-o',str(p)],check=True);subprocess.run([p],check=True)

 def test_native_wheel_dispatch_obeys_dom_cancellation(self):
  painter=(HERE/'painter.cpp').read_text()
  self.assertIn('static bool dispatch_wheel(',painter)
  self.assertIn('DOM_DELTA_PIXEL',painter)
  self.assertIn('event_target.dispatch_event(*event)',painter)
  self.assertIn('if(!dispatch_wheel(client_x,client_y,client_y+scroll_y,delta_y))',painter)
  self.assertIn('pointer_x=b/3.f;pointer_y=flags/3.f;auto delta_y=-a*45.f',painter)
  self.assertIn('pointer_x=source_x/2.f;pointer_y=source_y/2.f;auto delta_y=-a*45.f',painter)
  exercise=(HERE/'exercise.py').read_text()
  self.assertNotIn('LADYBIRD_SITE_WHEEL_ONLY',exercise)
 def test_input_gate_bounds_scroll_coordinates_separately_from_key_modifiers(self):
  raster=(HERE/'raster.c').read_text()
  self.assertIn('kind==3&&(a<0||a>255||b<0||b>2||flags<0||flags>7)',raster)
  self.assertIn('kind==4&&(a<-120||a>120||b<0||b>=1600||flags<0||flags>=1000)',raster)
  self.assertNotIn('kind<1||kind>5||flags<0||flags>7',raster)
 def test_url_keyboard_encoding(self):
  from input_keys import keys_for_character
  self.assertEqual(keys_for_character('H'),('shift','h'))
  self.assertEqual(keys_for_character('?'),('shift','slash'))
  self.assertEqual(keys_for_character('%'),('shift','5'))
  self.assertEqual(keys_for_character('/'),('slash',))
 def test_record_result_without_inherited_stress(self):
  record=self.sites_record_module()
  m={key:False for key in ('scope','fixture','resolution','scale','upstream_commit','artifacts','licenses')};m.update(scope='public-sites',inputs={},port_sources={})
  result=record.record_result(m,[{'boot':1},{'boot':2}],[])
  self.assertEqual(result['scope'],'public-sites');self.assertNotIn('stress',result);self.assertEqual(len(result['boots']),2)
 def test_record_requires_disposable_deletion(self):
  record=self.sites_record_module()
  record.require_cleanup(dict(passed=True,disposable_fixture_deleted=True))
  for v in (dict(passed=True),dict(passed=True,disposable_fixture_deleted=True,retained_running=True),dict(passed=True,disposable_fixture_deleted=True,cleanup_pending='locked'),dict(passed=True,disposable_fixture_deleted=True,cleanup_error='failed')):
   with self.assertRaises(AssertionError):record.require_cleanup(v)
 def test_worker_authority(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'authority';subprocess.run(['rustc','--test',str(HERE/'https-worker/src/authority.rs'),'-o',str(p)],env=dict(os.environ,LADYBIRD_GOOD_PORT='18443',LADYBIRD_BAD_PORT='18444',LADYBIRD_CORS_PORT='18445'),check=True);subprocess.run([p],check=True)
 def test_worker_phase_recovery(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'phase';subprocess.run(['rustc','--test',str(HERE/'https-worker/src/phase.rs'),'-o',str(p)],check=True);subprocess.run([p],check=True)
 def test_exact_authority(self):
  validate(SYSTEM);validate(POLL_SYSTEM,True);r=ET.fromstring(SYSTEM);pd=r.find("protection_domain[@name='ladybird_web']")
  for image in ('ladybird_desktop.elf','ladybird_mobile.elf'):
   target=ET.fromstring(SYSTEM);target.find("protection_domain[@name='ladybird_web']/program_image").set('path',image);validate(ET.tostring(target,encoding='unicode'))
  target=ET.fromstring(SYSTEM);target.find("protection_domain[@name='ladybird_web']/program_image").set('path','unverified.elf')
  with self.assertRaises(AssertionError):validate(ET.tostring(target,encoding='unicode'))
  expected={'heap':'rw','gc_pool':'rw','vm_stack':'rw','frame':'rw','https_request':'rw','https_response':'r','image_decode_slot':'rw'}
  if os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE') or os.getenv('LADYBIRD_NATIVE_FETCH_CANDIDATE','1')!='0':expected['https_upload']='rw'
  self.assertEqual({m.get('mr'):m.get('perms') for m in pd.findall('map')},expected)
  regions={m.get('name'):m for m in r.findall('memory_region')}
  self.assertEqual(regions['heap'].get('size'),'0x4000000')
  self.assertEqual(regions['gc_pool'].get('size'),'0x4000000')
  self.assertEqual(pd.find("map[@mr='gc_pool']").get('setvar_size'),'native_gc_pool_size')
  self.assertEqual({m.get('mr'):m.get('vaddr') for m in pd.findall('map') if m.get('mr') in ('heap','gc_pool','vm_stack')},{'heap':'0x40000000','gc_pool':'0x48000000','vm_stack':'0x4c000000'})
  ET.SubElement(pd,'map',mr='device_page_0',vaddr='0x74000000',perms='rw')
  with self.assertRaises(AssertionError):validate(ET.tostring(r,encoding='unicode'))
 def test_optional_csp_report_buffer_cannot_crash_browser_startup(self):
  source=(HERE/'https-worker/src/main.rs').read_text()
  self.assertIn('upload: Option<NonNull<u8>>',source)
  self.assertIn('NonNull::new(*sel4_microkit::var!(https_upload: usize = 0) as *mut u8)',source)
  self.assertIn('report && endpoint.upload.is_none()',source)
  self.assertNotIn('upload: memory_region_symbol!(https_upload:*mut u8)',source)
 def test_upstream_xmlhttprequest_is_linked_to_the_native_fetch_profile(self):
  build=(HERE/'build.py').read_text()
  profile=json.loads((STAGE/'binding-profile.json').read_text())
  for interface in ('XHR/XMLHttpRequest','XHR/XMLHttpRequestEventTarget','XHR/XMLHttpRequestUpload','XHR/ProgressEvent'):
   self.assertNotIn(interface,profile['interfaces'])
  xhr_binding=(STAGE/'generated/LibWeb/Bindings/XMLHttpRequest.cpp').read_text()
  self.assertIn('impl->open(method, url)',xhr_binding)
  self.assertIn('impl->send(body)',xhr_binding)
  for implementation in ('XMLHttpRequestEventTarget','XMLHttpRequestUpload','ProgressEvent','XMLHttpRequest'):
   self.assertIn("('XHR_'+n,STAGE/'source/Libraries/LibWeb/XHR'/(n+'.cpp'))",build)
   self.assertTrue((STAGE/'generated/LibWeb/Bindings'/(implementation+'.cpp')).is_file())
  for binding in ('XMLHttpRequestEventTarget','XMLHttpRequestUpload','ProgressEvent','XMLHttpRequest'):
   self.assertIn("('binding_'+n,STAGE/'generated/LibWeb/Bindings'/(n+'.cpp'))",build)
  self.assertIn("form_intrinsics_names+=('XMLHttpRequest','XMLHttpRequestEventTarget','XMLHttpRequestUpload','ProgressEvent')",build)
  self.assertIn("fetch_binding_names=('Request','Response','Headers','AbortController','AbortSignal','XMLHttpRequest','XMLHttpRequestEventTarget','XMLHttpRequestUpload','ProgressEvent')",build)
  native_scripts=(STAGE/'profile/NativeScripts.cpp').read_text()
  for name in ('XMLHttpRequest','XMLHttpRequestEventTarget','XMLHttpRequestUpload','ProgressEvent'):
   self.assertIn('define_intrinsic_accessor("'+name+'"',native_scripts)
  for target in ('desktop-link-command.json','mobile-link-command.json'):
   command=json.loads((STAGE/target).read_text())
   objects={Path(item).name for item in command if item.endswith('.o')}
   self.assertTrue({'XHR_XMLHttpRequest.o','binding_XMLHttpRequest.o','XHR_ProgressEvent.o','binding_ProgressEvent.o'}<=objects,target)
  self.assertTrue({'XHR_EventNames.o','NavigationByteSequenceOrder.o'}<=objects,target)
 def test_fixture_tls_and_routes(self):
  cfg=json.loads((STAGE/'fixture.json').read_text());cert=STAGE/'test-fixture-tls/ca.pem';ctx=ssl.create_default_context(cafile=str(cert))
  # Host connects to127.0.0.1 but authenticates the guest-visible10.0.2.2 SAN.
  import socket
  with serving(STAGE):
   with socket.create_connection(('127.0.0.1',cfg['good_port'])) as raw:
    with ctx.wrap_socket(raw,server_hostname='10.0.2.2') as tls:
     tls.sendall(b'GET /index.html HTTP/1.1\r\nHost: 10.0.2.2\r\nConnection: close\r\n\r\n');body=b''
     while chunk:=tls.recv(16384):body+=chunk
   self.assertIn(b'200 OK',body);self.assertIn(b'<script defer',body)
   with socket.create_connection(('127.0.0.1',cfg['good_port'])) as raw:
    with ctx.wrap_socket(raw,server_hostname='10.0.2.2') as tls:
     tls.sendall(b'GET /search-result.html?term=Ladybird+native HTTP/1.1\r\nHost: 10.0.2.2\r\nConnection: close\r\n\r\n');form_body=b''
     while chunk:=tls.recv(16384):form_body+=chunk
   self.assertIn(b'GET FORM PASSED',form_body)
  with serving(STAGE):
   with socket.create_connection(('127.0.0.1',cfg['good_port'])) as raw:
    with ctx.wrap_socket(raw,server_hostname='10.0.2.2') as tls:
     payload=b'hello from Ladybird'
     tls.sendall(b'POST /fetch-post.txt HTTP/1.1\r\nHost: 10.0.2.2\r\nContent-Type: text/plain\r\nContent-Length: '+str(len(payload)).encode()+b'\r\nConnection: close\r\n\r\n'+payload);post_response=b''
     while chunk:=tls.recv(16384):post_response+=chunk
   self.assertIn(b'200 OK',post_response);self.assertTrue(post_response.endswith(b'POST body: hello from Ladybird'))
   row=json.loads((STAGE/'requests.jsonl').read_text().splitlines()[-1]);self.assertEqual((row['method'],row['path'],row['body']),('POST','/fetch-post.txt','hello from Ladybird'))
   with self.assertRaises(ssl.SSLCertVerificationError):
    with socket.create_connection(('127.0.0.1',cfg['bad_port'])) as raw:ctx.wrap_socket(raw,server_hostname='10.0.2.2')
  self.assertTrue({'/index.html','/style.css','/script.js','/photo.png','/photo.jpg','/fetch-post.txt','/get-form.html','/post-form.html','/named-form.html'}<=set(routes()))
 def test_get_form_runtime_acceptance_is_wired(self):
  exercise=(HERE/'exercise.py').read_text();form=(STAGE/'profile/HTMLFormElement.cpp').read_text()
  build=(HERE/'build.py').read_text()
  server=(HERE/'fixture_server.py').read_text()
  self.assertIn('GET_FORMS_ENABLED=True',build)
  self.assertIn('get_form_navigation()',exercise)
  self.assertIn("'/post-form.html'",exercise)
  self.assertIn("'/named-form.html'",exercise)
  self.assertIn("NHTTPS\\|PAGE\\|url=",exercise)
  form_navigation=exercise.split(' def get_form_navigation():',1)[1].split("\n wait(r'BROWSER",1)[0]
  self.assertNotIn('BROWSER\\|NAVIGATION-COMMITTED',form_navigation)
  self.assertIn('/search-result.html?term=Ladybird+native',exercise)
  self.assertIn('FORM-NAVIGATION-BLOCKED\\|named-target',exercise)
  self.assertIn("self.record_request('POST')",server)
  self.assertIn("row['method']=='GET'",exercise)
  self.assertIn("row['path']=='/post-result.html'",exercise)
  self.assertIn("post_rows[0]['body']=='secret=Ladybird+native'",exercise)
  self.assertIn('native_browser_form_post',form)
  self.assertIn('FORM-NAVIGATION-BLOCKED|unsupported-post',form)
  self.assertIn('FORM-NAVIGATION-BLOCKED|named-target',form)
  self.assertIn('mutate_action_url',form)
 def test_candidate_csp_resource_bridge(self):
  transport=(HERE/'link_transport.cpp').read_text();build=(HERE/'build.py').read_text();images=(ROOT/'experiments/ladybird-native-images/images.cpp').read_text()
  server=(HERE/'fixture_server.py').read_text();exercise=(HERE/'exercise.py').read_text()
  self.assertIn('should_request_be_blocked_by_content_security_policy',transport)
  self.assertIn('set_policy_container(GC::Ref{doc.policy_container()})',transport)
  self.assertIn("('CSPBlockingAlgorithms','ContentSecurityPolicy/BlockingAlgorithms.cpp')",build)
  self.assertIn('csp_allows_resource(*m_document,m_url,Fetch::Infrastructure::Request::Destination::Image)',build)
  self.assertIn('url.scheme()=="resource"sv',transport)
  self.assertIn('doc.url().scheme()=="resource"sv',transport)
  self.assertIn('doc.url().serialized_host()=="ladybird-demo"sv',transport)
  self.assertIn('CSP|PACKAGE-ORIGIN-DENY',transport)
  self.assertIn("def ready(start=0,path='/index.html')",exercise)
  self.assertIn("LADYBIRD_SITE_ERROR_RECOVERY_ONLY",exercise)
  self.assertIn("origin+'/css-limit.html'",exercise)
  self.assertIn("Seven recoverable limit/unsupported cases",exercise)
  self.assertIn("wait(r'SITE\\|IDLE\\|pending=0',start)",exercise)
  self.assertIn('static void audit_when_drained()',build)
  self.assertIn('void audit(JS::VM& vm)',build)
  self.assertIn('NativeResources::audit(active_document->vm())',(HERE/'painter.cpp').read_text())
  self.assertIn('auto jobs=current?current->pending:0',build)
  self.assertIn('RES|AUDIT-WAIT',build)
  self.assertIn('ResourceLoader::the().pending_loads()',build)
  self.assertNotIn('csp_allows_resource',images,'candidate CSP must not mutate the pinned image prerequisite')
  self.assertIn("script-src 'self'; style-src 'self'; img-src 'none'",server)
  self.assertIn("'/csp-blocked.png' not in paths",exercise)
  self.assertIn("should_elements_inline_type_behavior_be_blocked_by_content_security_policy",(HERE/'parser_bridge.cpp').read_text())
  self.assertIn("CSP|BLOCK|inline-script",(HERE/'parser_bridge.cpp').read_text())
  self.assertIn("csp-blocked-inline-script",server)
  self.assertIn("securitypolicyviolation",server)
  self.assertIn("csp-image-violation-event",server)
  self.assertIn("PolicyList::from_object(element->document())",build)
 def test_csp_violation_report_fixture_is_bounded_and_credential_free(self):
  from fixture_server import routes
  content=routes()
  page=content['/csp-report.html'][1]
  external=content['/csp-report.js'][1]
  self.assertIn(b'<script>window.__cspInlineRan=true</script>',page)
  self.assertIn(b'src="/csp-report.js"',page)
  self.assertIn(b'window.__cspInlineRan!==true',external)
  self.assertIn(b'securitypolicyviolation',external)
  server=(HERE/'fixture_server.py').read_text()
  self.assertIn("headers['Content-Security-Policy']=\"script-src 'self'; report-uri /csp-report\"",server)
  self.assertIn("if path=='/csp-report':",server)
  self.assertIn("'application/csp-report'",server)
  self.assertIn("not self.headers.get('Cookie') and not self.headers.get('Authorization')",server)
  self.assertIn("violation.get('document-uri')",server)
  self.assertIn("violation.get('violated-directive')",server)
  exercise=(HERE/'exercise.py').read_text()
  self.assertIn("LADYBIRD_SITE_CSP_REPORT_ONLY",exercise)
  self.assertIn("csp-report-external-script",external.decode())
  self.assertIn("csp-report-parser-violation-event",exercise)
  self.assertIn("payload.get('document-uri')==origin+'/csp-report.html'",exercise)
  self.assertIn("report['content_type']=='application/csp-report'",exercise)
  adapter=(HERE/'inner_html_candidate.py').read_text()
  self.assertIn('NativeHTTPS::post_csp_report(endpoint.release_value(), report_body.bytes()',adapter)
  self.assertIn('REPORT-REDIRECT-DENIED',adapter)
  worker=(HERE/'https-worker/src/main.rs').read_text()
  self.assertIn('command == 3',worker)
  self.assertIn('metadata_length != http::CSP_REPORT_METADATA_LENGTH',worker)
  self.assertIn('!http::valid_csp_report_metadata(metadata)',worker)
  self.assertIn('http::CSP_REPORT_BODY_MAX',worker)
  self.assertIn('body.fill(0)',worker)
  payload=json.dumps({'csp-report':{'document-uri':'https://10.0.2.2/csp-report.html','violated-directive':'script-src-elem'}})
  with serving(STAGE) as config:
   def post(body,headers=None):
    connection=http.client.HTTPSConnection('127.0.0.1',config['good_port'],context=ssl._create_unverified_context(),timeout=3)
    connection.request('POST','/csp-report',body=body,headers={'Content-Type':'application/csp-report',**(headers or {})})
    response=connection.getresponse();status=response.status;response.read();connection.close();return status
   self.assertEqual(post(payload),204)
   self.assertEqual(post(payload,{'Cookie':'site-session=secret'}),400)
   self.assertEqual(post('{bad-json'),400)
   self.assertEqual(post('x'*16385),400)
 def test_prepare_refreshes_ca_fingerprint(self):
  import shutil
  from fixture_server import prepare
  with tempfile.TemporaryDirectory() as d:
   stage=Path(d)
   shutil.copytree(STAGE/'test-fixture-tls',stage/'test-fixture-tls');shutil.copytree(STAGE/'bad-cert',stage/'bad-cert')
   original=json.loads((STAGE/'fixture.json').read_text());stale=dict(original,ca_sha256='old-certificate')
   (stage/'fixture.json').write_text(json.dumps(stale));actual=prepare(stage)
   current_ca=hashlib.sha256((stage/'test-fixture-tls'/'ca.der').read_bytes()).hexdigest()
   self.assertEqual(actual['ca_sha256'],current_ca);self.assertNotEqual(actual['ca_sha256'],'old-certificate')
   self.assertEqual(actual['good_port'],original['good_port']);self.assertEqual(actual['bad_port'],original['bad_port'])
   openssl=Path('/opt/homebrew/opt/openssl@3/bin/openssl')
   if not openssl.exists():openssl=Path('/usr/bin/openssl')
   for certificate in ('ca.pem','server.pem'):
    self.assertEqual(subprocess.run([openssl,'x509','-checkend',str(30*24*60*60),'-noout','-in',stage/'test-fixture-tls'/certificate],capture_output=True).returncode,0,certificate)
    details=subprocess.run([openssl,'x509','-in',stage/'test-fixture-tls'/certificate,'-text','-noout'],capture_output=True,text=True,check=True).stdout
    self.assertIn('Public Key Algorithm: rsaEncryption',details,certificate)
    self.assertIn('Public-Key: (2048 bit)',details,certificate)
 def test_donor_tampering_rejected(self):
  import network
  with tempfile.TemporaryDirectory() as d:
   donor=Path(d);artifacts={}
   for name in network.NETWORK_IMAGES:
    (donor/name).write_bytes(b'fixture ELF');artifacts[name]=sha(donor/name)
   (donor/'build.json').write_text(json.dumps(dict(artifacts=artifacts)))
   network.validate_donor(donor);(donor/network.NETWORK_IMAGES[0]).write_bytes(b'changed')
   with self.assertRaises(AssertionError):network.validate_donor(donor)
 def test_strict_link(self):
  nm='/opt/homebrew/opt/llvm/bin/llvm-nm'
  # This standalone probe leaves the guarded, optional worker hooks weak.
  # Any other unresolved symbol still indicates a broken runtime link.
  text=subprocess.check_output([nm,'--undefined-only',str(STAGE/'libweb_probe.elf')],text=True)
  self.assertEqual({tuple(line.split()) for line in text.splitlines()}, {
   ('w','_user_strerror'),
   ('w','native_worker_browser_navigation_started'),
   ('w','native_worker_browser_retire_document'),
  })
  image_stage=ROOT/'build/ladybird-native-images';image_manifest=json.loads((image_stage/'build.json').read_text())
  image_hash=image_manifest['artifacts']['image_decoder.elf']
  self.assertEqual(sha(STAGE/'image_decoder.elf'),image_hash)
  site_manifest=json.loads((STAGE/'build.json').read_text())
  self.assertEqual(site_manifest['artifacts']['image_decoder.elf'],image_hash)
  self.assertEqual(site_manifest['inputs'][str(image_stage/'build.json')],sha(image_stage/'build.json'))
  symbols=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','-S',str(STAGE/'image_decoder.elf')],text=True)
  self.assertTrue(any(len(line.split())>=4 and line.split()[-2]=='D' and line.split()[-1]=='image_decode_slot' for line in symbols.splitlines()))
  desktop=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm',str(STAGE/'ladybird_desktop.elf')],text=True)
  self.assertIn('browser_window_frame',desktop);self.assertIn('browser_input_queue',desktop)
  self.assertIn('native_browser_event',desktop)
  self.assertIn('HTMLSourceElement17attribute_changed',desktop)
  self.assertIn('HTMLPictureElementPrototype10initialize',desktop)
  # Microkit patches these symbols in the ELF image before component startup.
  # BSS clearing would erase the patched addresses, leaving a page painted by
  # the browser but invisible to the OS display/input mappings. Keep every
  # setvar address slot in initialized data in both native runtimes.
  for elf_name,slots in (
   ('ladybird_desktop.elf',('paint_frame','browser_window_frame','browser_input_queue','desktop_display_mode','https_upload')),
   ('ladybird_mobile.elf',('paint_frame','mobile_browser_frame','mobile_browser_input','mobile_browser_state','https_upload')),
  ):
   symbols=subprocess.check_output([nm,'-S',str(STAGE/elf_name)],text=True)
   initialized={line.split()[-1] for line in symbols.splitlines() if len(line.split())>=4 and line.split()[-2]=='D'}
   self.assertTrue(set(slots)<=initialized,(elf_name,sorted(set(slots)-initialized)))
  if os.getenv('LADYBIRD_NATIVE_HISTORY_API_CANDIDATE')=='1':
   retained_symbols=(
    '--undefined=_ZN3Web4HTML20TraversableNavigable29traverse_the_history_by_deltaEiN2GC3PtrINS_3DOM8DocumentEEE',
    '--undefined=_ZN3Web4HTML6Window15for_each_activeEN2AK8FunctionIFNS2_17IterationDecisionERS1_EEE',
    '--undefined=_ZN3Web4HTML6Window10navigationEv',
    '--undefined=_ZN3Web4HTML6Window15custom_elementsEv',
    '--undefined=_ZN3Web4HTML6Window23consume_user_activationEv',
    '--undefined=_ZN3Web4HTML6Window38consume_history_action_user_activationEv',
    '--undefined=_ZN3Web4HTML6Window8locationEv',
    '--undefined=_ZNK3Web4HTML6Window21has_sticky_activationEv',
    '--undefined=_ZNK3Web4HTML6Window24has_transient_activationEv',
    '--undefined=_ZNK3Web4HTML6Window29has_history_action_activationEv',
   )
   for command_name,elf_name in (('link-command.json','libweb_probe.elf'),('desktop-link-command.json','ladybird_desktop.elf'),('mobile-link-command.json','ladybird_mobile.elf')):
    command=json.loads((STAGE/command_name).read_text())
    for symbol in retained_symbols:
     self.assertIn(symbol,command,command_name)
    symbols=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--defined-only','-C',str(STAGE/elf_name)],text=True)
    self.assertIn('TraversableNavigable::traverse_the_history_by_delta(int, GC::Ptr<Web::DOM::Document>)',symbols,elf_name)
    if elf_name in ('ladybird_desktop.elf','ladybird_mobile.elf'):
     window_profile=(STAGE/'profile/Window.cpp').read_text()
     active_iterator=window_profile.split('void Window::for_each_active(Function<IterationDecision(Window&)> callback)',1)[1].split('\n}\n',1)[0]
     self.assertIn('auto windows = all_windows();',active_iterator)
     self.assertIn('window.m_associated_document->is_fully_active()',active_iterator)
     self.assertIn('callback(window) == IterationDecision::Break',active_iterator)
     self.assertNotIn('unprovided-window-service',active_iterator)
    for method in (
     'Window::for_each_active(AK::Function<AK::IterationDecision (Web::HTML::Window&)>)',
     'Window::navigation()',
     'Window::custom_elements()',
     'Window::consume_user_activation()',
     'Window::consume_history_action_user_activation()',
     'Window::location()',
     'Window::has_sticky_activation() const',
     'Window::has_transient_activation() const',
     'Window::has_history_action_activation() const',
    ):
     self.assertIn(method,symbols,elf_name)
 def test_native_fetch_request_cancellation_is_linked(self):
  subprocess.run([sys.executable,str(HERE/'request_cancel_adapter_test.py')],check=True)
  subprocess.run([sys.executable,str(HERE/'pending_response_instrumentation_test.py')],check=True)
  command=json.loads((STAGE/'link-command.json').read_text())
  self.assertIn(str(STAGE/'NativeRequestAdapter.o'),command)
  request=(STAGE/'NativeRequestAdapter.o')
  symbols=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--defined-only','-C',str(request)],text=True)
  self.assertIn('Requests::Request::stop()',symbols)
  loader=(STAGE/'profile/ResourceLoader.cpp').read_text()
  self.assertIn('NativeHTTPS::cancel(state->ticket)',loader)
  self.assertIn('if(cancel_state->cancelled)return;',loader)
 def test_native_fetch_carries_only_bounded_body_bytes(self):
  loader=(STAGE/'profile/ResourceLoader.cpp').read_text();broker=(HERE/'broker.cpp').read_text();worker=(HERE/'https-worker/src/main.rs').read_text()
  self.assertIn('auto request_body=request.body().bytes();',loader);self.assertIn('request_body.size()>16384',loader)
  self.assertIn('request_body.size()<=16384',broker);self.assertIn('https_upload',broker)
  self.assertIn('body_length > http::REQUEST_BODY_MAX',worker);self.assertIn('request_with_body',worker)
 def test_no_source_private_keys(self):
  self.assertFalse(any(p.suffix in ('.key','.pem','.der') for p in HERE.rglob('*')))
 def test_utm_control_timeout_is_retryable_and_keeps_diagnostics(self):
  spec=importlib.util.spec_from_file_location('ladybird_native_sites_utm_control_for_verify',HERE/'utm_control.py')
  control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)
  failure=subprocess.TimeoutExpired([control.CTL,'status','fixture'],12,output=b'partial stdout',stderr=b'busy')
  with patch.object(control.subprocess,'run',side_effect=failure):result=control.ctl('status','fixture')
  self.assertEqual(result.returncode,124)
  self.assertEqual(result.stdout,'partial stdout')
  self.assertIn('timed out after 12 seconds',result.stderr)
  self.assertIn('busy',result.stderr)
 def test_direct_utm_qemu_runtime_bypasses_app_registry_and_is_diskless(self):
  runner=(HERE/'direct_runtime_utm.py').read_text()
  self.assertIn("qemu-aarch64-softmmu.framework/Versions/A/qemu-aarch64-softmmu",runner)
  self.assertIn("'-accel', 'hvf'",runner)
  self.assertIn("'-display', 'none'",runner)
  self.assertIn("'-nic', 'none'",runner)
  self.assertIn('utm_application_used=False',runner)
  self.assertIn('utm_registered=False',runner)
  self.assertIn("('saved_data_used', 'storage', 'regular_vm_touched', 'pixel_wifi_touched')",runner)
  self.assertIn('refusing to delete a live guest',runner)
  self.assertIn('clean_bundle(bundle, result[\'uuid\'], processes)',runner)
if __name__=='__main__':unittest.main()
