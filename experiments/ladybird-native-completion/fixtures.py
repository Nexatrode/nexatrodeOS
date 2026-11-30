# SPDX-License-Identifier: BSD-2-Clause
CORE_PAGE=b'''<!doctype html><html><head><title>Native page completion</title></head><body>
<h1>Native document completion</h1><p id="status">Waiting for page events</p>
<script>
globalThis.completionOrder=['parse'];globalThis.completionShown=false;
document.addEventListener('readystatechange',function(){completionOrder.push(document.readyState)});
document.addEventListener('DOMContentLoaded',function(){completionOrder.push('dcl');__httpsCheck('completion-dcl',document.readyState==='interactive')});
window.addEventListener('pageshow',function(e){
 completionOrder.push('pageshow');completionShown=true;
 __httpsCheck('completion-event-identity',typeof PageTransitionEvent==='function'&&e instanceof PageTransitionEvent&&e.persisted===false&&e.isTrusted&&e.bubbles&&e.cancelable);
 __httpsCheck('completion-order',completionOrder.join(',')==='parse,tail-micro,interactive,dcl,complete,load,pageshow');
});
window.addEventListener('load',function(){
 completionOrder.push('load');__httpsCheck('completion-load',document.readyState==='complete');
 setTimeout(function(){__httpsCheck('completion-pageshow-observed',completionShown);
 var s=__completionState();__httpsCheck('completion-state',s.loaded&&s.showing&&!s.parser&&!s.pending);
 __httpsCheck('completion-timing',s.interactive>0&&s.interactive<=s.dclStart&&s.dclStart<=s.dclEnd&&s.dclEnd<=s.complete&&s.complete<=s.loadStart&&s.loadStart<=s.loadEnd);
 var p=new PageTransitionEvent('pageshow',{persisted:true});__httpsCheck('completion-constructor',p instanceof PageTransitionEvent&&p.persisted&&!p.isTrusted&&!p.bubbles&&!p.cancelable);
 __httpsCheck('completion-clock',Number.isFinite(Date.now()),String(Date.now()));
 document.getElementById('status').textContent=completionShown?'Native pageshow and completion passed':'Native pageshow is missing';
 __httpsCheck('completion-probe-done',true);},50);
});
queueMicrotask(function(){completionOrder.push('tail-micro')});
</script><p>Real queued events and lifecycle state.</p></body></html>'''

DCL_IMAGE_PAGE=b'''<!doctype html><html><head><title>Completion resource race</title></head><body>
<h1>Resources created by page events</h1><button id="alive" type="button">Test responsive input</button><p id="status">Waiting for image completion</p>
<script>
globalThis.completionImage=null;globalThis.completionLoads=0;
document.getElementById('alive').addEventListener('click',function(){__httpsCheck('completion-ui-click',document.readyState==='interactive')});
document.addEventListener('DOMContentLoaded',function(){
 completionImage=document.createElement('img');completionImage.src='/completion-dcl.png';document.documentElement.appendChild(completionImage);
 __httpsCheck('completion-dcl-image-created',true);
});
window.addEventListener('load',function(){completionLoads++;
 __httpsCheck('completion-load-after-image',completionImage.complete&&completionImage.naturalWidth===96&&completionLoads===1);
 document.getElementById('status').textContent='Load waited for the DCL image';
});
window.addEventListener('pageshow',function(){__httpsCheck('completion-dcl-image-done',completionLoads===1)});
</script></body></html>'''

WAIT_PAGE=b'''<!doctype html><html><head><title>Native completion phases</title></head><body>
<h1>Styles, scripts and images</h1><button id="alive" type="button">Test responsive input</button><p id="status">Waiting for completion phases</p>
<script>
globalThis.phaseOrder=['prefix'];
document.getElementById('alive').addEventListener('click',function(){__httpsCheck('completion-ui-click',document.readyState==='interactive')});
document.addEventListener('readystatechange',function(){phaseOrder.push(document.readyState);if(document.readyState==='interactive')__httpsCheck('completion-phases-interactive',true)});
document.addEventListener('DOMContentLoaded',function(){phaseOrder.push('dcl');__httpsCheck('completion-phases-dcl',true);Promise.resolve().then(function(){phaseOrder.push('dclmicro')})});
window.addEventListener('load',function(){phaseOrder.push('load');__httpsCheck('completion-phases-loaded',document.getElementById('photo').complete&&document.getElementById('photo').naturalWidth===96)});
window.addEventListener('pageshow',function(){phaseOrder.push('pageshow');
 __httpsCheck('completion-phases-order',phaseOrder.join(',')==='prefix,interactive,defer,defermicro,dcl,dclmicro,async,asyncmicro,image,complete,load,pageshow',phaseOrder.join(','));
 document.getElementById('status').textContent='All upstream completion phases passed';__httpsCheck('completion-phases-done',true);
});
</script><link rel="stylesheet" href="/completion-wait.css"><script id="deferred" defer src="/completion-defer.js"></script><script id="asap" async src="/completion-async.js"></script><img id="photo" src="/completion-wait.jpg"></body></html>'''
DEFER_JS=b'''__httpsCheck('completion-deferred-ready',document.readyState==='interactive'&&document.styleSheets.length===1&&document.currentScript.id==='deferred');phaseOrder.push('defer');Promise.resolve().then(function(){phaseOrder.push('defermicro')});'''
ASYNC_JS=b'''__httpsCheck('completion-async-ready',document.readyState==='interactive'&&document.currentScript.id==='asap');phaseOrder.push('async');Promise.resolve().then(function(){phaseOrder.push('asyncmicro')});document.getElementById('photo').addEventListener('load',function(){phaseOrder.push('image')});'''

STOP_PAGE=b'''<!doctype html><html><head><title>Stop native completion</title></head><body>
<h1>Stop a pending page</h1><button id="alive" type="button">Test responsive input</button><p id="status">Waiting for Stop</p>
<script>
globalThis.stopDcl=0;globalThis.stopLoads=0;globalThis.stopShows=0;
document.getElementById('alive').addEventListener('click',function(){__httpsCheck('completion-ui-click',true)});
document.addEventListener('DOMContentLoaded',function(){stopDcl++;__httpsCheck('completion-stop-dcl',stopDcl===1)});
window.addEventListener('load',function(){stopLoads++;__httpsCheck('completion-stop-load',stopDcl===1&&stopLoads===1)});
window.addEventListener('pageshow',function(){stopShows++;__httpsCheck('completion-stop-show',stopShows===1);document.getElementById('status').textContent='Stopped page completed once';setTimeout(function(){var s=__completionState();__httpsCheck('completion-stop-state',s.loaded&&!s.parser&&!s.pending&&stopDcl===1&&stopLoads===1&&stopShows===1);document.getElementById('status').textContent='Stopped page recovered and ready';__httpsCheck('completion-stop-done',true)},30)});
</script><img id="photo" src="/completion-stop.png"></body></html>'''

PHASES=('interactive','defer','dcl','complete','load','pageshow','defer-micro','dcl-micro')
def callback_page(phase,action):
 assert phase in PHASES and action in ('stop','navigate')
 script=r'''
globalThis.callbackTarget='TARGET';globalThis.callbackAction='ACTION';globalThis.callbackActed=false;globalThis.callbackDcl=0;globalThis.callbackLoads=0;globalThis.callbackShows=0;
function completionStep(name){
 if((name==='defer'&&callbackTarget==='defer-micro')||(name==='dcl'&&callbackTarget==='dcl-micro')){Promise.resolve().then(function(){completionStep(callbackTarget)});return}
 if(callbackActed&&callbackAction==='navigate'){__httpsCheck('completion-old-event',false);return}
 if(name===callbackTarget&&!callbackActed){callbackActed=true;
  __httpsCheck('completion-callback-trigger',true);setTimeout(__fixtureStale,60000);
  if(callbackAction==='navigate')queueMicrotask(__fixtureStale);
  __completionAction(callbackAction);__httpsCheck('completion-callback-returned',true);
 }
}
document.addEventListener('readystatechange',function(){completionStep(document.readyState)});
document.addEventListener('DOMContentLoaded',function(){callbackDcl++;__httpsCheck('completion-callback-dcl-once',callbackDcl===1);completionStep('dcl')});
window.addEventListener('load',function(){callbackLoads++;__httpsCheck('completion-callback-load-once',callbackLoads===1);completionStep('load')});
window.addEventListener('pageshow',function(){callbackShows++;__httpsCheck('completion-callback-show-once',callbackShows===1);completionStep('pageshow');
 if(callbackAction==='stop')setTimeout(function(){var s=__completionState();__httpsCheck('completion-callback-stop-state',callbackActed&&callbackDcl===1&&callbackLoads===1&&callbackShows===1&&s.loaded&&!s.parser&&!s.pending);document.getElementById('status').textContent='Stop in TARGET completed once';__httpsCheck('completion-callback-done',true)},30);
});
'''.replace('TARGET',phase).replace('ACTION',action)
 return ('<!doctype html><html><head><title>Native callback lifecycle</title></head><body><h1>Native completion callback</h1><p id="status">Testing '+action+' in '+phase+'</p><script>'+script+'</script><script defer src="/completion-callback.js"></script></body></html>').encode()

def ordered_page(kind):
 assert kind in ('body','load','error')
 script=r'''
globalThis.orderedDcl=0;globalThis.orderedLoads=0;
document.addEventListener('DOMContentLoaded',function(){orderedDcl++;
 var s=document.createElement('script');s.async=false;s.setAttribute('id','ordered');s.setAttribute('src','/completion-ordered-KIND.js');
 s.addEventListener('load',function(){__httpsCheck('completion-ordered-element-load',true);if('KIND'==='load')__completionAction('stop')});
 s.addEventListener('error',function(){__httpsCheck('completion-ordered-element-error',true);if('KIND'==='error')__completionAction('stop')});
 document.documentElement.appendChild(s);__httpsCheck('completion-ordered-created',true);
});
window.addEventListener('load',function(){orderedLoads++;__httpsCheck('completion-ordered-window-load',orderedDcl===1&&orderedLoads===1)});
window.addEventListener('pageshow',function(){setTimeout(function(){var s=__completionState();__httpsCheck('completion-ordered-state',orderedDcl===1&&orderedLoads===1&&s.loaded&&!s.parser&&!s.pending);document.getElementById('status').textContent='Ordered KIND Stop recovered';__httpsCheck('completion-ordered-done',true)},30)});
'''.replace('KIND',kind)
 return ('<!doctype html><html><head><title>Ordered classic Stop</title></head><body><h1>Ordered classic Stop</h1><p id="status">Testing '+kind+'</p><script>'+script+'</script></body></html>').encode()

def extend(content):
 content['/no-completion-authority.html']=('text/html',b"<!doctype html><html><body><h1>Ordinary page authority</h1><p>Fixture controls are not exposed here.</p><script>__httpsCheck('completion-authority-absent',typeof __completionAction==='undefined'&&typeof __completionState==='undefined')</script></body></html>")
 content['/completion-core.html']=('text/html',CORE_PAGE)
 content['/completion-dcl-image.html']=('text/html',DCL_IMAGE_PAGE)
 content['/completion-dcl.png']=content['/photo.png']
 content['/completion-phases.html']=('text/html',WAIT_PAGE)
 content['/completion-wait.css']=('text/css',b'h1{color:#208050}')
 content['/completion-defer.js']=('text/javascript',DEFER_JS)
 content['/completion-async.js']=('text/javascript',ASYNC_JS)
 content['/completion-wait.jpg']=content['/photo.jpg']
 content['/completion-stop.html']=('text/html',STOP_PAGE)
 content['/completion-stop.png']=content['/photo.png']
 long_page=STOP_PAGE.replace(b'<img id="photo"',b'<p>Offline native history and restored scrolling.</p>'*45+b'<img id="photo"')
 content['/completion-long.html']=('text/html',long_page)
 content['/completion-long-b.html']=('text/html',long_page.replace(b'/completion-stop.png',b'/completion-forward.png'))
 content['/completion-forward.png']=content['/photo.png']
 content['/completion-callback.js']=('text/javascript',b"if(callbackTarget==='defer'||callbackTarget==='defer-micro')completionStep('defer');")
 for action in ('stop','navigate'):
  for phase in PHASES:content['/completion-'+action+'-'+phase+'.html']=('text/html',callback_page(phase,action))
 for kind in ('body','load','error'):
  content['/completion-ordered-'+kind+'.html']=('text/html',ordered_page(kind))
  content['/completion-ordered-'+kind+'.js']=('text/plain' if kind=='error' else 'text/javascript',b"__httpsCheck('completion-ordered-body-entered',true);"+(b"__completionAction('stop');" if kind=='body' else b'')+b"__httpsCheck('completion-ordered-body-returned',true);")
 return content

def add(content):
 import importlib.util
 from prepare import BLOCKING_SOURCE
 spec=importlib.util.spec_from_file_location('completion_blocking_fixtures',BLOCKING_SOURCE/'fixtures.py')
 parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
 from gates import Content
 return Content(extend(parent.add(content)))
