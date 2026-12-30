# SPDX-License-Identifier: BSD-2-Clause
"""Loopback-only controlled content. No host directory browsing or system trust edits."""
import base64,contextlib,datetime,hashlib,http.server,importlib.util,json,os,socket,ssl,subprocess,threading,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
timezone_spec=importlib.util.spec_from_file_location('ladybird_fixture_timezone',HERE/'time_zone_profile.py')
timezone_profile=importlib.util.module_from_spec(timezone_spec)
timezone_spec.loader.exec_module(timezone_profile)
def prepare(stage):
 def run(cmd,log):
  with open(log,'w') as out:subprocess.run(list(map(str,cmd)),stdout=out,stderr=subprocess.STDOUT,check=True)
 spec=importlib.util.spec_from_file_location('tls_fixture',ROOT/'experiments/netsurf-native/fixtures.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 ca=m.prepare_tls(stage,run)
 bad=stage/'bad-cert';bad.mkdir(exist_ok=True);m.prepare_tls(bad,run)
 p=stage/'fixture.json'
 if not p.exists():
  sockets=[]
  for _ in range(3):
   s=socket.socket();s.bind(('127.0.0.1',0));sockets.append(s)
  ports=[s.getsockname()[1] for s in sockets]
  p.write_text(json.dumps(dict(good_port=ports[0],bad_port=ports[1],cors_port=ports[2],ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest()),indent=2)+'\n')
  for s in sockets:s.close()
 cfg=json.loads(p.read_text())
 if 'cors_port' not in cfg:
  sock=socket.socket();sock.bind(('127.0.0.1',0));cfg['cors_port']=sock.getsockname()[1];sock.close()
 cfg['ca_sha256']=hashlib.sha256(ca.read_bytes()).hexdigest();p.write_text(json.dumps(cfg,indent=2)+'\n')
 (stage/'fixture_config.h').write_text(f'#pragma once\n#define HTTPS_GOOD_PORT {cfg["good_port"]}\n#define HTTPS_BAD_PORT {cfg["bad_port"]}\n#define HTTPS_CORS_PORT {cfg["cors_port"]}\n#define HTTPS_HOME "https://10.0.2.2:{cfg["good_port"]}/index.html"\n')
 return cfg
CSS=b'html,body,div,p,h1,form,input,button{display:block} head,title,link,script{display:none} body{margin:16px;color:#23374f;font-size:16px} h1{color:#aa3377;font-size:28px} img{display:block;width:96px;height:64px} #tiled{width:192px;height:64px;background-image:url(/photo.png);background-repeat:repeat-x} input{width:240px;height:32px;border:1px solid #23374f} button{width:240px;height:32px} p{margin:8px 0}'
SVG=b"<svg xmlns='http://www.w3.org/2000/svg' width='32' height='32' viewBox='0 0 32 32'><path d='M2 2 H30 V30 H2 Z' fill='#00ff00'/><path d='M16 3 A13 13 0 1 1 15.99 3 Z' fill='#ff0000'/><path d='M3 28 H29' fill='none' stroke='#ff00ff' stroke-width='4'/></svg>"
JS=b'''__httpsCheck('parser-ready-state-interactive',document.readyState==='interactive',document.readyState);
document.addEventListener('DOMContentLoaded',()=>__httpsCheck('parser-dom-content-loaded',document.readyState==='interactive',document.readyState));
document.getElementById('status').textContent='HTTPS CSS JavaScript PNG JPEG ready';
let field=document.getElementById('name');field.addEventListener('input',()=>__httpsCheck('typed',true,field.value));let button=document.getElementById('tap');button.addEventListener('click',()=>{document.getElementById('status').textContent='HTTPS button clicked';__httpsCheck('click',true)});document.getElementById('entry').addEventListener('submit',e=>{e.preventDefault();__httpsCheck('implicit-submit',e.submitter===button)});
window.addEventListener('load',()=>{let p=document.getElementById('png'),j=document.getElementById('jpeg');__httpsCheck('parser-ready-state-complete',document.readyState==='complete',document.readyState);__httpsCheck('resources',document.styleSheets.length===1 && p.complete && j.complete && p.naturalWidth===96 && j.naturalWidth===96);});'''

WORKER_FAILURES = b'''
function observe(url, sendPing) {
    return new Promise(resolve => {
        let worker;
        let timeout;
        function finish(result) {
            clearTimeout(timeout);
            if (worker) worker.terminate();
            resolve(result);
        }
        try {
            worker = new Worker(url);
        } catch (error) {
            resolve('exception:' + error.name);
            return;
        }
        timeout = setTimeout(() => finish('timeout'), 10000);
        worker.onerror = () => finish('error');
        worker.onmessage = event => {
            if (sendPing && event.data === 'ready') worker.postMessage('ping');
            else finish(event.data);
        };
    });
}

async function run() {
    const cases = [
        ['missing', '/native-worker-missing.js', 'error'],
        ['mime', '/native-worker-text.txt', 'error'],
        ['cross-origin', document.getElementById('cross').textContent, 'error'],
        ['cross-redirect', '/native-worker-cross-redirect.js', 'error'],
        ['same-redirect', '/native-worker-same-redirect.js', 'pong:ping']
    ];
    for (const [name, url, expected] of cases) {
        const actual = await observe(url, expected === 'pong:ping');
        __httpsCheck('native-worker-' + name, actual === expected, actual);
        if (actual !== expected) return;
        // Give the worker service time to consume the terminal acknowledgement
        // before admitting the next request through the single native slot.
        await new Promise(resolve => setTimeout(resolve, 500));
    }
    const result = await observe('/native-worker.js', true);
    if (result === 'pong:ping') await fetch('/native-worker-recovery-pass.txt');
    __httpsCheck('native-worker-after-failure', result === 'pong:ping', result);
}
run();
'''

WORKER_NAVIGATION = b'''
const mode = document.body.getAttribute('data-mode');
const worker = new Worker(mode === 'starting' ? '/native-worker-delayed.js' : '/native-worker.js');
worker.onerror = () => __httpsCheck('native-worker-navigation-' + mode, false);
if (mode === 'starting') {
    setTimeout(() => location.assign('/native-worker-navigation-result.html'), 500);
} else {
    worker.onmessage = event => {
        if (event.data === 'ready') worker.postMessage('ping');
        if (event.data === 'pong:ping') location.assign('/native-worker-navigation-result.html');
    };
}
'''

WORKER_PARALLEL = b'''
async function run() {
    const worker = new Worker('/native-worker-parallel-held.js');
    let timer;
    const roundtrip = new Promise(resolve => {
        timer = setTimeout(() => resolve('timeout'), 40000);
        worker.onerror = () => resolve('error');
        worker.onmessage = event => {
            if (event.data === 'ready') worker.postMessage('ping');
            else resolve(event.data);
        };
    });
    try {
        // The response means the server received the worker request. Its
        // script stays gated until the server sends the independent response.
        let started = false;
        for (let attempt = 0; attempt < 20 && !started; ++attempt) {
            const response = await fetch('/native-worker-parallel-started.txt?' + attempt);
            started = await response.text() === 'started';
            if (!started) await new Promise(resolve => setTimeout(resolve, 100));
        }
        if (!started) throw new Error('worker script request was not observed');
        const fast = await fetch('/native-worker-parallel-fast.txt');
        if (!fast.ok || await fast.text() !== 'page response') throw new Error('page request did not finish during worker download');
        const result = await roundtrip;
        if (result !== 'pong:ping') throw new Error(result);
        const report = await fetch('/native-worker-parallel-pass.txt');
        if (!report.ok) throw new Error('test result could not be recorded');
        __httpsCheck('native-worker-parallel-https', true, result);
    } catch (error) {
        __httpsCheck('native-worker-parallel-https', false, String(error));
    } finally {
        clearTimeout(timer);
        worker.terminate();
    }
}
run();
'''


WORKER_MODULE = b'''
function exercise(url, expected, options = {type: 'module'}) {
    return new Promise((resolve, reject) => {
        const worker = new Worker(url, options);
        const timeout = setTimeout(() => finish(false, 'timeout: ' + url), 20000);
        function finish(ok, result) {
            clearTimeout(timeout);
            worker.terminate();
            if (ok) resolve(result);
            else reject(new Error(result));
        }
        worker.onerror = () => finish(expected === 'error', 'error');
        worker.onmessage = event => {
            if (event.data === 'ready') worker.postMessage('ping');
            else finish(event.data === expected, String(event.data));
        };
    });
}

async function run() {
    try {
        const expected = 'pong:ping:shared-shared-json:worker-native';
        await exercise('/native-worker-module/entries/main.js', expected);
        await exercise('/native-worker-module/missing.js', 'error');
        await exercise('/native-worker-module/mime.js', 'error');
        await exercise(document.body.getAttribute('data-cross'), 'error');
        await exercise('/native-worker-module/cross-import.js', 'error');
        await exercise('/native-worker-module/csp.js', 'error');
        await exercise('/native-worker-module/csp-json.js', 'error');
        await exercise('/native-worker-module/csp-redirect.js', 'error');
        await exercise('/native-worker-module/oversized.js', 'error');
        await exercise('/native-worker-module/failed-siblings.js', 'error');
        await exercise('/native-worker-module/entries/main.js', expected);
        await exercise('/native-worker.js', 'pong:ping', {type: 'classic'});
        await fetch('/native-worker-module/pass.txt');
        __httpsCheck('native-worker-module-graph', true);
    } catch (error) {
        __httpsCheck('native-worker-module-graph', false, String(error));
    }
}
run();
'''


WORKER_FETCH_PAGE = b'''
const worker = new Worker(location.pathname.endsWith('/blocked.html') ? 'blocked.js' : 'worker.js');
worker.onmessage = async ({data}) => {
    if (data === 'abort-ready') {
        for (let attempt = 0; attempt < 30; ++attempt) {
            const state = await fetch('slow-started.txt?' + attempt);
            if (await state.text() === 'started') {
                worker.postMessage('abort');
                return;
            }
        }
        __httpsCheck('native-worker-fetch', false, 'slow request did not start');
        worker.terminate();
        return;
    }
    if (data === 'ok') await fetch(location.pathname.endsWith('/blocked.html') ? 'blocked-pass.txt' : 'pass.txt');
    __httpsCheck('native-worker-fetch', data === 'ok', String(data));
    worker.terminate();
};
worker.onerror = () => __httpsCheck('native-worker-fetch', false, 'worker start failed');
'''

WORKER_FETCH_SCRIPT = b'''
function check(condition, reason) {
    if (!condition) throw new Error(reason);
}
async function rejects(promise, name) {
    try { await promise; }
    catch (error) { check(error.name === name, String(error)); return; }
    throw new Error('Expected ' + name);
}
async function run() {
    const request = new Request('resource.json', {headers: new Headers({'X-Nexa-Test': 'worker'})});
    const response = await fetch(request);
    check(response instanceof Response && response.ok && response.headers.get('X-Nexa-Test') === 'worker', 'GET and headers');
    check((await response.json()).answer === 42, 'JSON body');
    const missing = await fetch('missing.txt');
    check(missing.status === 404 && !missing.ok, 'HTTP error status');
    const head = await fetch('resource.json', {method: 'HEAD'});
    check(head.ok && (await head.text()) === '', 'HEAD body');
    const post = await fetch('echo.txt', {method: 'POST', body: 'worker body'});
    check(await post.text() === 'worker body', 'POST body');
    const large = await fetch('large.txt');
    check(large.ok && (await large.text()).length === 560 * 1024, 'response spans the worker pump budget');
    const redirect = await fetch('redirect.txt');
    check(redirect.redirected && redirect.url.endsWith('/resource.json') && redirect.ok, 'upstream redirect');
    await rejects(fetch('redirect.txt', {redirect: 'error'}), 'TypeError');
    const manual = await fetch('redirect.txt', {redirect: 'manual'});
    check(manual.type === 'opaqueredirect' && manual.status === 0, 'manual redirect');
    await rejects(fetch('resource.json?auth', {headers: {Authorization: 'Bearer fixture'}}), 'TypeError');
    const cors = await fetch('__CROSS_ORIGIN__/native-worker-fetch/cors.txt');
    check(cors.type === 'cors' && await cors.text() === 'cross-origin worker', 'CORS response');
    await rejects(fetch('__CROSS_ORIGIN__/native-worker-fetch/no-cors.txt'), 'TypeError');
    const controller = new AbortController();
    const slow = fetch('slow.txt', {signal: controller.signal});
    self.onmessage = ({data}) => { if (data === 'abort') controller.abort(); };
    postMessage('abort-ready');
    await rejects(slow, 'AbortError');
    check((await fetch('after-abort.txt')).ok, 'recovery after abort');
    postMessage('ok');
}
run().catch(error => postMessage(String(error)));
'''

WORKER_TIMER_PAGE = b'''
function observe(script, expected) {
    return new Promise((resolve, reject) => {
        const worker = globalThis.activeTimerWorker = new Worker(script);
        function finish(ok, value) {
            worker.terminate();
            globalThis.activeTimerWorker = null;
            if (ok) resolve();
            else reject(new Error(String(value)));
        }
        worker.onerror = event => finish(false, event.message || 'worker failed');
        worker.onmessage = ({data}) => finish(data === expected, data);
    });
}
async function run() {
    await observe('timers.js', 'timeout, promise, interval, interval');
    await observe('replacement.js', 'replacement ready');
    await fetch('pass.txt');
    __httpsCheck('native-worker-timers', true);
}
run().catch(error => __httpsCheck('native-worker-timers', false, String(error)));
'''

WORKER_TIMER_SCRIPT = b'''
const seen = [];
const canceled = setTimeout(() => seen.push('canceled timeout'), 80);
clearTimeout(canceled);
const canceledInterval = setInterval(() => seen.push('canceled interval'), 80);
clearInterval(canceledInterval);
setTimeout(function () {
    seen.push(this === self ? 'timeout' : 'wrong callback receiver');
}, 100);
setTimeout(() => Promise.resolve().then(() => seen.push('promise')), 150);
const interval = setInterval(() => {
    seen.push('interval');
    if (seen.filter(value => value === 'interval').length === 2) {
        clearInterval(interval);
        setTimeout(() => {
            // Allow the page to receive the mailbox event and terminate us
            // even when UTM takes several seconds to schedule the browser.
            setTimeout(() => fetch('retired.txt'), 15000);
            postMessage(seen.join(', '));
        }, 350);
    }
}, 270);
'''

WORKER_POOL_PAGE = b'''
const live = new Set();
function open(script, options) {
    const worker = new Worker(script, options);
    live.add(worker);
    return worker;
}
function message(worker, request) {
    return new Promise((resolve, reject) => {
        worker.onerror = event => reject(new Error(event.message || 'worker failed'));
        worker.onmessage = event => resolve(event.data);
        if (request !== undefined) worker.postMessage(request);
    });
}
function check(condition) {
    if (!condition) throw new Error('worker pool isolation or recovery failed');
}
function close(worker) {
    worker.terminate();
    live.delete(worker);
}
async function run() {
    const first = open('first.js');
    const second = open('second.js', {type: 'module'});
    check(await message(second) === 'second ready');
    check(await message(second, 'fetch') === 'second response');
    check(await new Promise(resolve => {
        const denied = open('excess.js');
        denied.onerror = () => resolve(true);
        denied.onmessage = () => resolve(false);
        setTimeout(() => resolve(false), 8000);
    }));

    // The server withholds the first worker response until after this
    // page proves the second worker's response and reuses the first slot.
    close(first);
    check(await message(second, 'after') === 'second after terminate');
    const replacement = open('replacement.js');
    check(await message(replacement) === 'replacement active');
    check(await (await fetch('release.txt')).text() === 'released');
    check(await message(second, 'still') === 'second still active');
    close(replacement);
    close(second);
    await fetch('pass.txt');
    __httpsCheck('native-worker-pool', true);
}
run().catch(error => {
    for (const worker of live) worker.terminate();
    __httpsCheck('native-worker-pool', false, String(error));
});
'''

WORKER_POOL_SECOND = b'''
self.onmessage = async ({data}) => {
    const response = await fetch(data + '.txt');
    postMessage(await response.text());
};
setTimeout(() => postMessage('second ready'), 30);
'''

WORKER_DYNAMIC_PAGE = b'''
globalThis.nativeWorker = new Worker('classic.js');
const worker = globalThis.nativeWorker;
worker.onerror = event => __httpsCheck('native-worker-dynamic', false, event.message);
worker.onmessage = async ({data}) => {
    if (data !== 'dynamic imports passed') {
        __httpsCheck('native-worker-dynamic', false, String(data));
        return;
    }
    worker.postMessage('pending');
    try {
        const held = await fetch('wait-until-held.txt');
        if (!held.ok) throw new Error('worker did not request delayed module');
        worker.terminate();
        const replacement = globalThis.nativeWorker = new Worker('module.js', {type: 'module'});
        const result = await new Promise((resolve, reject) => {
            replacement.onmessage = event => resolve(event.data);
            replacement.onerror = () => reject(new Error('replacement module worker failed'));
        });
        if (result !== 'replacement passed') throw new Error(String(result));
        replacement.terminate();
        await fetch('release-delay.txt');
        await fetch('pass.txt');
        __httpsCheck('native-worker-dynamic', true);
    } catch (error) {
        __httpsCheck('native-worker-dynamic', false, String(error));
    }
};
'''

WORKER_DYNAMIC_CLASSIC = b'''
const check = (value, label) => { if (!value) throw new Error(label); };
async function denied(specifier, options) {
    try { await import(specifier, options); }
    catch (error) { check(error instanceof TypeError, 'wrong rejection'); return; }
    throw new Error('accepted ' + specifier);
}
self.onmessage = () => import('./delayed.js').then(() => fetch('stale.txt'));
(async () => {
    const [first, second] = await Promise.all([import('./nested.js'), import('./nested.js')]);
    check(first === second && first.answer === 42, 'namespace identity and nested graph');
    const parsed = await import('./value.json', {with: {type: 'json'}});
    check(parsed.default === 42, 'JSON import');
    await denied('./mime.js');
    await denied('./missing.js');
    await denied('./bad-type.css', {with: {type: 'css'}});
    await denied('./outside.js');
    await denied('./cross-redirect.js');
    check((await import('./nested.js')).answer === 42, 'recovery');
    postMessage('dynamic imports passed');
})().catch(error => postMessage(String(error)));
'''

WORKER_DYNAMIC_MODULE = b'''
try {
    const namespace = await import('./nested.js');
    if (namespace.answer !== 42) throw new Error('replacement worker import failed');
    // The entry point and the two loaded JavaScript modules leave 29 slots.
    for (let i = 0; i < 29; ++i) {
        if ((await import('./quota-' + i + '.js')).default !== i)
            throw new Error('module quota rejected an allowed entry');
    }
    let rejected = false;
    try { await import('./quota-29.js'); }
    catch (error) { rejected = error instanceof TypeError; }
    if (!rejected || (await import('./nested.js')) !== namespace)
        throw new Error('module quota or cache reuse failed');
    postMessage('replacement passed');
} catch (error) {
    postMessage(String(error));
}
'''


class WorkerPoolFixture:
    def __init__(self):
        self.started = threading.Event()
        self.release = threading.Event()
        self.delayed_module = threading.Event()
        self.release_module = threading.Event()

    def response(self, path):
        dynamic = '/native-worker-dynamic/'
        if path == dynamic + 'test.html':
            self.delayed_module.clear()
            self.release_module.clear()
        elif path == dynamic + 'delayed.js':
            self.delayed_module.set()
            released = self.release_module.wait(100)
            return (200 if released else 504), 'text/javascript', b'export default true;'
        elif path == dynamic + 'wait-until-held.txt':
            started = self.delayed_module.wait(15)
            return (200 if started else 504), 'text/plain', b'delayed'
        elif path == dynamic + 'release-delay.txt':
            self.release_module.set()
            return 200, 'text/plain', b'released'
        base = '/native-worker-pool/'
        if not path.startswith(base):
            return None
        if path == base + 'test.html':
            self.started.clear()
            self.release.clear()
        elif path == base + 'held.txt':
            self.started.set()
            released = self.release.wait(40)
            return (200 if released else 504), 'text/plain', b'first response'
        elif path == base + 'fetch.txt':
            started = self.started.wait(15)
            return (200, 'text/plain', b'second response') if started else (504, 'text/plain', b'first lane never started')
        elif path == base + 'release.txt':
            self.release.set()
            return 200, 'text/plain', b'released'
        return None


def worker_fetch_fixture_response(method, path, request_headers, body=b'', *, slow_started=None):
    base = '/native-worker-fetch/'
    if not path.startswith(base):
        return None
    name = path[len(base):]
    if name == 'resource.json' and method in ('GET', 'HEAD'):
        return 200, 'application/json', b'{"answer":42}', {'X-Nexa-Test': request_headers.get('X-Nexa-Test', '')}
    if name == 'echo.txt' and method == 'POST':
        return 200, 'text/plain', body, {}
    if name == 'large.txt' and method == 'GET':
        return 200, 'text/plain', b'x' * (560 * 1024), {}
    if name == 'redirect.txt' and method == 'GET':
        return 302, 'text/plain', b'redirect', {'Location': base + 'resource.json'}
    if name == 'cors.txt' and method == 'GET':
        return 200, 'text/plain', b'cross-origin worker', {'Access-Control-Allow-Origin': '*'}
    if name == 'worker.js' and slow_started is not None:
        slow_started.clear()
    if name == 'slow-started.txt' and method == 'GET':
        return 200, 'text/plain', b'started' if slow_started.is_set() else b'pending', {}
    if name == 'slow.txt' and method == 'GET':
        slow_started.set()
        time.sleep(12)
        return 200, 'text/plain', b'late response', {}
    return None


class WorkerParallelFixture:
    def __init__(self):
        self.started = threading.Event()
        self.release = threading.Event()
        self.expired = threading.Event()

    def response(self, path):
        if path == '/native-worker-parallel.html':
            self.started.clear()
            self.release.clear()
            self.expired.clear()
        elif path == '/native-worker-parallel-held.js':
            self.started.set()
            if not self.release.wait(30):
                self.expired.set()
                return 504, 'text/plain', b'worker download barrier expired'
        elif path == '/native-worker-parallel-started.txt':
            state = b'started' if self.started.is_set() else b'pending'
            return 200, 'text/plain', state
        elif path == '/native-worker-parallel-fast.txt':
            if not self.started.is_set() or self.release.is_set() or self.expired.is_set():
                return 409, 'text/plain', b'worker script is not waiting'
            return 200, 'text/plain', b'page response'
        elif path == '/native-worker-parallel-pass.txt':
            return 200, 'text/plain', b'passed'
        return None

    def response_sent(self, path, status):
        if path == '/native-worker-parallel-fast.txt' and status == 200:
            self.release.set()


def hold_worker_script(path, navigation_requested):
 if path=='/native-worker-navigation-starting.html':navigation_requested.clear()
 if path=='/native-worker-navigation-result.html':navigation_requested.set()
 if path=='/native-worker-delayed.js':
  navigation_requested.wait(10)
  time.sleep(8)

def worker_fixture_policy_headers(path):
 if path=='/native-worker-module/csp.js':
  return {'Content-Security-Policy': "script-src 'none'"}
 if path=='/native-worker-module/csp-json.js':
  return {'Content-Security-Policy': "connect-src 'none'"}
 if path=='/native-worker-module/csp-redirect.js':
  return {'Content-Security-Policy': "script-src 'self'"}
 if path=='/native-worker-fetch/blocked.js':
  return {'Content-Security-Policy': "connect-src 'none'"}
 if path=='/native-worker-dynamic/classic.js':
  return {'Content-Security-Policy': "script-src 'self'; connect-src 'self'"}
 return {}


def worker_fixture_redirect(path, other_port):
 if path=='/native-worker-same-redirect.js':return '/native-worker.js'
 if path=='/native-worker-cross-redirect.js':return f'https://10.0.2.2:{other_port}/native-worker-redirect-target.js'
 if path=='/native-worker-module/entries/main.js':return '/native-worker-module/real/main.js'
 if path=='/native-worker-module/redirect-dep.js':return f'https://10.0.2.2:{other_port}/native-worker-module/blocked/redirect.js'
 if path=='/native-worker-dynamic/cross-redirect.js':return f'https://10.0.2.2:{other_port}/native-worker-dynamic/denied.js'
 return None

def hold_resource_queue_fixture(path, releases):
    if path == '/queue-responsive-held.txt':
        time.sleep(12)
    for mode, release in releases.items():
        if path == f'/queue-{mode}-held.txt':
            release.wait(90)
        elif path == f'/queue-{mode}-result.html':
            release.set()

def routes(port=443,cors_port=443):
 assets=ROOT/'build/ladybird-native-images/assets'
 # Exact controlled asset bytes, never arbitrary paths from a request.
 content={'/index.html':('text/html',b'''<!doctype html><html><head><title>Native HTTPS</title><link rel="stylesheet" href="/style.css"><script defer src="/script.js"></script></head><body><h1>Ladybird native HTTPS</h1><p id="status">Loading controlled resources.</p><p>Verified TLS with external CSS, JavaScript and decoded PNG and JPEG.</p><form id="entry"><input id="name" value="Ada"><button id="tap" type="submit">Test native input</button></form><img id="png" src="/photo.png"><img id="jpeg" src="/photo.jpg"><div id="tiled"></div><p><a href="/index.html">Reload this controlled page</a></p><p>The page remains usable during background loading.</p></body></html>'''),'/style.css':('text/css',CSS),'/script.js':('text/javascript',JS),'/photo.png':('image/png',(assets/'photo.png').read_bytes()),'/photo.jpg':('image/jpeg',(assets/'photo.jpg').read_bytes())}
 content['/native-worker.html']=('text/html',b'''<!doctype html><html><head><title>Native dedicated worker probe</title><script defer src="/native-worker-parent.js"></script></head><body><h1>Native dedicated worker probe</h1><p id="result">Starting worker.</p></body></html>''')
 content['/native-worker-parent.js']=('text/javascript',b'''function startWorker(second){let worker,finished=false;const roundtrip=second?'native-worker-second-message-roundtrip':'native-worker-message-roundtrip';const fail=reason=>{if(!finished){finished=true;__httpsCheck(roundtrip,false,String(reason));}};try{worker=new Worker('/native-worker.js',{name:second?'native-worker-second':'native-worker-probe'});worker.onerror=event=>fail(event.message||'worker error');worker.onmessage=event=>{if(event.data==='ready'){__httpsCheck(second?'native-worker-second-script-executed':'native-worker-script-executed',true,event.data);worker.postMessage('ping');return;}if(event.data==='pong:ping'){finished=true;__httpsCheck(roundtrip,true,event.data);worker.terminate();if(!second)setTimeout(()=>startWorker(true),1000);else fetch('/native-worker-roundtrip-pass.txt');}else fail('unexpected message '+String(event.data));};setTimeout(()=>fail('timeout'),12000);}catch(error){__httpsCheck(roundtrip,false,error.name+': '+error.message);}}startWorker(false);''')
 content['/native-worker.js']=('text/javascript',b'''
self.onmessage = async event => {
    if (event.data === 'ping') {
        await Promise.resolve();
        self.postMessage('pong:ping');
    }
};
self.postMessage('ready');
''')
 content['/native-worker-failures.html']=('text/html',f'''<!doctype html><html><head><title>Native Worker recovery</title><script defer src="/native-worker-failures.js"></script></head><body><p id="cross">https://10.0.2.2:{cors_port}/native-worker-cross-target.js</p></body></html>'''.encode())
 content['/native-worker-failures.js']=('text/javascript',WORKER_FAILURES)
 for mode in ('starting','running'):
  content[f'/native-worker-navigation-{mode}.html']=('text/html',f'''<!doctype html><html><head><script defer src="/native-worker-navigation.js"></script></head><body data-mode="{mode}">Worker navigation</body></html>'''.encode())
 content['/native-worker-navigation.js']=('text/javascript',WORKER_NAVIGATION)
 content['/native-worker-navigation-result.html']=content['/native-worker.html']
 content['/native-worker-delayed.js']=content['/native-worker.js']
 module='/native-worker-module/'
 content[module+'test.html']=('text/html',f'''<!doctype html><title>Module workers</title><script defer src="{module}test.js"></script><body data-cross="https://10.0.2.2:{cors_port}{module}cross-entry.js">Native module workers</body>'''.encode())
 content[module+'test.js']=('text/javascript',WORKER_MODULE)
 content[module+'real/main.js']=('text/javascript',b'''
import { left } from './left.js';
import { right } from './right.js';
import data from '../data.json' with {type:'json'};
const suffix = await Promise.resolve('worker-native');
const ownLocation = self.location.pathname.endsWith('/real/main.js')
    && import.meta.url.endsWith('/real/main.js')
    && import.meta.resolve('./left.js').endsWith('/real/left.js');
self.onmessage = event => self.postMessage(
    ownLocation ? 'pong:' + event.data + ':' + left + '-' + right + '-' + data.words + ':' + suffix : 'wrong URL');
self.postMessage('ready');
''')
 content[module+'real/left.js']=('text/javascript',b"import { shared } from '../shared.js';export const left=shared;")
 content[module+'real/right.js']=('text/javascript',b"import { shared } from '../shared.js';export const right=shared;")
 content[module+'shared.js']=('text/javascript',b"export const shared='shared';")
 content[module+'data.json']=('application/json',b'{"words":"json"}')
 content[module+'missing.js']=('text/javascript',b"import './missing-dep.js';")
 content[module+'mime.js']=('text/javascript',b"import './text.txt';")
 content[module+'text.txt']=('text/plain',b"export const unused=1;")
 content[module+'cross-import.js']=('text/javascript',f"import 'https://10.0.2.2:{cors_port}{module}cross-dep.js';".encode())
 content[module+'csp.js']=('text/javascript',b"import './blocked/csp.js';")
 content[module+'csp-json.js']=('text/javascript',b"import './blocked/data.json' with {type:'json'};")
 content[module+'blocked/data.json']=('application/json',b'{}')
 content[module+'csp-redirect.js']=('text/javascript',b"import './redirect-dep.js';")
 content[module+'oversized.js']=('text/javascript',b'/*'+b' '*(256*1024)+b'*/')
 content[module+'failed-siblings.js']=('text/javascript',b"import './missing-first.js';import './unused-after-failure.js';")
 content[module+'unused-after-failure.js']=('text/javascript',b"self.postMessage('stale worker ran');")
 for name in ('cross-entry.js','cross-dep.js','blocked/csp.js','blocked/redirect.js'):
  content[module+name]=('text/javascript',b"self.postMessage('should not run');")
 content[module+'pass.txt']=('text/plain',b'passed')
 worker_fetch='/native-worker-fetch/'
 for page in ('test.html','blocked.html'):
  content[worker_fetch+page]=('text/html',b'<!doctype html><title>Worker Fetch</title><script defer src="page.js"></script><p>Worker Fetch</p>')
 content[worker_fetch+'page.js']=('text/javascript',WORKER_FETCH_PAGE)
 content[worker_fetch+'worker.js']=('text/javascript',WORKER_FETCH_SCRIPT.replace(b'__CROSS_ORIGIN__',f'https://10.0.2.2:{cors_port}'.encode()))
 content[worker_fetch+'blocked.js']=('text/javascript',b"fetch('blocked-target.txt').then(()=>postMessage('CSP allowed request'),error=>postMessage(error.name==='TypeError'?'ok':String(error)))")
 worker_timers='/native-worker-timers/'
 content[worker_timers+'test.html']=('text/html',b'<!doctype html><title>Worker timers</title><script defer src="page.js"></script><p>Worker timers</p>')
 content[worker_timers+'page.js']=('text/javascript',WORKER_TIMER_PAGE)
 content[worker_timers+'timers.js']=('text/javascript',WORKER_TIMER_SCRIPT)
 content[worker_timers+'replacement.js']=('text/javascript',b"setTimeout(() => postMessage('replacement ready'), 15000);")
 for name in ('pass.txt','retired.txt'):
  content[worker_timers+name]=('text/plain',b'worker timer fixture')
 worker_pool='/native-worker-pool/'
 dynamic='/native-worker-dynamic/'
 content[dynamic+'test.html']=('text/html',b'<!doctype html><title>Worker dynamic import</title><script defer src="page.js"></script><p>Worker dynamic import</p>')
 content[dynamic+'page.js']=('text/javascript',WORKER_DYNAMIC_PAGE)
 cross_url=f'https://10.0.2.2:{cors_port}{dynamic}denied.js'.encode()
 content[dynamic+'classic.js']=('text/javascript',WORKER_DYNAMIC_CLASSIC.replace(b"'./outside.js'",b"'"+cross_url+b"'"))
 content[dynamic+'module.js']=('text/javascript',WORKER_DYNAMIC_MODULE)
 content[dynamic+'nested.js']=('text/javascript',b"import {value} from './nested-value.js'; export const answer = await Promise.resolve(value);")
 content[dynamic+'nested-value.js']=('text/javascript',b'export const value = 42;')
 content[dynamic+'value.json']=('application/json',b'42')
 content[dynamic+'mime.js']=('text/plain',b'export default false;')
 content[dynamic+'denied.js']=('text/javascript',b'export default false;')
 content[dynamic+'pass.txt']=('text/plain',b'passed')
 for i in range(30):
  content[dynamic+f'quota-{i}.js']=('text/javascript',f'export default {i};'.encode())
 content[worker_pool+'test.html']=('text/html',b'<!doctype html><title>Concurrent workers</title><script defer src="page.js"></script><p>Concurrent workers</p>')
 content[worker_pool+'page.js']=('text/javascript',WORKER_POOL_PAGE)
 content[worker_pool+'first.js']=('text/javascript',b"fetch('held.txt').then(()=>fetch('stale.txt'));")
 content[worker_pool+'second.js']=('text/javascript',WORKER_POOL_SECOND)
 content[worker_pool+'replacement.js']=('text/javascript',b"setTimeout(() => postMessage('replacement active'), 20);")
 content[worker_pool+'excess.js']=('text/javascript',b"postMessage('unexpected third worker');")
 for name,value in (('after.txt',b'second after terminate'),('still.txt',b'second still active'),
                    ('pass.txt',b'passed'),('stale.txt',b'unexpected stale worker')):
  content[worker_pool+name]=('text/plain',value)
 for name in ('pass.txt','blocked-pass.txt','after-abort.txt','blocked-target.txt','no-cors.txt'):
  content[worker_fetch+name]=('text/plain',b'worker fetch fixture')
 content['/native-worker-parallel.html']=('text/html',b'<!doctype html><title>Concurrent worker HTTPS</title><script defer src="/native-worker-parallel.js"></script><p>Concurrent worker HTTPS</p>')
 content['/native-worker-parallel.js']=('text/javascript',WORKER_PARALLEL)
 content['/native-worker-parallel-held.js']=content['/native-worker.js']
 for path in ('/native-worker-roundtrip-pass.txt','/native-worker-recovery-pass.txt'):
  content[path]=('text/plain',b'passed')
 content['/native-worker-text.txt']=('text/plain',content['/native-worker.js'][1])
 for path in ('/native-worker-cross-target.js','/native-worker-redirect-target.js'):
  content[path]=content['/native-worker.js']
 content['/native.xhtml']=('application/xhtml+xml',b'''<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Native XHTML</title></head><body><h1>Ladybird XML document</h1><div id="xhtml-box" style="width:80px;height:24px">XML parsed by upstream LibXML</div><script><![CDATA[
const root=document.documentElement, box=document.querySelector('#xhtml-box');
__httpsCheck('xml-document-instance',document instanceof Document,document.constructor.name+':'+document.contentType);
__httpsCheck('xml-content-type',document.contentType==='application/xhtml+xml',document.contentType);
__httpsCheck('xml-namespaces',root.localName==='html'&&root.namespaceURI==='http://www.w3.org/1999/xhtml'&&box&&box.namespaceURI==='http://www.w3.org/1999/xhtml',String([root.localName,root.namespaceURI,box&&box.namespaceURI]));
__httpsCheck('xml-text-content',box&&box.textContent==='XML parsed by upstream LibXML',box&&box.textContent);
const rect=box&&box.getBoundingClientRect();
__httpsCheck('xml-layout',!!rect&&rect.width===80&&rect.height===24,String(rect&&[rect.width,rect.height]));
]]></script></body></html>''')
 content['/native-domparser.html']=('text/html',b'''<!doctype html><html><head><title>Native DOMParser</title></head><body><h1>Upstream DOMParser</h1><script>
function check(name,ok,detail){__httpsCheck(name,ok,detail);if(!ok)throw new Error(name+': '+detail);}
check('domparser-global',typeof DOMParser==='function',typeof DOMParser);
const parser=new DOMParser();
const html=parser.parseFromString('<!doctype html><main id="html-result"><p>parsed html</p></main>','text/html');
check('domparser-html-document',html instanceof Document&&html.contentType==='text/html'&&html.getElementById('html-result').textContent==='parsed html',html.contentType);
const xml=parser.parseFromString('<root xmlns="urn:nexatrode:test"><leaf>parsed xml</leaf></root>','application/xml');
check('domparser-xml-document',xml instanceof Document&&xml.contentType==='application/xml'&&xml.documentElement.namespaceURI==='urn:nexatrode:test'&&xml.documentElement.textContent==='parsed xml',xml.contentType+':'+xml.documentElement.namespaceURI);
const malformed=parser.parseFromString('<root>','application/xml');
check('domparser-malformed-recovery',malformed.contentType==='application/xml'&&malformed.documentElement.localName==='parsererror',malformed.documentElement.localName);
const textXml=parser.parseFromString('<feed><entry>text XML</entry></feed>','text/xml');
check('domparser-text-xml',textXml.contentType==='text/xml'&&textXml.documentElement.localName==='feed'&&textXml.documentElement.textContent==='text XML',textXml.contentType);
const xhtml=parser.parseFromString('<html xmlns="http://www.w3.org/1999/xhtml"><body><p id="x">XHTML</p></body></html>','application/xhtml+xml');
check('domparser-xhtml',xhtml.contentType==='application/xhtml+xml'&&xhtml.documentElement.namespaceURI==='http://www.w3.org/1999/xhtml'&&xhtml.getElementById('x').textContent==='XHTML',xhtml.contentType);
const svg=parser.parseFromString('<svg xmlns="http://www.w3.org/2000/svg"><path id="shape" d="M0 0L2 2"/></svg>','image/svg+xml');
check('domparser-svg',svg.contentType==='image/svg+xml'&&svg.documentElement.localName==='svg'&&svg.getElementById('shape').namespaceURI==='http://www.w3.org/2000/svg',svg.contentType);
let serialized=new XMLSerializer().serializeToString(svg.documentElement);
check('xmlserializer-global-and-namespace',typeof XMLSerializer==='function'&&serialized.includes('xmlns="http://www.w3.org/2000/svg"')&&serialized.includes('d="M0 0L2 2"'),serialized);
const roundTrip=parser.parseFromString(serialized,'image/svg+xml');
check('xmlserializer-svg-roundtrip',roundTrip.documentElement.namespaceURI==='http://www.w3.org/2000/svg'&&roundTrip.getElementById('shape').getAttribute('d')==='M0 0L2 2',roundTrip.documentElement.localName);
const xmlEscaping=parser.parseFromString('<root/>','application/xml');xmlEscaping.documentElement.textContent='A&B < C';
check('xmlserializer-escapes-text',new XMLSerializer().serializeToString(xmlEscaping.documentElement)==='<root>A&amp;B &lt; C</root>',new XMLSerializer().serializeToString(xmlEscaping.documentElement));
const largeXml=parser.parseFromString('<root/>','application/xml');largeXml.documentElement.textContent='x'.repeat(65537);let serializationRejected=false;
try{new XMLSerializer().serializeToString(largeXml.documentElement);}catch(error){serializationRejected=error.name==='QuotaExceededError';}
check('xmlserializer-output-bound',serializationRejected,serializationRejected?'QuotaExceededError':'not rejected');
let unsupportedTypeRejected=false;
try{parser.parseFromString('<root/>','text/plain');}catch(error){unsupportedTypeRejected=error.name==='TypeError';}
check('domparser-unsupported-type',unsupportedTypeRejected,unsupportedTypeRejected?'TypeError':'not rejected');
let large='';for(let i=0;i<65537;i++)large+='x';let rejected=false;
try{parser.parseFromString(large,'text/html');}catch(error){rejected=error.name==='QuotaExceededError';}
check('domparser-input-bound',rejected,rejected?'QuotaExceededError':'not rejected');
</script></body></html>''')
 content['/native-wasm.html']=('text/html',b'''<!doctype html><html><head><title>Native WebAssembly</title></head><body><h1>UPSTREAM WEBASSEMBLY</h1><p id="status">Testing upstream WebAssembly.</p><script>
function check(name,ok,detail){__httpsCheck(name,ok,detail);if(!ok)throw new Error(name+': '+detail);}
check('wasm-global',typeof WebAssembly==='object'&&typeof WebAssembly.validate==='function'&&typeof WebAssembly.Module==='function',String(typeof WebAssembly)+','+typeof WebAssembly.validate+','+typeof WebAssembly.Module+','+Object.getOwnPropertyNames(WebAssembly).join(','));
const bytes=new Uint8Array([0,97,115,109,1,0,0,0,1,7,1,96,2,127,127,1,127,3,2,1,0,7,10,1,6,97,110,115,119,101,114,0,0,10,9,1,7,0,32,0,32,1,106,11]);
check('wasm-validate-valid',WebAssembly.validate(bytes),'valid i32.add module rejected');
const module=new WebAssembly.Module(bytes);
const instance=new WebAssembly.Instance(module);
check('wasm-call-export',instance.exports.answer(19,23)===42,String(instance.exports.answer(19,23)));
const importedBytes=new Uint8Array([0,97,115,109,1,0,0,0,1,7,1,96,2,127,127,1,127,2,11,1,3,101,110,118,3,97,100,100,0,0,3,2,1,0,7,10,1,6,97,110,115,119,101,114,0,1,10,10,1,8,0,32,0,32,1,16,0,11]);
const importedModule=new WebAssembly.Module(importedBytes);const importedInstance=new WebAssembly.Instance(importedModule,{env:{add:(left,right)=>left+right}});
check('wasm-imported-function',importedInstance.exports.answer(19,23)===42,String(importedInstance.exports.answer(19,23)));
const loopBytes=new Uint8Array([0,97,115,109,1,0,0,0,1,4,1,96,0,0,3,2,1,0,7,8,1,4,115,112,105,110,0,0,10,9,1,7,0,3,64,12,0,11,11]);
const loopInstance=new WebAssembly.Instance(new WebAssembly.Module(loopBytes));let loopLimited=false;
try{loopInstance.exports.spin();}catch(error){loopLimited=error instanceof WebAssembly.RuntimeError;}
check('wasm-instruction-budget',loopLimited,loopLimited?'infinite loop trapped':'infinite loop returned without trap');
const memory=new WebAssembly.Memory({initial:1,maximum:2});new Uint32Array(memory.buffer)[0]=0x1234;
check('wasm-memory-growth',memory.grow(1)===1&&memory.buffer.byteLength===131072&&new Uint32Array(memory.buffer)[0]===0x1234,String(memory.buffer.byteLength));
let oversizedMemoryRejected=false;try{new WebAssembly.Memory({initial:257,maximum:257});}catch(error){oversizedMemoryRejected=error instanceof TypeError||error instanceof RangeError;}
check('wasm-memory-bound',oversizedMemoryRejected,oversizedMemoryRejected?'over-16MiB memory rejected':'oversized memory was accepted');
const invalid=new Uint8Array([0,97,115,109,1,0,0,0,0]);
check('wasm-validate-invalid',WebAssembly.validate(invalid)===false,'invalid module accepted');
let invalidRejected=false;try{new WebAssembly.Module(invalid);}catch(error){invalidRejected=error instanceof WebAssembly.CompileError;}
check('wasm-compile-error',invalidRejected,'invalid module did not throw CompileError');
Promise.resolve(WebAssembly.compile(bytes)).then(async compiled=>{
 check('wasm-async-compile',compiled instanceof WebAssembly.Module,'compile() returned wrong value');
 const asyncInstance=await WebAssembly.instantiate(compiled);
 check('wasm-async-instantiate',asyncInstance.exports.answer(20,22)===42,'async export returned wrong result');
 document.getElementById('status').textContent='UPSTREAM WEBASSEMBLY PASSED';
 check('wasm-complete',true);
}).catch(error=>{__httpsCheck('wasm-async-error',false,error.name+': '+error.message);throw error;});
</script><script src="/native-wasm-memory.js"></script><script src="/native-wasm-imports.js"></script></body></html>''')
 content['/native-wasm-memory.js']=('text/javascript',b'''const aggregateMemories=[new WebAssembly.Memory({initial:64,maximum:64}),new WebAssembly.Memory({initial:64,maximum:64}),new WebAssembly.Memory({initial:64,maximum:64})];
check('wasm-aggregate-memory-alloc',aggregateMemories.every(memory=>memory.buffer.byteLength===4194304),'three 4MiB memories did not allocate');
const growingMemory=new WebAssembly.Memory({initial:32,maximum:64});let aggregateGrowthRejected=false;
try{growingMemory.grow(32);}catch(error){aggregateGrowthRejected=error instanceof RangeError||error instanceof TypeError;}
check('wasm-aggregate-memory-grow',aggregateGrowthRejected,aggregateGrowthRejected?'process-wide memory cap rejected growth':'growth exceeded aggregate memory cap');
let aggregateAllocationRejected=false;try{new WebAssembly.Memory({initial:256,maximum:256});}catch(error){aggregateAllocationRejected=error instanceof TypeError||error instanceof RangeError;}
check('wasm-aggregate-memory-limit',aggregateAllocationRejected,aggregateAllocationRejected?'process-wide memory cap rejected allocation':'allocation exceeded aggregate memory cap');
''')
 content['/native-wasm-imports.js']=('text/javascript',b'''check('wasm-import-script-start',true,'import script started');
const importBytes=new Uint8Array([0,97,115,109,1,0,0,0,2,40,3,3,101,110,118,6,109,101,109,111,114,121,2,1,1,2,3,101,110,118,1,103,3,127,0,3,101,110,118,5,116,97,98,108,101,1,112,1,1,2,7,27,3,6,109,101,109,111,114,121,2,0,6,103,108,111,98,97,108,3,0,5,116,97,98,108,101,1,0]);
__httpsCheck('wasm-import-module-before',true,'about to construct imported module');
const importModule=new WebAssembly.Module(importBytes);
__httpsCheck('wasm-import-module-after',true,'imported module constructed');
const descriptors=WebAssembly.Module.imports(importModule), exportDescriptors=WebAssembly.Module.exports(importModule);
check('wasm-import-descriptors',descriptors.length===3&&descriptors[0].kind==='memory'&&descriptors[1].kind==='global'&&descriptors[2].kind==='table',JSON.stringify(descriptors));
check('wasm-export-descriptors',exportDescriptors.length===3&&exportDescriptors[0].kind==='memory'&&exportDescriptors[1].kind==='global'&&exportDescriptors[2].kind==='table',JSON.stringify(exportDescriptors));
const importedMemory=new WebAssembly.Memory({initial:1,maximum:2});
check('wasm-import-memory-created',importedMemory instanceof WebAssembly.Memory,String(importedMemory));
const importedGlobal=new WebAssembly.Global({value:'i32',mutable:false},7);
check('wasm-import-global-created',importedGlobal instanceof WebAssembly.Global,String(importedGlobal));
const importedTable=new WebAssembly.Table({element:'anyfunc',initial:1,maximum:2});
check('wasm-import-table-created',importedTable instanceof WebAssembly.Table,String(importedTable));
check('wasm-import-memory-store-live',importedMemory.grow(0)===1,'imported memory store address is live');
const tableOnlyBytes=new Uint8Array([0,97,115,109,1,0,0,0,2,16,1,3,101,110,118,5,116,97,98,108,101,1,112,1,1,2,7,9,1,5,116,97,98,108,101,1,0]);
const tableOnlyInstance=new WebAssembly.Instance(new WebAssembly.Module(tableOnlyBytes),{env:{table:importedTable}});
check('wasm-table-only-import',tableOnlyInstance.exports.table===importedTable,String(tableOnlyInstance.exports.table===importedTable));
const wasmUleb=value=>{const out=[];do{let byte=value&127;value>>>=7;if(value)byte|=128;out.push(byte);}while(value);return out;};
const wasmName=value=>[...wasmUleb(value.length),...Array.from(value,c=>c.charCodeAt(0))];
const wasmSection=(id,payload)=>[id,...wasmUleb(payload.length),...payload];
const wasmImportCase=(name,kind,type)=>{
 const importEntry=[...wasmName('env'),...wasmName(name),kind,...type];
 const moduleBytes=new Uint8Array([0,97,115,109,1,0,0,0,...wasmSection(2,[1,...importEntry])]);
 const object={memory:importedMemory,g:importedGlobal,table:importedTable}[name];
 const instance=new WebAssembly.Instance(new WebAssembly.Module(moduleBytes),{env:{[name]:object}});
 return instance instanceof WebAssembly.Instance;
};
check('wasm-memory-only-import',wasmImportCase('memory',2,[1,1,2]),'memory-only module instantiated');
check('wasm-global-only-import',wasmImportCase('g',3,[127,0]),'global-only module instantiated');
// WebAssembly indices are counted in separate index spaces by external kind.
// This module has one imported memory and one imported global, so both export
// indices are zero even though the imports appear at different section slots.
check('wasm-memory-global-imports',(()=>{const names=['memory','g'],kinds=[2,3],types=[[1,1,2],[127,0]];const imports=names.map((name,i)=>[...wasmName('env'),...wasmName(name),kinds[i],...types[i]]);const exports=names.map((name,i)=>[...wasmName(name),kinds[i],0]);const bytes=new Uint8Array([0,97,115,109,1,0,0,0,...wasmSection(2,[2,...imports.flat()]),...wasmSection(7,[2,...exports.flat()])]);const x=new WebAssembly.Instance(new WebAssembly.Module(bytes),{env:{memory:importedMemory,g:importedGlobal}}).exports;return x.memory===importedMemory&&x.g===importedGlobal;})(),'memory/global wrapper identity');
const nonfunctionInstance=new WebAssembly.Instance(importModule,{env:{memory:importedMemory,g:importedGlobal,table:importedTable}});
check('wasm-nonfunction-imports',nonfunctionInstance instanceof WebAssembly.Instance,'instance construction failed');
const exportedMemory=nonfunctionInstance.exports.memory, exportedGlobal=nonfunctionInstance.exports.global, exportedTable=nonfunctionInstance.exports.table;
const wrapperIdentity=[exportedMemory===importedMemory,exportedGlobal===importedGlobal,exportedTable===importedTable];
__httpsCheck('wasm-nonfunction-export-wrapper-identity',wrapperIdentity.every(Boolean),JSON.stringify(wrapperIdentity));
check('wasm-table-export-wrapper-identity',wrapperIdentity[2],JSON.stringify(wrapperIdentity));
const oldTableLength=importedTable.length, oldMemoryBytes=importedMemory.buffer.byteLength;
importedMemory.grow(1);importedTable.grow(1);
check('wasm-nonfunction-shared-state',exportedMemory.buffer.byteLength===oldMemoryBytes+65536&&exportedGlobal.value===7&&exportedTable.length===oldTableLength+1,JSON.stringify([exportedMemory.buffer.byteLength,exportedGlobal.value,exportedTable.length]));
let badImportRejected=false;try{new WebAssembly.Instance(importModule,{env:{memory:{},g:importedGlobal,table:importedTable}});}catch(error){badImportRejected=error instanceof WebAssembly.LinkError;}
check('wasm-nonfunction-import-type-error',badImportRejected,badImportRejected?'wrong memory import rejected':'wrong memory import accepted');
 ''')
 if os.getenv('LADYBIRD_SITE_DISPLAYLIST_GRADIENT_CANDIDATE'):
  content['/displaylist-gradient.html']=('text/html',b'''<!doctype html><html><head><title>Upstream display-list paint</title><style>body{margin:0}#gradient{display:block;width:240px;height:48px;background-image:linear-gradient(90deg,red 0%,red 30%,blue 70%,blue 100%)}#rounded{display:block;width:80px;height:48px;background-color:#00ff00;border-top-left-radius:18px;border-top-right-radius:18px;border-bottom-right-radius:18px;border-bottom-left-radius:18px}#radial{display:block;width:80px;height:48px;background-image:radial-gradient(ellipse at center,#ffff00 0%,#ff00ff 100%)}#roundedclip{display:block;width:80px;height:48px;background-image:linear-gradient(#00ffff,#00ffff);border-radius:18px}#shadow{display:block;width:80px;height:48px;background-color:#111111;border-radius:10px;box-shadow:0 0 12px 6px #ff8000}#conic{display:block;width:80px;height:48px;background-image:conic-gradient(red 0deg 44deg,green 45deg 134deg,blue 135deg 224deg,yellow 225deg 314deg,red 315deg 360deg)}#inset{display:block;width:120px;height:80px;background-color:#111111;border-radius:10px;box-shadow:inset 0 0 8px 2px #ff8000}#stroke-demo{display:block;width:16px;height:16px}#path-fill-demo{position:absolute;left:550px;top:5px}#blend-under,#blend-over{position:absolute;left:400px;top:5px;width:40px;height:40px}#blend-under{background-color:blue}#blend-over{background-color:red;mix-blend-mode:multiply}#blend-difference-under,#blend-difference-over{position:absolute;left:60px;top:5px;width:40px;height:40px}#blend-difference-under{background-color:blue}#blend-difference-over{background-color:red;mix-blend-mode:difference}#filter-invert,#filter-gray,#filter-chain{position:absolute;top:5px;width:40px;height:40px}#filter-invert{left:120px;background-color:red;filter:invert(1)}#filter-gray{left:180px;background-color:red;filter:grayscale(1)}#filter-chain{left:240px;background-color:red;filter:invert(1) grayscale(1)}#filter-backdrop-under{position:absolute;left:290px;top:60px;width:140px;height:80px;background-image:linear-gradient(90deg,red 0%,red 50%,blue 50%,blue 100%)}#filter-backdrop{position:absolute;left:330px;top:70px;width:60px;height:60px;background-color:rgba(255,255,255,.15);border-radius:12px;backdrop-filter:blur(8px) drop-shadow(2px 2px 3px #ff00ff) invert(1)}#filter-blur,#filter-blur-chain{position:absolute;top:70px;width:40px;height:40px;background-color:red}#filter-blur{left:300px;filter:blur(4px)}#filter-blur-chain{left:360px;filter:invert(1) blur(4px)}#filter-drop-shadow,#filter-shadow-chain{position:absolute;top:130px;width:40px;height:40px;background-color:white}#filter-drop-shadow{left:300px;filter:drop-shadow(6px 4px 3px #00ff00)}#filter-shadow-chain{left:360px;filter:invert(1) drop-shadow(6px 4px 3px #ff00ff)}#filter-text-shadow{position:absolute;left:10px;top:170px;font-size:20px;color:#fff;text-shadow:0 0 5px #ff00ff}@media(max-width:360px){#blend-under,#blend-over{left:10px;top:5px}#filter-backdrop-under{left:0}#filter-backdrop{left:40px}#filter-blur{left:10px}#filter-blur-chain{left:80px}#filter-drop-shadow{left:10px}#filter-shadow-chain{left:80px}}</style><script>addEventListener('load',()=>{let declarations='',computed='';try{for(let i=0;i<document.styleSheets.length;i++){let rules=document.styleSheets[i].cssRules;for(let j=0;j<rules.length;j++)if(rules[j].selectorText==='#filter-invert')declarations=rules[j].style.getPropertyValue('filter');}computed=getComputedStyle(document.getElementById('filter-invert')).getPropertyValue('filter');}catch(e){computed='error:'+e.name;}__httpsCheck('filter-cssom',true,declarations+'|'+computed);let gradientValue=getComputedStyle(document.getElementById('gradient')).getPropertyValue('background-image');__httpsCheck('displaylist-gradient-computed',gradientValue.includes('gradient'),gradientValue);__httpsCheck('displaylist-gradient-loaded',true)})</script></head><body><img id="stroke-demo" src="/vector-stroke.svg"><svg id="path-fill-demo" width="32" height="16" viewBox="0 0 32 16"><defs><linearGradient id="path-fill-gradient" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="32" y2="0"><stop offset="0" stop-color="#ff0000"/><stop offset="1" stop-color="#0000ff"/></linearGradient></defs><path d="M0 0H32V16H0Z" fill="url(#path-fill-gradient)"/></svg><div id="gradient"></div><div id="rounded"></div><div id="radial"></div><div id="roundedclip"></div><div id="shadow"></div><div id="conic"></div><div id="inset"></div><div id="blend-under"></div><div id="blend-over"></div><div id="blend-difference-under"></div><div id="blend-difference-over"></div><div id="filter-invert"></div><div id="filter-gray"></div><div id="filter-chain"></div><div id="filter-backdrop-under"></div><div id="filter-backdrop"></div><div id="filter-blur"></div><div id="filter-blur-chain"></div><div id="filter-drop-shadow"></div><div id="filter-shadow-chain"></div><p id="filter-text-shadow">Nexa</p><p>Display-list paint fixture.</p></body></html>''')
  content['/vector-stroke.svg']=('image/svg+xml',b'''<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><path d="M2 8 L14 8" fill="none" stroke="#ff00ff" stroke-width="4"/></svg>''')
  content['/path-fill-gradient.svg']=('image/svg+xml',b'''<svg xmlns="http://www.w3.org/2000/svg" width="32" height="16" viewBox="0 0 32 16"><defs><linearGradient id="fill" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="32" y2="0"><stop offset="0" stop-color="#ff0000"/><stop offset="1" stop-color="#0000ff"/></linearGradient></defs><path d="M0 0H32V16H0Z" fill="url(#fill)"/></svg>''')
  content['/path-fill-gradient.html']=('text/html',b'''<!doctype html><html><head><style>body{margin:0}ul{margin:8px;padding-left:28px;font-size:24px}svg{display:block;width:32px;height:16px}path{fill:url(#fill)}</style><script>addEventListener('load',()=>{const p=document.querySelector('svg path');const g=document.getElementById('fill');if(p)p.setAttribute('fill','url(#fill)');const fill=p?getComputedStyle(p).getPropertyValue('fill'):'missing';__httpsCheck('svg-path-dom',!!p&&p.namespaceURI==='http://www.w3.org/2000/svg',p?p.namespaceURI:'missing');__httpsCheck('svg-path-class',!!p&&p.constructor.name==='SVGPathElement',p?p.constructor.name+'|'+p.getAttribute('d'):'missing');__httpsCheck('svg-path-instance',!!p&&p.constructor.name==='SVGPathElement'&&p instanceof p.constructor,p?p.constructor.name:'missing');__httpsCheck('svg-gradient-class',!!g&&g.constructor.name==='SVGLinearGradientElement',g?g.constructor.name:'missing');__httpsCheck('svg-gradient-stops',!!g&&g.querySelectorAll('stop').length===2,g?g.querySelectorAll('stop').length:'missing');__httpsCheck('svg-path-computed-fill',(fill==='url(#fill)'||fill==='url(\"#fill\")'),fill);__httpsCheck('svg-path-api',!!p&&typeof p.getTotalLength==='function'&&typeof p.getBBox==='function',p?typeof p.getTotalLength+'|'+typeof p.getBBox:'missing');const made=document.createElementNS('http://www.w3.org/2000/svg','path');__httpsCheck('svg-path-factory',made.constructor.name==='SVGPathElement',made.constructor.name);const r=p?p.getBoundingClientRect():null;__httpsCheck('svg-path-layout',!!r&&r.width>0&&r.height>0,r?`${r.x},${r.y},${r.width},${r.height}`:'missing')})</script></head><body><ul><li>Path test</li></ul><svg xmlns="http://www.w3.org/2000/svg" width="32" height="16" viewBox="0 0 32 16"><defs><linearGradient id="fill" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="32" y2="0"><stop offset="0" stop-color="#ff0000"/><stop offset="1" stop-color="#0000ff"/></linearGradient><radialGradient id="stroke-radial" gradientUnits="userSpaceOnUse" cx="16" cy="8" r="16"><stop offset="0" stop-color="#00ff00"/><stop offset="1" stop-color="#0000ff"/></radialGradient></defs><path d="M0 0H32V16H0Z" fill="url(#fill)"/><path d="M0 8H32" fill="none" stroke="url(#fill)" stroke-width="4"/><path d="M0 12H32" fill="none" stroke="url(#stroke-radial)" stroke-width="2"/></svg><svg xmlns="http://www.w3.org/2000/svg" width="32" height="16" viewBox="0 0 32 16"><defs><pattern id="tiles" x="0" y="0" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="2" height="4" fill="#ff0000"/><rect x="2" width="2" height="4" fill="#0000ff"/></pattern></defs><path d="M0 0H32V16H0Z" fill="url(#tiles)"/></svg></body></html>''')
  # Reserve a separate phone probe away from the overlapping filter and
  # text-shadow samples. Keep the original page for standalone blend tests.
  mime,page=content['/displaylist-gradient.html']
  content['/displaylist-mobile.html']=(mime,page.replace(b'</style>',b'#roundedclip{position:absolute;left:200px;top:350px}</style>'))
 if os.getenv('LADYBIRD_SITE_DISPLAYLIST_CONTEXT_CANDIDATE'):
  content['/displaylist-context.html']=('text/html',b'''<!doctype html><html><head><title>Upstream opacity and transform contexts</title><style>body{margin:0}#translated{display:block;width:40px;height:30px;background-color:#00ff00;transform:translate(10px,5px)}#scaled{display:block;width:20px;height:16px;margin:10px 0 0 20px;background-color:#00ffff;transform:scale(2,1)}#rotated{display:block;width:20px;height:30px;margin-left:20px;background-color:#ffff00;transform:rotate(90deg)}#opaque{display:block;width:80px;height:48px;background-color:#ff0000}#translucent{display:block;width:80px;height:48px;background-color:#ff0000;opacity:.5}#shadow-text{display:block;font-size:24px;color:#000;text-shadow:4px 4px 3px #ff00ff}#scroll-area{display:block;width:100px;height:60px;overflow-x:scroll;overflow-y:scroll}#scroll-content{width:180px;height:120px;background-color:#88aa44}</style><script>addEventListener('load',()=>{let a=document.getElementById('scroll-area'),c=document.getElementById('scroll-content'),ar=a.getBoundingClientRect(),cr=c.getBoundingClientRect();__httpsCheck('displaylist-context-loaded',true);__httpsCheck('scrollbar-overflow-computed',getComputedStyle(a).getPropertyValue('overflow-y')==='scroll');__httpsCheck('scrollbar-area-size',ar.width===100&&ar.height===60);__httpsCheck('scrollbar-content-overflows',cr.width>ar.width&&cr.height>ar.height)})</script></head><body><div id="translated"></div><div id="scaled"></div><div id="rotated"></div><div id="opaque"></div><div id="translucent"></div><p>Visual-context fixture.</p><p id="shadow-text">Visible text shadow.</p><div id="scroll-area"><div id="scroll-content"></div></div></body></html>''')
 content['/history-api.html']=('text/html',b'''<!doctype html><html><body><h1>UPSTREAM HISTORY API</h1><p id="status">Testing History API.</p><script>
const status=document.getElementById('status');
const initialLength=history.length;
function check(name,ok,detail){__httpsCheck(name,ok,detail);if(!ok)throw new Error(name+': '+detail);}
try{
 check('history-api-present',typeof History==='function'&&history instanceof History&&typeof history.pushState==='function'&&typeof history.replaceState==='function',typeof History);
 history.pushState({step:1},'','#one');
 check('history-push-one',location.hash==='#one'&&history.state.step===1&&history.length===initialLength+1,String([location.hash,history.state.step,history.length]));
 history.pushState({step:2},'','#two');
 check('history-push-two',location.hash==='#two'&&history.state.step===2&&history.length===initialLength+2,String([location.hash,history.state.step,history.length]));
 history.replaceState({step:2,replaced:true},'','#two');
 check('history-replace-state',history.state.step===2&&history.state.replaced===true&&history.length===initialLength+2,String([history.state.step,history.state.replaced,history.length]));
 window.addEventListener('popstate',function onBack(event){
  check('history-popstate-back',location.hash==='#one'&&history.state.step===1&&event.state.step===1,String([location.hash,history.state.step,event.state.step]));
  window.addEventListener('popstate',function onForward(forwardEvent){
   let ok=location.hash==='#two'&&history.state.step===2&&history.state.replaced===true&&forwardEvent.state.replaced===true;
   check('history-popstate-forward',ok,String([location.hash,history.state.step,history.state.replaced]));
   status.textContent=ok?'UPSTREAM HISTORY API PASSED':'History API failed';
   __httpsCheck('history-api-complete',ok);
  },{once:true});
  history.forward();
 },{once:true});
 history.back();
}catch(error){__httpsCheck('history-api-exception',false,error.name+': '+error.message);throw error;}
</script></body></html>''')
 content['/textarea.html']=('text/html',b'''<!doctype html><html><head><title>Native textarea input</title><style>textarea{display:block;width:360px;height:90px}button{display:block;width:220px;height:36px}</style></head><body><h1>Native textarea</h1><textarea id="notes" maxlength="8">Start</textarea><button id="finish" type="button">Finish editing</button><script>
const notes=document.getElementById('notes');let typed=0,before=0,changed=0,selectionChanges=0;
notes.setSelectionRange(1,3,'backward');__httpsCheck('textarea-set-range-api',notes.selectionStart===1&&notes.selectionEnd===3&&notes.selectionDirection==='backward',String([notes.selectionStart,notes.selectionEnd,notes.selectionDirection]));
notes.addEventListener('selectionchange',()=>selectionChanges++);
notes.addEventListener('beforeinput',e=>{if(!e.isTrusted||!['insertText','insertLineBreak','deleteContentBackward','deleteContentForward'].includes(e.inputType))throw new Error('bad beforeinput');before++;if(e.data==='!')e.preventDefault();});
notes.addEventListener('keydown',e=>{if(e.key==='y')__httpsCheck('textarea-selection-api',notes.selectionStart===5&&notes.selectionEnd===6&&notes.selectionDirection==='backward',String([notes.selectionStart,notes.selectionEnd,notes.selectionDirection]));});
notes.addEventListener('input',e=>{if(!e.isTrusted)throw new Error('untrusted input');typed++;});
notes.addEventListener('change',e=>{if(!e.isTrusted)throw new Error('untrusted change');changed++;__httpsCheck('textarea-change',notes.value==='Sarty\\nz'&&typed===7&&before===8&&changed===1,String([notes.value,typed,before,changed]));});
document.getElementById('finish').addEventListener('click',()=>__httpsCheck('textarea-button',notes.value==='Sarty\\nz'&&changed===1&&selectionChanges>0,String([notes.value,changed,selectionChanges])));
__httpsCheck('textarea-ready',notes.value==='Start'&&notes.form===null&&notes.maxLength===8);
</script></body></html>''')
 content['/textarea-pointer.html']=('text/html',b'''<!doctype html><html><head><title>Native textarea pointer caret</title><style>textarea{display:block;width:360px;height:90px}</style></head><body><h1>Native textarea pointer caret</h1><textarea id="pointer-notes">abcdefghijabcdefghij</textarea><script>
const notes=document.getElementById('pointer-notes');
notes.addEventListener('keydown',event=>{if(event.key==='ArrowRight'){const start=notes.selectionStart,end=notes.selectionEnd;__httpsCheck('textarea-pointer-caret',start===end&&start>0&&start<notes.value.length,String([start,end,notes.value.length]));}});
__httpsCheck('textarea-pointer-ready',notes.value==='abcdefghijabcdefghij');
</script></body></html>''')
 content['/unicode-text.html']=('text/html','''<!doctype html><html><head><title>Native Unicode text input</title><style>textarea{display:block;width:320px;height:90px}</style></head><body><h1>Native Unicode text input</h1><textarea id="unicode-notes"></textarea><script>
const notes=document.getElementById('unicode-notes'),before=[],inputs=[],expected='é東🙂';
notes.addEventListener('beforeinput',event=>{if(!event.isTrusted)throw new Error('untrusted beforeinput');if(event.inputType==='insertText')before.push(event.data);else if(event.inputType!=='deleteContentBackward'||event.data!==null)throw new Error('invalid delete beforeinput');});
notes.addEventListener('input',event=>{inputs.push(event.data);if(!event.isTrusted)throw new Error('invalid trusted input');if(notes.value===expected)__httpsCheck('unicode-text-insert',before.join('|')==='é|東|🙂'&&inputs.join('|')==='é|東|🙂'&&notes.selectionStart===4&&notes.selectionEnd===4,String([notes.value,before.join('|'),inputs.join('|'),notes.selectionStart,notes.selectionEnd]));if(event.inputType==='deleteContentBackward'&&notes.value==='é東')__httpsCheck('unicode-delete-emoji',notes.value==='é東'&&notes.selectionStart===2&&notes.selectionEnd===2,String([notes.value,notes.selectionStart,notes.selectionEnd]));if(event.inputType==='deleteContentBackward'&&notes.value==='é')__httpsCheck('unicode-delete-cjk',notes.value==='é'&&notes.selectionStart===1&&notes.selectionEnd===1,String([notes.value,notes.selectionStart,notes.selectionEnd]));});
__httpsCheck('unicode-text-ready',notes.value==='');
</script></body></html>'''.encode('utf-8'))
 content['/toggle-controls.html']=('text/html',b'''<!doctype html><html><head><title>Native toggle controls</title><style>input{display:block;width:20px;height:20px}label{display:block}</style></head><body><h1>Native toggle controls</h1><input id="updates" type="checkbox"><label id="updates-label" for="updates">Remember updates</label><input id="choice-a" type="radio" name="choice" checked><label id="choice-a-label" for="choice-a">First choice</label><input id="choice-b" type="radio" name="choice"><label id="choice-b-label" for="choice-b">Second choice</label><p id="toggle-status">Waiting</p><script>
const updates=document.getElementById('updates'),a=document.getElementById('choice-a'),b=document.getElementById('choice-b'),status=document.getElementById('toggle-status');
let toggleInput=0,toggleChange=0,radioInput=0,radioChange=0;
document.getElementById('updates-label').addEventListener('click',e=>__httpsCheck('checkbox-label-click-event',e.isTrusted));
updates.addEventListener('input',e=>{toggleInput++;if(!e.isTrusted||updates.checked!==(toggleInput%2===1))throw new Error('checkbox input event '+JSON.stringify([e.isTrusted,updates.checked,toggleInput]));});
updates.addEventListener('change',e=>{toggleChange++;if(!e.isTrusted||updates.checked!==(toggleChange%2===1))throw new Error('checkbox change event '+JSON.stringify([e.isTrusted,updates.checked,toggleChange]));if(toggleChange===1)__httpsCheck('checkbox-activated',toggleInput===1);if(toggleChange===2)__httpsCheck('checkbox-label-activated',toggleInput===2);if(toggleChange===3)__httpsCheck('checkbox-keyboard-activated',toggleInput===3);});
b.addEventListener('input',e=>{if(!e.isTrusted||!b.checked||a.checked)throw new Error('radio input event');radioInput++;});
b.addEventListener('change',e=>{if(!e.isTrusted||!b.checked||a.checked)throw new Error('radio change event');radioChange++;__httpsCheck('radio-group-activated',radioInput===1&&radioChange===1);status.textContent='Checkbox and radio controls work.';});
__httpsCheck('toggle-controls-ready',updates.type==='checkbox'&&a.type==='radio'&&b.type==='radio'&&a.checked&&!b.checked,JSON.stringify([updates.type,a.type,b.type,updates.checked,a.checked,b.checked,a.defaultChecked,b.defaultChecked]));
</script></body></html>''')
 content['/custom-elements.html']=('text/html',b'''<!doctype html><html><body>
<native-card id="parsed" status="ready"></native-card>
<script>
let constructed=0,connected=0,attributeChanges=[];
class NativeCard extends HTMLElement {
 static get observedAttributes(){return ['status']}
 constructor(){constructed++;super()}
 connectedCallback(){connected++;this.setAttribute('connected','yes')}
 attributeChangedCallback(name,oldValue,newValue){attributeChanges.push(name+':'+oldValue+'>'+newValue)}
}
customElements.define('native-card',NativeCard);
let parsed=document.getElementById('parsed');
__httpsCheck('custom-elements-global',typeof customElements==='object'&&typeof HTMLElement==='function');
__httpsCheck('custom-element-registered',customElements.get('native-card')===NativeCard,typeof customElements.get('native-card'));
__httpsCheck('custom-element-parser-base',parsed instanceof HTMLElement,parsed&&parsed.constructor.name);
__httpsCheck('custom-element-upgrade',parsed instanceof NativeCard&&constructed===1,constructed);
__httpsCheck('custom-element-connected',connected===1&&parsed.getAttribute('connected')==='yes',connected);
__httpsCheck('custom-element-initial-attribute',attributeChanges.includes('status:null>ready'),attributeChanges.join(','));
let created=document.createElement('native-card');created.setAttribute('id','created');document.body.appendChild(created);
// Append and attribute operations queue reactions for the next microtask in
// this native binding profile. Observe them after those reactions drain.
Promise.resolve().then(()=>{
__httpsCheck('custom-element-dynamic-create',created instanceof NativeCard&&constructed===2&&connected===2&&created.getAttribute('connected')==='yes',[constructed,connected,created instanceof NativeCard,created.isConnected,created.getAttribute('connected')].join('|'));
let before=attributeChanges.length;created.setAttribute('status','active');
Promise.resolve().then(()=>{
__httpsCheck('custom-element-attribute-change',attributeChanges.length===before+1&&attributeChanges[attributeChanges.length-1]==='status:null>active',attributeChanges.join(','));
});
});
</script></body></html>''')
 content['/number-controls.html']=('text/html',b'''<!doctype html><html><head><title>Native number controls</title><style>input{display:block;width:240px;height:32px;margin-bottom:12px}</style></head><body><h1>Native number controls</h1><label for="quantity">Quantity</label><input id="quantity" type="number" min="1" max="9" step="2" value="3"><p id="number-status">Waiting</p><script>
const quantity=document.getElementById('quantity');let numberEvents=[];
quantity.addEventListener('beforeinput',event=>{if(!event.isTrusted||event.inputType!=='insertText')throw new Error('untrusted number beforeinput');numberEvents.push('beforeinput');});
quantity.addEventListener('input',event=>{if(!event.isTrusted)throw new Error('untrusted number input');numberEvents.push('input');});
quantity.addEventListener('change',event=>{if(!event.isTrusted)throw new Error('untrusted number change');numberEvents.push('change');if(quantity.value==='5')__httpsCheck('number-arrow-up',numberEvents.slice(-3).join(',')==='beforeinput,input,change',String([quantity.value,numberEvents]));if(quantity.value==='3')__httpsCheck('number-arrow-down',numberEvents.slice(-3).join(',')==='beforeinput,input,change',String([quantity.value,numberEvents]));if(quantity.value==='1')__httpsCheck('number-min-bound',quantity.getAttribute('min')==='1',quantity.value);});
let api=quantity.getAttribute('type')==='number'&&quantity.value==='3'&&quantity.getAttribute('step')==='2';
__httpsCheck('number-controls-ready',api&&quantity.getAttribute('min')==='1'&&quantity.getAttribute('max')==='9',String([api,quantity.value]));
</script></body></html>''')
 content['/range-controls.html']=('text/html',b'''<!doctype html><html><head><title>Native range and validation controls</title><style>input{display:block;width:240px;height:28px;margin:12px 0}</style></head><body><h1>Native range controls</h1><form id="range-form"><label for="level">Level</label><input id="level" type="range" min="0" max="10" step="2" value="4" required></form><form id="pattern-form"><label for="pattern-field">Three uppercase letters</label><input id="pattern-field" type="text" pattern="[A-Z]{3}" value="abc"></form><form id="address-form"><label for="email-field">Email</label><input id="email-field" type="email" value="reader@@example.com"><label for="url-field">Website</label><input id="url-field" type="url" value="not a URL"></form><p id="range-status">Waiting</p><script>
const level=document.getElementById('level'),rangeForm=document.getElementById('range-form'),patternField=document.getElementById('pattern-field'),patternForm=document.getElementById('pattern-form'),emailField=document.getElementById('email-field'),urlField=document.getElementById('url-field'),addressForm=document.getElementById('address-form');let rangeInputs=0,rangeChanges=0,invalidEvents=0,patternInvalidEvents=0,addressInvalidEvents=0;
level.addEventListener('invalid',event=>{if(!event.cancelable||event.bubbles)throw new Error('invalid event flags mismatch');invalidEvents++;});
level.setCustomValidity('');const initialValidity=level.required&&level.willValidate&&level.validity.valid&&level.validationMessage===''&&rangeForm.checkValidity()&&!rangeForm.noValidate;
level.setCustomValidity('fixture custom error');const customValidity=!level.checkValidity()&&!rangeForm.checkValidity()&&level.validity.customError&&level.validationMessage==='fixture custom error'&&invalidEvents===2;
level.setCustomValidity('');const restoredValidity=level.reportValidity()&&level.validity.valid&&level.validationMessage===''&&invalidEvents===2;
__httpsCheck('range-validation-api',initialValidity&&customValidity&&restoredValidity,String([initialValidity,customValidity,restoredValidity,invalidEvents,level.validationMessage]));
patternField.addEventListener('invalid',event=>{if(!event.cancelable||event.bubbles)throw new Error('pattern invalid event flags mismatch');patternInvalidEvents++;});
const patternRejects=!patternField.checkValidity()&&patternForm.checkValidity()===false&&patternField.validity.patternMismatch&&patternField.pattern==='[A-Z]{3}'&&patternField.validationMessage!==''&&patternInvalidEvents===2;
patternField.value='ABC';const patternAccepts=patternField.checkValidity()&&patternForm.checkValidity()&&patternField.validity.valid&&!patternField.validity.patternMismatch&&patternInvalidEvents===2;
__httpsCheck('pattern-validation-api',patternRejects&&patternAccepts,String([patternRejects,patternAccepts,patternInvalidEvents,patternField.validationMessage]));
for(const control of [emailField,urlField])control.addEventListener('invalid',event=>{if(!event.cancelable||event.bubbles)throw new Error('address invalid event flags mismatch');addressInvalidEvents++;});
const addressRejects=emailField.type==='email'&&urlField.type==='url'&&emailField.validity.typeMismatch&&urlField.validity.typeMismatch&&!emailField.checkValidity()&&!urlField.checkValidity()&&addressForm.checkValidity()===false&&addressInvalidEvents===4;
emailField.value='  reader@example.com  ';urlField.value=' https://example.com/path  ';
const addressAccepts=emailField.value==='reader@example.com'&&urlField.value==='https://example.com/path'&&!emailField.validity.typeMismatch&&!urlField.validity.typeMismatch&&emailField.checkValidity()&&urlField.checkValidity()&&addressForm.checkValidity()&&addressInvalidEvents===4;
__httpsCheck('email-url-validation-api',addressRejects&&addressAccepts,String([addressRejects,addressAccepts,addressInvalidEvents,emailField.value,urlField.value]));
level.addEventListener('input',event=>{if(!event.isTrusted)throw new Error('untrusted range input');rangeInputs++;if(level.value==='6')__httpsCheck('range-keyboard-step',rangeInputs===1&&level.valueAsNumber===6&&level.min==='0'&&level.max==='10'&&level.step==='2',String([level.value,level.valueAsNumber,rangeInputs]));if(level.value==='8')__httpsCheck('range-pointer-step',rangeInputs>=2&&level.valueAsNumber===8,String([level.value,level.valueAsNumber,rangeInputs]));});
level.addEventListener('change',event=>{if(!event.isTrusted)throw new Error('untrusted range change');rangeChanges++;if(level.value==='6')__httpsCheck('range-keyboard-commit',rangeChanges===1,String([level.value,rangeChanges]));if(level.value==='8')__httpsCheck('range-pointer-commit',rangeChanges===2,String([level.value,rangeChanges]));});
__httpsCheck('range-controls-ready',level.type==='range'&&level.value==='4'&&level.valueAsNumber===4&&level.min==='0'&&level.max==='10'&&level.step==='2'&&typeof level.stepUp==='function'&&typeof level.stepDown==='function',String([level.type,level.value,level.valueAsNumber,level.min,level.max,level.step,typeof level.stepUp,typeof level.stepDown]));
</script></body></html>''')
 content['/select-controls.html']=('text/html',b'''<!doctype html><html><head><title>Native select controls</title><style>select{display:block;width:240px;height:32px;margin-bottom:12px}</style></head><body><h1>Native select controls</h1><label for="single-choice">Single choice</label><select id="single-choice"><option value="alpha">Alpha</option><option value="disabled" disabled>Unavailable</option><option value="beta">Beta</option><option value="gamma">Gamma</option><option value="delta">Delta</option></select><label for="multi-choice">Multiple choice</label><select id="multi-choice" multiple><option value="one" selected>One</option><option value="two">Two</option><option value="three">Three</option><option value="four">Four</option><option value="five">Five</option><option value="six">Six</option><option value="seven">Seven</option><option value="eight">Eight</option><option value="nine">Nine</option><option value="ten">Ten</option></select><p id="select-status">Waiting</p><script>
const single=document.getElementById('single-choice'),multiple=document.getElementById('multi-choice');
let singleEvents=[],multiEvents=[];
single.addEventListener('input',event=>{if(!event.isTrusted)throw new Error('untrusted select input');singleEvents.push('input');});
single.addEventListener('change',event=>{if(!event.isTrusted)throw new Error('untrusted select change');singleEvents.push('change');if(single.value==='beta')__httpsCheck('select-disabled-option-skipped',single.selectedIndex===2&&singleEvents.join(',')==='input,change',String([single.value,single.selectedIndex,singleEvents]));if(single.value==='gamma')__httpsCheck('select-typeahead',singleEvents.slice(-2).join(',')==='input,change',String([single.value,singleEvents]));if(single.value==='delta')__httpsCheck('select-pointer-choice',single.selectedIndex===4&&singleEvents.slice(-2).join(',')==='input,change',String([single.value,single.selectedIndex,singleEvents]));});
multiple.addEventListener('input',event=>{if(!event.isTrusted)throw new Error('untrusted multiple select input');multiEvents.push('input');});
multiple.addEventListener('change',event=>{if(!event.isTrusted)throw new Error('untrusted multiple select change');multiEvents.push('change');if(multiple.options[1].selected)__httpsCheck('multiple-select-toggle',multiple.selectedOptions.length===2&&multiple.value==='one'&&multiEvents.join(',')==='input,change',String([multiple.value,multiple.selectedOptions.length,multiEvents]));});
__httpsCheck('select-controls-ready',single.value==='alpha'&&multiple.multiple&&multiple.value==='one'&&typeof multiple.options==='object'&&multiple.options!==null&&multiple.options.length===10,String([single.value,multiple.multiple,multiple.value,typeof multiple.options,single.selectedIndex,multiple.selectedIndex,multiple.constructor.name,typeof multiple.item]));
</script></body></html>''')
 content['/image-retire-empty.html']=('text/html',b'<!doctype html><html><body><p>Replacement document has no stylesheet or image elements.</p></body></html>')
 content['/animation-frame.html']=('text/html',b'''<!doctype html><html><body><h1>Native animation frames</h1><p id="result">Waiting for rendering frames.</p><script>
window.addEventListener('error',event=>__httpsCheck('raf-js-error',true,event.message));
__httpsCheck('raf-visible',document.hidden===false&&document.visibilityState==='visible',document.hidden+','+document.visibilityState);
let api=typeof requestAnimationFrame==='function'&&typeof cancelAnimationFrame==='function';
__httpsCheck('raf-api',api,typeof requestAnimationFrame+','+typeof cancelAnimationFrame);
if(api){
 let canceled=false;let canceledId=requestAnimationFrame(()=>{canceled=true});cancelAnimationFrame(canceledId);
 let firstHandle=requestAnimationFrame(first=>{
  let firstOk=Number.isFinite(first)&&first>=0;
  // A fresh disposable browser has a page time-origin of only seconds old;
  // a leaked host monotonic timestamp is far outside this range.
  let firstTimeIsDocumentRelative=Number.isFinite(first)&&first>=0&&first<120000;
  document.getElementById('result').textContent='First animation frame ran';
  __httpsCheck('raf-first',firstOk,String(first));
  __httpsCheck('raf-time-origin',firstTimeIsDocumentRelative,String(first));
  requestAnimationFrame(second=>{
   let secondOk=Number.isFinite(second)&&second>=first;
   document.getElementById('result').textContent='Second animation frame ran';
   __httpsCheck('raf-second',secondOk,String(second));
   __httpsCheck('raf-cancel',!canceled);
  });
 });
 __httpsCheck('raf-handle',Number.isInteger(firstHandle)&&firstHandle>0,String(firstHandle));
}
</script></body></html>''')
 content['/mutation-observer.html']=('text/html',b'''<!doctype html><html><body><h1>Native MutationObserver</h1><p id="result">Waiting for microtasks.</p><script>
window.addEventListener('error',event=>__httpsCheck('mo-js-error',true,event.message));
let api=typeof MutationObserver==='function';
__httpsCheck('mo-api',api,typeof MutationObserver);
if(api){
 let delivered=0;let callbackRecords=[];let callbackObserver=null;
 let target=document.createElement('div');
 let observer=new MutationObserver((records,subject)=>{delivered++;callbackRecords=records;callbackObserver=subject;});
 observer.observe(target,{attributes:true,attributeOldValue:true});
 target.setAttribute('data-nexa','one');target.setAttribute('data-nexa','two');
 __httpsCheck('mo-sync',delivered===0,String(delivered));
 queueMicrotask(()=>{
  __httpsCheck('mo-delivery',delivered===1,String(delivered));
  __httpsCheck('mo-record-count',callbackRecords.length===2,String(callbackRecords.length));
  __httpsCheck('mo-record-observer',callbackObserver===observer);
  __httpsCheck('mo-record-type',callbackRecords.length===2&&callbackRecords[0].type==='attributes');
  __httpsCheck('mo-record-target',callbackRecords.length===2&&callbackRecords[0].target===target);
  __httpsCheck('mo-record-name',callbackRecords.length===2&&callbackRecords[0].attributeName==='data-nexa');
  __httpsCheck('mo-record-old-values',callbackRecords.length===2&&callbackRecords[0].oldValue===null&&callbackRecords[1].oldValue==='one',callbackRecords.length===2?String([callbackRecords[0].type,callbackRecords[0].attributeName,callbackRecords[0].oldValue,callbackRecords[1].oldValue]):'missing');
  __httpsCheck('mo-take-empty',observer.takeRecords().length===0);
  observer.disconnect();target.setAttribute('data-nexa','three');
  let drainTarget=document.createElement('div');let drainCalls=0;
  let drainObserver=new MutationObserver(()=>drainCalls++);drainObserver.observe(drainTarget,{childList:true});
  drainTarget.appendChild(document.createTextNode('record'));
  let drained=drainObserver.takeRecords();
  __httpsCheck('mo-take-records',drained.length===1&&drained[0].type==='childList',String([drained.length,drained[0]&&drained[0].type]));
  drainObserver.disconnect();
  queueMicrotask(()=>{
   __httpsCheck('mo-disconnect',delivered===1,String(delivered));
   __httpsCheck('mo-drain-suppresses-callback',drainCalls===0,String(drainCalls));
  });
 });
}
</script></body></html>''')
 content['/resize-observer.html']=('text/html',b'''<!doctype html><html><head><title>Native ResizeObserver</title></head><body><h1>Native ResizeObserver</h1><div id="observed" style="display:block;width:100px;height:40px;padding:4px;border:2px solid rgb(18,52,86)"></div><script>
const target=document.getElementById('observed');let calls=0,loopErrors=0;const supported=typeof ResizeObserver==='function'&&typeof ResizeObserverEntry==='function'&&typeof ResizeObserverSize==='function';
__httpsCheck('resize-observer-api',supported,String([typeof ResizeObserver,typeof ResizeObserverEntry,typeof ResizeObserverSize]));
const authoredBorderWidth=target.style.getPropertyValue('border-top-width'),authoredBorderStyle=target.style.getPropertyValue('border-top-style');
__httpsCheck('resize-observer-authored-border',authoredBorderWidth==='2px'&&authoredBorderStyle==='solid',String([authoredBorderWidth,authoredBorderStyle,target.style.getPropertyValue('border-width'),target.style.getPropertyValue('border-style'),target.style.border]));
if(supported){
 window.addEventListener('error',event=>{loopErrors++;const ok=event instanceof ErrorEvent&&event.message==='ResizeObserver loop completed with undelivered notifications.'&&event.cancelable&&!event.bubbles&&loopErrors===1;__httpsCheck('resize-observer-loop-error',ok,String([event.constructor.name,event.message,event.cancelable,event.bubbles,loopErrors]));event.preventDefault();});
 const observer=new ResizeObserver((entries,subject)=>{
  calls++;const entry=entries[0],size=entry&&entry.contentBoxSize&&entry.contentBoxSize[0],border=entry&&entry.borderBoxSize&&entry.borderBoxSize[0],device=entry&&entry.devicePixelContentBoxSize&&entry.devicePixelContentBoxSize[0];
  const expected=calls===1?100:160,expectedBorder=expected+12,dpr=window.devicePixelRatio,style=getComputedStyle(target);
  const sizesOk=size instanceof ResizeObserverSize&&size.inlineSize===expected&&size.blockSize===40&&border instanceof ResizeObserverSize&&border.inlineSize===expectedBorder&&border.blockSize===52&&device instanceof ResizeObserverSize&&device.inlineSize===expected*dpr&&device.blockSize===40*dpr;
  __httpsCheck(calls===1?'resize-observer-initial':'resize-observer-updated',entries.length===1&&subject===observer&&entry.target===target&&entry instanceof ResizeObserverEntry&&entry.contentRect.width===expected&&entry.contentRect.height===40&&style.borderTopWidth==='2px'&&style.borderTopStyle==='solid'&&sizesOk,String([calls,entries.length,entry&&entry.contentRect.width,size&&size.inlineSize,border&&border.inlineSize,style.borderTopWidth,style.borderTopStyle,device&&device.inlineSize,dpr]));
  if(calls===1)target.style.width='160px';
  else if(calls===2){observer.unobserve(target);target.style.width='180px';observer.disconnect();requestAnimationFrame(()=>__httpsCheck('resize-observer-disconnect',calls===2&&loopErrors===1,String([calls,loopErrors])));}
 });
 observer.observe(target,{box:'border-box'});
}
</script></body></html>''')
 content['/intersection-observer.html']=('text/html',b'''<!doctype html><html><head><title>Native IntersectionObserver</title></head><body><h1>Native IntersectionObserver</h1><div id="observed" style="display:block;width:80px;height:40px;background:rgb(20,80,120)"></div><script>
const target=document.getElementById('observed');let calls=0;const supported=typeof IntersectionObserver==='function'&&typeof IntersectionObserverEntry==='function';
__httpsCheck('intersection-observer-api',supported,String([typeof IntersectionObserver,typeof IntersectionObserverEntry]));
__httpsCheck('intersection-observer-viewport',window.innerWidth>0&&window.innerHeight>0,String([window.innerWidth,window.innerHeight,document.documentElement.clientWidth,document.documentElement.clientHeight]));
if(supported){
 const probe=new IntersectionObserver(()=>{},{threshold:[0.75,0.25]});
 __httpsCheck('intersection-observer-thresholds',probe.thresholds.length===2&&probe.thresholds[0]===0.25&&probe.thresholds[1]===0.75,String(probe.thresholds));probe.disconnect();
 let limit=false;try{new IntersectionObserver(()=>{},{threshold:Array(65).fill(0)});}catch(error){limit=error&&error.name==='QuotaExceededError';}
 __httpsCheck('intersection-observer-limit',limit,String(limit));
 const observer=new IntersectionObserver((entries,subject)=>{
  calls++;const entry=entries[0];const valid=entries.length===1&&subject===observer&&entry instanceof IntersectionObserverEntry&&entry.target===target;
  if(calls===1){__httpsCheck('intersection-observer-visible',valid&&entry.isIntersecting&&entry.intersectionRatio>0,String([valid,entry.isIntersecting,entry.intersectionRatio]));target.style.display='none';}
  else if(calls===2){__httpsCheck('intersection-observer-hidden',valid&&!entry.isIntersecting&&entry.intersectionRatio===0,String([valid,entry.isIntersecting,entry.intersectionRatio]));observer.disconnect();target.style.display='block';requestAnimationFrame(()=>__httpsCheck('intersection-observer-disconnect',calls===2,String(calls)));}
 });
 // Install the target after the navigation document is active. This also
 // exercises the ordinary first-render opportunity used by lazy-loaded pages.
 requestAnimationFrame(()=>{
  const rect=target.getBoundingClientRect();
  __httpsCheck('intersection-observer-geometry',rect.width>0&&rect.height>0,String([rect.x,rect.y,rect.width,rect.height]));
  observer.observe(target);
 });
}
</script></body></html>''')
 content['/svg-image.html']=('text/html',b'''<!doctype html><html><body><h1>Native SVG image</h1><p id="result">Waiting for SVG decode.</p><img id="vector" src="/vector.svg"><script>
let image=document.getElementById('vector');
image.addEventListener('load',()=>{let ok=image.complete&&image.naturalWidth===32&&image.naturalHeight===32&&image.currentSrc.endsWith('/vector.svg');document.getElementById('result').textContent=ok?'SVG decoded 32 by 32':'SVG dimensions failed';__httpsCheck('svg-image-load',ok,String([image.complete,image.naturalWidth,image.naturalHeight,image.currentSrc]));});
image.addEventListener('error',()=>__httpsCheck('svg-image-load',false,'error event'));
</script></body></html>''')
 content['/vector.svg']=('image/svg+xml',SVG)
 content['/fetch-api.html']=('text/html',b'''<!doctype html><html><head><link rel="stylesheet" href="https://10.0.2.2:__CORS_PORT__/cross-style.css"><script defer src="https://10.0.2.2:__CORS_PORT__/cross-script.js"></script></head><body><h1>Native Fetch API</h1><p id="result">Waiting for fetch().</p><div id="cross-origin-style">Cross-origin CSS</div><img id="cross-origin-image" src="https://10.0.2.2:__CORS_PORT__/photo.png"><script>
window.addEventListener('error',event=>__httpsCheck('fetch-api-js-error',true,event.message));
window.addEventListener('load',()=>{let image=document.getElementById('cross-origin-image'),style=getComputedStyle(document.getElementById('cross-origin-style'));__httpsCheck('fetch-api-no-cors-subresource-script',window.crossOriginScriptLoaded===true,String(window.crossOriginScriptLoaded));__httpsCheck('fetch-api-no-cors-subresource-style',style.color==='rgb(20, 80, 120)',style.color);__httpsCheck('fetch-api-no-cors-subresource-image',image.complete&&image.naturalWidth===96&&image.naturalHeight===48,String([image.complete,image.naturalWidth,image.naturalHeight]));});
</script><script>
let fetchAvailable=typeof window.fetch==='function';
__httpsCheck('fetch-api-function',fetchAvailable,typeof window.fetch);
let requestTypesAvailable=typeof Request==='function'&&typeof Headers==='function';
__httpsCheck('fetch-api-request-types',requestTypesAvailable,typeof Request+','+typeof Headers);
if(fetchAvailable&&requestTypesAvailable){
 let headers=new Headers({'X-Nexa-Test':'present'});
 let request=new Request('/fetch-api-data.txt',{headers});
 __httpsCheck('fetch-api-request',request instanceof Request&&request.method==='GET'&&request.headers.get('x-nexa-test')==='present');
window.fetch(request).then(response=>{
 let responseBinding=typeof Response==='function';
 __httpsCheck('fetch-api-response-binding',responseBinding,typeof Response);
 let headersOk=responseBinding&&response instanceof Response&&response.ok&&response.status===200&&response.headers.get('content-type')==='text/plain';
 __httpsCheck('fetch-api-response',headersOk);
 return response&&typeof response.text==='function'?response.text():Promise.reject(new Error('Response.text unavailable'));
}).then(text=>{
 let bodyOk=text==='Ladybird native fetch works';
 document.getElementById('result').textContent=bodyOk?'Fetch API passed':'Fetch body mismatch';
 __httpsCheck('fetch-api-body',bodyOk);
 return fetch('https://10.0.2.2:__CORS_PORT__/cors-allow.txt');
}).then(response=>{__httpsCheck('fetch-api-cors-allow',response instanceof Response&&response.ok);return response.text()}).then(text=>{__httpsCheck('fetch-api-cors-body',text==='CORS response allowed');return fetch('https://10.0.2.2:__CORS_PORT__/cors-no-allow.txt')}).then(()=>__httpsCheck('fetch-api-cors-denied',false),()=>__httpsCheck('fetch-api-cors-denied',true)).then(()=>fetch('https://10.0.2.2:__CORS_PORT__/cors-credentials.txt',{credentials:'include'})).then(response=>{__httpsCheck('fetch-api-cors-credentials-allowed',response instanceof Response&&response.ok);return response.text()}).then(text=>{__httpsCheck('fetch-api-cors-credentials-body',text==='Credentialed CORS response allowed');return fetch('https://10.0.2.2:__CORS_PORT__/cors-credentials-wildcard.txt',{credentials:'include'})}).then(()=>__httpsCheck('fetch-api-cors-credentials-wildcard-denied',false),()=>__httpsCheck('fetch-api-cors-credentials-wildcard-denied',true)).then(()=>fetch('https://10.0.2.2:__CORS_PORT__/cors-credentials-no-acac.txt',{credentials:'include'})).then(()=>__httpsCheck('fetch-api-cors-credentials-no-acac-denied',false),()=>__httpsCheck('fetch-api-cors-credentials-no-acac-denied',true)).then(()=>fetch('https://10.0.2.2:__CORS_PORT__/cors-preflight.txt',{method:'PATCH',headers:{'X-Nexa-Test':'preflight'}})).then(response=>{__httpsCheck('fetch-api-cors-preflight-response',response instanceof Response&&response.ok);return response.text()}).then(text=>__httpsCheck('fetch-api-cors-preflight-body',text==='Preflighted CORS response')).then(()=>fetch('https://10.0.2.2:__CORS_PORT__/cors-preflight-denied-method.txt',{method:'PATCH',headers:{'X-Nexa-Test':'preflight'}})).then(()=>__httpsCheck('fetch-api-cors-preflight-method-denied',false),()=>__httpsCheck('fetch-api-cors-preflight-method-denied',true)).then(()=>fetch('https://10.0.2.2:__CORS_PORT__/cors-preflight-denied-header.txt',{method:'PATCH',headers:{'X-Nexa-Test':'preflight'}})).then(()=>__httpsCheck('fetch-api-cors-preflight-header-denied',false),()=>__httpsCheck('fetch-api-cors-preflight-header-denied',true)).then(()=>fetch('/fetch-post.txt',{method:'POST',headers:{'Content-Type':'text/plain'},body:'hello from Ladybird'})).then(response=>response.text()).then(text=>__httpsCheck('fetch-api-post-body',text==='POST body: hello from Ladybird',text)).catch(error=>__httpsCheck('fetch-api-error',false,error.message));
}
</script></body></html>'''.replace(b'__CORS_PORT__',str(cors_port).encode()))
 content['/fetch-api-data.txt']=('text/plain',b'Ladybird native fetch works')
 content['/xhr-native.html']=('text/html',b'''<!doctype html><html><head><title>Native XMLHttpRequest</title></head><body><h1>UPSTREAM XMLHTTPREQUEST</h1><p id="xhr-result">Testing same-origin HTTPS requests.</p><script>
function check(name,ok,detail){__httpsCheck(name,ok,detail);if(!ok)throw new Error(name+': '+detail);}
window.addEventListener('load',()=>{
 check('xhr-global',typeof XMLHttpRequest==='function'&&typeof ProgressEvent==='function',JSON.stringify([typeof XMLHttpRequest,typeof ProgressEvent]));
 const get=new XMLHttpRequest(),states=[],events=[];
 get.onreadystatechange=()=>{states.push(get.readyState);if(get.readyState===4)events.push('ready');};
 get.addEventListener('load',()=>events.push('load'));
 get.onloadend=()=>{events.push('loadend');const orderOk=events.indexOf('ready')>=0&&events.indexOf('ready')<events.indexOf('load')&&events.indexOf('load')<events.indexOf('loadend');check('xhr-event-order',orderOk,JSON.stringify(events));};
 get.onload=()=>{
  const getOk=get.readyState===4&&get.status===200&&get.responseText==='XHR GET response'&&get.getResponseHeader('X-Nexa-Test')==='xhr-header-ok'&&states.includes(1)&&states[states.length-1]===4;
  check('xhr-get',getOk,JSON.stringify([get.status,get.responseText,get.getResponseHeader('X-Nexa-Test'),states]));
  const post=new XMLHttpRequest();
  post.onload=()=>{
   const ok=post.readyState===4&&post.status===200&&post.responseText==='XHR POST body accepted';check('xhr-post',ok,JSON.stringify([post.status,post.responseText]));
   const json=new XMLHttpRequest();json.responseType='json';json.onload=()=>{
    const jsonOk=json.readyState===4&&json.status===200&&json.response&&json.response.ok===true&&json.response.count===7;
    check('xhr-response-type-json',jsonOk,JSON.stringify([json.status,json.response]));
    const cancelled=new XMLHttpRequest(),cancelEvents=[];
    cancelled.addEventListener('abort',()=>cancelEvents.push('abort'));
    cancelled.addEventListener('loadend',()=>cancelEvents.push('loadend'));
    // abort() dispatches loadend in DONE, then resets to UNSENT before returning.
    let endState;
    cancelled.onloadend=()=>{endState=cancelled.readyState;};
    cancelled.open('GET','/xhr-native-response.txt');cancelled.send();cancelled.abort();
    {
     const abortOk=endState===4&&cancelled.readyState===0&&cancelled.status===0&&cancelEvents.join(',')==='abort,loadend';
     check('xhr-abort',abortOk,JSON.stringify([endState,cancelled.readyState,cancelled.status,cancelEvents]));
     const recovery=new XMLHttpRequest();recovery.onload=()=>{
      const recoveryOk=recovery.status===200&&recovery.responseText==='XHR GET response';
      check('xhr-after-abort',recoveryOk,JSON.stringify([recovery.status,recovery.responseText]));
      const timed=new XMLHttpRequest(),timeoutEvents=[];timed.timeout=1000;
      timed.addEventListener('timeout',()=>timeoutEvents.push('timeout'));
      timed.addEventListener('loadend',()=>timeoutEvents.push('loadend'));
      timed.onload=()=>check('xhr-timeout',false,'slow response unexpectedly loaded');
      timed.ontimeout=()=>{
       const timeoutOk=timed.readyState===4&&timed.status===0&&timeoutEvents[0]==='timeout';
       check('xhr-timeout',timeoutOk,JSON.stringify([timed.readyState,timed.status,timeoutEvents]));
      };
      timed.onloadend=()=>{
       const orderOk=timeoutEvents.join(',')==='timeout,loadend';
       check('xhr-timeout-event-order',orderOk,JSON.stringify(timeoutEvents));
       document.getElementById('xhr-result').textContent='XMLHttpRequest GET, POST, JSON, abort and timeout passed';
      };
      timed.open('GET','/xhr-native-slow.txt');timed.send();
     };recovery.onerror=()=>check('xhr-after-abort',false,'network error');
     recovery.open('GET','/xhr-native-response.txt');recovery.send();
    }
   };json.onerror=()=>check('xhr-response-type-json',false,'network error');
   json.open('GET','/xhr-native-json.json');json.send();
  };
  post.onerror=()=>check('xhr-post',false,'network error');
  post.open('POST','/xhr-native-post.txt');post.setRequestHeader('Content-Type','text/plain');post.send('xhr post body');
 };
 get.onerror=()=>check('xhr-get',false,'network error');
 get.open('GET','/xhr-native-response.txt');get.send();
});
</script></body></html>''')
 content['/xhr-native-response.txt']=('text/plain',b'XHR GET response')
 content['/xhr-native-slow.txt']=('text/plain',b'XHR timeout fixture response')
 content['/xhr-native-json.json']=('application/json',b'{"ok":true,"count":7}')
 content['/text-encoding.html']=('text/html; charset=utf-8','''<!doctype html><html><head><meta charset="utf-8"><title>Native text encoding</title></head><body><h1>UPSTREAM TEXT ENCODING</h1><script>
function encodingCheck(name,ok,detail){__httpsCheck(name,ok,detail);if(!ok)throw new Error(name+': '+detail);}
window.addEventListener('load',()=>{
 encodingCheck('text-encoding-global',typeof TextEncoder==='function'&&typeof TextDecoder==='function',JSON.stringify([typeof TextEncoder,typeof TextDecoder]));
 const encoded=new TextEncoder().encode('café 💙');
 const expected=[99,97,102,195,169,32,240,159,146,153];
 encodingCheck('text-encoder-utf8',encoded.length===expected.length&&expected.every((byte,index)=>encoded[index]===byte),JSON.stringify(Array.from(encoded)));
 const destination=new Uint8Array(5),into=new TextEncoder().encodeInto('A💙Z',destination);
 encodingCheck('text-encoder-encodeinto',into.read===3&&into.written===5&&Array.from(destination).join(',')==='65,240,159,146,153',JSON.stringify([into.read,into.written,Array.from(destination)]));
 const decoded=new TextDecoder().decode(encoded);
 encodingCheck('text-decoder-utf8',decoded==='café 💙',decoded);
 const legacy=new TextDecoder('windows-1252').decode(new Uint8Array([128]));
 encodingCheck('text-decoder-label',legacy==='€',legacy);
 let fatal=false;try{new TextDecoder('utf-8',{fatal:true}).decode(new Uint8Array([195,40]));}catch(error){fatal=error instanceof TypeError;}
 encodingCheck('text-decoder-fatal',fatal,String(fatal));
 const bom=[239,187,191,120];
 const stripped=new TextDecoder().decode(new Uint8Array(bom));
 const kept=new TextDecoder('utf-8',{ignoreBOM:true}).decode(new Uint8Array(bom));
 encodingCheck('text-decoder-bom',stripped==='x'&&kept.length===2&&kept.charCodeAt(0)===0xfeff&&kept[1]==='x',JSON.stringify([stripped,kept]));
});
</script></body></html>'''.encode('utf-8'))
 content['/module-cors-anonymous.html']=('text/html',b'''<!doctype html><html><head><title>Anonymous module CORS</title><script type=module src="https://10.0.2.2:__CORS_PORT__/module-cors-allowed.js"></script><script type=module src="https://10.0.2.2:__CORS_PORT__/module-cors-wildcard.js"></script><script type=module src="https://10.0.2.2:__CORS_PORT__/module-cors-missing.js"></script><script type=module src="https://10.0.2.2:__CORS_PORT__/module-cors-mismatch.js"></script><script type=module src="https://10.0.2.2:__CORS_PORT__/module-cors-redirect.js"></script></head><body><h1>Anonymous module CORS</h1><script>window.addEventListener('load',()=>{__httpsCheck('module-cors-exact-origin',globalThis.moduleCorsAllowed===true);__httpsCheck('module-cors-wildcard',globalThis.moduleCorsWildcard===true);__httpsCheck('module-cors-missing-denied',globalThis.moduleCorsMissingRan!==true);__httpsCheck('module-cors-mismatch-denied',globalThis.moduleCorsMismatchRan!==true);__httpsCheck('module-cors-redirect-denied',globalThis.moduleCorsRedirectRan!==true);});</script></body></html>'''.replace(b'__CORS_PORT__',str(cors_port).encode()))
 content['/module-cors-credentials.html']=('text/html',b'''<!doctype html><html><head><title>Credentialed module CORS</title><script type=module crossorigin="use-credentials" src="https://10.0.2.2:__CORS_PORT__/module-cors-credentialed.js"></script><script type=module crossorigin="use-credentials" src="https://10.0.2.2:__CORS_PORT__/module-cors-credentialed-wildcard.js"></script><script type=module crossorigin="use-credentials" src="https://10.0.2.2:__CORS_PORT__/module-cors-credentialed-no-acac.js"></script></head><body><h1>Credentialed module CORS</h1><script>window.addEventListener('load',()=>{__httpsCheck('module-cors-credentials-allowed',globalThis.moduleCorsCredentialed===true);__httpsCheck('module-cors-credentials-wildcard-denied',globalThis.moduleCorsCredentialedWildcardRan!==true);__httpsCheck('module-cors-credentials-no-acac-denied',globalThis.moduleCorsCredentialedNoAcacRan!==true);});</script></body></html>'''.replace(b'__CORS_PORT__',str(cors_port).encode()))
 sri_good=b'globalThis.goodIntegrityModuleRan=true;\n'
 sri_bad=b'globalThis.badIntegrityModuleRan=true;\n'
 sri_good_hash=base64.b64encode(hashlib.sha384(sri_good).digest()).decode('ascii')
 sri_mismatch_hash=base64.b64encode(hashlib.sha384(b'not the module source').digest()).decode('ascii')
 content['/module-sri.html']=('text/html',f'''<!doctype html><html><head><title>Module integrity</title><script type="module" src="/module-sri-good.js" integrity="sha384-{sri_good_hash}"></script><script type="module" src="/module-sri-bad.js" integrity="sha384-{sri_mismatch_hash}"></script></head><body><h1>Module integrity</h1><script>window.addEventListener('load',()=>__httpsCheck('module-script-sri',globalThis.goodIntegrityModuleRan===true&&globalThis.badIntegrityModuleRan!==true));</script></body></html>'''.encode())
 content['/module-sri-good.js']=('text/javascript',sri_good)
 content['/module-sri-bad.js']=('text/javascript',sri_bad)
 content['/module-cors-fixture.js']=('text/javascript',b'''function moduleTrial(path,label,expectedLoad,condition){let element=document.createElement('script');element.type='module';element.src='https://10.0.2.2:__CORS_PORT__/'+path;element.onload=()=>__httpsCheck(label,expectedLoad&&condition());element.onerror=()=>__httpsCheck(label,!expectedLoad);document.documentElement.appendChild(element);}
moduleTrial('module-cors-allowed.js','module-cors-exact-origin',true,()=>globalThis.moduleCorsAllowed===true);
moduleTrial('module-cors-wildcard.js','module-cors-wildcard',true,()=>globalThis.moduleCorsWildcard===true);
moduleTrial('module-cors-missing.js','module-cors-missing-denied',false,()=>false);
moduleTrial('module-cors-mismatch.js','module-cors-mismatch-denied',false,()=>false);
moduleTrial('module-cors-redirect.js','module-cors-redirect-denied',false,()=>false);
function credentialedModuleTrial(path,label,expectedLoad,condition){let element=document.createElement('script');element.type='module';element.crossOrigin='use-credentials';element.src='https://10.0.2.2:__CORS_PORT__/'+path;element.onload=()=>__httpsCheck(label,expectedLoad&&condition());element.onerror=()=>__httpsCheck(label,!expectedLoad);document.documentElement.appendChild(element);}
credentialedModuleTrial('module-cors-credentialed.js','module-cors-credentials-allowed',true,()=>globalThis.moduleCorsCredentialed===true);
credentialedModuleTrial('module-cors-credentialed-wildcard.js','module-cors-credentials-wildcard-denied',false,()=>false);
credentialedModuleTrial('module-cors-credentialed-no-acac.js','module-cors-credentials-no-acac-denied',false,()=>false);'''.replace(b'__CORS_PORT__',str(cors_port).encode()))
 content['/fetch-post.txt']=('text/plain',b'POST body accepted')
 content['/cross-style.css']=('text/css',b'#cross-origin-style{color:rgb(20,80,120)}')
 content['/cross-script.js']=('text/javascript',b'window.crossOriginScriptLoaded=true;')
 content['/cors-allow.txt']=('text/plain',b'CORS response allowed')
 content['/cors-no-allow.txt']=('text/plain',b'CORS response must be blocked')
 content['/cors-credentials.txt']=('text/plain',b'Credentialed CORS response allowed')
 content['/cors-credentials-wildcard.txt']=('text/plain',b'Wildcard CORS credentials must be rejected')
 content['/cors-credentials-no-acac.txt']=('text/plain',b'CORS credentials without ACAC must be rejected')
 content['/cors-preflight.txt']=('text/plain',b'Preflighted CORS response')
 content['/cors-preflight-denied-method.txt']=('text/plain',b'PATCH is not allowed by this preflight')
 content['/cors-preflight-denied-header.txt']=('text/plain',b'X-Nexa-Test is not allowed by this preflight')
 content['/module-cors-allowed.js']=('text/javascript',b"import { moduleCorsDependency } from './module-cors-dependency.js'; globalThis.moduleCorsAllowed=moduleCorsDependency===42;")
 content['/module-cors-dependency.js']=('text/javascript',b'export const moduleCorsDependency=42;')
 content['/module-cors-wildcard.js']=('text/javascript',b'globalThis.moduleCorsWildcard=true;')
 content['/module-cors-missing.js']=('text/javascript',b'globalThis.moduleCorsMissingRan=true;')
 content['/module-cors-mismatch.js']=('text/javascript',b'globalThis.moduleCorsMismatchRan=true;')
 content['/module-cors-redirect.js']=('text/javascript',b'not the final module')
 content['/module-cors-redirect-final.js']=('text/javascript',b'globalThis.moduleCorsRedirectRan=true;')
 content['/module-cors-credentialed.js']=('text/javascript',b"import { moduleCorsCredentialedDependency } from './module-cors-credentialed-dependency.js'; globalThis.moduleCorsCredentialed=moduleCorsCredentialedDependency===7;")
 content['/module-cors-credentialed-dependency.js']=('text/javascript',b'export const moduleCorsCredentialedDependency=7;')
 content['/module-cors-credentialed-wildcard.js']=('text/javascript',b'globalThis.moduleCorsCredentialedWildcardRan=true;')
 content['/module-cors-credentialed-no-acac.js']=('text/javascript',b'globalThis.moduleCorsCredentialedNoAcacRan=true;')
 content['/fetch-cancel.html']=('text/html',b'''<!doctype html><html><body><h1>Native Fetch abort</h1><script>
__httpsCheck('fetch-abort-controller-global',typeof AbortController==='function',typeof AbortController);
try {
 let controller=new AbortController();
 let pending=fetch('/fetch-api-slow.txt',{signal:controller.signal});
 // Give the native scheduler enough time to hand the request to the worker,
 // then abort well before the fixture server's three-second response delay.
 setTimeout(()=>controller.abort(),2000);
 __httpsCheck('fetch-abort-signal',controller.signal.aborted===false);
 pending.then(()=>__httpsCheck('fetch-abort-resolved',false),error=>{
  __httpsCheck('fetch-abort-rejected',error.name==='AbortError',error.name);
  return fetch('/fetch-api-recovery.txt');
 }).then(response=>response.text()).then(text=>{
  __httpsCheck('fetch-after-abort',text==='request transport recovered');
 }).catch(error=>__httpsCheck('fetch-abort-error',false,error.message));
} catch(error) { __httpsCheck('fetch-abort-setup-exception',false,error.message); }
</script></body></html>''')
 content['/fetch-api-slow.txt']=('text/plain',b'this response should be canceled')
 content['/fetch-api-recovery.txt']=('text/plain',b'request transport recovered')
 content['/get-form.html']=('text/html',b'''<!doctype html><html><body><h1>GET form navigation</h1><form id="search" action="/search-result.html" method="get"><input id="term" name="term" value="Ladybird native"><button id="go" type="submit">Search</button></form></body></html>''')
 content['/post-form.html']=('text/html',b'''<!doctype html><html><body><h1>POST form round trip</h1><form id="post" action="/post-result.html" method="post"><input id="secret" name="secret" value="Ladybird native"><button id="post-go" type="submit">Submit</button></form></body></html>''')
 for redirect_status in (301,302,303,307,308):
  form=f'''<!doctype html><html><body><h1>POST redirect {redirect_status}</h1><form id="post-redirect" action="/post-redirect-{redirect_status}" method="post"><input id="secret" name="secret" value="Ladybird native"><button id="post-redirect-go" type="submit">Submit</button></form></body></html>'''.encode()
  content[f'/post-redirect-form-{redirect_status}.html']=('text/html',form)
 content['/named-form.html']=('text/html',b'''<!doctype html><html><body><h1>Named target must be blocked</h1><form id="named" action="/named-result.html" method="get" target="_blank"><input id="term" name="term" value="must-not-open"><button id="named-go" type="submit">Open</button></form></body></html>''')
 content['/csp-resources.html']=('text/html',b'''<!doctype html><html><head><title>Native CSP resources</title><link rel="stylesheet" href="/csp-allowed.css"><script>window.__cspInlineRan=true</script><script defer src="/csp-allowed.js"></script></head><body><h1 id="styled">CSP resource test</h1><p id="result">Waiting for permitted resources.</p><img id="blocked" src="/csp-blocked.png"></body></html>''')
 content['/csp-report.html']=('text/html',b'''<!doctype html><html><head><title>Native CSP report</title><script src="/csp-report.js"></script><script>window.__cspInlineRan=true</script></head><body><h1>CSP report delivery</h1><p id="result">Waiting for the permitted external script.</p></body></html>''')
 content['/csp-report.js']=('text/javascript',b'''document.addEventListener('securitypolicyviolation',function(event){__httpsCheck('csp-report-parser-violation-event',event.blockedURI==='inline'&&event.violatedDirective.indexOf('script-src')===0,String([event.blockedURI,event.violatedDirective]));});window.addEventListener('load',function(){__httpsCheck('csp-report-external-script',true);__httpsCheck('csp-report-blocked-inline',window.__cspInlineRan!==true);});''')
 content['/csp-allowed.css']=('text/css',b'#styled{color:#aa3377}')
 content['/csp-allowed.js']=('text/javascript',b'''document.addEventListener('securitypolicyviolation',function(){__httpsCheck('csp-image-violation-event',true);});let image=document.getElementById('blocked');image.setAttribute('src','/csp-blocked.png?late');window.addEventListener('load',function(){let initialImage=document.getElementById('blocked');__httpsCheck('csp-allowed-script',true);__httpsCheck('csp-allowed-stylesheet',document.styleSheets.length===1);__httpsCheck('csp-blocked-image',initialImage.complete&&initialImage.naturalWidth===0);__httpsCheck('csp-blocked-inline-script',window.__cspInlineRan!==true);});''')
 content['/csp-blocked.png']=('image/png',(assets/'photo.png').read_bytes())
 content['/document-body-setter.html']=('text/html',b'''<!doctype html><html><body><main id="old-body">old</main><script>
let oldBody=document.body,nextBody=document.createElement('body');
nextBody.id='new-body';nextBody.textContent='replacement body';document.body=nextBody;
let replaced=document.body===nextBody&&oldBody.parentNode===null&&document.body.textContent==='replacement body';
let invalidName='';try{document.body=document.createElement('div')}catch(e){invalidName=e.name}
let nullName='';try{document.body=null}catch(e){nullName=e.name}
let stable=document.body===nextBody&&document.body.textContent==='replacement body';
__httpsCheck('document-body-setter',replaced&&invalidName==='HierarchyRequestError'&&nullName==='HierarchyRequestError'&&stable);
</script></body></html>''')
 content['/url-search-params.html']=('text/html',b'''<!doctype html><html><head><script>
let params=new URLSearchParams('a=1&a=2&space=hello+world');
let initial=params.get('a')==='1'&&params.getAll('a').length===2&&params.get('space')==='hello world';
params.append('b','x y');let appended=params.get('b')==='x y';
params.set('a','3');let set=params.getAll('a').length===1&&params.get('a')==='3';
params.delete('b');
__httpsCheck('url-search-params',typeof URLSearchParams==='function'&&initial&&appended&&set&&!params.has('b')&&params.toString()==='a=3&space=hello+world');
</script></head><body>URLSearchParams</body></html>''')
 content['/url-blob.html']=('text/html',b'''<!doctype html><html><head><script>
try {
 const blob=new Blob(['ladybird blob round trip'],{type:'text/plain'});
 const url=URL.createObjectURL(blob);
 const parsed=new URL(url);
 fetch(url).then(response=>response.text()).then(text=>{
  URL.revokeObjectURL(url);
  const roundTrip=typeof URL==='function'&&typeof URL.createObjectURL==='function'&&parsed.protocol==='blob:'&&text==='ladybird blob round trip';
  __httpsCheck('url-blob-round-trip',roundTrip);
  fetch(url).then(response=>__httpsCheck('url-blob-revoke-denied',!response.ok)).catch(()=>__httpsCheck('url-blob-revoke-denied',roundTrip));
 },error=>__httpsCheck('url-blob-round-trip',false,error.message));
} catch(error) { __httpsCheck('url-blob-round-trip',false,error.message); }
</script></head><body>Blob URL</body></html>''')
 content['/document-collection.html']=('text/html',b'''<!doctype html><html><body><div id="named" class="group first">first</div><div id="second" class="group">second</div><script>
let collection=document.getElementsByTagName('div');
let initial=collection instanceof HTMLCollection&&collection.length===2&&collection.item(0).id==='named'&&collection.namedItem('named').id==='named';
let added=document.createElement('div');added.id='added';document.body.appendChild(added);
let live=collection.length===3&&collection[2]===added;
document.body.removeChild(added);
let removed=collection.length===2;
let classes=document.getElementsByClassName('group');
let classInitial=classes instanceof HTMLCollection&&classes.length===2&&classes[0].id==='named';
document.getElementById('second').className='other';let classRemoved=classes.length===1;
document.getElementById('second').className='group';let classRestored=classes.length===2;
__httpsCheck('document-collection',typeof HTMLCollection==='function'&&initial&&live&&removed&&classInitial&&classRemoved&&classRestored);
</script></body></html>''')
 content['/document-name-list.html']=('text/html',b'''<!doctype html><html><body><input id="named-one" name="target"><input id="named-two" name="target"><script>
let collection=document.getElementsByName('target');
let initial=collection instanceof NodeList&&collection.length===2&&collection.item(0).id==='named-one';
let added=document.createElement('input');added.id='named-three';added.setAttribute('name','target');document.body.appendChild(added);
let live=collection.length===3&&collection.item(2)===added;
document.body.removeChild(added);
let removed=collection.length===2&&collection.item(1).id==='named-two';
__httpsCheck('document-name-list',typeof NodeList==='function'&&initial&&live&&removed);
</script></body></html>''')
 content['/parent-node.html']=('text/html',b'''<!doctype html><html><body><section id="scope"><p id="first" class="pick">one</p><p id="second" class="pick">two</p></section><p id="outside" class="pick">outside</p><script>
let scope=document.getElementById('scope');
let documentFirst=document.querySelector('#scope > p.pick');
let elementFirst=scope.querySelector('.pick');
let selectorMethods=elementFirst.matches('p.pick')&&elementFirst.matches('#first')&&elementFirst.closest('section')===scope&&elementFirst.closest('body')===document.body&&elementFirst.closest('main')===null&&!scope.matches('p');
let documentList=document.querySelectorAll('p.pick');
let elementList=scope.querySelectorAll('p.pick');
let initial=documentList instanceof NodeList&&elementList instanceof NodeList&&documentList.length===3&&elementList.length===2&&documentList.item(0)===documentFirst&&elementList.item(0)===elementFirst&&elementList[1].id==='second';
let added=document.createElement('p');added.id='added';added.className='pick';scope.appendChild(added);
let staticSnapshot=documentList.length===3&&elementList.length===2&&document.querySelectorAll('p.pick').length===4&&scope.querySelectorAll('p.pick').length===3;
let invalidDocument=false,invalidElement=false,invalidMatches=false,invalidClosest=false;
try{document.querySelector('[')}catch(error){invalidDocument=error.name==='SyntaxError'}
try{scope.querySelectorAll('[')}catch(error){invalidElement=error.name==='SyntaxError'}
try{elementFirst.matches('[')}catch(error){invalidMatches=error.name==='SyntaxError'}
try{elementFirst.closest('[')}catch(error){invalidClosest=error.name==='SyntaxError'}
__httpsCheck('query-selector-static-snapshot',initial&&staticSnapshot&&document.querySelector('#missing')===null&&scope.querySelector('#outside')===null);
__httpsCheck('query-selector-invalid-syntax',invalidDocument&&invalidElement&&invalidMatches&&invalidClosest);
__httpsCheck('query-selector-matches-closest',selectorMethods);
</script></body></html>''')
 content['/node-is-connected.html']=('text/html',b'''<!doctype html><html><body><script>
let parent=document.createElement('main'),child=document.createElement('span');
let initiallyDetached=parent.isConnected===false&&child.isConnected===false;
parent.appendChild(child);let detachedSubtree=parent.isConnected===false&&child.isConnected===false;
document.body.appendChild(parent);let attachedSubtree=parent.isConnected===true&&child.isConnected===true;
document.body.removeChild(parent);let detachedAgain=parent.isConnected===false&&child.isConnected===false;
__httpsCheck('node-is-connected',initiallyDetached&&detachedSubtree&&attachedSubtree&&detachedAgain);
</script></body></html>''')
 content['/trusted-inner-html.html']=('text/html',b'''<!doctype html><html><head></head><body><div id="target">original</div><script>
const factory=window.trustedTypes;
const sameObject=factory!==undefined&&factory===window.trustedTypes;
let policy=null,created=false,accepted=false,blocked=false,roundTrip=false,rawErrorName='not-thrown';
__httpsCheck('trusted-types-factory-defined',factory!==undefined&&factory!==null);
__httpsCheck('trusted-types-same-object',sameObject);
try {
 policy=factory.createPolicy('native-fixture',{createHTML:value=>value});
 created=!!policy&&typeof policy.createHTML==='function';
 __httpsCheck('trusted-types-policy-created',created);
 const target=document.getElementById('target');
 target.innerHTML=policy.createHTML('<b id="trusted-child">trusted content</b>');
 accepted=target.firstChild&&target.firstChild.localName==='b'&&document.getElementById('trusted-child').textContent==='trusted content';
 __httpsCheck('trusted-types-inner-html-accepted',!!accepted);
 try { target.innerHTML='<i id="raw-child">raw content</i>'; }
 catch(error) { rawErrorName=error.name;blocked=error.name==='TypeError'; }
 __httpsCheck('trusted-types-raw-error-type',rawErrorName==='TypeError',rawErrorName);
 __httpsCheck('trusted-types-raw-child-absent',document.getElementById('raw-child')===null,document.getElementById('raw-child')?'inserted':'absent');
 __httpsCheck('trusted-types-raw-string-blocked',blocked);
 roundTrip=target.innerHTML==='<b id="trusted-child">trusted content</b>'&&document.getElementById('raw-child')===null;
 __httpsCheck('trusted-types-inner-html-round-trip',roundTrip);
} catch(error) { __httpsCheck('trusted-types-exception',false); }
__httpsCheck('trusted-inner-html',sameObject&&created&&accepted&&blocked&&roundTrip);
</script></body></html>''')
 content['/document-factories.html']=('text/html',b'''<!doctype html><html><body><div id="mount"></div><script>
let factoryApi=typeof document.createDocumentFragment==='function'&&typeof document.createComment==='function'&&typeof document.createAttribute==='function'&&typeof document.createAttributeNS==='function'&&typeof document.createElementNS==='function'&&typeof document.getElementsByTagNameNS==='function';
let factoryFragment=null,factoryComment=null,factorySvg=null,factoryPath=null,factoryPlain=null,factoryAttr=null,factoryXmlAttr=null;
try{factoryFragment=document.createDocumentFragment();factoryComment=document.createComment('native comment');factorySvg=document.createElementNS('http://www.w3.org/2000/svg','svg');factoryPath=document.createElementNS('http://www.w3.org/2000/svg','path');factoryPlain=document.createElementNS(null,'plain');factoryPath.setAttribute('class','marker');factoryAttr=document.createAttribute('data-note');factoryAttr.value='draft';factoryXmlAttr=document.createAttributeNS('http://www.w3.org/XML/1998/namespace','xml:lang');factoryXmlAttr.value='en';factoryFragment.appendChild(factoryComment);factoryFragment.appendChild(factorySvg);factorySvg.appendChild(factoryPath);document.getElementById('mount').appendChild(factoryFragment)}catch(e){factoryApi=false}
let factoryShape=!!factoryFragment&&factoryFragment.nodeType===11&&factoryFragment.firstChild===null&&factoryComment.nodeType===8&&factoryComment.textContent==='native comment'&&factoryComment.parentNode===document.getElementById('mount')&&factorySvg.namespaceURI==='http://www.w3.org/2000/svg'&&factorySvg.localName==='svg'&&factoryPath.namespaceURI==='http://www.w3.org/2000/svg'&&factoryPath.localName==='path'&&factoryPlain.namespaceURI===null&&factoryPlain.localName==='plain'&&factoryAttr.value==='draft'&&factoryXmlAttr.value==='en';
__httpsCheck('document-factories',factoryApi&&factoryShape);
let factoryTags=null,factoryClasses=null,factoryNamespaces=null,factoryCollections=false,factoryLive=false,factoryTokens=null,factoryClassList=false;
try{factoryTags=factorySvg.getElementsByTagName('path');factoryClasses=factorySvg.getElementsByClassName('marker');factoryNamespaces=factorySvg.getElementsByTagNameNS('http://www.w3.org/2000/svg','path');let factoryMatches=document.getElementsByTagNameNS('http://www.w3.org/2000/svg','path');factoryCollections=factoryMatches instanceof HTMLCollection&&factoryMatches.length===1&&factoryMatches.item(0)===factoryPath&&factoryTags instanceof HTMLCollection&&factoryClasses instanceof HTMLCollection&&factoryNamespaces instanceof HTMLCollection&&factoryTags.length===1&&factoryClasses.length===1&&factoryNamespaces.length===1;factoryTokens=factoryPath.classList;factoryClassList=factoryTokens instanceof DOMTokenList&&factoryTokens.length===1&&factoryTokens.item(0)==='marker'&&factoryTokens.contains('marker')&&factoryTokens.value==='marker';factoryTokens.add('selected','visible');factoryClassList=factoryClassList&&factoryPath.className==='marker selected visible'&&factoryTokens.length===3&&factoryTokens.toggle('selected',false)===false&&factoryTokens.replace('visible','active')===true&&factoryTokens.value==='marker active'&&factoryTokens.item(1)==='active';try{factoryTokens.add('two words')}catch(e){factoryClassList=factoryClassList&&e.name==='InvalidCharacterError'}factoryClassList=factoryClassList&&factoryTokens.length===2;let factoryAdded=document.createElementNS('http://www.w3.org/2000/svg','path');factoryAdded.setAttribute('class','marker');factorySvg.appendChild(factoryAdded);factoryLive=factoryTags.length===2&&factoryClasses.length===2&&factoryNamespaces.length===2;factorySvg.removeChild(factoryAdded);factoryLive=factoryLive&&factoryTags.length===1&&factoryClasses.length===1&&factoryNamespaces.length===1}catch(e){}
__httpsCheck('element-live-collections',factoryCollections&&factoryLive);
__httpsCheck('element-class-list',factoryClassList);
let factoryPointer=false;
try{let factoryEvent=new PointerEvent('pointermove',{pointerId:7,width:3,height:4,pressure:0.5,pointerType:'pen',isPrimary:true,clientX:9,clientY:11});factoryPointer=factoryEvent instanceof PointerEvent&&factoryEvent.pointerId===7&&factoryEvent.width===3&&factoryEvent.height===4&&factoryEvent.pressure===0.5&&factoryEvent.pointerType==='pen'&&factoryEvent.isPrimary===true&&factoryEvent.clientX===9&&factoryEvent.clientY===11&&factoryEvent.getCoalescedEvents().length===0&&factoryEvent.getPredictedEvents().length===0;let factoryDispatched=false;factoryPath.addEventListener('pointermove',function(e){factoryDispatched=e.target===factoryPath&&e.pointerId===7});factoryPath.dispatchEvent(factoryEvent);factoryPointer=factoryPointer&&factoryDispatched}catch(e){}
__httpsCheck('pointer-event-constructor',factoryPointer);
let factoryReflection=false,factoryAttachment=false;
try{let factoryReflected=document.createElement('div');factoryReflected.setAttribute('data-note','draft');let factoryNames=factoryReflected.getAttributeNames();let factoryOn=factoryReflected.toggleAttribute('hidden',true);let factoryOff=factoryReflected.toggleAttribute('hidden',false);factoryReflection=factoryNames.length===1&&factoryNames[0]==='data-note'&&factoryReflected.hasAttributes()&&factoryReflected.hasAttribute('data-note')&&factoryReflected.getAttributeNS(null,'data-note')==='draft'&&factoryReflected.hasAttributeNS(null,'data-note')&&factoryOn===true&&factoryOff===false&&!factoryReflected.hasAttribute('hidden');factoryReflected.removeAttributeNS(null,'data-note');factoryReflection=factoryReflection&&!factoryReflected.hasAttributes()&&factoryReflected.getAttributeNS(null,'data-note')===null;let factoryInvalidName=false;try{document.createElementNS(null,'svg:bad')}catch(e){factoryInvalidName=e.name==='NamespaceError'}factoryReflection=factoryReflection&&factoryInvalidName;let factoryHost=document.createElement('div'),factoryDetached=document.createAttribute('data-live');factoryDetached.value='draft';let factoryMap=factoryHost.attributes;let factoryMapReady=factoryMap instanceof NamedNodeMap&&factoryMap.length===0&&factoryDetached instanceof Attr&&factoryDetached.name==='data-live'&&factoryDetached.localName==='data-live'&&factoryDetached.namespaceURI===null&&factoryDetached.prefix===null&&factoryDetached.value==='draft'&&factoryDetached.ownerElement===null&&factoryDetached.specified===true;let factoryFirst=factoryMap.setNamedItem(factoryDetached);let factoryAttached=factoryMap.length===1&&factoryMap.item(0)===factoryDetached&&factoryMap[0]===factoryDetached&&factoryMap['data-live']===factoryDetached&&factoryMap.getNamedItem('data-live')===factoryDetached&&factoryDetached.ownerElement===factoryHost&&factoryHost.getAttribute('data-live')==='draft';let factoryReplacement=document.createAttribute('data-live');factoryReplacement.value='final';let factoryOld=factoryMap.setNamedItem(factoryReplacement);let factoryReplaced=factoryOld===factoryDetached&&factoryDetached.ownerElement===null&&factoryReplacement.ownerElement===factoryHost&&factoryMap.length===1&&factoryHost.getAttribute('data-live')==='final';let factoryXml=document.createAttributeNS('http://www.w3.org/XML/1998/namespace','xml:lang');factoryXml.value='en';let factoryPrevious=factoryMap.setNamedItemNS(factoryXml);let factoryNsAttached=factoryPrevious===null&&factoryXml instanceof Attr&&factoryXml.ownerElement===factoryHost&&factoryXml.namespaceURI==='http://www.w3.org/XML/1998/namespace'&&factoryXml.prefix==='xml'&&factoryXml.localName==='lang'&&factoryMap.getNamedItemNS('http://www.w3.org/XML/1998/namespace','lang')===factoryXml&&factoryHost.getAttributeNS('http://www.w3.org/XML/1998/namespace','lang')==='en'&&factoryMap.length===2;let factoryRemoved=factoryMap.removeNamedItem('data-live');let factoryRemovedNs=factoryMap.removeNamedItemNS('http://www.w3.org/XML/1998/namespace','lang');factoryAttachment=factoryMapReady&&factoryFirst===null&&factoryAttached&&factoryReplaced&&factoryNsAttached&&factoryRemoved===factoryReplacement&&factoryRemovedNs===factoryXml&&factoryReplacement.ownerElement===null&&factoryXml.ownerElement===null&&factoryMap.length===0}catch(e){}
__httpsCheck('element-attribute-reflection',factoryReflection);
__httpsCheck('document-attribute-attachment',factoryAttachment);
</script></body></html>''')
 content['/native-pointer.html']=('text/html',b'''<!doctype html><html><body><a id="native-pointer-target" href="/pointer-navigation-must-not-happen">Tap to verify native pointer input</a><script>
var target=document.getElementById('native-pointer-target'),sequence='',eventsTrusted=true,targetsMatch=true,pointerType='';
function record(name,event){if(sequence)sequence+=',';sequence+=name;eventsTrusted=eventsTrusted&&event.isTrusted===true;targetsMatch=targetsMatch&&event.target===target;}
target.addEventListener('pointerdown',function(event){pointerType=event.pointerType;record('pointerdown',event);});
target.addEventListener('mousedown',function(event){record('mousedown',event);});
target.addEventListener('pointerup',function(event){record('pointerup',event);});
target.addEventListener('mouseup',function(event){record('mouseup',event);});
target.addEventListener('click',function(event){record('click',event);event.preventDefault();__httpsCheck('native-pointer-input-sequence',sequence==='pointerdown,mousedown,pointerup,mouseup,click'&&eventsTrusted&&targetsMatch&&pointerType.length>0&&event.button===0);});
</script></body></html>''')
 content['/native-pointer-scroll.html']=('text/html',b'''<!doctype html><html><head><style>body{min-height:1800px}#native-scroll-target{display:inline-block;margin:18px;padding:12px}</style></head><body><a id="native-scroll-target" href="/pointer-scroll-navigation-must-not-happen">Scroll this pointer target away</a><div style="height:1500px"></div><script>
var target=document.getElementById('native-scroll-target'),entered=false;
target.addEventListener('pointerenter',event=>{entered=event.target===target&&!event.bubbles&&!event.cancelable;__httpsCheck('native-scroll-boundary-enter',entered);});
target.addEventListener('pointerout',event=>{if(entered)__httpsCheck('native-scroll-boundary-out',event.target===target&&event.bubbles&&event.relatedTarget!==target);});
target.addEventListener('pointerleave',event=>{if(entered)__httpsCheck('native-scroll-boundary-leave',event.target===target&&!event.bubbles&&!event.cancelable&&event.relatedTarget!==target);});
</script></body></html>''')
 content['/nested-overflow-wheel.html']=('text/html',b'''<!doctype html><html><head><style>body{min-height:1400px}#wheel-box{margin:16px;width:220px;height:100px;overflow:auto;border:2px solid #19cbe0}#wheel-target{display:block;height:400px;padding:8px;background:#19384a}</style></head><body><div id="wheel-box"><a id="wheel-target" href="/nested-wheel-navigation-must-not-happen">Wheel inside this overflow box</a></div><div style="height:1000px"></div></body></html>''')
 content['/native-pointer-capture.html']=('text/html',b'''<!doctype html><html><body><div id="pointer-parent"><a id="native-pointer-capture" href="/pointer-capture-navigation-must-not-happen">Drag to verify pointer capture</a></div><script>
var captureTarget=document.getElementById('native-pointer-capture'),parent=document.getElementById('pointer-parent'),captureState={down:false,got:false,moved:false,up:false,lost:false},cancelState={down:false,got:false,canceled:false,lost:false,up:false},boundaryState={over:false,overBubbles:false,enter:false,parentEnter:false,parentEnterCount:0,out:false,outBubbles:false,leave:false,parentLeave:false,mouseOver:false,mouseOverBubbles:false,mouseEnter:false,mouseEnterCount:0,mouseOut:false,mouseOutBubbles:false,mouseLeave:false},pointerDownCount=0;
parent.addEventListener('pointerenter',event=>{boundaryState.parentEnter=boundaryState.parentEnter||event.target===parent;boundaryState.parentEnterCount++;});
parent.addEventListener('pointerover',event=>{if(event.target===captureTarget)boundaryState.overBubbles=event.bubbles;});
captureTarget.addEventListener('pointerover',event=>{boundaryState.over=event.target===captureTarget&&event.relatedTarget!==captureTarget&&event.bubbles;});
captureTarget.addEventListener('pointerenter',event=>{boundaryState.enter=event.target===captureTarget&&event.relatedTarget!==captureTarget&&!event.bubbles&&!event.cancelable;__httpsCheck('native-pointer-boundary-enter',boundaryState.over&&boundaryState.overBubbles&&boundaryState.enter&&boundaryState.parentEnter&&boundaryState.parentEnterCount===1,String(event.relatedTarget));});
parent.addEventListener('pointerout',event=>{if(event.target===captureTarget)boundaryState.outBubbles=event.bubbles;});
captureTarget.addEventListener('pointerout',event=>{boundaryState.out=event.target===captureTarget&&event.relatedTarget!==captureTarget&&event.bubbles;});
captureTarget.addEventListener('pointerleave',event=>{boundaryState.leave=event.target===captureTarget&&event.relatedTarget!==captureTarget&&!event.bubbles&&!event.cancelable;__httpsCheck('native-pointer-boundary-target-leave',boundaryState.out&&boundaryState.outBubbles&&boundaryState.leave,String(event.relatedTarget));});
parent.addEventListener('pointerleave',event=>{boundaryState.parentLeave=boundaryState.parentLeave||event.target===parent;__httpsCheck('native-pointer-boundary-leave',boundaryState.out&&boundaryState.leave&&boundaryState.parentLeave,String(event.relatedTarget));});
parent.addEventListener('mouseover',event=>{if(event.target===captureTarget)boundaryState.mouseOverBubbles=event.bubbles;});
captureTarget.addEventListener('mouseover',event=>{boundaryState.mouseOver=event.target===captureTarget&&event.relatedTarget!==captureTarget&&event.bubbles;});
parent.addEventListener('mouseout',event=>{if(event.target===captureTarget)boundaryState.mouseOutBubbles=event.bubbles;});
captureTarget.addEventListener('mouseout',event=>{boundaryState.mouseOut=event.target===captureTarget&&event.relatedTarget!==captureTarget&&event.bubbles;});
parent.addEventListener('mouseenter',event=>{boundaryState.mouseEnter=event.target===parent;boundaryState.mouseEnterCount++;});
captureTarget.addEventListener('mouseenter',event=>{boundaryState.mouseEnter=boundaryState.mouseEnter&&event.target===captureTarget&&event.relatedTarget!==captureTarget&&!event.bubbles&&!event.cancelable;__httpsCheck('native-mouse-boundary-enter',boundaryState.mouseOver&&boundaryState.mouseOverBubbles&&boundaryState.mouseEnter&&boundaryState.mouseEnterCount===1);});
parent.addEventListener('mouseleave',event=>{boundaryState.mouseLeave=boundaryState.mouseLeave||event.target===parent;});
captureTarget.addEventListener('mouseleave',event=>{boundaryState.mouseLeave=event.target===captureTarget&&event.relatedTarget!==captureTarget&&!event.bubbles&&!event.cancelable;__httpsCheck('native-mouse-boundary-target-leave',boundaryState.mouseOut&&boundaryState.mouseOutBubbles&&boundaryState.mouseLeave);});
captureTarget.addEventListener('pointerdown',event=>{pointerDownCount++;captureTarget.setPointerCapture(event.pointerId);if(pointerDownCount===1){captureState.down=event.target===captureTarget&&captureTarget.hasPointerCapture(event.pointerId);__httpsCheck('native-pointer-capture-down',captureState.down,String(event.pointerId));}else{cancelState.down=event.target===captureTarget&&captureTarget.hasPointerCapture(event.pointerId);__httpsCheck('native-pointer-cancel-down',cancelState.down,String(event.pointerId));}});
captureTarget.addEventListener('gotpointercapture',event=>{if(pointerDownCount===1){captureState.got=event.target===captureTarget&&captureTarget.hasPointerCapture(event.pointerId);__httpsCheck('native-pointer-capture-got',captureState.got,String(event.pointerId));}else{cancelState.got=event.target===captureTarget&&captureTarget.hasPointerCapture(event.pointerId);__httpsCheck('native-pointer-cancel-got',cancelState.got,String(event.pointerId));}});
captureTarget.addEventListener('pointermove',event=>{if(captureState.got){captureState.moved=event.target===captureTarget;__httpsCheck('native-pointer-capture-move',captureState.moved,String(event.clientX)+','+String(event.clientY));}});
captureTarget.addEventListener('pointerup',event=>{if(pointerDownCount===1){captureState.up=event.target===captureTarget;__httpsCheck('native-pointer-capture-up',captureState.up,String(event.pointerId));}else cancelState.up=true;});
captureTarget.addEventListener('pointercancel',event=>{cancelState.canceled=pointerDownCount===2&&event.target===captureTarget;__httpsCheck('native-pointer-cancel-event',cancelState.canceled,String(event.pointerId));});
captureTarget.addEventListener('lostpointercapture',event=>{if(pointerDownCount===1){captureState.lost=event.target===captureTarget&&!captureTarget.hasPointerCapture(event.pointerId);__httpsCheck('native-pointer-capture-lost',captureState.lost,String(event.pointerId));__httpsCheck('native-pointer-capture-sequence',captureState.down&&captureState.got&&captureState.moved&&captureState.up&&captureState.lost,String(JSON.stringify(captureState)));}else{cancelState.lost=event.target===captureTarget&&!captureTarget.hasPointerCapture(event.pointerId);__httpsCheck('native-pointer-cancel-lost',cancelState.lost,String(event.pointerId));__httpsCheck('native-pointer-cancel-sequence',cancelState.down&&cancelState.got&&cancelState.canceled&&cancelState.lost&&!cancelState.up,String(JSON.stringify(cancelState)));}});
</script></body></html>''')
 pointer_page=content['/native-pointer-capture.html'][1]
 pointer_script=pointer_page.split(b'<script>\n',1)[1].split(b'</script>',1)[0]
 content['/native-pointer-capture.js']=('text/javascript',pointer_script)
 content['/native-pointer-capture.html']=('text/html',pointer_page.replace(b'<script>\n'+pointer_script+b'</script>',b'<script src="/native-pointer-capture.js"></script>',1))
 long_target=b'https://10.0.2.2:'+str(port).encode()+b'/'+b'a'*3000
 long_link=b'<p><a href="'+long_target+b'">Reject oversized destination</a></p>'
 content['/long-link.html']=('text/html',content['/index.html'][1].replace(b'<body>',b'<body>'+long_link,1))
 content['/wrong-type']=('text/html-bogus',content['/index.html'][1])
 content['/case-type']=('TEXT/HTML; charset=UTF-8',content['/index.html'][1])
 content['/policy.html']=('text/html',content['/index.html'][1].replace(b'/script.js',b'/policy.js'))
 content['/policy.js']=('text/javascript',JS+b"window.addEventListener('load',()=>{let i=document.createElement('img');i.addEventListener('load',()=>__httpsCheck('packaged-allowed',true));i.addEventListener('error',()=>__httpsCheck('packaged-denied',true));i.src='resource://ladybird-demo/assets/photo.png';document.documentElement.appendChild(i)});")
 content['/pending.html']=('text/html',b'''<!doctype html><html><head><title>Pending request</title><link rel="stylesheet" href="/slow.css"></head><body><p>Stop the pending stylesheet request.</p></body></html>''')
 content['/errors.html']=('text/html',content['/index.html'][1].replace(b'/script.js',b'/errors.js'))
 errors=b"""window.addEventListener('load',()=>{let count=0;let fail=()=>{if(++count===4)__httpsCheck('negative-resources',true)};
 for(let [tag,path] of [['link','/missing.css'],['script','/photo.png'],['script','/overscript.js'],['img','/corrupt.png']]){let el=document.createElement(tag);el.addEventListener('error',fail);if(tag==='link'){el.setAttribute('rel','stylesheet');el.setAttribute('href',path)}else el.setAttribute('src',path);document.documentElement.appendChild(el)}});"""
 content['/errors.js']=('text/javascript',JS+errors)
 content['/overscript.js']=('text/javascript',b"__httpsCheck('should-not-run',false);"+b' '*65537)
 content['/style-attribute.html']=('text/html',b'<html><body><p style="color:red">inline style</p></body></html>')
 content['/inline-style-limit.html']=('text/html',b'<html><body><p style="color:'+b'x'*4097+b'">bounded inline style</p></body></html>')
 content['/stylesheet-flex-layout.html']=('text/html',b'<html><head><link rel="stylesheet" href="/flex-layout.css"></head><body><div id="flex-row"><div id="item-a"></div><div id="item-b"></div></div><script>window.addEventListener("load",function(){let row=document.getElementById("flex-row"),a=document.getElementById("item-a"),b=document.getElementById("item-b"),s=getComputedStyle(row),r=row.getBoundingClientRect(),ra=a.getBoundingClientRect(),rb=b.getBoundingClientRect();let gap=Math.round(rb.left-ra.right),ok=s.display==="flex"&&s.width==="200px"&&s.height==="50px"&&s.gap==="12px"&&s.rowGap==="12px"&&s.columnGap==="12px"&&r.width===200&&r.height===50&&ra.width===60&&rb.width===80&&gap===12;__httpsCheck("mobile-flex-custom-property",ok,[s.display,s.width,s.height,s.gap,s.rowGap,s.columnGap,r.width,r.height,ra.width,rb.width,gap].join("|"))})</script></body></html>')
 content['/flex-layout.css']=('text/css',b'html{--native-flex-gap:12px}#flex-row{display:flex;gap:var(--native-flex-gap);width:200px;height:50px}#item-a{width:60px;height:40px;background:#dd5533}#item-b{width:80px;height:40px;background:#22aa77}')
 content['/calc-layout.html']=('text/html',b'<html><head><link rel="stylesheet" href="/calc-layout.css"></head><body><div id="calc-parent"><div id="calc-child"></div><div id="min-child"></div><div id="clamp-child"></div></div><script>window.addEventListener("load",function(){let parent=document.getElementById("calc-parent"),calc=document.getElementById("calc-child"),min=document.getElementById("min-child"),clamp=document.getElementById("clamp-child"),p=parent.getBoundingClientRect(),c=calc.getBoundingClientRect(),m=min.getBoundingClientRect(),l=clamp.getBoundingClientRect();let ok=p.width===300&&c.width===260&&m.width===240&&l.width===220;__httpsCheck("css-math-sizing",ok,[p.width,c.width,m.width,l.width].join("|"))})</script></body></html>')
 content['/calc-layout.css']=('text/css',b'#calc-parent{width:300px;height:200px}#calc-child{width:calc(100% - 40px);height:20px}#min-child{width:min(80%,240px);height:20px}#clamp-child{width:clamp(100px,80%,220px);height:20px}')
 content['/unsupported-svg.html']=('text/html',b'<html><body><h1>Unsupported</h1><svg><circle/></svg></body></html>')
 content['/template.html']=('text/html',b"<html><body><template id='inert'><p>hidden</p></template><script>try{let t=document.getElementById('inert');let templateGlobal=typeof HTMLTemplateElement==='function';__httpsCheck('template-interface-global',templateGlobal);let isTemplate=!!t&&t.localName==='template'&&templateGlobal&&t instanceof HTMLTemplateElement;__httpsCheck('template-element',isTemplate);let fragmentGlobal=typeof DocumentFragment==='function';__httpsCheck('template-fragment-global',fragmentGlobal);let content=isTemplate?t.content:null;let isFragment=!!content&&fragmentGlobal&&content instanceof DocumentFragment;__httpsCheck('template-fragment',isFragment,content&&content.nodeType);let text=isFragment?content.textContent:'';__httpsCheck('template-fragment-text',text==='hidden',text);let visibleChildren=isTemplate&&t.childNodes.length===0;__httpsCheck('template-visible-children',visibleChildren);__httpsCheck('template-content',isTemplate&&isFragment&&text==='hidden'&&visibleChildren)}catch(e){__httpsCheck('template-exception',false,e.name+': '+e.message)}</script></body></html>")
 content['/declarative-shadow.html']=('text/html',b'''<!doctype html><html><body>
<div id="open-host"><template shadowrootmode="open"><span id="shadow-content">inside shadow</span></template><p id="light-content">light dom</p></div>
<div id="closed-host"><template shadowrootmode="closed"><b>closed content</b></template></div>
<script>
try {
 const host=document.getElementById('open-host'), root=host&&host.shadowRoot;
 const open=!!root&&root.mode==='open'&&root.textContent==='inside shadow'&&root.firstChild&&root.firstChild.localName==='span';
 __httpsCheck('declarative-shadow-open-root',open,root&&root.mode+':'+root.textContent);
 __httpsCheck('declarative-shadow-tree-isolation',open&&document.getElementById('shadow-content')===null&&host.childNodes.length===1&&host.firstChild.id==='light-content');
 const closedHost=document.getElementById('closed-host');
 __httpsCheck('declarative-shadow-closed-root',!!closedHost&&closedHost.shadowRoot===null);
} catch(e) { __httpsCheck('declarative-shadow-exception',false,e.name+': '+e.message); }
</script></body></html>''')
 content['/document-write.html']=('text/html',b'''<!doctype html><html><body><p id="write-before">before</p><script>
try {
  document.write('<p id="write-inserted">written</p>');
  document.writeln('<p id="writeln-inserted">line written</p>');
} catch (e) { __httpsCheck('document-write-exception', false, e.name + ': ' + e.message); }
</script><p id="write-after">after</p><script>
try {
  let written = document.getElementById('write-inserted');
  let line = document.getElementById('writeln-inserted');
  let after = document.getElementById('write-after');
  __httpsCheck('document-write-content', !!written && written.textContent === 'written');
  __httpsCheck('document-writeln-content', !!line && line.textContent === 'line written');
  let htmlText = document.documentElement.textContent;
  let bodyValue = document.body;
  let bodyNodes = document.documentElement.getElementsByTagName('body').length;
  let prototype = Object.getPrototypeOf(document);
  let bodyDescriptors = [];
  for (let depth = 0; prototype && depth < 6; depth++, prototype = Object.getPrototypeOf(prototype)) {
    let body = Object.getOwnPropertyDescriptor(prototype, 'body');
    let root = Object.getOwnPropertyDescriptor(prototype, 'documentElement');
    bodyDescriptors.push(depth + ':' + typeof (body && body.get) + '/' + typeof (root && root.get));
  }
  __httpsCheck('document-write-body-present', bodyValue !== undefined && bodyValue !== null, 'type=' + typeof bodyValue + ';tag=' + (bodyValue && bodyValue.localName) + ';nodes=' + bodyNodes + ';prototypeChain=' + bodyDescriptors.join(','));
  __httpsCheck('document-write-order', htmlText.indexOf('written') < htmlText.indexOf('after'));
} catch (e) { __httpsCheck('document-write-check-exception', false, e.name + ': ' + e.message); }
</script></body></html>''')
 content['/document-write-limit.html']=('text/html',b'''<!doctype html><html><body><script>
let oversized = 'x';
for (let i = 0; i < 17; ++i) oversized += oversized;
document.write(oversized);
</script><p>write limit must reject</p></body></html>''')
 content['/unsupported-custom.html']=('text/html',b'''<html><body><my-element id="custom">custom</my-element><script>
const custom=document.getElementById('custom');
__httpsCheck('unregistered-custom-element',custom instanceof HTMLElement&&custom.localName==='my-element'&&custom.textContent==='custom');
</script></body></html>''')
 content['/text-limit.html']=('text/html',b"<html><body><p>"+b'x'*(600*1024)+b"</p></body></html>")
 large_text=b'Lorem ipsum dolor sit amet, consectetur adipiscing elit. '*700
 # Keep each parser text node within the native shaping bound while retaining
 # a large 39.9 KB scrollable page spread across ordinary paragraphs.
 large_text_nodes=[large_text[i:i+3990] for i in range(0,len(large_text),3990)]
 content['/large-text.html']=('text/html',b'<html><body><div id="large-text">'+b''.join(b'<p>'+chunk+b'</p>' for chunk in large_text_nodes)+b'''</div><script>
__httpsCheck('large-text-content',document.getElementById('large-text').textContent.length===39900);
</script></body></html>''')
 content['/input-targets.html']=('text/html',b"<html><head><style>input,button{width:240px;height:32px}</style></head><body><input id='field' value='Ada'><button id='idless' type='button'>Idless</button><button id='first' type='button'>First duplicate</button><button id='second' type='button'>Second duplicate</button><script>let field=document.getElementById('field');field.removeAttribute('id');field.addEventListener('input',()=>__httpsCheck('idless-typed',true,field.value));let button=document.getElementById('idless');button.removeAttribute('id');button.addEventListener('click',()=>__httpsCheck('idless-click',true));let second=document.getElementById('second');second.id='duplicate';document.getElementById('first').id='duplicate';second.addEventListener('click',()=>__httpsCheck('duplicate-click',true));__httpsCheck('input-targets-ready',true);</script></body></html>")
 content['/async-error.html']=('text/html',b"<html><head><script>let failures=0;window.addEventListener('error',e=>{e.preventDefault();if(++failures===2)__httpsCheck('async-errors',true)});setTimeout(()=>{throw new Error('timer')},1);queueMicrotask(()=>{throw new Error('microtask')});Promise.resolve().then(()=>{throw new Error('reaction')}).catch(()=>__httpsCheck('promise-error-handled',true));</script></head><body><h1>Async errors recover</h1></body></html>")
 content['/large-tree.html']=('text/html',b'''<!doctype html><title>Large document</title>
<style>main p { margin: 0; height: 28px } #last-section { width: 180px; color: rgb(17, 136, 68) }</style>
<h1>Large document</h1><main>'''+b'<p>A paragraph in the document.</p>'*1350+b'''
<p id="last-section">Last section of the document.</p></main>
<form>'''+b'<button type="button">Choice</button>'*24+b'''
<button type="button" id="last-choice">Last choice</button></form><script>
addEventListener('load', () => {
 const last = document.getElementById('last-section');
 const count = document.querySelectorAll('main p').length;
 const top = last.getBoundingClientRect().top;
 const width = getComputedStyle(last).width;
 __httpsCheck('large-tree-layout', count === 1351 && top > 35000 && width === '180px',
     count + '/' + top + '/' + width);
 const choice = document.getElementById('last-choice');
 __httpsCheck('large-tree-controls', document.querySelectorAll('form button').length === 25 &&
     choice.getBoundingClientRect().top > top);
 const repeated = Array.from({length: 24}, () => last.getBoundingClientRect());
 __httpsCheck('large-tree-repeated-geometry', repeated.every(rect => rect.top === top && rect.width === 180));
 last.style.width = '190px';
 __httpsCheck('large-tree-mutated-geometry', last.getBoundingClientRect().width === 190);
});
addEventListener('scroll', () => {
 if (window.scrollY > 35000) __httpsCheck('large-tree-scroll', true, String(window.scrollY));
});
</script>''')
 content['/node-limit.html']=('text/html',b'<html><body>'+b'<p>x</p>'*2200+b'</body></html>')
 content['/many-links.html']=('text/html',b'''<!doctype html><title>Many links</title>
<style>body { margin: 0 } p { margin: 0; height: 26px }</style>
<p><a href="/many-links-forbidden.html" id="cancel-link">Stay on this page</a></p>'''
  + b'<p><a href="/many-links-forbidden.html">Earlier link</a></p>'*160
  + b'''<p id="position-last-link"><a href="/many-links-destination.html"><span>Open the last link</span></a></p>
<script>document.getElementById('cancel-link').addEventListener('click', event => {
    event.preventDefault();
    __httpsCheck('many-links-canceled', true);
});</script>''')
 content['/many-links-destination.html']=('text/html',b'''<!doctype html><title>Link destination</title>
<h1>Last link opened</h1><script>__httpsCheck('many-links-arrived', true);</script>''')
 styles = []
 modules = []
 for index in range(18):
  path = f'/queue-burst/style-{index}.css'
  styles.append(f'<link rel="stylesheet" href="{path}">')
  mime = 'text/css; charset=utf-8' if index % 2 else 'text/css'
  content[path] = (mime, f'#sheet-{index} {{ width: {100 + index}px; }}'.encode())
 for index in range(4):
  path = f'/queue-burst/module-{index}.js'
  modules.append(f'<script type="module" src="{path}"></script>')
  content[path] = ('text/javascript', f'globalThis.queueModule{index} = true;'.encode())
 for index in range(40):
  content[f'/queue-burst/asset-{index}.txt'] = ('text/plain', str(index).encode())
 content['/queue-burst.html'] = ('text/html', ('''
<!doctype html><title>Resource queue burst</title>
<script>
const assets = Promise.all(Array.from({ length: 40 }, async (_, index) => {
    try {
        const response = await fetch('/queue-burst/asset-' + index + '.txt');
        return response.ok && await response.text() === String(index);
    } catch {
        return false;
    }
}));
window.addEventListener('load', async () => {
    const sheets = Array.from({ length: 18 }, (_, index) =>
        getComputedStyle(document.getElementById('sheet-' + index)).width === (100 + index) + 'px');
    const stylesOK = sheets.every(Boolean);
    const modulesOK = Array.from({ length: 4 }, (_, index) =>
        globalThis['queueModule' + index] === true).every(Boolean);
    const fetchesOK = (await assets).every(Boolean);
    __httpsCheck('queue-burst-styles', stylesOK);
    __httpsCheck('queue-burst-modules', modulesOK);
    __httpsCheck('queue-burst-fetches', fetchesOK);
    if (stylesOK && modulesOK && fetchesOK)
        await fetch('/queue-burst/pass.txt');
});
</script>
''' + ''.join(styles + modules) + '<body><h1>Resource queue burst</h1>'
  + ''.join(f'<div id="sheet-{index}">Stylesheet {index}</div>' for index in range(18))).encode())
 content['/queue-burst/pass.txt'] = ('text/plain', b'pass')
 responsive_paragraphs = '<p>Page content that stays scrollable during loading.</p>' * 60
 content['/queue-responsive.html'] = ('text/html', ('''
<!doctype html><title>Input during load</title>
<body><input id="typing" aria-label="Test text"><div id="article">
''' + responsive_paragraphs + '''
</div><script>
const field = document.getElementById('typing');
let held = true;
field.addEventListener('input', () => {
    if (field.value === 'abc')
        __httpsCheck('queue-responsive-typing', held);
});
window.addEventListener('scroll', () => {
    if (window.scrollY > 0 && held)
        __httpsCheck('queue-responsive-scroll', true);
});
fetch('/queue-responsive-held.txt').then(response => response.text()).then(text => {
    held = false;
    const paragraph = document.createElement('p');
    paragraph.textContent = text;
    document.getElementById('article').appendChild(paragraph);
    __httpsCheck('queue-responsive-settled', text === 'Resource finished');
});
</script></body>''').encode())
 content['/queue-responsive-held.txt'] = ('text/plain', b'Resource finished')
 def padded_script(size, source):
  return b'/*'+b'x'*(size-len(source)-4)+b'*/'+source

 content['/queue-large-script.html'] = ('text/html', b'''
<!doctype html><title>Large external scripts</title>
<script defer src="/queue-large-classic.js"></script>
<script type="module" src="/queue-large-entry.js"></script>
<script>
window.addEventListener('load', async () => {
    try {
        await import('/queue-oversized.js');
        __httpsCheck('queue-oversize-rejected', false);
    } catch {
        __httpsCheck('queue-oversize-rejected', true);
        const small = await import('/queue-small.js');
        __httpsCheck('queue-large-recovery', small.value === 7 && !globalThis.oversizedExecuted);
    }
});
</script>
<p>Large scripts</p>
''')
 for path, size, source in (
  ('/queue-large-classic.js', 96 * 1024, b"__httpsCheck('queue-large-classic', true);"),
  ('/queue-large-entry.js', 128 * 1024, b"import { value } from './queue-large-dependency.js'; __httpsCheck('queue-large-module', value === 42);"),
  ('/queue-large-dependency.js', 256 * 1024, b'export const value = 42;'),
  ('/queue-oversized.js', 256 * 1024 + 1, b'globalThis.oversizedExecuted = true;'),
 ):
  content[path] = ('text/javascript', padded_script(size, source))
 content['/queue-small.js'] = ('text/javascript', b'export const value = 7;')
 # Two parser-inserted classics, five external modules, and a final classic
 # fit even under the former eight-element cap when each counts only once.
 admission_scripts = [
  '<script>globalThis.admission = ["first"]</script>',
  '<script>admission.push("second")</script>',
  *[f'<script type="module" src="/queue-script-admission-{index}.js"></script>' for index in range(5)],
  '<script>admission.push("last"); addEventListener("load", () => '
  '__httpsCheck("queue-script-admission", admission.join(",") === "first,second,last,0,1,2,3,4"))</script>',
 ]
 content['/queue-script-admission.html'] = ('text/html', (
  '<!doctype html><title>Script admission</title>' + ''.join(admission_scripts)
 ).encode())
 for index in range(5):
  content[f'/queue-script-admission-{index}.js'] = ('text/javascript', f'admission.push({index});'.encode())
 # The independently bounded element count still rejects a 33rd script even
 # when all sources are tiny. Observe from a listener on the 32nd script.
 admission_limit = int((HERE/'linked_resource_limits.h').read_text().split('document_scripts = ', 1)[1].split(';', 1)[0])
 quota_scripts = '<script>globalThis.admissionCount = 1;</script>'
 quota_scripts += '<script>++admissionCount;</script>' * (admission_limit - 2)
 quota_scripts += f'''<script>
  ++admissionCount;
  addEventListener("load", () => __httpsCheck("queue-script-admission-cap", admissionCount === {admission_limit}));
 </script>'''
 quota_scripts += '<script>++admissionCount;</script>'
 content['/queue-script-admission-cap.html'] = ('text/html', (
  '<!doctype html><title>Script element cap</title>' + quota_scripts
 ).encode())
 content['/queue-input-types.html'] = ('text/html', br'''
<!doctype html><html><head><title>Native input states</title>
<style>input { display: inline-block; width: 160px; height: 32px }</style></head><body>
<form id="inputs" action="/queue-input-result.html">
<input id="hidden" name="token" type="hidden" value="fixture">
<input id="search" name="query" type="SEARCH" value="initial">
<input id="phone" type="tel" value="123">
<input id="password" type="password" value="fixture-password">
<input id="unknown" type="other">
<input id="file" type="file" required>
<input id="submit" name="operation" type="submit" value="lookup">
<input id="reset" type="reset" value="Reset">
</form>
<div id="search-host"></div>
<div id="input-transitions"></div>
<script>
const get = id => document.getElementById(id);
const check = (name, ok) => __httpsCheck('queue-input-' + name, ok);
const search = get('search'), hidden = get('hidden'), phone = get('phone'), password = get('password');
const form = get('inputs'), file = get('file');
check('parsed', search.type === 'search' && hidden.type === 'hidden' && phone.type === 'tel' &&
    password.type === 'password' && get('unknown').type === 'text');
search.value = 'a\nb'; phone.value = '1\r2'; password.value = 'a\nb';
check('sanitized', search.value === 'ab' && phone.value === '12' && password.value === 'ab');
hidden.focus();
check('hidden', hidden.getClientRects().length === 0 && !hidden.willValidate &&
    document.activeElement !== hidden && hidden.value === 'fixture');
const root = get('search-host').attachShadow({mode: 'open'});
const created = document.createElement('input');
root.appendChild(created);
created.type = 'search';
check('shadow-search', created.type === 'search' && root.firstChild === created);
const changing = document.createElement('input');
get('input-transitions').appendChild(changing);
changing.value = 'changed';
changing.type = 'hidden';
check('transition-hidden', changing.type === 'hidden' && changing.getAttribute('value') === 'changed' &&
    changing.getClientRects().length === 0);
changing.type = 'search';
check('transition-search', changing.type === 'search' && changing.value === 'changed' &&
    changing.getBoundingClientRect().height > 0);
check('file', file.type === 'file' && file.value === '' && file.validity.valueMissing);
file.disabled = true;
let reset = 0;
form.addEventListener('reset', () => reset++);
form.reset();
check('reset', reset === 1 && search.value === 'initial' && password.value === 'fixture-password');
let submitted = false;
form.addEventListener('submit', event => {
    submitted = true;
    check('submit', search.value === 'native');
});
search.addEventListener('input', event => {
    if (search.value === 'native')
        check('keyboard', event.isTrusted);
});
search.value = '';
check('ready', reset === 1 && !submitted);
</script></body></html>''')
 content['/queue-input-result.html'] = ('text/html', b'''<!doctype html><title>Search result</title>
<p>Search result</p><script>__httpsCheck('queue-input-result',
    location.search === '?token=fixture&query=native&operation=lookup');</script>''')
 content['/queue-web-platform.html'] = ('text/html', b'''
<!doctype html><html><head><title>Native web platform</title>
<style>#responsive { width: 40px; } @media (min-width: 500px) { #responsive { width: 80px; } }</style>
</head><body>
<a id="anchor" href="./article?old=1#before" rel="help">Original link</a>
<div id="responsive">Responsive content</div>
<div id="declarative"><template shadowrootmode="open"><span id="old-shadow-child">Replace this</span></template></div>
<div id="closed"></div><div id="custom"></div>
<script>
const check = (name, ok, detail = '') => __httpsCheck('queue-web-platform-' + name, ok, detail);
const rejects = (name, run) => {
    try { run(); return false; } catch (error) { return error.name === name; }
};
try {
    const anchor = document.getElementById('anchor');
    check('anchor', anchor instanceof HTMLAnchorElement && anchor.href === location.origin + '/article?old=1#before' &&
        anchor.origin === location.origin && anchor.pathname === '/article' && anchor.search === '?old=1' && anchor.hash === '#before');
    anchor.search = '?next=2';
    anchor.hash = 'after';
    anchor.target = '_self';
    anchor.text = 'Updated link';
    check('anchor-mutation', String(anchor) === location.origin + '/article?next=2#after' && anchor.relList.contains('help') &&
        anchor.getAttribute('target') === '_self' && anchor.textContent === 'Updated link');

    const declarative = document.getElementById('declarative');
    const existingRoot = declarative.shadowRoot;
    const removed = existingRoot.firstChild;
    const root = declarative.attachShadow({mode: 'open'});
    const closedHost = document.getElementById('closed');
    const closed = closedHost.attachShadow({mode: 'closed'});
    check('shadow-identity', root instanceof ShadowRoot && root === existingRoot && root === declarative.shadowRoot &&
        root.firstChild === null && !removed.isConnected && closed.host === closedHost && closed.mode === 'closed' && closedHost.shadowRoot === null);
    check('shadow-errors', rejects('NotSupportedError', () => declarative.attachShadow({mode: 'open'})) &&
        rejects('NotSupportedError', () => anchor.attachShadow({mode: 'open'})) &&
        rejects('TypeError', () => document.getElementById('custom').attachShadow({mode: 'invalid'})));
    class NativeShadowCheck extends HTMLElement {
        constructor() {
            super();
            const scoped = this.attachShadow({mode: 'open'});
            const value = document.createElement('div');
            value.id = 'scoped';
            scoped.appendChild(value);
            const sheet = new CSSStyleSheet();
            sheet.replaceSync('#scoped { width: 119px; }');
            scoped.adoptedStyleSheets = [sheet];
        }
    }
    customElements.define('native-shadow-check', NativeShadowCheck);
    const custom = document.createElement('native-shadow-check');
    document.getElementById('custom').appendChild(custom);
    check('custom-shadow', custom instanceof NativeShadowCheck && custom.shadowRoot &&
        getComputedStyle(custom.shadowRoot.firstChild).width === '119px');

    const wide = matchMedia('(min-width: 500px)');
    const compact = matchMedia('(max-height: 500px)');
    const highResolution = matchMedia('(min-resolution: 2dppx)');
    const target = document.getElementById('responsive');
    check('media', wide instanceof MediaQueryList && wide.media.includes('500px') &&
        wide.matches === (innerWidth >= 500) && compact.matches === (innerHeight <= 500) &&
        highResolution.matches === (devicePixelRatio >= 2) && getComputedStyle(target).width === (wide.matches ? '80px' : '40px'),
        JSON.stringify([innerWidth, innerHeight, devicePixelRatio, wide.media, wide.matches, compact.matches, highResolution.matches]));
    compact.addEventListener('change', event => check('media-change', event instanceof MediaQueryListEvent &&
        event.matches === compact.matches && event.matches === (innerHeight <= 500) && event.media === compact.media));
    check('ready', true);
} catch (error) {
    check('ready', false, `${error.name}: ${error.message}`);
}
</script></body></html>''')
 content['/queue-constructed-css.html'] = ('text/html', b'''
<!doctype html><html><head><title>Constructed stylesheets</title>
<link id="same" rel="stylesheet" href="/queue-constructed-same.css">
<link id="cross" rel="stylesheet" href="https://10.0.2.2:__CORS_PORT__/queue-constructed-cross.css">
</head><body><div id="target">Document style</div>
<div id="host"><template shadowrootmode="open"><div id="target">Shadow style</div></template></div>
<div id="linked">Linked style</div>
<script>
addEventListener('load', async () => {
    const check = (name, ok, detail = '') => __httpsCheck('queue-constructed-' + name, ok, detail);
    const throws = (name, run) => {
        try { run(); return false; } catch (error) { return error.name === name; }
    };
    try {
        const target = document.getElementById('target');
        const host = document.getElementById('host');
        const root = host.shadowRoot;
        const inner = root.firstChild;
        const sheet = new CSSStyleSheet();
        sheet.replaceSync('@import url("/queue-constructed-should-not-fetch.css"); #target { width: 123px; }');
        check('constructor', sheet instanceof StyleSheet && sheet.cssRules instanceof CSSRuleList &&
            sheet.cssRules === sheet.rules && sheet.cssRules.length === 1 && sheet.cssRules.item(0) === sheet.cssRules[0]);
        document.adoptedStyleSheets = [sheet];
        const width = node => getComputedStyle(node).width;
        const isolated = width(inner) !== '123px';
        root.adoptedStyleSheets.push(sheet);
        check('adoption', isolated && width(target) === '123px' && width(inner) === '123px' &&
            document.adoptedStyleSheets[0] === sheet && root.adoptedStyleSheets.length === 1,
            `${width(target)} / ${width(inner)}`);
        const replacement = await sheet.replace('#target { width: 146px; }');
        check('replace', replacement === sheet && width(target) === '146px' && width(inner) === '146px',
            `${replacement === sheet} / ${width(target)} / ${width(inner)}`);
        sheet.insertRule('#target { width: 171px; }', 1);
        const inserted = width(target) === '171px' && width(inner) === '171px';
        sheet.deleteRule(1);
        check('rules', inserted && width(target) === '146px' && width(inner) === '146px',
            `${inserted} / ${width(target)} / ${width(inner)}`);
        sheet.disabled = true;
        const disabled = width(target) !== '146px' && width(inner) !== '146px';
        sheet.disabled = false;
        check('enabled', disabled && width(target) === '146px' && width(inner) === '146px',
            `${disabled} / ${width(target)} / ${width(inner)}`);
        const list = root.adoptedStyleSheets;
        list.push(sheet);
        list.pop();
        sheet.replaceSync('#target { width: 151px; }');
        const duplicate = width(inner) === '151px';
        list.length = 0;
        check('removal', duplicate && list.length === 0 && width(inner) !== '151px' && width(target) === '151px',
            `${duplicate} / ${list.length} / ${width(target)} / ${width(inner)}`);
        const link = document.getElementById('cross').sheet;
        const own = document.getElementById('same').sheet;
        check('origin', own.cssRules.length === 1 && width(document.getElementById('linked')) === '93px' &&
            throws('SecurityError', () => link.cssRules) && throws('SecurityError', () => link.rules) &&
            throws('SecurityError', () => link.insertRule('div { color: red }')) &&
            throws('SecurityError', () => link.deleteRule(0)));
        check('limits', throws('RangeError', () => { list.length = 1000; }) &&
            throws('TypeError', () => Object.defineProperty(list, '0', {
                value: {}, enumerable: true, writable: true, configurable: true })) &&
            throws('NotAllowedError', () => list.push(own)) &&
            throws('QuotaExceededError', () => sheet.replaceSync(' '.repeat(65537))) && width(target) === '151px');
        check('ready', true);
    } catch (error) {
        check('ready', false, `${error.name}: ${error.message}`);
    }
});
</script></body></html>'''.replace(b'__CORS_PORT__',str(cors_port).encode()))
 content['/queue-constructed-same.css'] = ('text/css', b'#linked { height: 28px; }')
 content['/queue-constructed-cross.css'] = ('text/css', b'#linked { width: 93px; }')
 content['/queue-scroll-api.html'] = ('text/html', b'''
<!doctype html><title>Native scrolling APIs</title>
<style>
body { min-height: 1500px; }
#box { width: 180px; height: 80px; overflow: auto; }
#content { width: 500px; height: 340px; background-color: #204080; }
</style>
<div id="box"><div id="content">Scrollable content</div></div>
<script>
addEventListener('load', () => verifyScrolling().catch(error => {
    __httpsCheck('queue-scroll-api-events', false, String(error));
}));
async function verifyScrolling() {
    const box = document.getElementById('box');
    const root = document.scrollingElement;
    const initial = document.getElementById('content').getBoundingClientRect();
    __httpsCheck('queue-scroll-api-metrics', (root === document.documentElement || root === document.body) &&
        box.scrollWidth >= 500 && box.scrollHeight >= 340 &&
        box.clientWidth <= 180 && box.clientHeight <= 80,
        String([root?.nodeName, document.documentElement.nodeName, box.scrollWidth, box.scrollHeight,
            box.clientWidth, box.clientHeight]));

    let elementEvents = 0;
    let viewportEvents = 0;
    const elementEvent = new Promise(resolve => box.addEventListener('scroll', event => {
        if (event.target === box) ++elementEvents;
        resolve();
    }, { once: true }));
    const viewportEvent = new Promise(resolve => document.addEventListener('scroll', event => {
        if (event.target === document) ++viewportEvents;
        resolve();
    }, { once: true }));
    const result = box.scrollTo({ left: 35, top: 60 });
    const moved = document.getElementById('content').getBoundingClientRect();
    __httpsCheck('queue-scroll-api-element', box.scrollLeft === 35 && box.scrollTop === 60 &&
        Math.abs(initial.left - moved.left - 35) < 1 &&
        Math.abs(initial.top - moved.top - 60) < 1);
    await box.scrollBy(5, 12);
    await box.scrollTo({ top: 78 });
    __httpsCheck('queue-scroll-api-relative', box.scrollLeft === 40 && box.scrollTop === 78);
    await box.scroll(-50, 50000);
    __httpsCheck('queue-scroll-api-clamped', box.scrollLeft === 0 &&
        Math.abs(box.scrollTop - (box.scrollHeight - box.clientHeight)) <= 2);
    const detached = document.createElement('div');
    await detached.scrollTo({ left: Infinity, top: 100 });
    __httpsCheck('queue-scroll-api-detached', detached.scrollLeft === 0 && detached.scrollTop === 0);

    await window.scrollTo(0, 70);
    await root.scrollTo({ top: 90 });
    await window.scrollBy({ top: 34 });
    __httpsCheck('queue-scroll-api-viewport', window.scrollY === 124 &&
        window.pageYOffset === 124 && root.scrollTop === 124);
    await Promise.all([elementEvent, viewportEvent, result]);
    __httpsCheck('queue-scroll-api-events', elementEvents === 1 && viewportEvents === 1 &&
        result instanceof Promise);
}
</script>
''')
 content['/queue-dialog.html'] = ('text/html', b'''
<!doctype html><title>Native HTML dialog</title>
<button id="opener" type="button">Open dialog</button>
<button id="outside" type="button">Outside control</button>
<dialog id="dialog"><button id="inside" type="button">Close dialog</button></dialog>
<script>
const dialog = document.getElementById('dialog');
const opener = document.getElementById('opener');
const inside = document.getElementById('inside');
__httpsCheck('queue-dialog-interface', dialog instanceof HTMLDialogElement &&
    document.createElement('dialog') instanceof HTMLDialogElement && !dialog.open);
__httpsCheck('queue-dialog-hidden', getComputedStyle(dialog).display === 'none');
dialog.show();
__httpsCheck('queue-dialog-show', dialog.open && !dialog.matches(':modal'));
dialog.close('initial');
__httpsCheck('queue-dialog-close', !dialog.open && dialog.returnValue === 'initial');
opener.focus();
dialog.showModal();
__httpsCheck('queue-dialog-modal', dialog.open && dialog.matches(':modal') &&
    getComputedStyle(dialog).position === 'fixed');
function preventClose(event) { event.preventDefault(); }
dialog.addEventListener('cancel', preventClose);
dialog.requestClose('canceled');
__httpsCheck('queue-dialog-cancel', dialog.open && dialog.returnValue === 'initial');
dialog.removeEventListener('cancel', preventClose);
dialog.requestClose('accepted');
__httpsCheck('queue-dialog-return', !dialog.open && dialog.returnValue === 'accepted' &&
    document.activeElement === opener);
dialog.showModal();
__httpsCheck('queue-dialog-ready', dialog.open);
inside.addEventListener('click', () => dialog.close());
inside.addEventListener('focus', () => {
    __httpsCheck('queue-dialog-keyboard-focus', document.activeElement === inside);
});
dialog.addEventListener('close', () => {
    if (!dialog.open)
        __httpsCheck('queue-dialog-keyboard-close', document.activeElement === opener);
});
</script>
''')
 content['/queue-navigator.html'] = ('text/html', b'''
<!doctype html><title>Native Navigator</title><script>
__httpsCheck('queue-navigator-object', navigator === window.navigator &&
    navigator === window.clientInformation && navigator instanceof Navigator &&
    Object.prototype.toString.call(navigator) === '[object Navigator]');
__httpsCheck('queue-navigator-identity', navigator.userAgent === 'Ladybird-NexatrodeOS/0.1' &&
    navigator.platform === 'NexatrodeOS' && navigator.appCodeName === 'Mozilla');
__httpsCheck('queue-navigator-language', navigator.language === 'en' &&
    navigator.languages[0] === navigator.language && Object.isFrozen(navigator.languages));
__httpsCheck('queue-navigator-capabilities', typeof navigator.onLine === 'boolean' &&
    !('sendBeacon' in navigator) && !('geolocation' in navigator) &&
    !('mediaDevices' in navigator) && !('serial' in navigator));
</script>
''')
 zone_name, zone = timezone_profile.configured_timezone()
 dates = [datetime.datetime(2026, month, 15, 12, tzinfo=datetime.timezone.utc).astimezone(zone)
          for month in (1, 7)]
 # Include local-to-UTC construction and parse, the same native offset
 # lookup exercised by libraries that construct dates without a UTC suffix.
 cases = [(int(date.timestamp()) * 1000, date.month - 1, date.day, date.hour, date.minute,
           -int(date.utcoffset().total_seconds()) // 60, date.strftime('%Y-%m-%dT%H:%M:00'))
          for date in dates]
 content['/queue-timezone.html'] = ('text/html', f'''
<!doctype html><title>Native Date timezone</title><script>
const zone = {json.dumps(zone_name)};
const cases = {json.dumps(cases)};
const dateParts = cases.every(([epoch, month, day, hour, minute, offset]) => {{
    const date = new Date(epoch);
    return date.getFullYear() === 2026 && date.getMonth() === month &&
        date.getDate() === day && date.getHours() === hour && date.getMinutes() === minute &&
        date.getTimezoneOffset() === offset &&
        date.toTimeString().includes('(' + zone + ')');
}});
const localConstruction = cases.every(([epoch, month, day, hour, minute, offset, stamp]) => {{
    return new Date(2026, month, day, hour, minute).getTime() === epoch && Date.parse(stamp) === epoch;
}});
const clock = Date.now();
__httpsCheck('queue-timezone-date', dateParts);
__httpsCheck('queue-timezone-local', localConstruction);
__httpsCheck('queue-timezone-clock', clock > Date.UTC(2025, 0, 1) && clock < Date.UTC(2106, 0, 1));
</script>
'''.encode())
 content['/queue-tree.html'] = ('text/html', b'''
<!doctype html><title>DOM traversal</title>
<div id="root"><section id="skip"><span id="first">one</span></section>
<section id="reject"><span id="pruned">two</span></section><span id="last">three</span></div>
<p id="outside">outside</p>
<script>
const root = document.getElementById('root');
const first = document.getElementById('first');
const last = document.getElementById('last');
const filter = {
    acceptNode(node) {
        if (node.id === 'skip') return NodeFilter.FILTER_SKIP;
        if (node.id === 'reject') return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
    }
};
const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, filter);
const structureOK = walker instanceof TreeWalker && walker.root === root &&
    walker.currentNode === root && walker.whatToShow === NodeFilter.SHOW_ELEMENT;
const walkOK = walker.nextNode() === first && walker.nextNode() === last &&
    walker.nextNode() === null && walker.previousNode() === first;
walker.currentNode = root;
const relativeOK = walker.firstChild() === first && walker.parentNode() === root &&
    walker.lastChild() === last && walker.parentNode() === root;
const text = document.createTreeWalker(root, NodeFilter.SHOW_TEXT,
    node => node.data.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP);
const textOK = text.nextNode().data === 'one' && text.nextNode().data === 'two' &&
    text.nextNode().data === 'three' && text.nextNode() === null;
const iterator = document.createNodeIterator(root, NodeFilter.SHOW_ELEMENT, filter);
const ids = [];
for (let node; (node = iterator.nextNode());) ids.push(node.id);
const iteratorOK = iterator instanceof NodeIterator && iterator.root === root &&
    ids.join(',') === 'root,first,pruned,last' && iterator.previousNode() === last;
__httpsCheck('queue-tree-walker', structureOK && walkOK && relativeOK && textOK);
__httpsCheck('queue-node-iterator', iteratorOK);
</script>
''')
 content['/queue-pseudo.html'] = ('text/html', b'''
<!doctype html><title>Pseudo-element selectors</title>
<link rel="stylesheet" href="/queue-pseudo.css">
<span id="target"></span><span id="other"></span>
<script>
addEventListener('load', () => {
    const target = document.getElementById('target').getBoundingClientRect();
    const other = document.getElementById('other').getBoundingClientRect();
    __httpsCheck('queue-pseudo', target.width === 123 && target.height === 18 &&
        other.width === 0 && document.querySelector('span::before') === null);
});
</script>
''')
 content['/queue-pseudo.css'] = ('text/css', b'''
span { display: inline-block }
#target::before { content: ""; display: block; width: 123px; height: 18px }
#absent::before { content: ""; display: block; width: 200px; height: 20px }
''')
 for mode in ('stop', 'replace'):
  content[f'/queue-{mode}.html'] = ('text/html', f'''
<!doctype html><title>Held resource queue</title>
<h1>Held resource queue</h1>
<script>
fetch('/queue-{mode}-held.txt').then(() => __httpsCheck('queue-held-delivered', true), () => {{}});
for (let index = 0; index < 63; ++index)
    fetch('/queue-{mode}-stale.txt?' + index).catch(() => {{}});
__httpsCheck('queue-{mode}-issued', true);
</script>
'''.encode())
  content[f'/queue-{mode}-held.txt'] = ('text/plain', b'held')
  content[f'/queue-{mode}-stale.txt'] = ('text/plain', b'stale')
  content[f'/queue-{mode}-result.html'] = ('text/html', f'''
<!doctype html><title>Resource queue recovered</title>
<h1>Resource queue recovered</h1>
<script>__httpsCheck('queue-{mode}-result', true);</script>
'''.encode())
 style_padding=b'/*'+b'x'*32760+b'*/'
 content['/large-inline-stylesheets.html']=('text/html',b'<!doctype html><title>Inline stylesheet test</title>'
  + (b'<style>'+style_padding+b'#target { display: block; width: 180px; }</style>')*5
  + b'''<div id="target">Inline stylesheets loaded</div><script>
window.addEventListener('load', () => {
    const target = document.getElementById('target');
    const sheets = document.styleSheets.length;
    const width = getComputedStyle(target).width;
    __httpsCheck('large-inline-stylesheets', sheets === 5 && width === '180px', sheets + '/' + width);
});
</script>''')
 content['/inline-stylesheets-quota.html']=('text/html',b'<!doctype html><title>Stylesheet quota</title>'
  + (b'<style>'+style_padding+b'</style>')*7
  + b"<script>__httpsCheck('stylesheet-after-quota', false)</script>")
 content['/icon-mask.svg']=('image/svg+xml',b'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 20 20"><title>Fixture icon</title><g fill="#000"><path d="M3 3H17V7H7V17H3Z"/></g></svg>')
 unused_masks=b''.join(f'.unused-{i} {{ mask-image: url(/icon-mask.svg?unused={i}); }}\n'.encode() for i in range(20))
 content['/icon-masks.css']=('text/css',unused_masks+b'''
body { margin: 16px; background-color: #fff; }
.icon { display: block; width: 32px; height: 32px; margin: 8px; background-color: #b020d0; }
#remote { mask-image: url(/icon-mask.svg); }
#inline { -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20' viewBox='0 0 20 20'%3E%3Cpath fill='%23000' d='M3 3H17V7H7V17H3Z'/%3E%3C/svg%3E"); }
#broken { mask-image: url(/missing-icon-mask.svg); }
''')
 content['/icon-masks.html']=('text/html',b'''<!doctype html><title>SVG icon masks</title><link rel="stylesheet" href="/icon-masks.css">
<div class="icon" id="remote"></div><div class="icon" id="inline"></div><div class="icon" id="broken"></div>
<script>addEventListener('load',()=>{for(const id of ['remote','inline','broken']){
const el=document.getElementById(id), r=el.getBoundingClientRect();
__httpsCheck('icon-mask-'+id,getComputedStyle(el).getPropertyValue('mask-image').includes('url('),r.left+','+r.top+','+r.width+','+r.height);
}});</script>''')
 content['/rectangular-clip.html']=('text/html',b'''<!doctype html>
<title>Rectangular CSS clipping</title>
<style>
body { margin: 0; background-color: white; }
.toolbar { position: relative; height: 200px; }
.icon { position: absolute; left: 18px; top: 18px; width: 25px; height: 25px; background-color: #008140; }
.icon + span, .skip:not(:focus) {
    display: block; position: absolute !important; clip: rect(1px, 1px, 1px, 1px);
    top: 18px; left: 18px; width: 1px; height: 1px; margin: -1px;
    border: 0; padding: 0; overflow: hidden; color: #da178d;
}
.partial { position: absolute; top: 60px; left: 18px; width: 100px;
    height: 25px; clip: rect(0px, 35px, 25px, 0px); }
.partial > div { width: 100px; height: 25px; background-color: #2050ef; }
.visible { position: relative; top: 114px; left: 18px; width: 60px;
    height: 25px; clip: rect(1px, 1px, 1px, 1px); background-color: #e47820; }
.menu { visibility: hidden; color: #da178d; }
input:checked ~ .menu { visibility: visible; }
</style>
<div class="toolbar">
  <a href="#main"><span class="icon" aria-hidden="true"></span><span id="label">Navigation label</span></a>
  <a id="skip" class="skip" href="#main">Jump to main content</a>
  <div class="partial"><div></div></div>
  <div class="visible"></div>
</div>
<p id="main">Visible page content</p>
<input id="menu-toggle" type="checkbox" aria-label="Menu">
<div id="menu" class="menu">Hidden menu content</div>
<script>
addEventListener('load', () => {
    const label = document.getElementById('label');
    const style = getComputedStyle(label);
    const rect = label.getBoundingClientRect();
    __httpsCheck('rectangular-clip-label',
        style.position === 'absolute' && style.getPropertyValue('clip').startsWith('rect(')
        && rect.width === 1 && rect.height === 1 && label.textContent === 'Navigation label');
    const skip = document.getElementById('skip');
    const clip = () => getComputedStyle(skip).getPropertyValue('clip');
    const initiallyClipped = clip().startsWith('rect(');
    skip.focus();
    const focusRevealsLink = clip() === 'auto';
    skip.blur();
    __httpsCheck('rectangular-clip-focus', initiallyClipped && focusRevealsLink && clip().startsWith('rect('));
    const toggle = document.getElementById('menu-toggle');
    const menu = document.getElementById('menu');
    const visibility = () => getComputedStyle(menu).getPropertyValue('visibility');
    const initiallyHidden = visibility() === 'hidden';
    toggle.checked = true;
    const checkedRevealsMenu = visibility() === 'visible';
    toggle.checked = false;
    __httpsCheck('rectangular-clip-menu', initiallyHidden && checkedRevealsMenu && visibility() === 'hidden');
});
</script>''')
 def linked_css(size, rule):
  return ('text/css', b'/*'+b'x'*(size-len(rule)-4)+b'*/'+rule)
 content['/queue-linked-css-at-limit.css']=linked_css(512*1024,b'.unused { color: red; }'*1800+b'#target { width: 137px; }')
 content['/queue-linked-css-over-limit.css']=linked_css(512*1024+1,b'#target { width: 147px; }')
 content['/queue-linked-css-second.css']=linked_css(480*1024,b'#target { height: 59px; }')
 content['/queue-linked-css-over-document.css']=linked_css(32*1024+1,b'#target { width: 157px; }')
 content['/queue-linked-css-small.css']=('text/css',b'#target { width: 167px; }')
 content['/queue-linked-css-budget.html']=('text/html',br'''<!doctype html><title>Linked stylesheet budgets</title>
<p id="target">Linked stylesheet budgets</p><div id="styles"></div>
<script>
function addSheet(name, done) {
  const link = document.createElement('link');
  link.setAttribute('rel', 'stylesheet');
  link.addEventListener('load', () => done(true));
  link.addEventListener('error', () => done(false));
  link.setAttribute('href', '/queue-linked-css-' + name + '.css');
  document.getElementById('styles').appendChild(link);
}
const target = document.getElementById('target');
addSheet('over-limit', (oversize) => {
  __httpsCheck('linked-css-over-limit', !oversize);
  addSheet('at-limit', (large) => {
    __httpsCheck('linked-css-at-limit', large && target.getBoundingClientRect().width === 137);
    addSheet('second', (second) => {
      __httpsCheck('linked-css-second', second && target.getBoundingClientRect().height === 59);
      addSheet('over-document', (overflow) => {
        __httpsCheck('linked-css-over-document', !overflow && target.getBoundingClientRect().width === 137);
        addSheet('small', (small) => {
          __httpsCheck('linked-css-small-after-rejection', small && target.getBoundingClientRect().width === 167);
        });
      });
    });
  });
});
</script>''')
 content['/deep-limit.html']=('text/html',b'<html><body>'+b'<div>'*80+b'x'+b'</div>'*80+b'</body></html>')
 content['/attribute-limit.html']=('text/html',b'<html><body><p '+b' '.join(b'a'+str(i).encode()+b"='v'" for i in range(65))+b'>attributes</p></body></html>')
 content['/paint-limit.html']=('text/html',b'<html><body><p>'+b'a '*12000+b'</p></body></html>')
 content['/control-limit.html']=('text/html',b'<html><body>'+b'<input>'*17+b'</body></html>')
 content['/css-limit.html']=('text/html',b'<html><head><style>body{display:grid}</style></head><body><p>unsupported display</p></body></html>')
 content['/flex-layout.html']=('text/html',b'<html><body><div id="flex-row" style="display:flex;gap:4px;width:200px;height:50px"><div id="item-a" style="width:60px;height:40px;background:#dd5533"></div><div id="item-b" style="width:80px;height:40px;background:#22aa77"></div></div><script>let row=document.getElementById("flex-row");row.style.gap="12px";__httpsCheck("inline-cssom-named",row.style.gap==="12px"&&row.style.rowGap==="12px"&&row.style.columnGap==="12px");row.style.setProperty("gap","12px");__httpsCheck("inline-cssom",row.style.getPropertyValue("gap")==="12px"&&row.style.rowGap==="12px"&&row.style.columnGap==="12px");let computed=window.getComputedStyle(row);__httpsCheck("computed-style-values",computed.display==="flex"&&computed.width==="200px"&&computed.gap==="12px"&&computed.rowGap==="12px"&&computed.columnGap==="12px",[computed.display,computed.width,computed.gap,computed.rowGap,computed.columnGap].join("|"));row.style.columnGap="18px";let live18=computed.columnGap==="18px";row.style.columnGap="12px";let live12=computed.getPropertyValue("column-gap")==="12px";__httpsCheck("computed-style-live",live18&&live12,[live18,live12,computed.columnGap].join("|"));let readonly=false;try{computed.setProperty("width","1px")}catch(error){readonly=error.name==="NoModificationAllowedError"}__httpsCheck("computed-style-readonly",readonly&&computed.width==="200px");</script></body></html>')
 content['/inline-cssom-candidate.html']=('text/html',b'''<!doctype html><html><head><title>Inline CSSOM candidate</title></head><body><div id="box" style="display:block;--native-box-width:120px;--native-ink:#aa3377;width:var(--native-box-width);height:60px;border-width:2px;border-style:solid;border-color:#dd5533;border-radius:8px;overflow:hidden"><div id="child" style="color:var(--native-ink)">Inherited custom property</div></div><script>
const box=document.getElementById('box'), style=box.style, child=document.getElementById('child');
const initial=style.borderTopLeftRadius==='8px'&&style.borderBottomRightRadius==='8px'&&style.overflowX==='hidden'&&style.overflowY==='hidden';
__httpsCheck('inline-cssom-mobile-initial',initial,[style.borderTopLeftRadius,style.borderBottomRightRadius,style.overflowX,style.overflowY].join('|'));
const initialWidth=getComputedStyle(box).width, inheritedColor=getComputedStyle(child).color;
__httpsCheck('inline-cssom-custom-inheritance',initialWidth==='120px'&&inheritedColor==='rgb(170, 51, 119)',[initialWidth,inheritedColor].join('|'));
style.setProperty('--native-box-width','132px');
const liveWidth=getComputedStyle(box).width==='132px';
style.setProperty('--native-box-width','120px');
__httpsCheck('inline-cssom-custom-live',liveWidth&&getComputedStyle(box).width==='120px',[liveWidth,getComputedStyle(box).width].join('|'));
style.borderRadius='12px';
style.overflow='clip';
const computed=getComputedStyle(box),rect=box.getBoundingClientRect();
__httpsCheck('inline-cssom-mobile-shorthands',style.getPropertyValue('border-radius')==='12px'&&style.borderTopLeftRadius==='12px'&&style.overflowX==='clip'&&style.overflowY==='clip',[style.getPropertyValue('border-radius'),style.overflowX,style.overflowY].join('|'));
__httpsCheck('inline-cssom-mobile-computed',computed.borderTopLeftRadius==='12px'&&computed.borderBottomRightRadius==='12px'&&computed.overflowX==='clip'&&computed.overflowY==='clip'&&rect.width===124&&rect.height===64,[computed.borderTopLeftRadius,computed.overflowX,computed.overflowY,rect.width,rect.height].join('|'));
let denied=false;try{box.setAttribute('onclick','globalThis.inlineHandlerRan=true')}catch(error){denied=error.name==='NotSupportedError'}
__httpsCheck('inline-cssom-mobile-handler-denied',denied&&!('onclick' in box)&&!globalThis.inlineHandlerRan);
</script></body></html>''')
 content['/position-layout.html']=('text/html',b'<html><body><div id="position-parent" style="position:relative;top:10px;left:15px;width:180px;height:100px;background:#333"><div id="position-child" style="position:absolute;top:20px;left:30px;width:50px;height:24px;background:#dd5533">positioned</div><div id="position-edge-child" style="position:absolute;right:10px;bottom:8px;width:20px;height:10px;background:#22aa77"></div></div><div id="position-sticky" style="position:sticky;top:0;width:180px;height:28px;background:#22aa77">sticky header</div><div id="position-fixed" style="position:fixed;top:10px;left:20px;width:30px;height:16px;background:#2255dd"></div><button id="position-fixed-button" style="position:fixed;top:40px;left:70px;width:80px;height:32px">fixed action</button><div id="position-scroll-spacer" style="height:1600px"></div><script>let p=getComputedStyle(document.getElementById("position-parent"));let c=getComputedStyle(document.getElementById("position-child"));let e=getComputedStyle(document.getElementById("position-edge-child"));let f=document.getElementById("position-fixed"),fc=getComputedStyle(f),fr=f.getBoundingClientRect();let sticky=document.getElementById("position-sticky"),sc=getComputedStyle(sticky),sr=sticky.getBoundingClientRect();__httpsCheck("position-computed",p.position==="relative"&&p.top==="10px"&&p.left==="15px"&&c.position==="absolute"&&c.top==="20px"&&c.left==="30px"&&e.right==="10px"&&e.bottom==="8px",[p.position,p.top,p.left,c.position,c.top,c.left,e.right,e.bottom].join("|"));__httpsCheck("position-fixed-viewport",fc.position==="fixed"&&fr.x===20&&fr.y===10&&fr.width===30&&fr.height===16,[fc.position,fr.x,fr.y,fr.width,fr.height].join("|"));__httpsCheck("position-sticky-in-flow",sc.position==="sticky"&&sr.y>0&&sr.height===28,[sc.position,sr.y,sr.height].join("|"));let fixedButton=document.getElementById("position-fixed-button");fixedButton.addEventListener("click",()=>{let r=fixedButton.getBoundingClientRect(),s=sticky.getBoundingClientRect();__httpsCheck("position-sticky-scroll",s.y===0&&s.height===28,[window.scrollY,s.y,s.height].join("|"));__httpsCheck("position-fixed-scroll-click",r.x===70&&r.y===40,[r.x,r.y].join("|"));});</script></body></html>')
 content['/inline-style-layout.html']=content['/flex-layout.html']
 content['/grid-layout.html']=('text/html',b'<html><body><div id="grid-row" style="display:grid;grid-template-columns:80px 120px;column-gap:10px;width:210px;height:100px"><div id="cell-a" style="height:40px;background:#dd5533"></div><div id="cell-b" style="height:40px;background:#22aa77"></div></div></body></html>')
 content['/grid-limit.html']=('text/html',b'<html><body><div style="display:grid;grid-template-columns:repeat(1000000,1px)"><div>bounded</div></div></body></html>')
 content['/stylesheet-grid-layout.html']=('text/html',b'<html><head><link rel="stylesheet" href="/grid-layout.css"></head><body><div id="grid-row"><div id="cell-a"></div><div id="cell-b"></div></div></body></html>')
 content['/grid-layout.css']=('text/css',b'#grid-row{display:grid;grid-template-columns:80px 120px;column-gap:10px;width:210px;height:100px}#cell-a,#cell-b{height:40px}#cell-a{background:#dd5533}#cell-b{background:#22aa77}')
 content['/grid-autoflow-row.html']=('text/html',b'<html><body><div id="grid-auto-row" style="display:grid;grid-template-columns:50px 70px;column-gap:10px;width:130px"><div id="grid-row-a" style="width:20px;height:10px"></div><div id="grid-row-b" style="width:20px;height:10px"></div><div id="grid-row-c" style="width:20px;height:10px"></div></div></body></html>')
 content['/grid-autoflow-column.html']=('text/html',b'<html><body><div id="grid-auto-column" style="display:grid;grid-auto-flow:column;grid-template-rows:20px 30px;row-gap:5px;height:55px"><div id="grid-column-a" style="width:25px;height:10px"></div><div id="grid-column-b" style="width:25px;height:10px"></div><div id="grid-column-c" style="width:25px;height:10px"></div></div></body></html>')
 content['/grid-autoflow-row.css']=('text/css',b'#grid-auto-row{display:grid;grid-template-columns:50px 70px;column-gap:10px;width:130px}#grid-row-a,#grid-row-b,#grid-row-c{width:20px;height:10px}')
 content['/grid-autoflow-row-stylesheet.html']=('text/html',b'<html><head><link rel="stylesheet" href="/grid-autoflow-row.css"></head><body><div id="grid-auto-row"><div id="grid-row-a"></div><div id="grid-row-b"></div><div id="grid-row-c"></div></div></body></html>')
 content['/grid-autoflow-column.css']=('text/css',b'#grid-auto-column{display:grid;grid-auto-flow:column;grid-template-rows:20px 30px;row-gap:5px;height:55px}#grid-column-a,#grid-column-b,#grid-column-c{width:25px;height:10px}')
 content['/grid-autoflow-column-stylesheet.html']=('text/html',b'<html><head><link rel="stylesheet" href="/grid-autoflow-column.css"></head><body><div id="grid-auto-column"><div id="grid-column-a"></div><div id="grid-column-b"></div><div id="grid-column-c"></div></div></body></html>')
 content['/grid-extent-limit.html']=('text/html',b'<html><body><div style="display:grid;grid-template-columns:20px">'+b'<div style="height:1px"></div>'*258+b'</div></body></html>')
 content['/grid-fr-layout.html']=('text/html',b'<html><body><div id="grid-fr-row" style="display:grid;grid-template-columns:1fr 2fr;column-gap:20px;width:300px;height:100px"><div id="grid-fr-a" style="height:40px;background:#dd5533"></div><div id="grid-fr-b" style="height:40px;background:#22aa77"></div></div></body></html>')
 content['/stylesheet-grid-fr-layout.html']=('text/html',b'<html><head><link rel="stylesheet" href="/grid-fr-layout.css"></head><body><div id="grid-fr-row"><div id="grid-fr-a"></div><div id="grid-fr-b"></div></div></body></html>')
 content['/grid-fr-layout.css']=('text/css',b'#grid-fr-row{display:grid;grid-template-columns:1fr 2fr;column-gap:20px;width:300px;height:100px}#grid-fr-a,#grid-fr-b{height:40px}#grid-fr-a{background:#dd5533}#grid-fr-b{background:#22aa77}')
 content['/grid-intrinsic.html']=('text/html',b'<html><body><div id="grid-intrinsic-row" style="display:grid;grid-template-columns:min-content max-content minmax(min-content,max-content) fit-content(80px);column-gap:12px;width:560px"><div id="grid-intrinsic-min">alpha beta gamma</div><div id="grid-intrinsic-max">alpha beta gamma</div><div id="grid-intrinsic-range">alpha beta gamma</div><div id="grid-intrinsic-fit">alpha beta gamma</div></div></body></html>')
 content['/stylesheet-grid-intrinsic.html']=('text/html',b'<html><head><link rel="stylesheet" href="/grid-intrinsic.css"></head><body><div id="grid-intrinsic-row"><div id="grid-intrinsic-min">alpha beta gamma</div><div id="grid-intrinsic-max">alpha beta gamma</div><div id="grid-intrinsic-range">alpha beta gamma</div><div id="grid-intrinsic-fit">alpha beta gamma</div></div></body></html>')
 content['/grid-intrinsic.css']=('text/css',b'#grid-intrinsic-row{display:grid;grid-template-columns:min-content max-content minmax(min-content,max-content) fit-content(80px);column-gap:12px;width:560px}')
 content['/grid-auto-flow-dense.html']=('text/html',b'<html><body><div id="grid-dense" style="display:grid;grid-template-columns:50px 50px 50px;grid-auto-rows:30px;grid-auto-flow:row dense;column-gap:5px;row-gap:5px;width:160px"><div id="grid-dense-wide-a" style="grid-column:span 2"></div><div id="grid-dense-wide-b" style="grid-column:span 2"></div><div id="grid-dense-small"></div></div></body></html>')
 content['/grid-repeat-minmax.html']=('text/html',b'<html><body><div id="grid-repeat" style="display:grid;grid-template-columns:repeat(2,minmax(40px,1fr));column-gap:20px;width:220px;height:100px"><div id="grid-repeat-a" style="height:40px"></div><div id="grid-repeat-b" style="height:40px"></div></div></body></html>')
 content['/grid-repeat-minmax.css']=('text/css',b'#grid-repeat{display:grid;grid-template-columns:repeat(2,minmax(40px,1fr));column-gap:20px;width:220px;height:100px}#grid-repeat-a,#grid-repeat-b{height:40px}')
 content['/stylesheet-grid-repeat-minmax.html']=('text/html',b'<html><head><link rel="stylesheet" href="/grid-repeat-minmax.css"></head><body><div id="grid-repeat"><div id="grid-repeat-a"></div><div id="grid-repeat-b"></div></div></body></html>')
 content['/grid-auto-repeat.html']=('text/html',b'<html><body><div id="grid-auto-fit" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(100px,1fr));column-gap:10px;width:320px;height:100px"><div id="grid-auto-fit-a" style="height:40px"></div><div id="grid-auto-fit-b" style="height:40px"></div></div><div id="grid-auto-fill" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(100px,1fr));column-gap:10px;width:320px;height:100px"><div id="grid-auto-fill-a" style="height:40px"></div><div id="grid-auto-fill-b" style="height:40px"></div></div></body></html>')
 content['/media-query-inline.html']=('text/html',b'<html><head><style>#media-grid{display:grid;grid-template-columns:80px;width:200px;height:40px}#media-item{height:20px}#media-orientation-grid{display:grid;grid-template-columns:100px;width:200px;height:40px}#media-orientation-item{height:20px}#media-height-grid{display:grid;grid-template-columns:120px;width:200px;height:40px}#media-height-item{height:20px}#media-scheme-grid{display:grid;grid-template-columns:100px;width:200px;height:40px}#media-scheme-item{height:20px}@media screen and (min-width:500px){#media-grid{grid-template-columns:120px}}@media screen and (max-width:499px){#media-grid{grid-template-columns:40px}}@media screen and (orientation:landscape){#media-orientation-grid{grid-template-columns:160px}}@media screen and (orientation:portrait){#media-orientation-grid{grid-template-columns:60px}}@media screen and (max-height:500px){#media-height-grid{grid-template-columns:40px}}@media screen and (prefers-color-scheme:dark){#media-scheme-grid{grid-template-columns:70px}}@media screen and (prefers-color-scheme:light){#media-scheme-grid{grid-template-columns:50px}}</style></head><body><div id="media-grid"><div id="media-item"></div></div><div id="media-orientation-grid"><div id="media-orientation-item"></div></div><div id="media-height-grid"><div id="media-height-item"></div></div><div id="media-scheme-grid"><div id="media-scheme-item"></div></div></body></html>')
 content['/media-query-linked.html']=('text/html',b'<html><head><link rel="stylesheet" href="/media-query.css"></head><body><div id="media-grid"><div id="media-item"></div></div><div id="media-orientation-grid"><div id="media-orientation-item"></div></div><div id="media-height-grid"><div id="media-height-item"></div></div><div id="media-scheme-grid"><div id="media-scheme-item"></div></div></body></html>')
 content['/media-query.css']=('text/css',b'#media-grid{display:grid;grid-template-columns:80px;width:200px;height:40px}#media-item{height:20px}#media-orientation-grid{display:grid;grid-template-columns:100px;width:200px;height:40px}#media-orientation-item{height:20px}#media-height-grid{display:grid;grid-template-columns:120px;width:200px;height:40px}#media-height-item{height:20px}#media-scheme-grid{display:grid;grid-template-columns:100px;width:200px;height:40px}#media-scheme-item{height:20px}@media screen and (min-width:500px){#media-grid{grid-template-columns:120px}}@media screen and (max-width:499px){#media-grid{grid-template-columns:40px}}@media screen and (orientation:landscape){#media-orientation-grid{grid-template-columns:160px}}@media screen and (orientation:portrait){#media-orientation-grid{grid-template-columns:60px}}@media screen and (max-height:500px){#media-height-grid{grid-template-columns:40px}}@media screen and (prefers-color-scheme:dark){#media-scheme-grid{grid-template-columns:70px}}@media screen and (prefers-color-scheme:light){#media-scheme-grid{grid-template-columns:50px}}')
 # Exercise media preferences tied to the native device profile: NexatrodeOS
 # currently requests reduced motion and the display runs at 2 CSS px/device px.
 media_base=b'#media-motion-grid,#media-resolution-grid,#media-pointer-grid,#media-hover-grid{display:grid;grid-template-columns:100px;width:200px;height:40px}#media-motion-item,#media-resolution-item,#media-pointer-item,#media-hover-item{height:20px}'
 media_rules=b'@media screen and (prefers-reduced-motion:reduce){#media-motion-grid{grid-template-columns:60px}}@media screen and (prefers-reduced-motion:no-preference){#media-motion-grid{grid-template-columns:30px}}@media screen and (min-resolution:2dppx){#media-resolution-grid{grid-template-columns:80px}}@media screen and (max-resolution:1.5dppx){#media-resolution-grid{grid-template-columns:40px}}@media screen and (pointer:coarse){#media-pointer-grid{grid-template-columns:40px}}@media screen and (pointer:fine){#media-pointer-grid{grid-template-columns:80px}}@media screen and (hover:none){#media-hover-grid{grid-template-columns:40px}}@media screen and (hover:hover){#media-hover-grid{grid-template-columns:80px}}'
 for path in ('/media-query-inline.html','/media-query-linked.html'):
  mime,html=content[path]
  html=html.replace(b'</body>',b'<div id="media-motion-grid"><div id="media-motion-item"></div></div><div id="media-resolution-grid"><div id="media-resolution-item"></div></div><div id="media-pointer-grid"><div id="media-pointer-item"></div></div><div id="media-hover-grid"><div id="media-hover-item"></div></div></body>')
  media_api_probe=b'''<script>const wideMedia=window.matchMedia('(min-width: 500px)');const narrowMedia=window.matchMedia('(max-width: 499px)');const compactMedia=window.matchMedia('(max-height: 500px)');const coarseMedia=window.matchMedia('(pointer: coarse)');const fineMedia=window.matchMedia('(pointer: fine)');const hoverMedia=window.matchMedia('(hover: hover)');const noHoverMedia=window.matchMedia('(hover: none)');const anyCoarseMedia=window.matchMedia('(any-pointer: coarse)');const anyFineMedia=window.matchMedia('(any-pointer: fine)');const anyHoverMedia=window.matchMedia('(any-hover: hover)');const resolutionMedia=window.matchMedia('(min-resolution: 2dppx)');compactMedia.addEventListener('change',event=>__httpsCheck('media-match-height-change',event.matches===(window.innerHeight<=500)&&compactMedia.matches===event.matches));const pixelRatio=window.devicePixelRatio;const mediaMatchOk=wideMedia.matches===(window.innerWidth>=500)&&narrowMedia.matches===(window.innerWidth<=499)&&wideMedia.media.length>0&&typeof wideMedia.addListener==='function'&&typeof compactMedia.addEventListener==='function'&&typeof pixelRatio==='number'&&Number.isFinite(pixelRatio)&&pixelRatio>0&&resolutionMedia.matches===(pixelRatio>=2);__httpsCheck('media-match-api',mediaMatchOk,JSON.stringify([window.innerWidth,window.innerHeight,wideMedia.matches,narrowMedia.matches,wideMedia.media,typeof wideMedia.addListener,typeof compactMedia.addEventListener,pixelRatio,resolutionMedia.matches]));__httpsCheck('media-input-capability-api',coarseMedia.matches!==fineMedia.matches&&hoverMedia.matches!==noHoverMedia.matches&&anyCoarseMedia.matches===coarseMedia.matches&&anyFineMedia.matches===fineMedia.matches&&anyHoverMedia.matches===hoverMedia.matches);</script>'''
  html=html.replace(b'</body>',media_api_probe+b'</body>')
  if path.endswith('inline.html'):
   html=html.replace(b'</style>',media_base+media_rules+b'</style>')
  content[path]=(mime,html)
 mime,css=content['/media-query.css']
 content['/media-query.css']=(mime,css+media_base+media_rules)
 content['/geometry.html']=('text/html',b'''<!doctype html><html><head></head><body style="margin:0"><div id="box" style="display:block;width:120px;height:40px"></div><div id="wrap" style="display:block;width:88px;font-size:16px"><span id="wrapped">one two three four five six seven eight nine</span></div><div id="hidden" style="display:none"></div><script>
__httpsCheck('domrect-start',true,'');
let b=document.getElementById('box');__httpsCheck('domrect-lookup',!!b,'');
let r=b.getBoundingClientRect(),h=document.getElementById('hidden');
__httpsCheck('domrect-initial',r.width===120&&r.height===40,String([r.x,r.y,r.width,r.height]));
let c=[],clientError='';try{c=b.getClientRects()}catch(e){clientError=String(e)}
__httpsCheck('domrect-client-rects',!clientError&&c.length===1&&c[0].width===120&&c[0].height===40,clientError||String([c.length,c.length?c[0].width:0,c.length?c[0].height:0]));
let wrapped=document.getElementById('wrapped'),wrap=document.getElementById('wrap'),fragments=wrapped.getClientRects(),bounds=wrapped.getBoundingClientRect(),wrapBounds=wrap.getBoundingClientRect();
__httpsCheck('domrect-inline-text',wrapped.textContent.length>=40,'');
__httpsCheck('domrect-inline-display',getComputedStyle(wrapped).display==='inline','');
__httpsCheck('domrect-inline-fragments',fragments.length>=2&&fragments[0].height>0&&fragments[1].height>0&&bounds.width>=fragments[0].width&&bounds.height>=fragments[0].height,String([fragments.length,bounds.width,bounds.height,wrapBounds.width,wrapBounds.height,getComputedStyle(wrap).display,getComputedStyle(wrap).width,wrapped.textContent.length]));
let hr=h.getBoundingClientRect();__httpsCheck('domrect-hidden-zero',hr.width===0&&hr.height===0,'');
let hc=h.getClientRects();__httpsCheck('domrect-hidden-client-rects',hc.length===0,'');
b.style.width='140px';r=b.getBoundingClientRect();c=b.getClientRects();
__httpsCheck('domrect-after-style-reflow',r.width===140&&c.length===1&&c[0].width===140,'');
</script></body>''')
 content['/grid-areas-layout.html']=('text/html',b'<html><body><div id="grid-areas-row" style="display:grid;grid-template-columns:100px 100px;grid-template-rows:40px 60px;grid-template-areas:\'hero hero\' \'side main\';column-gap:10px;row-gap:5px;width:210px;height:105px"><div id="cell-hero" style="grid-area:hero;height:40px;background:#dd5533"></div><div id="cell-side" style="grid-area:side;height:60px;background:#22aa77"></div><div id="cell-main" style="grid-area:main;height:60px;background:#3366cc"></div></div></body></html>')
 content['/grid-subgrid.html']=('text/html',b'''<!doctype html><html><body><div id="subgrid-parent" style="display:grid;grid-template-columns:80px 120px;column-gap:10px;width:210px"><div id="subgrid-child" style="display:grid;grid-template-columns:subgrid;grid-column:1 / span 2"><div id="subgrid-a" style="height:24px"></div><div id="subgrid-b" style="height:24px"></div></div></div><script>
const a=document.getElementById('subgrid-a').getBoundingClientRect(),b=document.getElementById('subgrid-b').getBoundingClientRect();
const ok=Math.abs(a.width-80)<1&&Math.abs(b.width-120)<1&&Math.abs(b.x-(a.x+90))<1&&a.height===24&&b.height===24;
__httpsCheck('grid-subgrid-track-geometry',ok,String([a.x,a.width,b.x,b.width]));
</script></body></html>''')
 content['/stylesheet-grid-areas-layout.html']=('text/html',b'<html><head><link rel="stylesheet" href="/grid-areas-layout.css"></head><body><div id="grid-areas-row"><div id="cell-hero"></div><div id="cell-side"></div><div id="cell-main"></div></div></body></html>')
 content['/grid-areas-layout.css']=('text/css',b'#grid-areas-row{display:grid;grid-template-columns:100px 100px;grid-template-rows:40px 60px;grid-template-areas:\'hero hero\' \'side main\';column-gap:10px;row-gap:5px;width:210px;height:105px}#cell-hero{grid-area:hero;height:40px;background:#dd5533}#cell-side{grid-area:side;height:60px;background:#22aa77}#cell-main{grid-area:main;height:60px;background:#3366cc}')
 content['/table-layout.html']=('text/html',b'''<!doctype html><html><body><table id="table-root" style="width:300px"><caption>Quarterly totals</caption><thead><tr><th id="table-span" colspan="2">Quarter</th></tr></thead><tbody><tr><td id="table-rowspan" rowspan="2">North</td><td id="table-top">12</td></tr><tr><td id="table-lower">14</td></tr></tbody></table></body></html>''')
 content['/stylesheet-table-layout.html']=('text/html',b'''<!doctype html><html><head><link rel="stylesheet" href="/table-layout.css"></head><body><table id="table-root"><caption>Quarterly totals</caption><thead><tr><th id="table-span" colspan="2">Quarter</th></tr></thead><tbody><tr><td id="table-rowspan" rowspan="2">North</td><td id="table-top">12</td></tr><tr><td id="table-lower">14</td></tr></tbody></table></body></html>''')
 content['/table-layout.css']=('text/css',b'''#table-root{width:300px;border-collapse:collapse}#table-root caption{height:20px}#table-root th,#table-root td{height:24px;padding:2px}''')
 content['/queue-check.html']=('text/html',b'''<!doctype html><title>Checkbox invalidation</title>
<style>p { color: #115533 } input { width: 30px }</style>
<main>'''+b'<p>Stable paragraph</p>'*35+b'''</main><input type="checkbox" id="box"><script>
addEventListener('load', () => {
 const box=document.getElementById("box"),para=document.querySelector("p");
 const old=para.getBoundingClientRect().width;
 box.checked=true;
 __httpsCheck("local-state",box.checked && getComputedStyle(box).width==="30px");
 __httpsCheck("local-siblings",getComputedStyle(para).color==="rgb(17, 85, 51)" && para.getBoundingClientRect().width===old);
});
</script>''')
 content['/selector-lists.html']=('text/html',b'''<!doctype html><title>Selector lists</title>
<style>
:is(#absent, .match) { width: 130px }
:where(.match) { height: 40px }
.match:hover { width: 190px }
.sample, #ranked { color: #aa3377 }
.sample[data-mode] { color: #004488 }
[data-mode] { width: 82px }
.sample { width: 93px }
@media (min-width: 300px) { .changed > span { color: #115533 } }
</style>
<div class="match" id="target">Selector lists</div>
<div class="sample" id="ranked" data-mode="test"><span id="label">Inherited</span></div>
<script>addEventListener('load', () => {
 const element = document.getElementById('target');
 const rect = element.getBoundingClientRect();
 __httpsCheck('selector-lists', rect.width === 130 && rect.height === 40 &&
     element.matches(':is(.absent, .match)') && element.matches(':where(.match)'));
 const ranked = document.getElementById('ranked');
 const label = document.getElementById('label');
 __httpsCheck('selector-cascade', getComputedStyle(label).color === 'rgb(170, 51, 119)' &&
     getComputedStyle(ranked).width === '93px');
 ranked.setAttribute('class', 'changed');
 __httpsCheck('selector-update', getComputedStyle(label).color === 'rgb(17, 85, 51)' &&
     getComputedStyle(ranked).width === '82px');
});</script>''')
 content['/rule-limit.html']=('text/html',b'<html><head><style>'+b'p{color:red}'*1537+b'</style></head><body><p>rules</p></body></html>')
 large_rule_css=[f'#unused-rule-{i}{{color:#123456}}'.encode() for i in range(300)]
 # Exercise the aggregate author rule budget across normal-sized style nodes.
 large_rule_styles=b''.join(b'<style>'+b''.join(large_rule_css[i:i+50])+b'</style>' for i in range(0,len(large_rule_css),50))
 content['/large-rule-sheet.html']=('text/html',b'<html><head>'+large_rule_styles+b'''<style>#rule-budget-target{width:137px;height:20px;color:#123456}</style></head><body><div id="rule-budget-target"></div><script>
addEventListener('load',()=>{const target=document.getElementById('rule-budget-target'),rect=target.getBoundingClientRect();
__httpsCheck('large-css-rule-sheet',window.getComputedStyle(target).width==='137px'&&rect.width===137,[window.getComputedStyle(target).width,rect.width].join('|'));});
</script></body></html>''')
 content['/formatting.html']=('text/html',b'<html><body>'+b'<b><i><p>repair</b>works</i></p>'*8+b'</body></html>')
 content['/inline-style.html']=('text/html',b'<html><head><style>h1{color:#aa3377}</style></head><body><h1>Inline stylesheet</h1></body></html>')
 content['/script-error.html']=('text/html',b"<html><head><script>this is invalid !!!</script><script>throw new Error('ordinary page error')</script></head><body><h1>Script error recovery</h1></body></html>")
 content['/retry.html']=('text/html',b'<html><body><h1>Retry succeeded</h1></body></html>')
 content['/cross-navigation-final.html']=('text/html',b'<!doctype html><html><body><h1 id="cross-navigation">CROSS ORIGIN NAVIGATION PASSED</h1></body></html>')
 content['/status-304']=('text/html',b'<html><body>not a redirect</body></html>')
 content['/corrupt.png']=('image/png',b'\x89PNG\r\n\x1a\ntruncated')
 content['/css-import-bounded.html']=('text/html',b'''<!doctype html><html><head><title>Bounded CSS imports</title><link rel="stylesheet" href="/css-import-root.css"><link rel="stylesheet" href="/css-import-depth-1.css"><link rel="stylesheet" href="/css-import-not-css.css"><script>
window.addEventListener('load',()=>{
 const width=id=>getComputedStyle(document.getElementById(id)).width;
 __httpsCheck('css-import-nested-upstream',width('css-import-nested')==='123px',width('css-import-nested'));
 __httpsCheck('css-import-depth-eight-allowed',width('css-import-depth-9')==='99px',width('css-import-depth-9'));
 __httpsCheck('css-import-depth-nine-denied',width('css-import-depth-10')!=='101px',width('css-import-depth-10'));
 __httpsCheck('css-import-rejects-non-css-mime',width('css-import-not-css')!=='103px',width('css-import-not-css'));
});
</script></head><body><div id="css-import-nested"></div><div id="css-import-depth-9"></div><div id="css-import-depth-10"></div><div id="css-import-not-css"></div></body></html>''')
 content['/css-import-root.css']=('text/css',b'@import url("/css-import-child.css");')
 content['/css-import-child.css']=('text/css',b'#css-import-nested{width:123px;height:20px}')
 content['/shadow-stylesheet.html']=('text/html',b'''<!doctype html><title>Shadow stylesheet ownership</title>
<div id="host"><template shadowrootmode="open"><style>#target { height: 23px }</style><div id="target">Shadow content</div></template></div>
<script>
const host = document.getElementById('host');
const root = host.shadowRoot;
const style = root.firstChild;
const target = root.childNodes[1];
window.addEventListener('load', () => {
 const replacement = '#target { height: 29px }';
 style.textContent = replacement;
 __httpsCheck('shadow-stylesheet-replaced', target.isConnected && style.textContent === replacement);
 host.parentNode.removeChild(host);
 __httpsCheck('shadow-stylesheet-detached', !target.isConnected);
});
</script>''')
 content['/css-import-not-css.css']=('text/html',b'#css-import-not-css{width:103px;height:20px}')
 content['/css-import-quirks.html']=('text/html',b'''<html><head><link rel="stylesheet" href="/css-import-not-css.css"><script>addEventListener('load',()=>{const width=getComputedStyle(document.getElementById('css-import-not-css')).width;__httpsCheck('css-import-quirks-same-origin-exception',width==='103px',width)})</script></head><body><div id="css-import-not-css"></div></body></html>''')
 content['/css-import-cross-origin-quirks.html']=('text/html',f'''<html><head><link rel="stylesheet" href="https://10.0.2.2:{cors_port}/css-import-not-css.css"><script>addEventListener('load',()=>{{const width=getComputedStyle(document.getElementById('css-import-not-css')).width;__httpsCheck('css-import-quirks-cross-origin-rejected',width!=='103px',width)}})</script></head><body><div id="css-import-not-css"></div></body></html>'''.encode())
 content['/webfont.html']=('text/html',b'''<!doctype html><html><head><style>@font-face{font-family:NexaRemoteRoboto;src:url('/oversized-webfont.ttf') format('truetype'),url('/roboto-webfont.woff2') format('woff2'),url('/roboto-webfont.ttf') format('truetype');font-style:normal;font-weight:400}#webfont-target{font-family:NexaRemoteRoboto,sans-serif;font-size:40px;color:rgb(17,136,68)}</style></head><body><p id="webfont-target">Nexa web font</p><script>
addEventListener('load',()=>{
  __httpsCheck('webfont-document-complete',document.readyState==='complete',document.readyState);
  __httpsCheck('webfont-dom-ready',getComputedStyle(document.getElementById('webfont-target')).fontFamily.includes('NexaRemoteRoboto'));
  const fonts=document.fonts;
  __httpsCheck('document-fonts-api',!!fonts&&typeof fonts.load==='function'&&typeof fonts.check==='function');
  if(fonts&&typeof fonts.load==='function'&&typeof fonts.check==='function'){
    __httpsCheck('document-fonts-ready-api',!!fonts.ready&&typeof fonts.ready.then==='function');
    fonts.ready.then(()=>__httpsCheck('document-fonts-ready',true),()=>__httpsCheck('document-fonts-ready',false));
    __httpsCheck('document-fonts-check',typeof fonts.check('40px NexaRemoteRoboto','Nexa web font')==='boolean');
    fonts.load('40px NexaRemoteRoboto','Nexa web font').then(faces=>{
      __httpsCheck('document-fonts-load',faces.length>0);
      __httpsCheck('document-fonts-check-loaded',fonts.check('40px NexaRemoteRoboto','Nexa web font')===true);
    },()=>__httpsCheck('document-fonts-load',false));
  }
});
</script></body></html>''')
 # Same markup without @font-face: paints with the embedded Roboto fallback.
 content['/webfont-fallback.html']=('text/html',b'''<!doctype html><html><head><style>#webfont-target{font-family:sans-serif;font-size:40px;color:rgb(17,136,68)}</style></head><body><p id="webfont-target">Nexa web font</p><script>
addEventListener('load',()=>__httpsCheck('webfont-fallback-ready',true));
</script></body></html>''')
 content['/roboto-webfont.ttf']=('font/ttf',(ROOT/'experiments/slint-notes/assets/fonts/Roboto-Regular.ttf').read_bytes())
 # Lowercase maps to capital glyphs so the downloaded face is visible in scanout.
 content['/roboto-webfont.woff2']=('font/woff2',(HERE/'fixtures/NexaRemoteRobotoCaps.woff2').read_bytes())
 content['/oversized-webfont.ttf']=('font/ttf',b'\0\1\0\0'+b'X'*(1024*1024))
 for depth in range(1,10):
  body=(f'@import url("/css-import-depth-{depth+1}.css");' if depth<9 else '')
  if depth==9:body+='@import url("/css-import-depth-10.css");'
  if depth==9:body+='#css-import-depth-9{width:99px;height:20px}'
  content[f'/css-import-depth-{depth}.css']=('text/css',body.encode())
 content['/css-import-depth-10.css']=('text/css',b'#css-import-depth-10{width:101px;height:20px}')
 return content
@contextlib.contextmanager
def serving(stage):
 cfg=json.loads((stage/'fixture.json').read_text());content=routes(cfg['good_port'],cfg['cors_port']);replacement=threading.Event();worker_navigation=threading.Event();worker_parallel=WorkerParallelFixture();worker_pool=WorkerPoolFixture();worker_fetch_slow=threading.Event();log=stage/'requests.jsonl';lock=threading.Lock();servers=[];threads=[];retry_count=0
 resource_queue_releases={mode:threading.Event() for mode in ('stop','replace')}
 class Handler(http.server.BaseHTTPRequestHandler):
  protocol_version='HTTP/1.1'
  def log_message(self,*args):pass
  def record_request(self,method):
   body=b''
   if method in ('POST','PATCH'):
    try:length=int(self.headers.get('Content-Length','0'))
    except ValueError:length=-1
    if 0<=length<=16384:body=self.rfile.read(length)
    else:self.close_connection=True
   with lock:
    with log.open('a') as f:f.write(json.dumps(dict(method=method,path=self.path,port=self.server.server_port,origin=self.headers.get('Origin'),user_agent=self.headers.get('User-Agent'),cookie=self.headers.get('Cookie'),authorization=self.headers.get('Authorization'),acr_method=self.headers.get('Access-Control-Request-Method'),acr_headers=self.headers.get('Access-Control-Request-Headers'),test_header=self.headers.get('X-Nexa-Test'),content_type=self.headers.get('Content-Type'),body=body.decode('utf-8','replace'),time=time.time()))+'\n')
   return body
  def do_GET(self):
   self.read_only_request('GET')
  def do_HEAD(self):
   self.read_only_request('HEAD')
  def read_only_request(self,method):
   nonlocal retry_count
   self.record_request(method)
   path=self.path.split('?',1)[0];status=200;headers={}
   if path in ('/fetch-api-slow.txt','/xhr-native-slow.txt'):time.sleep(3)
   hold_worker_script(path,worker_navigation)
   hold_resource_queue_fixture(path,resource_queue_releases)
   headers.update(worker_fixture_policy_headers(path))
   if path=='/replace-slow.html':replacement.clear();replacement.wait(20);path='/index.html'
   if path=='/index.html':replacement.set()
   if path=='/slow.html':time.sleep(3);path='/index.html'
   if path=='/slow.css':time.sleep(8);path='/style.css'
   if path=='/retry.html':
    retry_count+=1
    if retry_count%2:status=503
   if path=='/status-304':status=304;headers['Location']='/index.html'
   if path=='/trusted-inner-html.html':headers['Content-Security-Policy']="require-trusted-types-for 'script'; trusted-types native-fixture"
   if path=='/csp-resources.html':headers['Content-Security-Policy']="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'none'"
   if path=='/csp-report.html':headers['Content-Security-Policy']="script-src 'self'; report-uri /csp-report"
   if path=='/cookie-start.html':
    headers['Set-Cookie']=['server=visible; Path=/; Secure; SameSite=Lax','secret=hidden; Path=/; Secure; HttpOnly; SameSite=Lax']
   if path in ('/cors-allow.txt','/cors-credentials.txt','/cors-credentials-no-acac.txt',
               '/module-cors-allowed.js','/module-cors-dependency.js',
               '/module-cors-credentialed.js','/module-cors-credentialed-dependency.js',
               '/module-cors-credentialed-no-acac.js'):
    headers['Access-Control-Allow-Origin']=self.headers.get('Origin','')
    if path=='/cors-credentials.txt':headers['Access-Control-Allow-Credentials']='true'
    if path in ('/module-cors-credentialed.js','/module-cors-credentialed-dependency.js'):
     headers['Access-Control-Allow-Credentials']='true'
   if path=='/module-cors-credentialed-wildcard.js':
    headers['Access-Control-Allow-Origin']='*'
    headers['Access-Control-Allow-Credentials']='true'
   if path=='/module-cors-wildcard.js':headers['Access-Control-Allow-Origin']='*'
   if path=='/module-cors-mismatch.js':headers['Access-Control-Allow-Origin']='https://wrong-origin.invalid'
   if path=='/module-cors-redirect.js':
    status=302;headers['Location']=f'https://10.0.2.2:{cfg["good_port"]}/module-cors-redirect-final.js';mime,body='text/plain',b'redirect'
   if path=='/cors-credentials-wildcard.txt':
    headers['Access-Control-Allow-Origin']='*'
    headers['Access-Control-Allow-Credentials']='true'
   if path=='/fetch-api.html':headers['Set-Cookie']='cors-session=present; Path=/; Secure; SameSite=Lax'
   if path=='/xhr-native-response.txt':headers['X-Nexa-Test']='xhr-header-ok'
   if path in ('/redirect','/cross','/cross-navigation','/downgrade','/loop'):
    status=302;headers['Location']={'/redirect':'/index.html','/cross':'https://10.0.2.2:18446/index.html','/cross-navigation':f'https://10.0.2.2:{cfg["cors_port"]}/cross-navigation-final.html','/downgrade':f'http://10.0.2.2:{cfg["good_port"]}/index.html','/loop':'/loop'}[path];mime,body='text/plain',b'redirect'
   elif path=='/oversize':mime,body='text/html',b'x'*65537
   elif path=='/search-result.html':
    from urllib.parse import parse_qs
    query=parse_qs(self.path.split('?',1)[1] if '?' in self.path else '')
    term=query.get('term',[''])[0]
    if term=='Ladybird native':mime,body='text/html',b'<!doctype html><html><body><h1 id="result">GET FORM PASSED</h1></body></html>'
    else:status=400;mime,body='text/plain',b'bad form query'
   elif path=='/post-redirect-result.html':
    from urllib.parse import parse_qs
    redirect_status=parse_qs(self.path.split('?',1)[1] if '?' in self.path else '').get('status',[''])[0]
    if redirect_status in ('301','302','303'):
     marker=f'post-redirect-{redirect_status}-get'
     text=f'POST REDIRECT {redirect_status} GET PASSED'
     mime,body='text/html',f'<!doctype html><html><body><h1 id="result">{text}</h1><script>__httpsCheck("{marker}",document.getElementById("result").textContent==="{text}")</script></body></html>'.encode()
    else:status=400;mime,body='text/plain',b'wrong redirect method'
   elif path=='/cookie-start.html':
    mime,body='text/html',b'''<!doctype html><html><body><h1>COOKIE START</h1><script>
const before=document.cookie;
__httpsCheck('cookie-response-visible',before.includes('server=visible')&&!before.includes('secret=hidden'),before);
document.cookie='script=written; Path=/; Secure; SameSite=Lax';
const after=document.cookie;
__httpsCheck('cookie-script-write',after.includes('script=written')&&!after.includes('secret=hidden'),after);
__httpsCheck('cookie-script-secure-origin',location.protocol==='https:');
</script></body></html>'''
   elif path=='/cookie-resource.html':
    mime,body='text/html',b'''<!doctype html><html><body><h1>COOKIE RESOURCE</h1><script src="/cookie-resource.js"></script><script>
const value=document.cookie;
__httpsCheck('cookie-resource-visible',globalThis.cookieResourceLoaded===true&&value.includes('server=visible')&&value.includes('script=written')&&value.includes('resource=returned')&&!value.includes('secret=hidden'),value);
</script></body></html>'''
   elif path=='/cookie-resource.js':
    mime,body='text/javascript',b"globalThis.cookieResourceLoaded=true;"
    headers['Set-Cookie']='resource=returned; Path=/; Secure; SameSite=Lax'
   elif path=='/cookie-return.html':
    mime,body='text/html',b'''<!doctype html><html><body><h1>COOKIE RETURN</h1><script>
const value=document.cookie;
__httpsCheck('cookie-return-visible',value.includes('server=visible')&&value.includes('script=written')&&value.includes('resource=returned')&&!value.includes('secret=hidden'),value);
</script></body></html>'''
   elif (worker_fetch:=worker_fetch_fixture_response(method,path,self.headers,slow_started=worker_fetch_slow)) is not None:
    status,mime,body,extra=worker_fetch;headers.update(extra)
   elif (destination:=worker_fixture_redirect(path,cfg['cors_port'])) is not None:
    status=302;headers['Location']=destination;mime,body='text/plain',b'redirect'
   elif (pool := worker_pool.response(path)) is not None:status,mime,body=pool
   elif (parallel := worker_parallel.response(path)) is not None:status,mime,body=parallel
   elif path in content:mime,body=content[path]
   else:status=404;mime,body='text/plain',b'not found'
   try:
    self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Connection','close')
    for k,v in headers.items():
     for value in v if isinstance(v,(list,tuple)) else (v,):self.send_header(k,value)
    self.end_headers()
    if method!='HEAD':self.wfile.write(body)
    worker_parallel.response_sent(path,status)
   except (BrokenPipeError,ConnectionResetError,ssl.SSLError):pass
  def do_OPTIONS(self):
   self.record_request('OPTIONS')
   path=self.path.split('?',1)[0]
   if path not in ('/cors-preflight.txt','/cors-preflight-denied-method.txt','/cors-preflight-denied-header.txt') or self.headers.get('Access-Control-Request-Method')!='PATCH' or self.headers.get('Access-Control-Request-Headers','').lower()!='x-nexa-test':
    self.send_response(403);self.send_header('Content-Length','0');self.send_header('Connection','close');self.end_headers();return
   allow_method='GET' if path=='/cors-preflight-denied-method.txt' else 'PATCH'
   allow_headers='x-other' if path=='/cors-preflight-denied-header.txt' else 'x-nexa-test'
   self.send_response(204);self.send_header('Access-Control-Allow-Origin',self.headers.get('Origin',''));self.send_header('Access-Control-Allow-Methods',allow_method);self.send_header('Access-Control-Allow-Headers',allow_headers);self.send_header('Access-Control-Max-Age','0');self.send_header('Vary','Origin');self.send_header('Content-Length','0');self.send_header('Connection','close');self.end_headers()
  def do_PATCH(self):
   self.record_request('PATCH')
   path=self.path.split('?',1)[0]
   if path!='/cors-preflight.txt' or self.headers.get('X-Nexa-Test')!='preflight':
    self.send_response(403);self.send_header('Content-Length','0');self.send_header('Connection','close');self.end_headers();return
   body=b'Preflighted CORS response';self.send_response(200);self.send_header('Content-Type','text/plain');self.send_header('Access-Control-Allow-Origin',self.headers.get('Origin',''));self.send_header('Content-Length',str(len(body)));self.send_header('Connection','close');self.end_headers();self.wfile.write(body)
  def do_POST(self):
   body=self.record_request('POST');path=self.path.split('?',1)[0]
   if (worker_fetch:=worker_fetch_fixture_response('POST',path,self.headers,body)) is not None:
    status,mime,response,headers=worker_fetch
    self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(response)));self.send_header('Connection','close')
    for name,value in headers.items():self.send_header(name,value)
    self.end_headers();self.wfile.write(response);return
   if path.startswith('/post-redirect-') and path.rsplit('-',1)[-1] in ('301','302','303','307','308'):
    redirect_status=int(path.rsplit('-',1)[-1])
    valid=self.headers.get('Content-Type','').split(';',1)[0].strip().lower()=='application/x-www-form-urlencoded' and body==b'secret=Ladybird+native'
    if not valid:self.send_response(400);self.send_header('Content-Length','0');self.end_headers();return
    redirect_body=b'redirect'
    self.send_response(redirect_status);self.send_header('Location',f'/post-redirect-result.html?status={redirect_status}');self.send_header('Content-Length',str(len(redirect_body)));self.send_header('Connection','close');self.end_headers();self.wfile.write(redirect_body);return
   if path=='/post-redirect-result.html':
    from urllib.parse import parse_qs
    redirect_status=parse_qs(self.path.split('?',1)[1] if '?' in self.path else '').get('status',[''])[0]
    if redirect_status in ('307','308') and self.headers.get('Content-Type','').split(';',1)[0].strip().lower()=='application/x-www-form-urlencoded' and body==b'secret=Ladybird+native':
     marker=f'post-redirect-{redirect_status}-post'
     text=f'POST REDIRECT {redirect_status} POST PASSED'
     response=f'<!doctype html><html><body><h1 id="result">{text}</h1><script>__httpsCheck("{marker}",document.getElementById("result").textContent==="{text}")</script></body></html>'.encode()
     self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Content-Length',str(len(response)));self.send_header('Connection','close');self.end_headers();self.wfile.write(response);return
    self.send_response(400);self.send_header('Content-Length','0');self.send_header('Connection','close');self.end_headers();return
   if path=='/post-result.html':
    from urllib.parse import parse_qs
    if self.headers.get('Content-Type','').split(';',1)[0].strip().lower()=='application/x-www-form-urlencoded' and parse_qs(body.decode('ascii','strict'))=={'secret':['Ladybird native']}:
     response=b'<!doctype html><html><body><h1>POST FORM PASSED</h1><p>Ladybird native</p></body></html>'
     self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Content-Length',str(len(response)));self.send_header('Connection','close');self.end_headers();self.wfile.write(response);return
    self.send_response(400);self.send_header('Content-Length','0');self.send_header('Connection','close');self.end_headers();return
   if path=='/csp-report':
    valid=self.headers.get('Content-Type','').split(';',1)[0].strip().lower()=='application/csp-report' and not self.headers.get('Cookie') and not self.headers.get('Authorization')
    try:
     report=json.loads(body.decode('utf-8'))
     violation=report.get('csp-report',{})
     valid=valid and isinstance(violation,dict) and isinstance(violation.get('document-uri'),str) and isinstance(violation.get('violated-directive'),str)
    except (UnicodeDecodeError,json.JSONDecodeError):valid=False
    self.send_response(204 if valid else 400);self.send_header('Content-Length','0');self.send_header('Connection','close');self.end_headers();return
   if path=='/xhr-native-post.txt':
    if body!=b'xhr post body':self.send_response(400);self.send_header('Content-Length','0');self.end_headers();return
    response=b'XHR POST body accepted';self.send_response(200);self.send_header('Content-Type','text/plain');self.send_header('Content-Length',str(len(response)));self.send_header('Connection','close');self.end_headers();self.wfile.write(response);return
   if path!='/fetch-post.txt':
    self.send_response(405);self.send_header('Content-Length','0');self.send_header('Connection','close');self.end_headers();return
   body=b'POST body: hello from Ladybird';self.send_response(200);self.send_header('Content-Type','text/plain');self.send_header('Content-Length',str(len(body)));self.send_header('Connection','close');self.end_headers();self.wfile.write(body)
 class Server(http.server.ThreadingHTTPServer):
  daemon_threads=True
  def handle_error(self,*a):pass
 try:
  for port,certdir in ((cfg['good_port'],stage/'test-fixture-tls'),(cfg['bad_port'],stage/'bad-cert/test-fixture-tls'),(cfg['cors_port'],stage/'test-fixture-tls')):
   server=Server(('127.0.0.1',port),Handler);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(certdir/'server.pem',certdir/'server.key');server.socket=ctx.wrap_socket(server.socket,server_side=True);servers.append(server)
   t=threading.Thread(target=server.serve_forever,daemon=True);t.start();threads.append(t)
  yield cfg
 finally:
  replacement.set()
  for s in servers:s.shutdown();s.server_close()
  for t in threads:t.join(timeout=2)
