# SPDX-License-Identifier: BSD-2-Clause
"""Loopback-only controlled content. No host directory browsing or system trust edits."""
import contextlib,hashlib,http.server,importlib.util,json,os,socket,ssl,subprocess,threading,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
_slow_response_release=None
def release_slow_response():
 if _slow_response_release is not None:_slow_response_release.set()
def prepare(stage):
 def run(cmd,log):
  with open(log,'w') as out:subprocess.run(list(map(str,cmd)),stdout=out,stderr=subprocess.STDOUT,check=True)
 spec=importlib.util.spec_from_file_location('tls_fixture',ROOT/'experiments/netsurf-native/fixtures.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 ca=m.prepare_tls(stage,run)
 bad=stage/'bad-cert';bad.mkdir(exist_ok=True);m.prepare_tls(bad,run)
 p=stage/'fixture.json'
 if not p.exists():
  sockets=[]
  for _ in range(2):
   s=socket.socket();s.bind(('127.0.0.1',0));sockets.append(s)
  ports=[s.getsockname()[1] for s in sockets]
  p.write_text(json.dumps(dict(good_port=ports[0],bad_port=ports[1],ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest()),indent=2)+'\n')
  for s in sockets:s.close()
 cfg=json.loads(p.read_text());cfg['ca_sha256']=hashlib.sha256(ca.read_bytes()).hexdigest();p.write_text(json.dumps(cfg,indent=2)+'\n')
 (stage/'fixture_config.h').write_text(f'#pragma once\n#define HTTPS_GOOD_PORT {cfg["good_port"]}\n#define HTTPS_BAD_PORT {cfg["bad_port"]}\n#define HTTPS_HOME "https://10.0.2.2:{cfg["good_port"]}/index.html"\n')
 return cfg
CSS=b'html,body,div,p,h1,form,input,button{display:block} head,title,link,script{display:none} body{margin:16px;color:#23374f;font-size:16px} h1{color:#aa3377;font-size:28px} img{display:block;width:96px;height:64px} input{width:240px;height:32px;border:1px solid #23374f} button{width:240px;height:32px} p{margin:8px 0}'
JS=b'''document.getElementById('status').textContent='HTTPS CSS JavaScript PNG JPEG ready';
let field=document.getElementById('name');field.addEventListener('input',()=>__httpsCheck('typed',true,field.value));document.getElementById('tap').addEventListener('click',()=>{document.getElementById('status').textContent='HTTPS button clicked';__httpsCheck('click',true)});
window.addEventListener('load',()=>{let p=document.getElementById('png'),j=document.getElementById('jpeg');__httpsCheck('resources',document.styleSheets.length===1 && p.complete && j.complete && p.naturalWidth===96 && j.naturalWidth===96);});'''
def routes(port=443):
 assets=ROOT/'build/ladybird-native-images/assets'
 # Exact controlled asset bytes, never arbitrary paths from a request.
 content={'/index.html':('text/html',b'''<!doctype html><html><head><title>Native HTTPS</title><link rel="stylesheet" href="/style.css"><script defer src="/script.js"></script></head><body><h1>Ladybird native HTTPS</h1><p id="status">Loading controlled resources.</p><p>Verified TLS with external CSS, JavaScript and decoded PNG and JPEG.</p><input id="name" value="Ada"><button id="tap" type="button">Test native input</button><img id="png" src="/photo.png"><img id="jpeg" src="/photo.jpg"><p><a href="/index.html">Reload this controlled page</a></p><p>The page remains usable during background loading.</p></body></html>'''),'/style.css':('text/css',CSS),'/script.js':('text/javascript',JS),'/photo.png':('image/png',(assets/'photo.png').read_bytes()),'/photo.jpg':('image/jpeg',(assets/'photo.jpg').read_bytes())}
 content['/long-link.html']=('text/html',content['/index.html'][1].replace(b'href="/index.html"',b'href="https://10.0.2.2:'+str(port).encode()+b'/'+b'a'*3000+b'"'))
 content['/wrong-type']=('text/html-bogus',content['/index.html'][1])
 content['/case-type']=('TEXT/HTML; charset=UTF-8',content['/index.html'][1])
 content['/policy.html']=('text/html',content['/index.html'][1].replace(b'/script.js',b'/policy.js'))
 content['/policy.js']=('text/javascript',JS+b"window.addEventListener('load',()=>{let i=document.createElement('img');i.addEventListener('load',()=>__httpsCheck('packaged-allowed',true));i.addEventListener('error',()=>__httpsCheck('packaged-denied',true));i.src='resource://ladybird-demo/assets/photo.png';document.documentElement.appendChild(i)});")
 content['/pending.html']=('text/html',content['/index.html'][1].replace(b'</head>',b"<link id='slow' rel='stylesheet' href='/slow.css'><script>document.getElementById('slow').addEventListener('error',()=>__httpsCheck('pending-link-error',true));__httpsCheck('cancel-armed',true);</script></head>"))
 content['/errors.html']=('text/html',content['/index.html'][1].replace(b'/script.js',b'/errors.js'))
 errors=b"""window.addEventListener('load',()=>{let count=0;let fail=()=>{if(++count===4)__httpsCheck('negative-resources',true)};
 for(let [tag,path] of [['link','/missing.css'],['script','/photo.png'],['script','/overscript.js'],['img','/corrupt.png']]){let el=document.createElement(tag);el.addEventListener('error',fail);if(tag==='link'){el.setAttribute('rel','stylesheet');el.setAttribute('href',path)}else el.setAttribute('src',path);document.documentElement.appendChild(el)}});"""
 content['/errors.js']=('text/javascript',JS+errors)
 content['/overscript.js']=('text/javascript',b"__httpsCheck('should-not-run',false);"+b' '*16385)
 content['/corrupt.png']=('image/png',b'\x89PNG\r\n\x1a\ntruncated')
 return content
@contextlib.contextmanager
def serving(stage):
 global _slow_response_release
 cfg=json.loads((stage/'fixture.json').read_text());content=routes(cfg['good_port']);replacement=threading.Event();log=stage/'requests.jsonl';lock=threading.Lock();servers=[];threads=[]
 _slow_response_release=threading.Event()
 class Handler(http.server.BaseHTTPRequestHandler):
  protocol_version='HTTP/1.1'
  def log_message(self,*args):pass
  def do_GET(self):
   with lock:
    with log.open('a') as f:f.write(json.dumps(dict(path=self.path,port=self.server.server_port,time=time.time()))+'\n')
   path=self.path.split('?',1)[0];status=200;headers={}
   if path=='/replace-slow.html':replacement.clear();replacement.wait(20);path='/index.html'
   if path=='/index.html':replacement.set()
   if path=='/slow.html':_slow_response_release.wait(30);path='/index.html'
   if path=='/slow.css':time.sleep(3);path='/style.css'
   if path in ('/redirect','/cross','/downgrade','/loop'):
    status=302;headers['Location']={'/redirect':'/index.html','/cross':f'https://10.0.2.2:{cfg["bad_port"]}/index.html','/downgrade':f'http://10.0.2.2:{cfg["good_port"]}/index.html','/loop':'/loop'}[path];mime,body='text/plain',b'redirect'
   elif path=='/oversize':mime,body='text/html',b'x'*65537
   elif path in content:mime,body=content[path]
   else:status=404;mime,body='text/plain',b'not found'
   try:
    self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Connection','close')
    for k,v in headers.items():self.send_header(k,v)
    self.end_headers();self.wfile.write(body)
   except (BrokenPipeError,ConnectionResetError,ssl.SSLError):pass
 class Server(http.server.ThreadingHTTPServer):
  daemon_threads=True
  def handle_error(self,*a):pass
 try:
  for port,certdir in ((cfg['good_port'],stage/'test-fixture-tls'),(cfg['bad_port'],stage/'bad-cert/test-fixture-tls')):
   server=Server(('127.0.0.1',port),Handler);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(certdir/'server.pem',certdir/'server.key');server.socket=ctx.wrap_socket(server.socket,server_side=True);servers.append(server)
   t=threading.Thread(target=server.serve_forever,daemon=True);t.start();threads.append(t)
  yield cfg
 finally:
  replacement.set()
  _slow_response_release.set();_slow_response_release=None
  for s in servers:s.shutdown();s.server_close()
  for t in threads:t.join(timeout=2)
