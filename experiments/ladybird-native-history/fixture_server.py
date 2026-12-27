# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import PARENT
spec=importlib.util.spec_from_file_location('history_fixture_parent',PARENT/'fixture_server.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
prepare=parent.prepare
inherited_routes=parent.routes
def routes(port=443,cors_port=443):
 content=inherited_routes(port,cors_port)
 content['/history-api.html']=('text/html',b'''<!doctype html><html><body><h1>UPSTREAM HISTORY API</h1><p id="status">Testing History API.</p><script>
const status=document.getElementById('status');
const initialLength=history.length;
function check(name,ok,detail){__httpsCheck(name,ok,detail);if(!ok)throw new Error(name+': '+detail);}
try{
 check('history-api-present',typeof History==='function'&&history instanceof History&&typeof history.pushState==='function'&&typeof history.replaceState==='function',typeof History);
 history.pushState({step:1},'','#one');
 check('history-push-one',location.hash==='#one'&&history.state.step===1&&history.length===initialLength+1,String([location.hash,history.state.step,history.length]));
 // Push and replace are synchronous at the script-visible API. Let the
 // implementation's serialized session-history task drain between distinct
 // operations so this fixture can isolate state restoration from queue races.
 setTimeout(()=>{
  history.pushState({step:2},'','#two');
  check('history-push-two',location.hash==='#two'&&history.state.step===2&&history.length===initialLength+2,String([location.hash,history.state.step,history.length]));
  setTimeout(()=>{
   history.replaceState({step:2,replaced:true},'','#two');
   check('history-replace-state',history.state.step===2&&history.state.replaced===true&&history.length===initialLength+2,String([history.state.step,history.state.replaced,history.length]));
   window.addEventListener('popstate',function onBack(event){
    let backOk=location.hash==='#one'&&history.state&&history.state.step===1&&event.state&&event.state.step===1;
    check('history-popstate-back',backOk,String([location.hash,history.state&&history.state.step,event.state&&event.state.step]));
    window.addEventListener('popstate',function onForward(forwardEvent){
     let ok=location.hash==='#two'&&history.state&&history.state.step===2&&history.state.replaced===true&&forwardEvent.state&&forwardEvent.state.replaced===true;
     check('history-popstate-forward',ok,String([location.hash,history.state&&history.state.step,history.state&&history.state.replaced]));
     status.textContent=ok?'UPSTREAM HISTORY API PASSED':'History API failed';
     __httpsCheck('history-api-complete',ok);
    },{once:true});
    history.forward();
   },{once:true});
   setTimeout(()=>history.back(),50);
  },50);
 },50);
}catch(error){__httpsCheck('history-api-exception',false,error.name+': '+error.message);throw error;}
</script></body></html>''')
 css=b'#history-tail{height:1400px} #focus-gap{height:650px} #focus-gap-two{height:650px} input,button{display:block;width:240px;height:32px}'
 content['/style.css']=('text/css',content['/style.css'][1]+css)
 for page in ('a','b','c'):
  next_page={'a':'b','b':'c','c':'a'}[page]
  body=(f"<html><head><link rel='stylesheet' href='/style.css'><title>History {page}</title></head><body><h1>History {page}</h1><input id='name' value='Ada'><p><a href='/history-{next_page}.html'>Next page</a></p><div id='history-tail'></div><p>History bottom {page}: <a href='/history-{next_page}.html'>Next from bottom</a></p><script>document.getElementById('name').addEventListener('input',e=>__httpsCheck('history-typed',true,e.target.value));__httpsCheck('history-{page}',true);</script></body></html>").encode()
  content['/history-'+page+'.html']=('text/html',body)
 content['/history-manual.html']=('text/html',b'''<!doctype html><html><head><link rel="stylesheet" href="/style.css"></head><body><h1>Manual History Scroll</h1><div id="history-tail"></div><p id="result">Checking scroll restoration.</p><script>history.scrollRestoration='manual';let ok=history.scrollRestoration==='manual';document.getElementById('result').textContent=ok?'Manual restoration selected':'Manual restoration failed';__httpsCheck('history-scroll-restoration-manual',ok,history.scrollRestoration);</script></body></html>''')
 content['/history-delayed.html']=('text/html',content['/history-a.html'][1].replace(b"href='/style.css'",b"href='/slow.css'").replace(b'History a',b'History delayed'))
 # This page deliberately exceeds the native hit-test link quota. It gives
 # the navigation history test a deterministic page-level rendering error;
 # inline SVG is accepted as a safe document and is not an error fixture.
 content['/too-many-links.html']=('text/html',('<html><body><h1>Bounded link error</h1>'+''.join(f'<a href="/history-a.html">link {i}</a>' for i in range(129))+'</body></html>').encode())
 content['/focus.html']=('text/html',b"<html><head><link rel='stylesheet' href='/style.css'></head><body><input id='start' value='one'><button id='first' type='button'>First duplicate</button><div id='focus-gap'></div><input id='plain' value='Ada'><input disabled value='disabled'><div id='focus-gap-two'></div><button id='last' type='button'>Last duplicate</button><script>let f=document.getElementById('plain'),last=document.getElementById('last');f.removeAttribute('id');document.getElementById('first').id='duplicate';last.id='duplicate';f.addEventListener('input',e=>__httpsCheck('offscreen-typed',true,e.target.value));last.addEventListener('click',()=>__httpsCheck('offscreen-click',true));__httpsCheck('focus-ready',true);</script></body></html>")
 content['/focus-single.html']=('text/html',b"<html><head><link rel='stylesheet' href='/style.css'></head><body><div id='history-tail'></div><input id='only' value='Ada'><script>let f=document.getElementById('only');f.removeAttribute('id');f.addEventListener('focus',()=>__httpsCheck('single-focus',true));f.addEventListener('input',e=>__httpsCheck('single-typed',true,e.target.value));__httpsCheck('single-ready',true);</script></body></html>")
 return content
parent.routes=routes
serving=parent.serving
