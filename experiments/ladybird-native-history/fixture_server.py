# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import PARENT
spec=importlib.util.spec_from_file_location('history_fixture_parent',PARENT/'fixture_server.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
prepare=parent.prepare
inherited_routes=parent.routes
def routes(port=443):
 content=inherited_routes(port)
 css=b'#history-tail{height:1400px} #focus-gap{height:650px} #focus-gap-two{height:650px} input,button{display:block;width:240px;height:32px}'
 content['/style.css']=('text/css',content['/style.css'][1]+css)
 for page in ('a','b','c'):
  next_page={'a':'b','b':'c','c':'a'}[page]
  body=(f"<html><head><link rel='stylesheet' href='/style.css'><title>History {page}</title></head><body><h1>History {page}</h1><input id='name' value='Ada'><p><a href='/history-{next_page}.html'>Next page</a></p><div id='history-tail'></div><p>History bottom {page}: <a href='/history-{next_page}.html'>Next from bottom</a></p><script>document.getElementById('name').addEventListener('input',e=>__httpsCheck('history-typed',true,e.target.value));__httpsCheck('history-{page}',true);</script></body></html>").encode()
  content['/history-'+page+'.html']=('text/html',body)
 content['/history-delayed.html']=('text/html',content['/history-a.html'][1].replace(b"href='/style.css'",b"href='/slow.css'").replace(b'History a',b'History delayed'))
 content['/focus.html']=('text/html',b"<html><head><link rel='stylesheet' href='/style.css'></head><body><input id='start' value='one'><button id='first' type='button'>First duplicate</button><div id='focus-gap'></div><input id='plain' value='Ada'><input disabled value='disabled'><div id='focus-gap-two'></div><button id='last' type='button'>Last duplicate</button><script>let f=document.getElementById('plain'),last=document.getElementById('last');f.removeAttribute('id');document.getElementById('first').id='duplicate';last.id='duplicate';f.addEventListener('input',e=>__httpsCheck('offscreen-typed',true,e.target.value));last.addEventListener('click',()=>__httpsCheck('offscreen-click',true));__httpsCheck('focus-ready',true);</script></body></html>")
 content['/focus-single.html']=('text/html',b"<html><head><link rel='stylesheet' href='/style.css'></head><body><div id='history-tail'></div><input id='only' value='Ada'><script>let f=document.getElementById('only');f.removeAttribute('id');f.addEventListener('focus',()=>__httpsCheck('single-focus',true));f.addEventListener('input',e=>__httpsCheck('single-typed',true,e.target.value));__httpsCheck('single-ready',true);</script></body></html>")
 return content
parent.routes=routes
serving=parent.serving
