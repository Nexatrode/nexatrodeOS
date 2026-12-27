# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,json,shutil,re
def emit(root,base,stage):
 source=root/'build/ladybird-native-sites/source'
 if not (stage/'source').exists():(stage/'source').symlink_to(source,target_is_directory=True)
 generated=root/'build/ladybird-native-sites/generated'
 if not (stage/'generated').exists():shutil.copytree(generated,stage/'generated')
 spec=importlib.util.spec_from_file_location('fragment_idl_generator',root/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 g.STAGE=stage;g.PROFILES=json.loads((root/'build/ladybird-native-sites/binding-profile.json').read_text())['interfaces']
 window_profile=g.PROFILES['HTML/Window']
 if 'attribute Location location;' not in window_profile:
  window_profile+='\n[LegacyUnforgeable] readonly attribute Location location;'
 # The current shared native-sites profile already generates upstream
 # Window.history. Only add it when composing against an older parent build.
 if 'attribute History history;' not in window_profile:
  window_profile+='\nreadonly attribute History history;'
 g.PROFILES['HTML/Window']=window_profile
 g.PROFILES['HTML/Location']='[LegacyUnforgeable] readonly attribute USVString href; [LegacyUnforgeable] attribute USVString hash;'
 g.main()
 text=(stage/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text();bodies=[]
 for name in ('Location','HashChangeEvent','PopStateEvent','History'):
  found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(found)==1,name;bodies.append(found[0])
 (stage/'FragmentIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/Location.h>\n#include <LibWeb/Bindings/HashChangeEvent.h>\n#include <LibWeb/Bindings/PopStateEvent.h>\n#include <LibWeb/Bindings/History.h>\n#include <LibWeb/Bindings/Event.h>\nnamespace Web::Bindings {\n'+'\n'.join(bodies)+'\n}\n')
