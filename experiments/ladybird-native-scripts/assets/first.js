__scriptCheck('defer-currentScript-and-readiness',document.currentScript instanceof HTMLScriptElement && document.currentScript.getAttribute('src')==='assets/first.js' && document.readyState==='interactive');
globalThis.packageState={order:['first'],loads:0,errors:0};
for(let id of ['photo','alpha']){
 let image=document.getElementById(id);
 if(image.getAttribute('data-state')==='loaded')packageState.loads++;
 else image.addEventListener('load',()=>packageState.loads++);
}
for(let id of ['corrupt','oversize']){
 let image=document.getElementById(id);
 if(image.getAttribute('data-state')==='failed')packageState.errors++;
 else image.addEventListener('error',()=>packageState.errors++);
}
document.getElementById('resource-status').textContent='External JavaScript loaded.';
