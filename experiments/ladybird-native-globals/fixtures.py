# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import SELECTION_SOURCE
spec=importlib.util.spec_from_file_location('globals_selection_pages',SELECTION_SOURCE/'fixtures.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
FRESH = "__httpsCheck('globals-fresh',typeof gv==='undefined'&&typeof gl==='undefined'&&typeof gc==='undefined'&&typeof gf==='undefined'&&typeof globalThis.visited==='undefined');"
INLINE = r'''
var gv=13;let gl=17;const gc=19;globalThis.visited=true;
function gf(){return gv+gl+gc}
function realmGlobal(){return globalThis}
function readVar(){return gv}
function readLet(){return gl}
function readConst(){return gc}
function writeGlobals(){gv+=1;gl+=2;return gv+gl+gc}
var ga=()=>gv+gl+gc;
function nested(){return ()=>gv+gl+gc}
'''
CHECKS = r'''
(function(){
 let check=(label,fn,expected=49)=>{try{__httpsCheck('globals-'+label,fn()===expected)}catch(e){__httpsCheck('globals-'+label,false,e.message)}};
 check('direct',()=>gv+gl+gc);check('named-now',()=>gf());check('arrow-now',()=>ga());check('nested-now',()=>nested()());
 __httpsCheck('globals-named-realm',realmGlobal()===globalThis);
 for(let [label,fn,expected] of [['var',readVar,13],['let',readLet,17],['const',readConst,19]])check('named-'+label,fn,expected);
 __httpsCheck('globals-window-var',window.gv===13);
 __httpsCheck('globals-window-lexical',typeof window.gl==='undefined'&&typeof window.gc==='undefined');
 check('named-write',()=>writeGlobals(),52);check('write-shared',()=>gv+gl+gc,52);
 __httpsCheck('globals-write-window',window.gv===14);
 setTimeout(()=>{check('named-timer',()=>gf(),52);check('arrow-timer',()=>ga(),52);__httpsCheck('globals-timer-done',true)},20);
 Promise.resolve().then(()=>{check('named-promise',()=>gf(),52);check('arrow-promise',()=>ga(),52);__httpsCheck('globals-promise-done',true)});
 document.getElementById('probe').addEventListener('click',()=>{check('named-click',()=>gf(),52);check('arrow-click',()=>ga(),52);check('nested-click',()=>nested()(),52);document.getElementById('status').textContent='Native globals and callbacks passed';setTimeout(()=>__httpsCheck('globals-stale',false),60000);__httpsCheck('globals-click-done',true)});
 __httpsCheck('globals-ready',true);
})();
'''
def html(head,body):return ('text/html',('<html><head><title>Native page globals</title>'+head+'</head><body><button id="probe" type="button">Test globals</button><p id="status">Waiting</p>'+body+'</body></html>').encode())
def add(content):
 content=parent.add(content)
 content['/globals-inline.html']=html('', '<script>'+FRESH+'</script><script>'+INLINE+'</script><script>'+CHECKS+'</script>')
 content['/globals-mixed.html']=html('<script defer src="/globals-external.js"></script>',r'''<script>
var sharedVar=23;let sharedLet=29;
function inlineRead(){return sharedVar+sharedLet}
function inlineRealm(){return globalThis}
</script>''')
 content['/globals-external.js']=('text/javascript',r'''
const externalConst=31;
function externalRead(){return inlineRead()+externalConst}
function externalWrite(){sharedVar=37;sharedLet=41}
(function(){
 try{__httpsCheck('globals-mixed-inline',inlineRead()===52);__httpsCheck('globals-mixed-external',externalRead()===83);__httpsCheck('globals-mixed-realm',inlineRealm()===globalThis);externalWrite();__httpsCheck('globals-mixed-write',inlineRead()===78&&externalRead()===109&&window.sharedVar===37&&typeof window.sharedLet==='undefined')}catch(e){__httpsCheck('globals-mixed-exception',false,e.message)}
 setTimeout(()=>{try{__httpsCheck('globals-mixed-timer',externalRead()===109)}catch(e){__httpsCheck('globals-mixed-timer',false,e.message)}__httpsCheck('globals-mixed-done',true)},20);
})();'''.encode())
 content['/globals-errors.html']=html('',r'''<script>let = ;</script><script>function expectedThrow(){throw new Error('expected inline failure')}expectedThrow();</script><script>
const afterError=43;function readAfterError(){return afterError}function realmAfterError(){return globalThis}
(function(){try{__httpsCheck('globals-error-recovery',readAfterError()===43&&realmAfterError()===globalThis)}catch(e){__httpsCheck('globals-error-recovery',false,e.message)}document.getElementById('status').textContent='Script error recovery passed';__httpsCheck('globals-errors-done',true)})();
</script>''')
 return content
