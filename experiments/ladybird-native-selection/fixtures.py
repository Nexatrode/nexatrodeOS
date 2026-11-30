# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import CONTROLS_SOURCE
spec=importlib.util.spec_from_file_location('selection_controls_pages',CONTROLS_SOURCE/'fixtures.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
def add(content):
 content=parent.add(content)
 # Old focus fixtures asserted append-only editing. State their intended end
 # range explicitly, so those tests still measure focus/reveal independently.
 # New selection fixtures below receive no such listener.
 for name in ('/focus.html','/focus-single.html'):
  mime,body=content[name];extra=b"<script>document.addEventListener('focusin',e=>{if(typeof e.target.setSelectionRange==='function'){let n=e.target.value.length;e.target.setSelectionRange(n,n)}})</script>"
  assert body.count(b'</body>')==1;content[name]=(mime,body.replace(b'</body>',extra+b'</body>'))

 def page(script):return ('text/html',('<html><head><title>Native selection</title></head><body><form id="selection-form"><input id="selection-field" value="reset"><p id="selection-status">Selection test</p></form><script>'+script+'</script></body></html>').encode())
 content['/selection-api.html']=page(r'''
let f=document.getElementById('selection-field');
let present=typeof f.setSelectionRange==='function' && typeof f.setRangeText==='function' && typeof f.select==='function' && typeof f.selectionStart==='number';
__httpsCheck('selection-api-present',present);
if(present){
 let selects=0,changes=0,inputs=0;
 f.addEventListener('select',e=>{selects++;__httpsCheck('selection-select-target',e.target===f&&e.bubbles)});
 f.addEventListener('selectionchange',e=>{changes++;__httpsCheck('selection-change-target',e.target===f&&e.bubbles&&!e.cancelable)});
 f.addEventListener('input',()=>inputs++);
 function check(label,value){__httpsCheck('selection-'+label,value)}
 f.value='abcdef';check('value-collapses-end',f.selectionStart===6&&f.selectionEnd===6&&f.selectionDirection==='none');
 f.setSelectionRange(1,4,'backward');check('backward',f.selectionStart===1&&f.selectionEnd===4&&f.selectionDirection==='backward');
 f.selectionStart=5;check('start-adjusts-end',f.selectionStart===5&&f.selectionEnd===5);
 f.selectionEnd=2;check('end-adjusts-start',f.selectionStart===2&&f.selectionEnd===2);
 f.selectionStart=null;f.selectionEnd=null;check('nullable',f.selectionStart===0&&f.selectionEnd===0);
 f.setSelectionRange(99,100,'invalid');check('clamp-direction',f.selectionStart===6&&f.selectionEnd===6&&f.selectionDirection==='none');
 f.setSelectionRange(4,2,'forward');check('reversed',f.selectionStart===2&&f.selectionEnd===2);
 f.select();check('select-all',f.selectionStart===0&&f.selectionEnd===6);
 f.setSelectionRange(1,3,'backward');f.setRangeText('XY');check('replace-selected',f.value==='aXYdef'&&f.selectionStart===1&&f.selectionEnd===3);
 let modes=['select','start','end','preserve'],ranges=[[1,2],[1,1],[2,2],[3,5]];
 for(let i=0;i<modes.length;i++){
  f.value='abcdef';f.setSelectionRange(4,6);f.setRangeText('Z',1,3,modes[i]);
  check('mode-'+modes[i],f.value==='aZdef'&&f.selectionStart===ranges[i][0]&&f.selectionEnd===ranges[i][1]);
 }
 let value=f.value,start=f.selectionStart,end=f.selectionEnd,threw=false;
 try{f.setRangeText('X',4,2)}catch(e){threw=e.name==='IndexSizeError'}
 check('invalid-range',threw&&f.value===value&&f.selectionStart===start&&f.selectionEnd===end);
 threw=false;try{Object.getPrototypeOf(f).setSelectionRange.call({},0,1)}catch(e){threw=e.name==='TypeError'}check('receiver',threw);
 f.value='A\uD83D\uDE00B';f.setSelectionRange(1,3);f.setRangeText('X');check('utf16-range',f.value==='AXB'&&f.selectionStart===1&&f.selectionEnd===2);
 f.value='\uD83D\uDE00';f.setRangeText('X',1,1,'end');check('split-dom-preserved',f.value.length===3&&f.value.charCodeAt(0)===0xd83d&&f.value.charCodeAt(2)===0xde00&&f.selectionStart===2);
 f.value='A'.repeat(4097);f.select();f.setRangeText('Short');check('long-range-replace',f.value==='Short'&&f.selectionStart===0&&f.selectionEnd===5);
 f.value='abcdef';document.getElementById('selection-form').reset();check('reset-clamp',f.value==='reset'&&f.selectionStart<=5&&f.selectionEnd<=5);
 check('queued-not-inline',selects===0&&changes===0&&inputs===0);
 setTimeout(()=>{check('queued-events',selects>0&&changes===1&&inputs===0);document.getElementById('selection-status').textContent='Native ranges passed'},60);
}
''')
 content['/selection-surrogate.html']=page(r"let f=document.getElementById('selection-field');f.value='A\uD800B\uDC00C';__httpsCheck('selection-surrogate-preserved',f.value.length===5&&f.value.charCodeAt(1)===0xd800&&f.value.charCodeAt(3)===0xdc00)")
 content['/selection-split.html']=page(r"let f=document.getElementById('selection-field');f.value='A'.repeat(4095)+'\uD83D\uDE00';__httpsCheck('selection-prefix-pair-preserved',f.value.length===4097&&f.value.charCodeAt(4095)===0xd83d&&f.value.charCodeAt(4096)===0xde00)")
 from editing_cases import CASES
 import json
 cases=[[name,old,start,end,want,ws,we,direction,mode] for name,keys,old,start,end,want,ws,we,direction,mode in CASES]
 content['/selection-editing.html']=('text/html',('<html><head><title>Native editing</title></head><body><input id="selection-field" style="width:160px" value="Ready"><input id="selection-other" value="Other"><p id="selection-status">Keyboard range tests</p><script>(function(){const cases='+json.dumps(cases,ensure_ascii=True)+r'''
 var f=document.getElementById('selection-field'),other=document.getElementById('selection-other');var index=-1,mode='',pending=false,edits=0,before=0;
 function arm(i){index=i;if(i>=cases.length){__httpsCheck('selection-editing-complete',true);return}let c=cases[i];mode=c[8];f.removeAttribute('readonly');f.value=c[1];f.setSelectionRange(c[2],c[3]);edits=before=0;pending=false;if(mode==='readonly')f.setAttribute('readonly','');if(document.activeElement!==f)f.focus();__httpsCheck('selection-armed-'+c[0],true)}
 f.addEventListener('click',()=>{try{if(index<0)arm(0)}catch(e){__httpsCheck('selection-setup-exception',false,e.message)}});
 f.addEventListener('keydown',e=>{if(e.key==='Shift'||e.key==='Control')return;pending=true;if(mode==='key-cancel')e.preventDefault()});
 f.addEventListener('beforeinput',e=>{before++;__httpsCheck('selection-before-trusted',e.isTrusted&&e.cancelable);if(mode==='before-cancel')e.preventDefault();if(mode==='change-range'){f.value='next';f.setSelectionRange(2,2)}if(mode==='make-readonly')f.setAttribute('readonly','');if(mode==='focus-other')other.focus()});
 f.addEventListener('input',e=>{edits++;__httpsCheck('selection-input-trusted',e.isTrusted&&!e.cancelable)});
 document.addEventListener('keyup',e=>{if(!pending||e.key==='Shift'||e.key==='Control')return;pending=false;let c=cases[index];let expectedEdits=['replace','erase-selected','erase-next','erase-pair','erase-combining','erase-zwj','erase-split','replace-at-limit','replace-long','reentrant-range'].includes(c[0])?1:0;
 __httpsCheck('selection-edit-'+c[0],f.value===c[4]&&f.selectionStart===c[5]&&f.selectionEnd===c[6]&&f.selectionDirection===c[7]&&edits===expectedEdits&&before===(expectedEdits||['before-cancel','make-readonly','focus-other'].includes(mode)?1:0));
 if(mode==='focus-other')__httpsCheck('selection-focus-replaced',document.activeElement===other);
 arm(index+1)});
 __httpsCheck('selection-editing-ready',true);})();
 '''+'</script></body></html>').encode())
 content['/selection-geometry.html']=('text/html',r'''<html><head><title>Native caret geometry</title></head><body>
 <input id="selection-field" style="width:110px;height:36px;padding:6px 8px;border-width:2px;border-style:solid;border-color:#8d9ca8;color:#772211;font-size:24px;background-color:#ffffff" value="office WIDE abcdefghijklmnopqrstuvwxyz">
 <button id="selection-resize" type="button">Change font and width</button>
 <input id="selection-first" value="First"><input id="selection-second" value="Second">
 <div style="height:450px"></div><input id="selection-low" value="Offscreen field">
 <script>(function(){let f=document.getElementById('selection-field');let changes=0,fresh=true;document.addEventListener('keyup',e=>{if(fresh&&e.key==='Tab'){fresh=false;__httpsCheck('selection-fresh-tab',document.activeElement===document.getElementById('selection-low'))}});let first=document.getElementById('selection-first'),second=document.getElementById('selection-second');first.id=second.id='duplicate';first.addEventListener('input',()=>__httpsCheck('selection-duplicate-first',first.value==='xFirst'&&second.value==='Second'));second.addEventListener('input',()=>__httpsCheck('selection-duplicate-second',first.value==='xFirst'&&second.value==='xSecond'));document.getElementById('selection-low').addEventListener('focus',()=>__httpsCheck('selection-low-focused',true));
 document.getElementById('selection-resize').addEventListener('click',()=>{f.style.width='75px';f.style.fontSize='32px';f.focus();__httpsCheck('selection-geometry-mutated',true)});
 f.addEventListener('keydown',e=>{if(e.key==='g'){e.preventDefault();f.style.width='75px';f.style.fontSize='32px';__httpsCheck('selection-active-style-mutated',true)}});f.addEventListener('click',()=>__httpsCheck('selection-pointer-start',f.selectionStart===0&&f.selectionEnd===0));f.addEventListener('keyup',e=>__httpsCheck('selection-geometry-key',e.isTrusted));
 __httpsCheck('selection-geometry-ready',true);
 })();</script></body></html>'''.encode())
 content['/selection-detach.html']=('text/html',r'''<html><head><title>Reentrant detachment</title></head><body><div id="selection-container"><input id="selection-field" value="Kept"></div><script>(function(){let f=document.getElementById('selection-field');f.addEventListener('beforeinput',()=>{document.getElementById('selection-container').textContent='Removed';setTimeout(()=>__httpsCheck('selection-detached-preserved',f.value==='Kept'),10)});f.addEventListener('input',()=>__httpsCheck('selection-detached-edited',false));__httpsCheck('selection-detach-ready',true)})();</script></body></html>'''.encode())
 content['/selection-replace-controls.html']=('text/html',('<html><head><title>Bounded view ownership</title></head><body><div id="selection-container">'+''.join('<input id="selection-slot-'+str(i)+'" value="Slot">' for i in range(16))+r'''</div><script>(function(){setTimeout(()=>{for(let i=0;i<16;i++)document.getElementById('selection-slot-'+i).focus();let parent=document.getElementById('selection-container');parent.removeChild(document.getElementById('selection-slot-0'));let next=document.createElement('input');next.id='selection-replacement';next.value='New';parent.appendChild(next);next.focus();__httpsCheck('selection-replaced-control',document.activeElement===next&&next.value==='New')},100)})();</script></body></html>''').encode())
 content['/selection-long.html']=('text/html',r'''<html><head><title>Long native caret window</title></head><body><input id="selection-field" style="width:110px;height:36px;padding:6px 8px;border-width:2px;border-style:solid;border-color:#8d9ca8;color:#772211;font-size:24px;background-color:#ffffff"><script>(function(){let f=document.getElementById('selection-field');f.value='A'.repeat(5000)+'END';f.addEventListener('keydown',e=>{if(e.key==='p'){e.preventDefault();let target=f.selectionStart===0?f.value.length:0;f.setSelectionRange(target,target);__httpsCheck(target?'selection-dom-range-end':'selection-dom-range-home',f.selectionStart===target&&f.selectionEnd===target)}});f.addEventListener('keyup',e=>{if(e.key==='End')__httpsCheck('selection-long-end',f.selectionStart===5003&&f.selectionEnd===5003);if(e.key==='Home')__httpsCheck('selection-long-home',f.selectionStart===0&&f.selectionEnd===0)});__httpsCheck('selection-long-ready',true)})();</script></body></html>'''.encode())
 for kind,value in (('too-long',"'A'.repeat(65537)"),('huge-cluster',"'a'+'\\u0301'.repeat(4096)")):
  script="let f=document.getElementById('selection-field');f.value="+value+";f.focus();__httpsCheck('selection-limit-ready',true)"
  content['/selection-'+kind+'.html']=page(script)
 content['/selection-activation.html']=('text/html',r'''<html><head><title>Reentrant activation</title></head><body><div id="selection-container"><button id="selection-button" type="button">Detached activation</button></div><script>(function(){let b=document.getElementById('selection-button'),up=0,clicks=0;b.addEventListener('mousedown',()=>{document.getElementById('selection-container').textContent='Removed';setTimeout(()=>__httpsCheck('selection-activation-detach',up===0&&clicks===0),30)});b.addEventListener('mouseup',()=>{up++;__httpsCheck('selection-stale-up',false)});b.addEventListener('click',()=>{clicks++;__httpsCheck('selection-stale-click',false)});b.focus();__httpsCheck('selection-activation-ready',true)})();</script></body></html>'''.encode())
 content['/selection-focus-admission.html']=('text/html',r'''<html><head><title>Focus admission after callbacks</title></head><body><input id="selection-a" value="A"><input id="selection-b" value="B"><script>(function(){let a=document.getElementById('selection-a'),b=document.getElementById('selection-b'),events=0;a.addEventListener('blur',()=>{b.style.display='none'});b.addEventListener('focus',()=>{events++;__httpsCheck('selection-hidden-focused',false)});a.focus();setTimeout(()=>{b.focus();__httpsCheck('selection-focus-readmission',document.activeElement!==b&&events===0)},50)})();</script></body></html>'''.encode())
 content['/selection-pointer-release.html']=('text/html',r'''<html><head><title>Pointer release readmission</title></head><body><button id="selection-button" type="button">Hidden by mouseup</button><script>(function(){let b=document.getElementById('selection-button'),clicks=0;b.addEventListener('mouseup',()=>{b.style.display='none';setTimeout(()=>__httpsCheck('selection-pointer-readmission',clicks===0),30)});b.addEventListener('click',()=>{clicks++;__httpsCheck('selection-hidden-click',false)});__httpsCheck('selection-pointer-release-ready',true)})();</script></body></html>'''.encode())
 return content
