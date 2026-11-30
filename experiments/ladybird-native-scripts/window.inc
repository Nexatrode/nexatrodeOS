/* SPDX-License-Identifier: BSD-2-Clause
 * Trusted local fixture probes. The two __fixture functions are diagnostics,
 * not resource brokers or production browser APIs.
 */
static void setup_window(Web::DOM::Document& doc){
 VERIFY(doc.active_element()==doc.body());printf("WINDOW|CHECK|navigation-focus-cleared\n");
 script(doc,R"JS(
 window===self && window===globalThis && window.document===document &&
 typeof setTimeout==='function' && typeof queueMicrotask==='function'
 )JS"sv);
 script(doc,R"JS(
 globalThis.scheduleState={order:[],interval:0,bad:0,focus:0,timerOrder:[],timerMicro:false,timerPromise:false};
 queueMicrotask(()=>scheduleState.order.push('micro'));
 Promise.resolve().then(()=>scheduleState.order.push('promise1')).then(()=>scheduleState.order.push('promise2'));
 setTimeout(()=>scheduleState.timerOrder.push(1),10);setTimeout(()=>scheduleState.timerOrder.push(2),10);
 window.addEventListener('focusin',e=>{scheduleState.focus++;if(e.currentTarget!==window || window.event!==e || document.activeElement!==e.target)scheduleState.bad++});
 let cancelled=setTimeout(()=>scheduleState.bad++,30);clearTimeout(cancelled);
 let stopped=setInterval(()=>scheduleState.bad++,30);clearInterval(stopped);
 let repeating=setInterval(()=>{scheduleState.interval++;if(scheduleState.interval===3)clearInterval(repeating)},20);
 setTimeout(function(arg){if(this!==window || arg!=='fixture')scheduleState.bad++;scheduleState.order.push('timeout');queueMicrotask(()=>scheduleState.timerMicro=true);Promise.resolve().then(()=>scheduleState.timerPromise=true)},40,'fixture');
 setTimeout(function finish(){
  // A busy host can delay the first pump; intervals do not catch up missed ticks.
  if(scheduleState.interval<3){setTimeout(finish,20);return;}
  let ok=scheduleState.bad===0 && scheduleState.timerMicro && scheduleState.timerPromise && scheduleState.timerOrder.join(',')==='1,2' && scheduleState.interval===3 && scheduleState.order.join(',')==='micro,promise1,promise2,timeout';
  document.getElementById('async').textContent='Window timers and Promises passed.';
  document.getElementById('async').className='ready';__fixtureDone(ok);
 },160);
 true
 )JS"sv);
 printf("WINDOW|CHECK|actual-global-WindowProxy-identity\n");
}
