#!/usr/bin/env python3
"""Force-link upstream SVG DOM and generated bindings; no guard is removed."""
import json,subprocess,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];CAND=ROOT/'build/ladybird-tokenizer-candidate';OUT=CAND/'svg-dom-link';OUT.mkdir(exist_ok=True)
SRC=ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/SVG';GEN=ROOT/'build/ladybird-svg-bindings/generated/LibWeb/Bindings';FRAG=ROOT/'build/ladybird-native-fragments'
units=['SVGElement','SVGGraphicsElement','SVGGeometryElement','SVGSVGElement','SVGPathElement','SVGTitleElement','SVGDescElement','SVGAnimatedRect','SVGMaskElement','SVGClipPathElement','SVGGradientElement','SVGPatternElement','SVGFilterElement']
filter_units=['SVGFEFloodElement','SVGFEFuncAElement','SVGFEFuncBElement','SVGFEFuncGElement','SVGFEFuncRElement','SVGFEBlendElement','SVGFEComponentTransferElement','SVGFECompositeElement','SVGFEGaussianBlurElement','SVGFEColorMatrixElement','SVGFEImageElement','SVGFEMergeElement','SVGFEMorphologyElement','SVGFEOffsetElement','SVGFEDropShadowElement','SVGFETurbulenceElement','SVGFEDisplacementMapElement','SVGFEMergeNodeElement','SVGComponentTransferFunctionElement','SVGAnimatedNumber','SVGAnimatedString','SVGAnimatedInteger','SVGAnimatedEnumeration']
filter_units+=['SVGNumber','SVGNumberList','SVGAnimatedNumberList','SVGLength','SVGAnimatedLength']
units+=filter_units
def compile_one(name,source,recipe):
 cmd=json.loads((FRAG/(recipe+'.command.json')).read_text());cmd[1:1]=['-I',str(GEN.parent.parent)]
 if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(OUT/(name+'.d'))
 cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(OUT/(name+'.o'))
 with (OUT/(name+'.log')).open('w') as log:subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
 return str(OUT/(name+'.o'))
def main():
 objects=[compile_one('probe',ROOT/'experiments/ladybird-native-network-next/svg_dom_link_probe.cpp','HTMLParser')]
 for n in units:
  objects.append(compile_one('impl-'+n,SRC/(n+'.cpp'),'HTMLParser'))
  objects.append(compile_one('binding-'+n,GEN/(n+'.cpp'),'binding_Location'))
 objects.append(compile_one('filter-standard-attributes',SRC/'SVGFilterPrimitiveStandardAttributes.cpp','HTMLParser'))
 objects.append(compile_one('filter-svg-list',SRC/'SVGList.cpp','HTMLParser'))
 upstream=ROOT/'build/ladybird-native-sites/source/Libraries'
 support=('LibWeb/SVG/TagNames.cpp','LibWeb/SVG/AttributeNames.cpp','LibWeb/XLink/AttributeNames.cpp','LibGfx/AffineTransform.cpp','LibWeb/SVG/SVGFitToViewBox.cpp','LibWeb/SVG/SVGUseElement.cpp','LibWeb/Layout/SVGSVGBox.cpp','LibWeb/Layout/SVGGeometryBox.cpp','LibWeb/ARIA/Roles.cpp','LibWeb/ARIA/AriaData.cpp','LibWeb/HTML/HTMLSelectElement.cpp','LibWeb/HTML/HTMLTableElement.cpp','LibWeb/HTML/HTMLLegendElement.cpp','LibWeb/HTML/HTMLSlotElement.cpp','LibWeb/HTML/HTMLLabelElement.cpp','LibWeb/SVG/SVGDecodedImageData.cpp','LibWeb/Layout/ReplacedBox.cpp','LibWeb/Layout/SVGGraphicsBox.cpp','LibWeb/Painting/SVGPathPaintable.cpp','LibWeb/Painting/SVGSVGPaintable.cpp','LibWeb/DOM/XMLDocument.cpp','LibWeb/HTML/HTMLDocument.cpp','LibWeb/DOM/CDATASection.cpp','LibWeb/DOM/ProcessingInstruction.cpp')
 # Full upstream request code with native retirement guards; not the smaller
 # request profile used by the running browser.
 from full_shared_request_profile import adapt
 full_request=OUT/'FullSharedResourceRequest.cpp'
 full_request.write_text(adapt((upstream/'LibWeb/HTML/SharedResourceRequest.cpp').read_text()))
 objects.append(compile_one('FullSharedResourceRequest',full_request,'HTMLParser'))
 for relative in support:
  objects.append(compile_one('support-'+relative.replace('/','_').replace('.cpp',''),upstream/relative,'HTMLParser'))
 # Retain the upstream SVG box and paintable hierarchy in the strict probe.
 # These are real implementations, not stubs; unresolved transitive
 # dependencies remain visible in the resulting link report.
 paint_support=('LibWeb/Layout/SVGBox.cpp','LibWeb/Painting/SVGGraphicsPaintable.cpp','LibWeb/Painting/SVGPaintable.cpp','LibWeb/Painting/Paintable.cpp','LibWeb/Painting/PaintableBox.cpp','LibWeb/Painting/ViewportPaintable.cpp','LibWeb/Painting/DisplayListRecordingContext.cpp','LibWeb/Painting/SVGMaskable.cpp','LibWeb/Painting/StackingContext.cpp','LibWeb/Painting/Scrollbar.cpp','LibWeb/Painting/BoxModelMetrics.cpp','LibWeb/CSS/VisualViewport.cpp','LibWeb/Painting/BackgroundPainting.cpp','LibWeb/Painting/BorderPainting.cpp','LibWeb/Painting/BorderRadiusCornerClipper.cpp','LibWeb/Painting/ScrollState.cpp','LibWeb/Painting/ShadowPainting.cpp','LibWeb/Painting/TableBordersPainting.cpp','LibWeb/CSS/EdgeRect.cpp')
 paint_support+=('LibGfx/CornerRadii.cpp','LibWeb/CSS/Sizing.cpp','LibWeb/Painting/Blending.cpp','LibWeb/Painting/BorderRadiiData.cpp','LibWeb/Painting/BordersData.cpp','LibWeb/Painting/DisplayListCommand.cpp','LibWeb/Painting/PaintableFragment.cpp','LibWeb/Painting/ResizeHandle.cpp','LibWeb/Painting/ResolvedCSSFilter.cpp')
 paint_support+=('LibWeb/CSS/Fetch.cpp','LibWeb/HTML/PotentialCORSRequest.cpp')
 paint_objects=[]
 for relative in paint_support:
  paint_objects.append(compile_one('support-'+relative.replace('/','_').replace('.cpp',''),upstream/relative,'HTMLParser'))
 objects+=paint_objects
 definitions=(GEN/'IntrinsicDefinitions.cpp').read_text()
 fragments=[]
 for n in units:
  pattern=r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+n+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}'
  matches=re.findall(pattern,definitions,re.M|re.S);assert len(matches)==1,n
  fragments.append(matches[0])
 includes=''.join('#include <LibWeb/Bindings/'+n+'.h>\n' for n in units)
 text='#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n'+includes+'namespace Web::Bindings {\n'+'\n'.join(fragments)+'\n}\n'
 (OUT/'SVGIntrinsic.cpp').write_text(text)
 objects.append(compile_one('SVGIntrinsic',OUT/'SVGIntrinsic.cpp','binding_Location'))
 cmd=json.loads((CAND/'link-command.json').read_text());old_shared=str(ROOT/'build/ladybird-native-sites/SharedResourceRequest.o');assert cmd.count(old_shared)==1;cmd.remove(old_shared)
 cmd[cmd.index('-o')+1]=str(OUT/'probe.elf');cmd+=objects+['--undefined=native_svg_dom_link_probe','--error-limit=0']
 (OUT/'link-command.json').write_text(json.dumps(cmd,indent=2)+'\n')
 with (OUT/'link.log').open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
 text=(OUT/'link.log').read_text();missing=[line.strip() for line in text.splitlines() if 'undefined symbol:' in line]
 errors=[line.strip() for line in text.splitlines() if 'error:' in line and 'undefined symbol:' not in line]
 (OUT/'report.json').write_text(json.dumps({'linked':r.returncode==0,'undefined_count':len(missing),'undefined':missing,'other_errors':errors},indent=2)+'\n')
 if errors:raise RuntimeError('strict link has non-undefined errors; inspect '+str(OUT/'link.log'))
 baseline=[arg for arg in cmd if arg not in paint_objects];baseline[baseline.index('-o')+1]=str(OUT/'baseline.elf')
 baseline_run=subprocess.run(baseline,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 (OUT/'baseline-link.log').write_text(baseline_run.stdout)
 old={line.split('undefined symbol: ',1)[1] for line in baseline_run.stdout.splitlines() if 'undefined symbol: ' in line}
 new={line.split('undefined symbol: ',1)[1] for line in text.splitlines() if 'undefined symbol: ' in line}
 (OUT/'comparison.json').write_text(json.dumps({'baseline_linked':baseline_run.returncode==0,'expanded_linked':r.returncode==0,'baseline_undefined_count':len(old),'expanded_undefined_count':len(new),'resolved':sorted(old-new),'new_dependencies':sorted(new-old),'added_sources':paint_support},indent=2)+'\n')
 excluded=['SVGFilterElement']+filter_units
 no_filter=[arg for arg in cmd if not arg.endswith(('/filter-standard-attributes.o','/filter-svg-list.o')) and not any(arg.endswith('/'+prefix+name+'.o') for prefix in ('impl-','binding-') for name in excluded)]
 no_filter[no_filter.index('-o')+1]=str(OUT/'no-filter.elf')
 no_filter_run=subprocess.run(no_filter,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 (OUT/'no-filter-link.log').write_text(no_filter_run.stdout)
 without_filter={line.split('undefined symbol: ',1)[1] for line in no_filter_run.stdout.splitlines() if 'undefined symbol: ' in line}
 (OUT/'filter-comparison.json').write_text(json.dumps({'without_filter_linked':no_filter_run.returncode==0,'with_filter_linked':r.returncode==0,'without_filter_undefined_count':len(without_filter),'with_filter_undefined_count':len(new),'resolved_by_filter':sorted(without_filter-new),'introduced_by_filter':sorted(new-without_filter)},indent=2)+'\n')
 print('Strict link:', 'PASS' if r.returncode==0 else 'unresolved dependencies',len(missing))
 print('Same-build baseline:',len(old),'expanded:',len(new),'resolved:',len(old-new),'new:',len(new-old))
 print('Without SVGFilterElement:',len(without_filter),'with:',len(new),'filter dependencies introduced:',len(new-without_filter))
if __name__=='__main__':main()
