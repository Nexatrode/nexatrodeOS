packageState.order.push('second');
setTimeout(()=>{queueMicrotask(()=>packageState.order.push('micro'));Promise.resolve().then(()=>{
 packageState.order.push('promise');
 let ok=packageState.order.join(',')==='first,second,micro,promise' && packageState.loads===2 && packageState.errors===2;
 document.getElementById('resource-status').textContent='Packaged CSS, scripts and images ready.';
 __packageReady(ok);
});},40);
