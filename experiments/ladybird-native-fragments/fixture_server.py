# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import COMPLETION_SOURCE
spec=importlib.util.spec_from_file_location('fragments_completion_server',COMPLETION_SOURCE/'fixture_server.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
prepare=parent.prepare
_owner=parent
while hasattr(_owner,"parent"):_owner=_owner.parent
routes=getattr(_owner.serving,"__wrapped__",_owner.serving).__globals__["routes"]
import contextlib,http.server,json,ssl,threading,time
@contextlib.contextmanager
def serving(stage):
 import gates
 gates.configure(stage)
 cfg=json.loads((stage/'fixture.json').read_text());content=routes(cfg['good_port']);replacement=threading.Event();log=stage/'requests.jsonl';lock=threading.Lock();servers=[];threads=[];retry_count=0
 class Handler(http.server.BaseHTTPRequestHandler):
  protocol_version='HTTP/1.1'
  def log_message(self,*args):pass
  def do_GET(self):
   nonlocal retry_count
   with lock:
    with log.open('a') as f:f.write(json.dumps(dict(path=self.path,port=self.server.server_port,time=time.time()))+'\n')
   path=self.path.split('?',1)[0];status=200;headers={}
   if path=='/replace-slow.html':replacement.clear();replacement.wait(20);path='/index.html'
   if path=='/index.html':replacement.set()
   if path=='/slow.html':time.sleep(3);path='/index.html'
   if path=='/slow.css':time.sleep(3);path='/style.css'
   if path=='/retry.html':
    retry_count+=1
    if retry_count%2:status=503
   if path=='/status-304':status=304;headers['Location']='/index.html'
   if path=='/inline.html':headers['Content-Security-Policy']="require-trusted-types-for 'script'; trusted-types native-fixture"
   if path=='/fragments-review-redirect':
    status=302;headers['Location']='/fragments-review-static.html';mime,body='text/plain',b'redirect'
   elif path in ('/redirect','/cross','/downgrade','/loop'):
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
  gates.release_all()
  replacement.set()
  for s in servers:s.shutdown();s.server_close()
  for t in threads:t.join(timeout=2)

