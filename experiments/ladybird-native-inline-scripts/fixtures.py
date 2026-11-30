# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,json
from prepare import GLOBALS_SOURCE
spec=importlib.util.spec_from_file_location('inline_scripts_globals_pages',GLOBALS_SOURCE/'fixtures.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
CORE=r'''
__fixtureCaptureScriptRecord(0);
var inlineRuns=0,inlineErrors=0,inlineLoads=0;
function inlineNamedTimer(){__httpsCheck('inline-named-timer',document.currentScript===null&&__fixtureScriptRecord(false,0));__httpsCheck('inline-timer-done',true)}
function inlineNamedClick(){__httpsCheck('inline-named-click',document.currentScript===null&&__fixtureScriptRecord(false,0));document.getElementById('status').textContent='Real inline scripts and callbacks passed';__httpsCheck('inline-click-done',true)}
window.addEventListener('error',function(e){e.preventDefault();inlineErrors++;__httpsCheck('inline-error-event',e.type==='error'&&e.cancelable&&e.message.includes('nested expected')&&document.currentScript.id==='throwing'&&__fixtureScriptRecord(true,0))});
(function(){
 let entry=document.currentScript;
 __httpsCheck('inline-parser-current',entry===document.getElementById('entry'));
 __httpsCheck('inline-parser-record',__fixtureScriptRecord(true,0));
 let child=document.createElement('script');child.id='nested';child.addEventListener('load',()=>inlineLoads++);
 child.textContent="__fixtureCaptureScriptRecord(1);inlineRuns++;__httpsCheck('inline-nested-current',document.currentScript===document.getElementById('nested'));__httpsCheck('inline-nested-record',__fixtureScriptRecord(true,1));__httpsCheck('inline-records-distinct',__fixtureScriptRecordsDiffer(0,1));";
 document.documentElement.appendChild(child);
 __httpsCheck('inline-dynamic-once',inlineRuns===1);
 __httpsCheck('inline-nested-restore',document.currentScript===entry&&__fixtureScriptRecord(true,0));
 child.textContent="__httpsCheck('inline-reexecuted',false)";document.documentElement.removeChild(child);document.documentElement.appendChild(child);
 __httpsCheck('inline-reinsert-once',inlineRuns===1);
 let late=document.createElement('script');late.id='late';document.documentElement.appendChild(late);
 late.textContent="__fixtureCaptureScriptRecord(2);inlineRuns++;__httpsCheck('inline-empty-later',document.currentScript===document.getElementById('late')&&__fixtureScriptRecord(true,2));";
 __httpsCheck('inline-empty-once',inlineRuns===2);
 let bad=document.createElement('script');bad.id='throwing';bad.textContent="throw new Error('nested expected')";document.documentElement.appendChild(bad);
 __httpsCheck('inline-error-restores',inlineErrors===1&&document.currentScript===entry&&__fixtureScriptRecord(true,0));
 setTimeout(inlineNamedTimer,20);
 Promise.resolve().then(()=>{__httpsCheck('inline-promise-record',document.currentScript===null&&__fixtureScriptRecord(false,0));__httpsCheck('inline-promise-done',true)});
 setTimeout(()=>__httpsCheck('inline-no-load',inlineLoads===0),25);
 document.getElementById('probe').addEventListener('click',inlineNamedClick);
 __httpsCheck('inline-ready',true);
})();
'''
def html(scripts,head=''):
 return ('text/html',('<html><head><title>Real inline scripts</title>'+head+'</head><body><button id="probe" type="button">Test native inline callbacks</button><p id="status">Native inline lifecycle</p>'+scripts+'</body></html>').encode())
def add(content):
 content=parent.add(content)
 # Intentional legacy failures now emit real Window ErrorEvents. Only these
 # two negative fixtures cancel them; unexpected unhandled errors still fail.
 for name,syntax,thrower,message in (('/script-error.html',b'<script>this is invalid',b'<script>throw new Error', 'ordinary page error'),('/globals-errors.html',b'<script>let = ;',b'<script>function expectedThrow','expected inline failure')):
  mime,body=content[name];assert body.count(b'<head>')==1 and body.count(syntax)==1 and body.count(thrower)==1
  body=body.replace(syntax,syntax.replace(b'<script>',b'<script id="legacy-syntax">')).replace(thrower,thrower.replace(b'<script>',b'<script id="legacy-throw">'))
  handler=('<script id="legacy-filter">window.addEventListener("error",e=>{let s=document.currentScript;if(s&&((s.id==="legacy-syntax"&&e.error instanceof SyntaxError)||(s.id==="legacy-throw"&&e.message==='+json.dumps(message)+'))){e.preventDefault();__httpsCheck("inline-legacy-error-handled",true)}});</script>').encode()
  content[name]=(mime,body.replace(b'<head>',b'<head>'+handler))
 content['/inline-scripts.html']=html('<script id="entry">'+CORE+'</script><script id="tagged" async defer>__fixtureCaptureScriptRecord(3);__httpsCheck("inline-tagged-immediate",document.currentScript===document.getElementById("tagged")&&__fixtureScriptRecord(true,3));</script>')
 content['/inline-inert.html']=html(r'''<script type="application/json">globalThis.inlineDataRan=true</script><script nomodule>globalThis.inlineNomoduleRan=true</script><script id="observer">
__httpsCheck('inline-inert-types',typeof inlineDataRan==='undefined'&&typeof inlineNomoduleRan==='undefined');
setTimeout(()=>{__httpsCheck('inline-inert-cleared',document.currentScript===null);__httpsCheck('inline-inert-done',true)},20);
</script>''')
 for size in (16384,16385):
  prefix="__httpsCheck('inline-byte-boundary',true);";source=prefix+' '*(size-len(prefix));assert len(source.encode())==size
  content['/inline-bytes-'+str(size)+'.html']=html('<script>let s=document.createElement("script");s.textContent='+json.dumps(prefix)+"+' '.repeat("+str(size-len(prefix))+');document.documentElement.appendChild(s);</script>')
 content['/inline-utf8-over.html']=html("<script>let s=document.createElement('script');s.textContent='/*'+'é'.repeat(8191)+'*/';document.documentElement.appendChild(s);</script>")
 for count in (15,16):
  content['/inline-count-'+str(count)+'.html']=html("<script>globalThis.inlineCount=0;for(let i=0;i<"+str(count)+";i++){let s=document.createElement('script');s.textContent='inlineCount++';document.documentElement.appendChild(s)}__httpsCheck('inline-count-boundary',inlineCount===15);</script>")
 content['/inline-recursive.html']=html("<script>function moreInline(){let s=document.createElement('script');s.textContent='moreInline()';document.documentElement.appendChild(s)}moreInline();</script>")
 content['/inline-external.html']=html('<script id="inline-owner">__fixtureCaptureScriptRecord(0);var inlineShared=7;function inlineFromExternal(current){__httpsCheck("inline-cross-record-call",__fixtureScriptRecord(current,0));return inlineShared}__httpsCheck("inline-before-external",document.currentScript.id==="inline-owner"&&__fixtureScriptRecord(true,0));</script>','<script id="external-owner" defer src="/inline-external.js"></script>')
 content['/inline-external.js']=('text/javascript',r'''__fixtureCaptureScriptRecord(1);function externalNamedTimer(){__httpsCheck('inline-external-named-timer',document.currentScript===null&&__fixtureScriptRecord(false,1)&&inlineFromExternal(false)===7);__httpsCheck('inline-external-done',true)}function externalNamedClick(){__httpsCheck('inline-external-named-click',document.currentScript===null&&__fixtureScriptRecord(false,1)&&inlineFromExternal(false)===7);__httpsCheck('inline-external-click-done',true)}__httpsCheck('inline-external-current',document.currentScript.id==='external-owner'&&__fixtureScriptRecord(true,1)&&__fixtureScriptRecordsDiffer(0,1)&&inlineFromExternal(true)===7);setTimeout(externalNamedTimer,20);document.getElementById('probe').addEventListener('click',externalNamedClick);'''.encode())
 content['/inline-navigate.html']=html(r'''<script>document.getElementById('probe').addEventListener('click',()=>{let s=document.createElement('script');s.id='navigate-error';s.textContent="throw new Error('native navigation test')";document.documentElement.appendChild(s);__httpsCheck('inline-navigation-callback-finished',true)});__httpsCheck('inline-navigation-ready',true);</script>''')
 for exhausted in (False,True):
  pre="for(let i=0;i<15;i++){let q=document.createElement('script');q.textContent='0;';document.documentElement.appendChild(q)}" if exhausted else ''
  source=pre+"let large=document.createElement('script');for(let i=0;i<300;i++)large.appendChild(document.createTextNode(' '.repeat(64)));document.documentElement.appendChild(large);"
  content['/inline-review-bounds'+('-exhausted' if exhausted else '')+'.html']=html('<script>'+source+'</script>')
 scripts=''.join('<script>globalThis.reviewParserCount=(globalThis.reviewParserCount||0)+1;'+("__httpsCheck('inline-review-parser16-ran',reviewParserCount===16);" if i==15 else '')+'</script>' for i in range(16))
 content['/inline-review-parser16.html']=html(scripts+'<div style="width:100px;height:50px;background-color:#af31c0">Following content reached</div>')
 content['/inline-review-parser17.html']=html(scripts+'<script>__httpsCheck("inline-seventeenth-ran",false);</script>')
 content['/inline-review-mixed.html']=html(scripts+'<script type="application/json">{"inert":true}</script><script nomodule>__fixtureStale()</script><script defer src="/inline-review-mixed.js"></script>')
 content['/inline-review-mixed.js']=('text/javascript',b"__httpsCheck('inline-review-mixed-quotas',reviewParserCount===16)")
 content['/inline-review-unicode-nodes.html']=html(r'''<script>let s=document.createElement('script');s.appendChild(document.createTextNode("globalThis.splitSource='\uD83D"));s.appendChild(document.createTextNode("\uDE00';__httpsCheck('inline-review-cross-node-unicode',splitSource==='\uD83D\uDE00');"));document.documentElement.appendChild(s);let t=document.createElement('script'),span=document.createElement('span');span.textContent='__fixtureStale()';t.appendChild(span);t.appendChild(document.createTextNode("__httpsCheck('inline-review-direct-text-only',true)"));document.documentElement.appendChild(t);</script>''')
 content['/inline-review-identity.html']=html(r'''<script id="record-a">__fixtureCaptureScriptRecord(0);let s=document.createElement('script');s.id='record-b';s.textContent="__fixtureCaptureScriptRecord(1);__httpsCheck('inline-review-distinct-records',__fixtureScriptRecordsDiffer(0,1));__httpsCheck('inline-review-reject-other-record',!__fixtureScriptRecord(true,0));";document.documentElement.appendChild(s);__httpsCheck('inline-review-return-record',__fixtureScriptRecord(true,0));</script>''')
 mime,body=content['/globals-errors.html'];content['/inline-review-filter.html']=(mime,body.replace(b'</body>',b'''<script>window.addEventListener('error',e=>{if(e.message==='inline unrelated'){__httpsCheck('inline-review-unexpected-not-canceled',!e.defaultPrevented);e.preventDefault()}});throw new Error('inline unrelated');</script></body>'''))
 content['/inline-review-parse-nav.html']=html('<script id="navigate-error">throw new Error("parser navigation expected");</script><p>OLD PARSER TAIL MUST NOT RUN</p><script>__fixtureStale();</script>')
 return content
