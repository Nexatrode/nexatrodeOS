#!/usr/bin/env python3
"""Relink the verified fragments frontend with the successor HTTPS policy."""
import hashlib, json, os, shutil, subprocess
from pathlib import Path
from native_link_profile import missing_upstream_support_sources, replace_native_event_handler, strip_duplicate_picture_source_intrinsics
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'build/ladybird-native-fragments'
STAGE=ROOT/'build/ladybird-native-network-next'
def main():
 STAGE.mkdir(exist_ok=True)
 for name in ('fixture_config.h',):
  shutil.copyfile(BASE/name,STAGE/name)
 shutil.copyfile(HERE/'policy.h',STAGE/'policy.h')
 shutil.copyfile(HERE/'cors_policy.h',STAGE/'cors_policy.h')
 from redirect_profile import emit
 emit(ROOT,BASE,STAGE)
 from resource_metadata_profile import emit as emit_resources
 emit_resources(ROOT,STAGE)
 # Route navigation and every fetched resource through the same upstream
 # Fetch MIME extractor. This preserves repeated Content-Type field handling
 # and compares media-type essence (so parameters do not reject valid data).
 mime_header='#include <LibWeb/Fetch/Infrastructure/HTTP/MIME.h>\n'
 def replace_once(source,old,new,label):
  assert source.count(old)==1,(label,source.count(old))
  return source.replace(old,new)
 painter_source=(STAGE/'painter.cpp').read_text()
 painter_source=replace_once(painter_source,
  'auto mime=headers.get("Content-Type"sv);\n  auto type=mime.has_value()?Web::MimeSniff::MimeType::parse(*mime):Optional<Web::MimeSniff::MimeType>{};',
  'auto type=Web::Fetch::Infrastructure::extract_mime_type(headers);','navigation MIME')
 (STAGE/'painter.cpp').write_text(mime_header+painter_source)
 scripts=(STAGE/'Scripts.cpp').read_text()
 scripts=replace_once(scripts,'  auto mime=response.header_list()->get("Content-Type"sv);',
  '  auto mime=Web::Fetch::Infrastructure::extract_mime_type(*response.header_list());','script MIME')
 scripts=replace_once(scripts,'!mime.has_value() || mime.value()!="text/javascript"sv',
  '!mime.has_value() || !mime->is_javascript()','script MIME essence')
 (STAGE/'Scripts.cpp').write_text(mime_header+scripts)
 links=(STAGE/'HTMLLinkElement.cpp').read_text()
 links=replace_once(links,'    auto mime=response.header_list()->get("Content-Type"sv);\n    if(!mime.has_value() || mime.value()!="text/css"sv)success=false;',
  '    auto mime=Web::Fetch::Infrastructure::extract_mime_type(*response.header_list());\n    if(!mime.has_value() || mime->essence()!="text/css"sv)success=false;','stylesheet MIME')
 (STAGE/'HTMLLinkElement.cpp').write_text(mime_header+links)
 images=(STAGE/'Images.cpp').read_text()
 images=replace_once(images,'state->mime=headers.get("Content-Type"sv).value_or(ByteString{});',
  'auto mime=Web::Fetch::Infrastructure::extract_mime_type(headers);state->mime=mime.has_value()?mime->essence().to_byte_string():ByteString{};','image MIME')
 (STAGE/'Images.cpp').write_text(mime_header+images)
 command=json.loads((BASE/'HTTPS.command.json').read_text())
 command[command.index('-MF')+1]=str(STAGE/'HTTPS.d')
 command[command.index('-c')+1]=str(STAGE/'HTTPS.cpp')
 command[command.index('-o')+1]=str(STAGE/'HTTPS.o')
 (STAGE/'HTTPS.command.json').write_text(json.dumps(command,indent=2)+'\n')
 with (STAGE/'HTTPS.log').open('w') as out:subprocess.run(command,check=True,stdout=out,stderr=subprocess.STDOUT)
 painter=json.loads((BASE/'painter.command.json').read_text())
 painter[painter.index('-MF')+1]=str(STAGE/'painter.d')
 painter[painter.index('-c')+1]=str(STAGE/'painter.cpp')
 painter[painter.index('-o')+1]=str(STAGE/'painter.o')
 (STAGE/'painter.command.json').write_text(json.dumps(painter,indent=2)+'\n')
 with (STAGE/'painter.log').open('w') as out:subprocess.run(painter,check=True,stdout=out,stderr=subprocess.STDOUT)
 # Disposable experiment only: preserve a bounded, sanitized exception message
 # in the guest trace to diagnose compatibility with public pages.
 reporter=(ROOT/'build/ladybird-native-sites/profile/ExceptionReport.cpp').read_text()
 old='        printf("SCRIPT|UNHANDLED-EXCEPTION\\n");'
 new='''        auto diagnostic=error_info.message.to_byte_string();
        auto filename=error_info.filename.to_byte_string();
        char safe[161];size_t count=0;
        for(size_t i=0;i<diagnostic.length()&&count<160;++i){unsigned char c=diagnostic.characters()[i];safe[count++]=(c>=32&&c<127)?char(c):' ';}
        safe[count]=0;printf("SCRIPT|DIAGNOSTIC|%s\\n",safe);
        char source[193];count=0;
        for(size_t i=0;i<filename.length()&&count<192;++i){unsigned char c=filename.characters()[i];source[count++]=(c>=32&&c<127)?char(c):' ';}
        source[count]=0;printf("SCRIPT|SOURCE|%s|%u|%u\\n",source,error_info.lineno,error_info.colno);
        printf("SCRIPT|UNHANDLED-EXCEPTION\\n");'''
 assert reporter.count(old)==1
 (STAGE/'ExceptionReport.cpp').write_text(reporter.replace(old,new))
 # Bound top-level input and parser text at 256 KiB; preserve the 512-node and
 # 64 KiB subresource limits. Worker response mapping already holds 2 MiB.
 bridge=(ROOT/'experiments/ladybird-native-completion/bridge.cpp').read_text()
 (STAGE/'ParserBoundary.cpp').write_text(bridge)
 parser_header=ROOT/'build/ladybird-native-completion/LibWeb/HTML/Parser/HTMLParser.h'
 header=parser_header.read_text()
 fragment_accessor='    bool is_parsing_fragment() const { return m_parsing_fragment; }\n'
 if fragment_accessor not in header:
  marker='    bool is_script_created() const { return m_script_created; }\n'
  assert header.count(marker)==1
  parser_header.write_text(header.replace(marker,marker+fragment_accessor))
 page=(ROOT/'experiments/ladybird-native-sites/page_limits.h').read_text()
 assert page.count('nodes=512,bytes=65536')==1
 (STAGE/'page_limits.h').write_text(page.replace('nodes=512,bytes=65536','nodes=512,bytes=262144'))
 resource_replacements={}
 sites=ROOT/'build/ladybird-native-sites'
 for name in ('ResourceLoader','LinkTransport','Images','HTMLLinkElement','Scripts','ExceptionReport','ParserBoundary'):
  owner=BASE if name=='Scripts' else (ROOT/'build/ladybird-native-completion' if name=='ParserBoundary' else sites)
  cmd=json.loads((owner/(name+'.command.json')).read_text())
  if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'))
  cmd[cmd.index('-c')+1]=str(STAGE/(name+'.cpp'))
  cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
  (STAGE/(name+'.command.json')).write_text(json.dumps(cmd,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
  resource_replacements[str(owner/(name+'.o'))]=str(STAGE/(name+'.o'))
 if os.getenv('LADYBIRD_REUSE_VERIFIED_BINDINGS'):
  verified=json.loads((STAGE/'navigator-verification.json').read_text())
  source=HERE/'tag_bindings.py'
  assert hashlib.sha256(source.read_bytes()).hexdigest()==verified['sources']['tag_bindings.py']
  profile=json.loads((STAGE/'binding-profile.json').read_text())['interfaces']
  assert 'getElementsByTagName' in profile['DOM/Document'] and 'Navigator navigator' in profile['HTML/Window']
  for name in ('Document.cpp','Window.cpp','Navigator.cpp','HTMLCollection.cpp'):
   assert (STAGE/'generated/LibWeb/Bindings'/name).is_file()
  for name in ('NavigatorIntrinsic.cpp','CollectionIntrinsic.cpp'):assert (STAGE/name).is_file()
  print('Reusing bindings generated for verified Navigator profile')
 else:
  from tag_bindings import main as generate_tags
  generate_tags()
 # The full image profile's native picture/source element classes rely on
 # these upstream helpers; keep their small dependencies in this link too.
 element_factory=(STAGE/'source/Libraries/LibWeb/DOM/ElementFactory.cpp').read_text()
 start='ErrorOr<FixedArray<FlyString>> valid_local_names_for_given_html_element_interface(StringView html_element_interface_name)'
 assert element_factory.count(start)==1
 position=element_factory.index(start);brace=element_factory.index('{',position);depth=0;end=None
 for offset in range(brace,len(element_factory)):
  if element_factory[offset]=='{':depth+=1
  elif element_factory[offset]=='}':
   depth-=1
   if depth==0:end=offset+1;break
 assert end is not None
 helper=element_factory[position:end]
 helper='#include <LibWeb/DOM/ElementFactory.h>\n#include <LibWeb/HTML/TagNames.h>\nnamespace Web::DOM {\n'+helper+'\n}\n'
 (STAGE/'NativeElementInterfaceNames.cpp').write_text(helper)
 window=(BASE/'Window.cpp').read_text()
 old='GC::Ref<Navigator> Window::navigator()\n{\nprintf("WINDOW|DENY|unprovided-window-service\\n");VERIFY_NOT_REACHED();\n}'
 new='GC::Ref<Navigator> Window::navigator()\n{\n    auto& realm=this->realm();\n    if(!m_navigator)m_navigator=realm.create<Navigator>(realm);\n    return GC::Ref{*m_navigator};\n}'
 assert window.count(old)==1
 (STAGE/'NavigatorWindow.cpp').write_text(window.replace(old,new))
 navigator=(STAGE/'source/Libraries/LibWeb/HTML/Navigator.cpp').read_text()
 assert navigator.count('    NavigatorGamepadPartial::check_for_connected_gamepads();')==1
 assert navigator.count('    NavigatorGamepadPartial::visit_edges(visitor);')==1
 navigator=navigator.replace('    NavigatorGamepadPartial::check_for_connected_gamepads();','').replace('    NavigatorGamepadPartial::visit_edges(visitor);','')
 (STAGE/'Navigator.cpp').write_text(navigator)
 navigator_id=(STAGE/'source/Libraries/LibWeb/HTML/NavigatorID.cpp').read_text()
 assert navigator_id.count('#include <LibWeb/Loader/UserAgent.h>')==1
 (STAGE/'NavigatorID.cpp').write_text(navigator_id.replace('#include <LibWeb/Loader/UserAgent.h>',''))
 extras=[]
 for name,source in (
  ('FetchCoreMIME',ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/Fetch/Infrastructure/HTTP/MIME.cpp'),
  ('FetchHTTPHeader',ROOT/'build/ladybird-native-sites/source/Libraries/LibHTTP/Header.cpp'),
  ('NativeCustomElementInvalidator',ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/CSS/Invalidation/CustomElementInvalidator.cpp'),
  ('NativeElementInterfaceNames',STAGE/'NativeElementInterfaceNames.cpp')):
  cmd=json.loads((BASE/'HTMLParser.command.json').read_text())
  cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'))
  cmd[cmd.index('-c')+1]=str(source)
  cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
  (STAGE/(name+'.command.json')).write_text(json.dumps(cmd,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
  extras.append(str(STAGE/(name+'.o')))
 for name,source in (
  ('tag_binding_HTMLPictureElement',STAGE/'generated/LibWeb/Bindings/HTMLPictureElement.cpp'),
  ('tag_binding_HTMLSourceElement',STAGE/'generated/LibWeb/Bindings/HTMLSourceElement.cpp'),
  ('tag_HTMLPictureElementIntrinsic',STAGE/'HTMLPictureElementIntrinsic.cpp'),
  ('tag_HTMLSourceElementIntrinsic',STAGE/'HTMLSourceElementIntrinsic.cpp'),
  ('NativeHTMLPictureElement',STAGE/'source/Libraries/LibWeb/HTML/HTMLPictureElement.cpp'),
  ('NativeHTMLSourceElement',ROOT/'build/ladybird-native-images/profile/HTMLSourceElement.cpp')):
  recipe=BASE/'binding_Location.command.json' if name.startswith('tag_binding_') or name.startswith('tag_HTML') else BASE/'HTMLParser.command.json'
  cmd=json.loads(recipe.read_text())
  if name.startswith('tag_'):cmd[1:1]=['-I',str(STAGE/'generated'),'-I',str(STAGE)]
  cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'))
  cmd[cmd.index('-c')+1]=str(source)
  cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
  (STAGE/(name+'.command.json')).write_text(json.dumps(cmd,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
  extras.append(str(STAGE/(name+'.o')))
 for name,source in (
  ('tag_binding_Document',STAGE/'generated/LibWeb/Bindings/Document.cpp'),
  ('tag_binding_Element',STAGE/'generated/LibWeb/Bindings/Element.cpp'),
  ('tag_binding_DOMTokenList',STAGE/'generated/LibWeb/Bindings/DOMTokenList.cpp'),
  ('tag_binding_Location',STAGE/'generated/LibWeb/Bindings/Location.cpp'),
  ('tag_binding_Window',STAGE/'generated/LibWeb/Bindings/Window.cpp'),
  ('tag_binding_Navigator',STAGE/'generated/LibWeb/Bindings/Navigator.cpp'),
  ('tag_NavigatorWindow',STAGE/'NavigatorWindow.cpp'),
  ('tag_Navigator',STAGE/'Navigator.cpp'),
  ('tag_NavigatorID',STAGE/'NavigatorID.cpp'),
  ('tag_GlobalPrivacyControl',STAGE/'source/Libraries/LibWeb/GPC/GlobalPrivacyControl.cpp'),
  ('tag_NavigatorIntrinsic',STAGE/'NavigatorIntrinsic.cpp'),
  ('tag_binding_HTMLCollection',STAGE/'generated/LibWeb/Bindings/HTMLCollection.cpp'),
  ('tag_HTMLCollection',STAGE/'source/Libraries/LibWeb/DOM/HTMLCollection.cpp'),
  ('tag_CollectionIntrinsic',STAGE/'CollectionIntrinsic.cpp'),
  ('tag_DOMTokenListIntrinsic',STAGE/'DOMTokenListIntrinsic.cpp')):
  recipe='Window' if name=='tag_NavigatorWindow' else ('binding_Location' if name.startswith('tag_binding_') or name in ('tag_CollectionIntrinsic','tag_NavigatorIntrinsic') else 'HTMLParser')
  cmd=json.loads((BASE/(recipe+'.command.json')).read_text())
  cmd[1:1]=['-I',str(STAGE/'generated'),'-I',str(STAGE)]
  cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'))
  cmd[cmd.index('-c')+1]=str(source)
  cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
  (STAGE/(name+'.command.json')).write_text(json.dumps(cmd,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
  if name=='tag_binding_Document':resource_replacements[str(sites/'binding_Document.o')]=str(STAGE/(name+'.o'))
  elif name=='tag_binding_Element':resource_replacements[str(sites/'binding_Element.o')]=str(STAGE/(name+'.o'))
  elif name=='tag_binding_Location':resource_replacements[str(BASE/'binding_Location.o')]=str(STAGE/(name+'.o'))
  elif name=='tag_binding_Window':resource_replacements[str(BASE/'binding_Window.o')]=str(STAGE/(name+'.o'))
  elif name=='tag_NavigatorWindow':resource_replacements[str(BASE/'Window.o')]=str(STAGE/(name+'.o'))
  else:extras.append(str(STAGE/(name+'.o')))
 link=replace_native_event_handler(json.loads((BASE/'link-command.json').read_text()),ROOT)
 old=str(BASE/'HTTPS.o');assert link.count(old)==1
 replacements={old:str(STAGE/'HTTPS.o'),str(BASE/'painter.o'):str(STAGE/'painter.o'),**resource_replacements}
 assert all(link.count(key)==1 for key in replacements)
 link=[replacements.get(arg,arg) for arg in link]
 link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
 # The inherited fragments link predates native-sites' upstream source
 # profile. Restore the small set of upstream support translation units that
 # the current native painter/resource objects reference but that the older
 # manifest omitted.
 layout=ROOT/'build/ladybird-native-layout'
 support_objects=[]
 for source in missing_upstream_support_sources(layout/'port'):
  source=Path(source)
  if not source.is_file():raise FileNotFoundError(f'missing upstream support source: {source}')
  name='profile_'+source.stem
  cmd=json.loads((BASE/'HTMLParser.command.json').read_text())
  cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'))
  cmd[cmd.index('-c')+1]=str(source)
  cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
  (STAGE/(name+'.command.json')).write_text(json.dumps(cmd,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
  support_objects.append(str(STAGE/(name+'.o')))
 link+=support_objects
 link+=strip_duplicate_picture_source_intrinsics(link,extras)
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as out:subprocess.run(link,check=True,stdout=out,stderr=subprocess.STDOUT)
 print('PASS successor frontend strict link')
if __name__=='__main__':main()
