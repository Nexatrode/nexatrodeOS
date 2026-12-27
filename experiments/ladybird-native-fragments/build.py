# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,validate_base
import fingerprint
from history_profile import emit as history_profile
from traversable_history_profile import emit as traversable_history_profile
WEB_BUILD=ROOT/'experiments/ladybird-native-web/build.py'
WEB_SPEC=importlib.util.spec_from_file_location('fragments_native_web_build',WEB_BUILD)
web_build=importlib.util.module_from_spec(WEB_SPEC);WEB_SPEC.loader.exec_module(web_build)
def main():
 m=validate_base();window=ROOT/'build/ladybird-native-window';sites=ROOT/'build/ladybird-native-sites'
 tool_manifest=ROOT/'build/ladybird-native-vm/build.json'
 compiler,linker=web_build.resolve_build_tools(tool_manifest)
 recorded_version=json.loads(tool_manifest.read_text()).get('compiler_version')
 actual_version=subprocess.check_output([str(compiler),'--version'],text=True).splitlines()[0]
 if recorded_version and recorded_version not in actual_version:raise RuntimeError(f'Pinned compiler mismatch: expected {recorded_version!r}, got {actual_version!r}')
 history_source=STAGE/'source/Libraries/LibWeb/HTML/History.cpp'
 (STAGE/'History.cpp').write_text(history_profile(history_source,STAGE))
 traversable_source=STAGE/'source/Libraries/LibWeb/HTML/TraversableNavigable.cpp'
 traversable_viewport=ROOT/'build/ladybird-native-layout/profile/TraversableNavigable.cpp'
 (STAGE/'TraversableNavigable.cpp').write_text(traversable_history_profile(traversable_source,traversable_viewport))
 generic=BASE/'HTMLParser.command.json';binding=sites/'binding_HTMLScriptElement.command.json'
 def inherited(name,recipe,source):
  command=json.loads(recipe.read_text());return name,recipe,source,command[command.index('-o')+1]
 jobs=[inherited(name,BASE/(name+'.command.json'),STAGE/(name+'.cpp')) for name in ('HTMLParser','Document','Scripts','painter')]
 # The current native-sites profile replaces Window's broad host services with
 # WindowHost.cpp and does not compile upstream Window.cpp. Fragment/history
 # needs the real Window::location/history accessors, so compile the adapted
 # implementation with the same pinned include/ABI flags and add it as one
 # profile object. WindowHost remains in the link for the bounded host hooks.
 jobs += [('Window',BASE/'WindowHost.command.json',STAGE/'Window.cpp',str(sites/'UpstreamWindowAnimationFrames.o'))]
 jobs += [('binding_Window',binding,STAGE/'generated/LibWeb/Bindings/Window.cpp',str(sites/'binding_Window.o'))]
 jobs += [('SelectorEngine',generic,STAGE/'SelectorEngine.cpp',str(ROOT/'build/ladybird-native-layout/objects/profile_SelectorEngine.cpp.o'))]
 # The current shell exposes a deliberately bounded native traversal adapter;
 # fragment/history operations are routed through that adapter directly.
 # Linking all upstream TraversableNavigable definitions here would collide
 # with the existing native viewport factory and focused-area service.
 jobs += [('Location',generic,STAGE/'Location.cpp',None),('binding_Location',binding,STAGE/'generated/LibWeb/Bindings/Location.cpp',None),('History',generic,STAGE/'History.cpp',str(sites/'HistoryImplementation.o')),('binding_History',binding,STAGE/'generated/LibWeb/Bindings/History.cpp',str(sites/'binding_History.o')),('HashChangeEvent',generic,sites/'source/Libraries/LibWeb/HTML/HashChangeEvent.cpp',str(sites/'HashChangeEventImplementation.o')),('binding_HashChangeEvent',binding,STAGE/'generated/LibWeb/Bindings/HashChangeEvent.cpp',str(sites/'binding_HashChangeEvent.o')),('PopStateEvent',generic,sites/'source/Libraries/LibWeb/HTML/PopStateEvent.cpp',str(sites/'PopStateEventImplementation.o')),('binding_PopStateEvent',binding,STAGE/'generated/LibWeb/Bindings/PopStateEvent.cpp',str(sites/'binding_PopStateEvent.o')),('FragmentIntrinsic',binding,STAGE/'FragmentIntrinsic.cpp',str(sites/'NavigationIntrinsics.o'))]
 # Reuse the current sites toolchain recipe; older selection/input stages may
 # have been pruned and are not part of this profile's declared dependency.
 jobs += [('HTTPS',BASE/'HTTPS.command.json',STAGE/'HTTPS.cpp',str(sites/'HTTPS.o')),('Anchor',generic,STAGE/'Anchor.cpp',str(sites/'NativeAnchor.o'))]
 profiles=[HERE/n for n in ('prepare.py','build.py','bindings.py','location_profile.py','frontend_profile.py','fragment_profile_fixes.py','history.h','history_profile.py','traversable_history_profile.py','adapt.py','adapt_profile_test.py','window_history_profile_test.py','history_upstream_profile_test.py','traversable_history_profile_test.py','prepare_syntax_test.py','fixture_control_bound_test.py')]+[WEB_BUILD]
 subprocess.run(['python3',str(HERE/'fixture_control_bound_test.py')],check=True,cwd=HERE)
 before=fingerprint.begin(HERE,STAGE,[BASE/'build.json',tool_manifest,*profiles,*[p for n,r,p,o in jobs],*STAGE.joinpath('LibWeb').rglob('*.h')])
 outputs=[];deps=[];replacements={};extra=[]
 for name,recipe,source,replaced in jobs:
  old=json.loads(recipe.read_text());flags=[];index=1
  while index<old.index('-c'):
   option=old[index];index+=1
   if option=='-MD':continue
   if option=='-MF':index+=1;continue
   flags.append(option)
  flags=[str(STAGE/'LibWeb/DOM/Document.h') if p.endswith('/LibWeb/DOM/Document.h') else p for p in flags]
  target=STAGE/(name+'.o')
  args=[str(compiler),'-I',str(STAGE/'generated'),'-I',str(STAGE),'-I',str(HERE),'-I',str(ROOT/'experiments/ladybird-native-window/support'),*flags,*(['-DNATIVE_FRAGMENTS_TEST_INPUT_ACK'] if name=='painter' else []),'-MD','-MF',str(STAGE/(name+'.d')),'-c',str(source),'-o',str(target)]
  command=STAGE/(name+'.command.json');command.write_text(json.dumps(args,indent=2)+'\n')
  with (STAGE/(name+'.log')).open('w') as f:process=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
  assert process.returncode==0,(STAGE/(name+'.log')).read_text()[-7500:]
  outputs.extend((target,command));deps+=fingerprint.dependencies(STAGE/(name+'.d'))
  if replaced:replacements[replaced]=str(target)
  else:extra.append(str(target))
 link=json.loads((BASE/'link-command.json').read_text());link[0]=str(linker);assert all(link.count(p)==1 for p in replacements)
 link=[replacements.get(p,p) for p in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf');link+=extra
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as f:process=subprocess.run(link,stdout=f,stderr=subprocess.STDOUT)
 assert process.returncode==0,(STAGE/'link.log').read_text()[-12000:]
 outputs.extend((STAGE/'libweb_probe.elf',STAGE/'link-command.json'))
 # Build the same fragment/history profile into the application ELFs that the
 # mobile and desktop composition steps already consume. Keep the probe link
 # above for the exhaustive disposable browser harness.
 for platform in ('desktop','mobile'):
  painter_command=json.loads((STAGE/'painter.command.json').read_text())
  painter_command=[arg for arg in painter_command if arg!='-DNATIVE_FRAGMENTS_TEST_INPUT_ACK']
  painter_command.insert(1,'-DLADYBIRD_'+platform.upper()+'_WINDOW')
  painter_command[painter_command.index('-o')+1]=str(STAGE/(platform+'_painter.o'))
  painter_command[painter_command.index('-MF')+1]=str(STAGE/(platform+'_painter.d'))
  with (STAGE/(platform+'_painter.command.json')).open('w') as f:f.write(json.dumps(painter_command,indent=2)+'\n')
  with (STAGE/(platform+'_painter.log')).open('w') as f:process=subprocess.run(painter_command,stdout=f,stderr=subprocess.STDOUT)
  assert process.returncode==0,(STAGE/(platform+'_painter.log')).read_text()[-7500:]
  deps+=fingerprint.dependencies(STAGE/(platform+'_painter.d'))
  outputs.extend((STAGE/(platform+'_painter.o'),STAGE/(platform+'_painter.d'),STAGE/(platform+'_painter.command.json')))
  app=json.loads((BASE/(platform+'-link-command.json')).read_text());app[0]=str(linker)
  replaced=[]
  for original,compiled in replacements.items():
   count=app.count(original)
   if count:replaced.append(original);app=[compiled if value==original else value for value in app]
  app_painter=sites/(platform+'_painter.o')
  assert app.count(str(app_painter))==1
  app=[str(STAGE/(platform+'_painter.o')) if value==str(app_painter) else value for value in app]
  replaced.append(str(app_painter))
  required=(str(sites/'HTMLParser.o'),str(sites/'Document.o'),str(sites/'Scripts.o'),str(app_painter),str(sites/'UpstreamWindowAnimationFrames.o'),str(sites/'binding_Window.o'),str(sites/'HTTPS.o'))
  assert all(path in replaced for path in required),(platform,'missing application object replacements',set(required)-set(replaced))
  app[app.index('-o')+1]=str(STAGE/('ladybird_'+platform+'.elf'));app+=extra
  command=STAGE/(platform+'-link-command.json');command.write_text(json.dumps(app,indent=2)+'\n')
  with (STAGE/(platform+'-link.log')).open('w') as f:process=subprocess.run(app,stdout=f,stderr=subprocess.STDOUT)
  assert process.returncode==0,(STAGE/(platform+'-link.log')).read_text()[-12000:]
  outputs.extend((STAGE/('ladybird_'+platform+'.elf'),command))
 fingerprint.finish(HERE,STAGE,before,deps,outputs)
 print('PASS strict native fragment probe plus desktop and mobile Ladybird application links')
if __name__=='__main__':main()
