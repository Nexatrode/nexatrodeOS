# SPDX-License-Identifier: BSD-2-Clause
CORE_PAGE=b'''<!doctype html><html><head><title>Native blocking scripts</title></head><body>
<h1>Parser-blocking classic scripts</h1><p id="status">Waiting for external script</p>
<script>globalThis.blockingOrder=['prefix'];</script>
<script id="blocker" src="/blocking-core.js"></script>
<p id="tail">The parser reached the following content.</p>
<script>
__httpsCheck('blocking-core-order',globalThis.blockingValue===41&&blockingOrder.join(',')==='prefix,external');
document.getElementById('status').textContent='Blocking script and following content checked';
__httpsCheck('blocking-core-done',true);
</script></body></html>'''
CORE_JS=b'''__httpsCheck('blocking-before-tail',document.getElementById('tail')===null);
__httpsCheck('blocking-current-script',document.currentScript.id==='blocker');
globalThis.blockingValue=41;blockingOrder.push('external');'''

def page(body):
 return ('<!doctype html><html><head><title>Native blocking lifecycle</title></head><body><h1>Native blocking lifecycle</h1>'+body+'</body></html>').encode()

UI=r'''<button id="alive" type="button">Test responsive input</button><p id="status">Parser is waiting</p>
<script id="prefix">globalThis.blockingOrder=['prefix'];globalThis.blockingClicks=0;__fixtureCaptureScriptRecord(0);
document.getElementById('alive').addEventListener('click',function(){blockingClicks++;__httpsCheck('blocking-ui-click',document.getElementById('tail')===null&&__fixtureScriptRecord(false,0));document.getElementById('status').textContent='Input worked while the parser waited';});</script>'''

ORDER_PAGE=page(UI+r'''<script>window.addEventListener('DOMContentLoaded',function(){blockingOrder.push('dcl');__httpsCheck('blocking-dcl',document.readyState==='interactive')});window.addEventListener('load',function(){blockingOrder.push('load');__httpsCheck('blocking-order-all',blockingOrder.join(',')==='prefix,a,micro,mid,b,tail,dcl,load');__httpsCheck('blocking-order-done',true)});</script>
<script id="blocker" src="/blocking-order-a.js"></script>
<script id="middle">__httpsCheck('blocking-middle',blockingOrder.join(',')==='prefix,a,micro');blockingOrder.push('mid');</script>
<script id="second" src="/blocking-order-b.js"></script>
<p id="tail">Following DOM arrived after both blockers.</p><style>#patch{display:block;width:100px;height:40px;background-color:#39a85a}</style><div id="patch">EOF styles</div>
<script>blockingOrder.push('tail');document.getElementById('status').textContent='Ordered blocking scripts and EOF styling passed';</script>''')
ORDER_A=r'''__fixtureCaptureScriptRecord(1);__httpsCheck('blocking-a',document.currentScript.id==='blocker'&&document.getElementById('tail')===null&&__fixtureScriptRecord(true,1));blockingOrder.push('a');
Promise.resolve().then(function(){blockingOrder.push('micro');__httpsCheck('blocking-micro',document.currentScript===null&&document.getElementById('middle')===null&&__fixtureScriptRecord(false,1));});
function blockingTimer(){__httpsCheck('blocking-named-timer',document.currentScript===null&&__fixtureScriptRecord(false,1))}setTimeout(blockingTimer,20);'''.encode()
ORDER_B=b"__httpsCheck('blocking-b',blockingOrder.join(',')==='prefix,a,micro,mid'&&document.getElementById('tail')===null&&document.currentScript.id==='second');blockingOrder.push('b');"
STYLE_PAGE=page(UI+r'''<link rel="stylesheet" href="/blocking-style.css"><script id="style-wait">__httpsCheck('blocking-style-ready',document.styleSheets.length===1&&document.getElementById('tail')===null);document.getElementById('status').textContent='Inline classic waited for its stylesheet';</script><p id="tail">Stylesheet wait completed.</p><script>__httpsCheck('blocking-style-done',true)</script>''')
HEAD_PAGE=b'''<!doctype html><html><head><title>Head blocker</title><script id="head-wait" src="/blocking-head.js"></script></head><body><h1>Head parser wait completed</h1><p id="tail">Body parsed afterward</p><script>__httpsCheck('blocking-head-done',globalThis.headReady===1)</script></body></html>'''
STOP_PAGE=page(UI+r'''<script id="stop-wait" src="/blocking-stop.js"></script><p id="tail">Stopped tail must not appear.</p><script>__httpsCheck('blocking-stop-tail-executed',false)</script>''')
NAV_PAGE=page(UI+r'''<script id="nav-wait" src="/blocking-navigation.js"></script><p id="tail">Old navigation tail must not appear.</p><script>__httpsCheck('blocking-navigation-tail-executed',false)</script>''')
ERROR_PAGE=page(r'''<p id="status">Testing failed blocking resources</p><script>globalThis.blockingResourceErrors=0;globalThis.blockingRuntimeErrors=0;
window.addEventListener('error',function(e){if(e.message==='blocking expected'){e.preventDefault();blockingRuntimeErrors++;}else if(e.target&&(e.target.id==='bad-mime'||e.target.id==='missing-script'))blockingResourceErrors++;},true);
window.addEventListener('load',function(){__httpsCheck('blocking-errors-done',blockingResourceErrors===2&&blockingRuntimeErrors===1&&globalThis.blockingGood===1);document.getElementById('status').textContent='Failed blocking resources resumed safely';});</script>
<script id="bad-mime" src="/blocking-bad-mime.js"></script><script id="missing-script" src="/blocking-missing.js"></script><script src="/blocking-throw.js"></script><script src="/blocking-good.js"></script><p id="tail">Failure recovery reached the tail.</p>''')
REENTRANT_PAGE=page('<script id="navigate-error" src="/blocking-reentrant.js"></script><p>OLD TAIL</p><script>__fixtureStale()</script>')

def extend(content):
 content['/blocking-core.html']=('text/html',CORE_PAGE)
 content['/blocking-core.js']=('text/javascript',CORE_JS)
 for path,body in (('order',ORDER_PAGE),('style',STYLE_PAGE),('head',HEAD_PAGE),('stop',STOP_PAGE),('navigation',NAV_PAGE),('errors',ERROR_PAGE),('reentrant',REENTRANT_PAGE)):
  content['/blocking-'+path+'.html']=('text/html',body)
 for path,body in {
  'order-a':ORDER_A,'order-b':ORDER_B,
  'head':b"__httpsCheck('blocking-head-before-body',document.getElementById('tail')===null&&document.currentScript.id==='head-wait');globalThis.headReady=1;",
  'stop':b"__httpsCheck('blocking-stop-script-executed',false);",
  'navigation':b"__httpsCheck('blocking-navigation-script-executed',false);",
  'throw':b"throw new Error('blocking expected');",
  'good':b'globalThis.blockingGood=1;',
  'reentrant':b"throw new Error('parser navigation expected');",
  'quota':b"__httpsCheck('blocking-quota-ran',true);",
 }.items():content['/blocking-'+path+'.js']=('text/javascript',body)
 content['/blocking-style.css']=('text/css',b'h1{color:#208050}')
 content['/blocking-bad-mime.js']=('text/plain',b'not javascript')
 content['/blocking-node-quota.html']=('text/html',b'<html><body>'+b'<p>prefix</p>'*200+b'<script src="/blocking-quota.js"></script>'+b'<p>suffix</p>'*280+b'<script>__httpsCheck("blocking-quota-tail-executed",false)</script></body></html>')
 # Attribute NULs are replaced by U+FFFD (three UTF-8 bytes). Body text
 # NULs are instead ignored by the HTML tree builder and cannot test this cap.
 content['/blocking-byte-quota.html']=('text/html',b'<html><body><p title="'+b'\0'*10000+b'">Prefix</p><script src="/blocking-quota.js"></script><p title="'+b'\0'*13000+b'">Suffix</p><script>__httpsCheck("blocking-quota-tail-executed",false)</script></body></html>')
 return content

def add(content):
 import importlib.util
 from pathlib import Path
 path=Path(__file__).resolve().parent.parent/'ladybird-native-parser/fixtures.py'
 spec=importlib.util.spec_from_file_location('blocking_parser_fixtures',path)
 parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
 from gates import Content
 return Content(extend(parent.add(content)))
