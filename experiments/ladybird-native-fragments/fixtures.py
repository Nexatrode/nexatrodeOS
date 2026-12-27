# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import COMPLETION_SOURCE
spec=importlib.util.spec_from_file_location('fragments_completion_fixtures',COMPLETION_SOURCE/'fixtures.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
PHASES=parent.PHASES
SCRIPT=r"""
globalThis.fragmentEvents=[];globalThis.fragmentLoads=0;globalThis.fragmentDcl=0;globalThis.historyEvents=[];
globalThis.fragmentRoot=document.documentElement;globalThis.fragmentMarker={kept:true};globalThis.fragmentPhase='';
document.getElementById('preserve').value='kept value';
document.addEventListener('DOMContentLoaded',()=>{fragmentDcl++;__httpsCheck('fragment-dcl-once',fragmentDcl===1)});
window.addEventListener('load',()=>{fragmentLoads++;__httpsCheck('fragment-load-once',fragmentLoads===1)});
window.addEventListener('hashchange',function(e){
 __httpsCheck('fragment-event',e instanceof HashChangeEvent&&e.isTrusted&&!e.bubbles&&!e.cancelable&&typeof e.oldURL==='string'&&typeof e.newURL==='string'&&e.oldURL!==e.newURL,e.oldURL+' -> '+e.newURL);
 __httpsCheck('fragment-state-preserved',fragmentRoot===document.documentElement&&fragmentMarker.kept&&document.getElementById('preserve').value==='kept value'&&fragmentLoads<=1&&fragmentDcl<=1);
 fragmentEvents.push(e.newURL);historyEvents.push('hashchange:'+location.hash);document.getElementById('status').textContent='Current section '+location.hash;
 if(history.state&&history.state.tag==='replaced')__httpsCheck('history-hash-order',historyEvents.slice(-2).join('|')==='popstate:replaced|hashchange:#state-replaced',historyEvents.slice(-2).join('|'));
 if(history.state&&history.state.tag==='second')__httpsCheck('history-hash-order',historyEvents.slice(-2).join('|')==='popstate:second|hashchange:#state-two',historyEvents.slice(-2).join('|'));
 __httpsCheck('fragment-change',true,location.hash);
 if(fragmentPhase==='capacity'&&e.newURL.endsWith('#capacity-35'))__httpsCheck('fragment-capacity-done',fragmentEvents.length===fragmentCapacityExpected);
 if(fragmentPhase==='reentrant'&&e.newURL.endsWith('#one')){location.hash='two';__httpsCheck('fragment-reentrant-returned',location.hash==='#two')}
});
window.addEventListener('popstate',function(e){
 __httpsCheck('history-popstate-event',e instanceof PopStateEvent&&e.isTrusted&&!e.bubbles&&!e.cancelable&&(e.state===null||typeof e.state.tag==='string'),String(e.state&&e.state.tag));
 let tag=e.state===null?'null':e.state.tag;historyEvents.push('popstate:'+tag);
 if(tag==='replaced')__httpsCheck('history-popstate-order',historyEvents[historyEvents.length-1]==='popstate:replaced'&&history.state.tag==='replaced');
 if(tag==='second')__httpsCheck('history-popstate-order',historyEvents[historyEvents.length-1]==='popstate:second'&&history.state.tag==='second');
});
function fragmentSet(value){var n=fragmentEvents.length;location.hash=value;__httpsCheck('fragment-sync',fragmentEvents.length===n&&document.URL===location.href);Promise.resolve().then(()=>__httpsCheck('fragment-microtask-before-event',fragmentEvents.length===n));}
for(let name of ['two','empty','top','missing','unicode'])document.getElementById('hash-'+name).addEventListener('click',()=>{fragmentPhase=name;fragmentSet({two:'two',empty:'',top:'top',missing:'absent',unicode:'café'}[name]);});
document.getElementById('hash-same').addEventListener('click',()=>{let n=fragmentEvents.length;location.hash=location.hash;setTimeout(()=>__httpsCheck('fragment-same-noop',fragmentEvents.length===n),50)});
document.getElementById('hash-bounds').addEventListener('click',()=>{let before=location.href,n=fragmentEvents.length,caught=false;try{location.hash='x'.repeat(2048)}catch(e){caught=e.name==='NotSupportedError'}__httpsCheck('fragment-bounds',caught&&location.href===before&&document.URL===before&&fragmentEvents.length===n)});
document.getElementById('hash-reentrant').addEventListener('click',()=>{fragmentPhase='reentrant';fragmentSet('one')});
document.getElementById('history-push').addEventListener('click',()=>{historyEvents.length=fragmentEvents.length=0;let before=history.length;let state={tag:'first',nested:{value:7}};history.pushState(state,'','#state-one');state.nested.value=9;let cloneOk=history.state.tag==='first'&&history.state.nested.value===7;history.replaceState(undefined,'','#state-undefined');let undefinedOk=history.state===undefined;history.replaceState(state,'','#state-one');let details={length:history.length,before,cloneOk,nested:history.state.nested.value,hash:location.hash,url:document.URL,href:location.href,historyEvents:historyEvents.length,fragmentEvents:fragmentEvents.length};__httpsCheck('history-undefined-state',undefinedOk&&history.state.tag==='first');__httpsCheck('history-push-state',history.length===Math.min(before+1,32)&&cloneOk&&history.state.nested.value===9&&location.hash==='#state-one'&&document.URL===location.href&&historyEvents.length===0&&fragmentEvents.length===0,JSON.stringify(details))});
document.getElementById('history-replace').addEventListener('click',()=>{let before=history.length;history.replaceState({tag:'replaced'},'','#state-replaced');__httpsCheck('history-replace-state',history.length===before&&history.state.tag==='replaced'&&location.hash==='#state-replaced'&&historyEvents.length===0&&fragmentEvents.length===0)});
document.getElementById('history-push-two').addEventListener('click',()=>{history.pushState({tag:'second'},'','#state-two');__httpsCheck('history-push-two-state',history.state.tag==='second'&&location.hash==='#state-two'&&historyEvents.length===0&&fragmentEvents.length===0)});
document.getElementById('history-reject').addEventListener('click',()=>{let before=history.length,url=location.href,tag=history.state&&history.state.tag,caught=[];for(let action of [()=>history.pushState({tag:'bad'},'','https://example.invalid/'),()=>history.pushState(()=>{},'',''),()=>history.pushState({tag:'long'},'','#'+'x'.repeat(2048))]){try{action()}catch(e){caught.push(e.name)}}__httpsCheck('history-reject-atomic',caught.includes('SecurityError')&&caught.includes('DataCloneError')&&caught.includes('NotSupportedError')&&history.length===before&&location.href===url&&(history.state&&history.state.tag)===tag)});
__httpsCheck('history-initial-state',typeof history==='object'&&history.length>=1&&history.state===null&&typeof PopStateEvent==='function');
__httpsCheck('fragment-location',typeof location==='object'&&location===window.location&&location.href===document.URL);
let testEvent=new HashChangeEvent('hashchange',{oldURL:'old',newURL:'new'});__httpsCheck('fragment-constructor',testEvent instanceof HashChangeEvent&&!testEvent.isTrusted&&testEvent.oldURL==='old'&&testEvent.newURL==='new');
__httpsCheck('fragment-ready',true);
"""
BUTTONS=''.join('<button type="button" id="hash-'+n+'">'+n+'</button>' for n in ('two','same','empty','top','missing','unicode','bounds','reentrant'))+''.join('<button type="button" id="history-'+n+'">history '+n+'</button>' for n in ('push','replace','push-two','reject'))
PAGE=('<!doctype html><html><head><title>Native fragments</title><style>h1,h2,p,div,button,input{display:block} .gap{height:650px} #hidden{display:none} h2:target{background-color:#00aa99}</style></head><body><h1>Native same-page navigation</h1><p id="status">Ready for fragments</p><p><a id="fragment-link-one" href="#one">First section</a></p><p><a id="fragment-link-two" href="#two">Second section</a></p><input id="preserve" value="initial">'+BUTTONS+'<div class="gap"></div><h2 id="one">First section</h2><p>Document state stays alive.</p><div class="gap"></div><h2 id="two">Second section</h2><p>Back and Forward preserve scroll.</p><div class="gap"></div><h2 id="café">Unicode section</h2><p id="hidden">Hidden target</p><div class="gap"></div><script>'+SCRIPT+'</script></body></html>').encode()
def add(content):
 from gates import Content
 content=parent.add(content)
 content['/fragments-core.html']=('text/html',PAGE)
 for name,extra,handler in (
  ('hidden','hash-hidden',"document.getElementById('hash-hidden').addEventListener('click',()=>{fragmentPhase='hidden';fragmentSet('hidden')});"),
  ('mutate','hash-mutate',"document.getElementById('hash-mutate').addEventListener('click',()=>{fragmentPhase='mutate';document.getElementById('one').id='retired-one';let next=document.createElement('h2');next.id='one';next.textContent='Moved target';document.documentElement.appendChild(next);fragmentSet('one')});"),
  ('capacity','hash-capacity',"document.getElementById('hash-capacity').addEventListener('click',()=>{fragmentPhase='capacity';globalThis.fragmentCapacityExpected=fragmentEvents.length+36;for(let i=0;i<36;i++)location.hash='capacity-'+i});"),
 ):
  page=PAGE.replace(b'<input id="preserve"',('<button type="button" id="'+extra+'">'+name+'</button><input id="preserve"').encode())
  page=page.replace(b'</script>',handler.encode()+b'</script>')
  content['/fragments-'+name+'.html']=('text/html',page)
 content['/fragments-other.html']=('text/html',PAGE.replace(b'Native same-page navigation',b'Another document'))
 content['/fragments-delay.html']=('text/html',PAGE.replace(b'</head>',b'<link rel="stylesheet" href="/fragments-delay.css"></head>').replace(b'<div class="gap"></div>',b'<img id="delayed" src="/fragments-delay.png"><div class="gap"></div>',1))
 retire=PAGE.replace(b'<input id="preserve"',b'<button type="button" id="hash-retire">Retire queued fragments</button><input id="preserve"')
 retire=retire.replace(b'</script>',b"document.getElementById('hash-retire').addEventListener('click',()=>{location.hash='one';location.hash='two'});window.addEventListener('hashchange',()=>{queueMicrotask(__fixtureStale);setTimeout(__fixtureStale,60000);__completionAction('navigate');__httpsCheck('fragment-retire-returned',true)});</script>")
 content['/completion-fragments-retire.html']=('text/html',retire)
 content['/fragments-delay.css']=('text/css',b'.gap{height:850px}')
 content['/fragments-delay.png']=content['/photo.png']
 from fragment_review_fixtures import add as review_add
 return Content(review_add(content))
