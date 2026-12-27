# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import HISTORY_SOURCE,HERE
spec=importlib.util.spec_from_file_location('inline_history_fixture',HISTORY_SOURCE/'fixture_server.py');history=importlib.util.module_from_spec(spec);spec.loader.exec_module(history)
prepare=history.prepare
inherited_routes=history.routes

def routes(port=443,cors_port=443):
 content=inherited_routes(port,cors_port)
 content['/inline-static.html']=('text/html',b"<html><head><title>Inline CSS</title></head><body><div id='box' style='display:block;width:220px;height:80px;background-color:#cc3344;color:#ffffff'>Inline style rendered</div><p><a href='/index.html'>Continue</a></p><script>__httpsCheck('inline-static',true);</script></body></html>")
 content['/inline.html']=('text/html',b"<html><head><title>Native CSSOM</title><link rel='stylesheet' href='/inline.css'><script defer src='/inline.js'></script></head><body><div id='container'><div id='box' style='display:block;width:220px;height:80px;background-color:#cc3344;color:#ffffff'><span id='child' style='color:var(--inline-accent)'>Inherited text</span></div></div><button id='action' type='button'>Next style change</button><button id='detach' type='button'>Detach or reattach</button></body></html>")
 content['/inline.css']=('text/css',(HERE/'fixtures/inline.css').read_bytes())
 content['/inline-probe.png']=content['/photo.png']
 content['/inline.js']=('text/javascript',(HERE/'fixtures/inline.js').read_bytes())
 for name,script in {
  'css-text':"document.getElementById('box').style.cssText='x'.repeat(4097)",
  'value':"document.getElementById('box').style.setProperty('width','x'.repeat(4097))",
  'name':"document.getElementById('box').style.setProperty('x'.repeat(257),'1px')",
  'storage':"document.getElementById('box').style.fontFamily='\"'+'A'.repeat(4000)+'\"'",
 }.items():
  body=('<html><body><div id="box" style="display:block;width:220px;height:80px;background-color:#cc3344;color:#ffffff">Budget</div><script>'+script+'</script></body></html>').encode()
  content['/inline-limit-'+name+'.html']=('text/html',body)
 for length in (4096,4097):
  style=b'width:120px;height:80px;background-color:#cc3344;';style+=b' '*(length-len(style))
  content['/inline-limit-'+str(length)+'.html']=('text/html',b'<html><body><div id="box" style="'+style+b'">Bounded attribute</div><script>__httpsCheck("inline-boundary",true)</script></body></html>')
 from review_fixtures import add
 return add(content)
history.parent.routes=routes
serving=history.serving
