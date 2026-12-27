# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,json,shutil,re

def location_api_profile():
 return '''[LegacyUnforgeable] stringifier attribute USVString href;
[LegacyUnforgeable] readonly attribute USVString origin;
[LegacyUnforgeable] attribute USVString protocol;
[LegacyUnforgeable] attribute USVString host;
[LegacyUnforgeable] attribute USVString hostname;
[LegacyUnforgeable] attribute USVString port;
[LegacyUnforgeable] attribute USVString pathname;
[LegacyUnforgeable] attribute USVString search;
[LegacyUnforgeable] attribute USVString hash;
[LegacyUnforgeable] undefined assign(USVString url);
[LegacyUnforgeable] undefined replace(USVString url);
[LegacyUnforgeable] undefined reload();'''

def emit(root,base,stage):
 source=root/'build/ladybird-native-sites/source'
 if not (stage/'source').exists():(stage/'source').symlink_to(source,target_is_directory=True)
 generated=root/'build/ladybird-native-selection/generated'
 if not (stage/'generated').exists():shutil.copytree(generated,stage/'generated')
 spec=importlib.util.spec_from_file_location('fragment_idl_generator',root/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 g.STAGE=stage;g.PROFILES=json.loads((root/'build/ladybird-native-selection/binding-profile.json').read_text())['interfaces']
 g.PROFILES['HTML/Window']+='\n[LegacyUnforgeable] readonly attribute Location location;\nreadonly attribute History history;'
 g.PROFILES['HTML/Location']=location_api_profile()
 g.main()
 text=(stage/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text();bodies=[]
 for name in ('Location','HashChangeEvent','PopStateEvent','History'):
  found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1,name;bodies.append(found[0])
 (stage/'FragmentIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/Location.h>\n#include <LibWeb/Bindings/HashChangeEvent.h>\n#include <LibWeb/Bindings/PopStateEvent.h>\n#include <LibWeb/Bindings/History.h>\n#include <LibWeb/Bindings/Event.h>\nnamespace Web::Bindings {\n'+'\n'.join(bodies)+'\n}\n')
