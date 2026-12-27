packageState.order.push('second');
setTimeout(()=>{queueMicrotask(()=>packageState.order.push('micro'));Promise.resolve().then(()=>{
 packageState.order.push('promise');
 let orderOk=packageState.order.join(',')==='first,second,micro,promise';
 let report=()=>{
  if(packageState.reported || packageState.loads!==2 || packageState.errors!==2)return;
  packageState.reported=true;
  document.getElementById('resource-status').textContent='Packaged CSS, scripts and images ready.';
  __packageReady(orderOk && packageState.loads===2 && packageState.errors===2);
 };
 report();
 if(!packageState.reported){
  for(let id of ['photo','alpha','corrupt','oversize']){
   let image=document.getElementById(id);
   image.addEventListener('load',report);
   image.addEventListener('error',report);
  }
 }
});},40);
