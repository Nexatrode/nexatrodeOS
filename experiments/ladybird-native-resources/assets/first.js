globalThis.packageState={order:['first'],loads:0,errors:0};
for(let id of ['photo','alpha'])document.getElementById(id).addEventListener('load',()=>packageState.loads++);
for(let id of ['corrupt','oversize'])document.getElementById(id).addEventListener('error',()=>packageState.errors++);
document.getElementById('resource-status').textContent='External JavaScript loaded.';
