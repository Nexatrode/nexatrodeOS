# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import COMPLETION_SOURCE, ROOT
spec=importlib.util.spec_from_file_location('fragments_completion_server',COMPLETION_SOURCE/'fixture_server.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
prepare=parent.prepare
_owner=parent
while hasattr(_owner,"parent"):_owner=_owner.parent
routes=getattr(_owner.serving,"__wrapped__",_owner.serving).__globals__["routes"]
sites_fixture_spec=importlib.util.spec_from_file_location(
 'native_sites_fixture_server',ROOT/'experiments/ladybird-native-sites/fixture_server.py')
sites_fixture=importlib.util.module_from_spec(sites_fixture_spec)
sites_fixture_spec.loader.exec_module(sites_fixture)
import base64,contextlib,hashlib,http.server,json,ssl,threading,time,os
@contextlib.contextmanager
def serving(stage, *, trusted_secondary=False):
 import gates
 gates.configure(stage)
 cfg=json.loads((stage/'fixture.json').read_text());content=gates.Content(routes(cfg['good_port']));replacement=threading.Event();worker_navigation=threading.Event();worker_parallel=sites_fixture.WorkerParallelFixture();worker_pool=sites_fixture.WorkerPoolFixture();worker_fetch_slow=threading.Event();log=stage/'requests.jsonl';lock=threading.Lock();servers=[];threads=[];retry_count=0;cookie_vault_first_served=False
 resource_queue_releases={mode:threading.Event() for mode in ('stop','replace')}
 # This server listens on the good and secondary fixture ports.
 content.update({path: response for path, response in sites_fixture.routes(cfg['good_port'],cfg['bad_port']).items()
                 if path.startswith(('/native-worker','/many-links','/table-layout','/queue-')) or path in {'/shadow-stylesheet.html', '/large-tree.html', '/node-limit.html',
                    '/stylesheet-table-layout.html', '/selector-lists.html',
                    '/large-inline-stylesheets.html', '/inline-stylesheets-quota.html', '/inline-style-limit.html'}})
 content['/domtokenlist.html']=('text/html',b"<html class='seed'><head><script>let c=document.documentElement.classList;let a=(c.contains('seed')&&!c.contains('missing'));c.add('one','two');let b=c.contains('one')&&c.contains('two');let d=c.replace('one','three')&&!c.contains('one')&&c.contains('three');let e=c.toggle('four')&&c.contains('four')&&!c.toggle('four')&&!c.contains('four');c.remove('seed','two','three');let f=c.length===0;__httpsCheck('domtokenlist',a&&b&&d&&e&&f)</script></head><body>DOMTokenList</body></html>")
 good=b'globalThis.sriGood=true;';bad=b'globalThis.sriBad=true;';plain=b'globalThis.sriPlain=true;'
 token='sha256-'+base64.b64encode(hashlib.sha256(good).digest()).decode()
 content['/sri-good.js']=('text/javascript',good);content['/sri-bad.js']=('text/javascript',bad);content['/sri-plain.js']=('text/javascript',plain)
 content['/script-sri.html']=('text/html',("<html><head><script src='/sri-good.js' integrity='%s'></script><script src='/sri-bad.js' integrity='%s'></script><script src='/sri-plain.js'></script><script>__httpsCheck('script-sri',globalThis.sriGood===true && globalThis.sriBad===undefined && globalThis.sriPlain===true)</script></head><body>SRI</body></html>"%(token,token)).encode())
 module_good=b'globalThis.moduleSriGood=true;';module_bad=b'globalThis.moduleSriBad=true;'
 module_token='sha384-'+base64.b64encode(hashlib.sha384(module_good).digest()).decode()
 content['/module-sri-good.js']=('text/javascript',module_good);content['/module-sri-bad.js']=('text/javascript',module_bad)
 content['/module-sri.html']=('text/html',("<html><head><script type='module' src='/module-sri-good.js' integrity='%s'></script><script type='module' src='/module-sri-bad.js' integrity='sha384-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'></script><script>window.addEventListener('load',()=>__httpsCheck('module-script-sri',globalThis.moduleSriGood===true && globalThis.moduleSriBad===undefined))</script></head><body>Module SRI</body></html>"%module_token).encode())
 content['/script-sri-redirect.html']=('text/html',("<html><head><script src='/sri-redirect-good.js' integrity='%s'></script><script src='/sri-redirect-bad.js' integrity='%s'></script><script>__httpsCheck('script-sri-redirect',globalThis.sriGood===true && globalThis.sriBad===undefined)</script></head><body>SRI redirect</body></html>"%(token,token)).encode())
 css_good=b'body { margin: 0 } #target { width: 120px; height: 80px; background-color: #ff0000 }';css_bad=css_good.replace(b'#ff0000',b'#0000ff')
 css_token='sha256-'+base64.b64encode(hashlib.sha256(css_good).digest()).decode()
 digest=lambda algorithm,body:algorithm+'-'+base64.b64encode(getattr(hashlib,algorithm)(body).digest()).decode()
 strong384=b'globalThis.sri384=true;';strong512=b'globalThis.sri512=true;';strong_deny=b'globalThis.sriStrongBad=true;'
 for name,body in (('384',strong384),('512',strong512),('strong-bad',strong_deny)):content['/sri-'+name+'.js']=('text/javascript',body)
 content['/sri-strong.html']=('text/html',("<html><head><script src='/sri-384.js' integrity='%s'></script><script src='/sri-512.js' integrity='sha256-incorrect %s'></script><script src='/sri-strong-bad.js' integrity='%s sha512-incorrect'></script><script>__httpsCheck('sri-strong',globalThis.sri384===true && globalThis.sri512===true && globalThis.sriStrongBad===undefined)</script></head><body>Strong hashes</body></html>"%(digest('sha384',strong384),digest('sha512',strong512),digest('sha256',strong_deny))).encode())
 for label,metadata,expected in (('384',digest('sha384',css_good),1),('512','sha256-incorrect '+digest('sha512',css_good),1),('strong-bad',digest('sha256',css_good)+' sha512-incorrect',0)):
  content['/style-sri-strong-'+label+'.html']=('text/html',("<html><head><link rel='stylesheet' href='/sri-good.css' integrity='%s'><script>window.addEventListener('load',()=>__httpsCheck('style-sri-strong-%s',document.styleSheets.length===%d))</script></head><body><div id='target'>Target</div></body></html>"%(metadata,label,expected)).encode())
 for path,body in (('/sri-good.css',css_good),('/sri-bad.css',css_bad),('/sri-plain.css',css_good)):content[path]=('text/css',body)
 for label,path,integrity,expected in (('good','/sri-good.css'," integrity='%s'"%css_token,1),('bad','/sri-bad.css'," integrity='%s'"%css_token,0),('plain','/sri-plain.css','',1)):
  content['/style-sri-'+label+'.html']=('text/html',("<html><head><link rel='stylesheet' href='%s'%s><script>window.addEventListener('load',()=>__httpsCheck('style-sri-%s',document.styleSheets.length===%d))</script></head><body><div id='target'>Target</div></body></html>"%(path,integrity,label,expected)).encode())
 content['/sri-malformed.html']=('text/html',b"<html><head><link rel='stylesheet' href='/sri-good.css' integrity='?'><link rel='stylesheet' href='/sri-bad.css' integrity='sha256-incorrect ?'><script src='/sri-good.js' integrity='?'></script><script src='/sri-bad.js' integrity='sha256-incorrect ?'></script><script>window.addEventListener('load',()=>__httpsCheck('sri-malformed',globalThis.sriGood===true && globalThis.sriBad===undefined && document.styleSheets.length===1))</script></head><body><div id='target'>Target</div></body></html>")
 content['/script-sri-malformed.html']=('text/html',b"<html><head><script src='/sri-good.js' integrity='?'></script><script src='/sri-bad.js' integrity='sha256-incorrect ?'></script><script>window.addEventListener('load',()=>__httpsCheck('script-sri-malformed',globalThis.sriGood===true && globalThis.sriBad===undefined))</script></head><body>Malformed script integrity</body></html>")
 for label,expected in (('good',1),('bad',0)):
  content['/style-sri-redirect-'+label+'.html']=('text/html',("<html><head><link rel='stylesheet' href='/sri-redirect-%s.css' integrity='%s'><script>window.addEventListener('load',()=>__httpsCheck('style-sri-redirect-%s',document.styleSheets.length===%d))</script></head><body><div id='target'>Target</div></body></html>"%(label,css_token,label,expected)).encode())
 for path,body in (('/sri-cors-good.css',css_good),('/sri-cors-bad.css',css_bad),('/sri-cors-deny.css',css_good)):content[path]=('text/css',body)
 for label,expected in (('good',1),('bad',0),('deny',0)):
  content['/style-sri-cors-'+label+'.html']=('text/html',("<html><head><link rel='stylesheet' crossorigin href='https://10.0.2.2:%d/sri-cors-%s.css' integrity='%s'><script>window.addEventListener('load',()=>__httpsCheck('style-sri-cors-%s',document.styleSheets.length===%d))</script></head><body><div id='target'>Target</div></body></html>"%(cfg['bad_port'],label,css_token,label,expected)).encode())
  content['/style-sri-cross-hop-'+label+'.html']=('text/html',("<html><head><link rel='stylesheet' crossorigin href='/sri-cross-hop-%s.css' integrity='%s'><script>window.addEventListener('load',()=>__httpsCheck('style-sri-cross-hop-%s',document.styleSheets.length===%d))</script></head><body><div id='target'>Target</div></body></html>"%(label,css_token,label,expected)).encode())
 content['/fragments-style-sri-slow.css']=('text/css',css_good)
 content['/style-sri-inflight.html']=('text/html',("<html><head></head><body><div id='target'>Target</div><script>let p=document.createElement('link');p.setAttribute('rel','stylesheet');p.setAttribute('integrity','%s');p.setAttribute('href','/fragments-style-sri-slow.css');p.addEventListener('load',()=>__httpsCheck('style-sri-inflight',document.styleSheets.length===1));p.addEventListener('error',()=>__httpsCheck('style-sri-inflight',false));document.getElementsByTagName('head')[0].appendChild(p);window.addEventListener('keydown',()=>{p.setAttribute('integrity','sha256-incorrect');__httpsCheck('style-sri-mutated',p.getAttribute('integrity')==='sha256-incorrect')});__httpsCheck('style-sri-ready',true)</script></body></html>"%css_token).encode())
 pending=b"__httpsCheck('sri-inflight',true);";pending_token='sha256-'+base64.b64encode(hashlib.sha256(pending).digest()).decode()
 content['/fragments-sri-slow.js']=('text/javascript',pending)
 content['/script-sri-inflight.html']=('text/html',("<html><head><script id='pending' async integrity='%s' src='/fragments-sri-slow.js'></script><script>window.addEventListener('keydown',()=>{let p=document.getElementById('pending');p.setAttribute('integrity','sha256-incorrect');__httpsCheck('sri-mutated',p.getAttribute('integrity')==='sha256-incorrect')});__httpsCheck('sri-ready',true)</script></head><body>SRI pending</body></html>"%pending_token).encode())
 cross_good=b'globalThis.sriCrossGood=true;';cross_bad=b'globalThis.sriCrossBad=true;';cross_deny=b'globalThis.sriCrossDeny=true;'
 for path,body in (('/sri-cors-good.js',cross_good),('/sri-cors-bad.js',cross_bad),('/sri-cors-deny.js',cross_deny)):content[path]=('text/javascript',body)
 cross_token='sha256-'+base64.b64encode(hashlib.sha256(cross_good).digest()).decode();deny_token='sha256-'+base64.b64encode(hashlib.sha256(cross_deny).digest()).decode()
 content['/script-sri-cors.html']=('text/html',("<html><head><script crossorigin src='https://10.0.2.2:%d/sri-cors-good.js' integrity='%s'></script><script crossorigin src='https://10.0.2.2:%d/sri-cors-bad.js' integrity='%s'></script><script crossorigin src='https://10.0.2.2:%d/sri-cors-deny.js' integrity='%s'></script><script>__httpsCheck('sri-cors',globalThis.sriCrossGood===true && globalThis.sriCrossBad===undefined && globalThis.sriCrossDeny===undefined)</script></head><body>SRI cross origin</body></html>"%(cfg['bad_port'],cross_token,cfg['bad_port'],cross_token,cfg['bad_port'],deny_token)).encode())
 content['/script-sri-cross-hop.html']=('text/html',("<html><head><script crossorigin src='/sri-cross-hop-good.js' integrity='%s'></script><script crossorigin src='/sri-cross-hop-bad.js' integrity='%s'></script><script crossorigin src='/sri-cross-hop-deny.js' integrity='%s'></script><script>__httpsCheck('sri-cross-hop',globalThis.sriCrossGood===true && globalThis.sriCrossBad===undefined && globalThis.sriCrossDeny===undefined)</script></head><body>SRI cross origin redirect</body></html>"%(cross_token,cross_token,deny_token)).encode())
 chain_good=b'globalThis.sriChainGood=true;';chain_bad=b'globalThis.sriChainBad=true;';chain_deny=b'globalThis.sriChainDeny=true;'
 for label,body in (('good',chain_good),('bad',chain_bad),('deny',chain_deny)):content['/sri-chain-final-'+label+'.js']=('text/javascript',body)
 for label,body in (('good',css_good),('bad',css_bad),('deny',css_good)):content['/sri-chain-final-'+label+'.css']=('text/css',body)
 content['/script-sri-chain.html']=('text/html',("<html><head><script crossorigin src='https://10.0.2.2:%d/sri-chain-hop-good.js' integrity='%s'></script><script crossorigin src='https://10.0.2.2:%d/sri-chain-hop-bad.js' integrity='%s'></script><script crossorigin src='https://10.0.2.2:%d/sri-chain-hop-deny.js' integrity='%s'></script><script>__httpsCheck('sri-chain',globalThis.sriChainGood===true && globalThis.sriChainBad===undefined && globalThis.sriChainDeny===undefined)</script></head><body>SRI tainted chain</body></html>"%(cfg['bad_port'],digest('sha256',chain_good),cfg['bad_port'],digest('sha256',chain_good),cfg['bad_port'],digest('sha256',chain_deny))).encode())
 for label,expected in (('good',1),('bad',0),('deny',0)):
  content['/style-sri-chain-'+label+'.html']=('text/html',("<html><head><link rel='stylesheet' crossorigin href='https://10.0.2.2:%d/sri-chain-hop-%s.css' integrity='%s'><script>window.addEventListener('load',()=>__httpsCheck('style-sri-chain-%s',document.styleSheets.length===%d))</script></head><body><div id='target'>Target</div></body></html>"%(cfg['bad_port'],label,css_token,label,expected)).encode())
 content['/sri-events.html']=('text/html',("""<html><head></head><body><div id='target'>Target</div><script>
 let events='',count=0;function record(x){events+=x+';';count++;if(count===4)__httpsCheck('sri-events',events.includes('sg-load;')&&events.includes('sb-error;')&&events.includes('cg-load;')&&events.includes('cb-error;')&&globalThis.sriGood===true&&globalThis.sriBad===undefined&&document.styleSheets.length===1)}
 function script(id,url,hash){let e=document.createElement('script');e.addEventListener('load',()=>record(id+'-load'));e.addEventListener('error',()=>record(id+'-error'));e.setAttribute('integrity',hash);e.setAttribute('src',url);document.getElementsByTagName('head')[0].appendChild(e)}
 function sheet(id,url,hash){let e=document.createElement('link');e.setAttribute('rel','stylesheet');e.addEventListener('load',()=>record(id+'-load'));e.addEventListener('error',()=>record(id+'-error'));e.setAttribute('integrity',hash);e.setAttribute('href',url);document.getElementsByTagName('head')[0].appendChild(e)}
 script('sg','/sri-good.js','%s');script('sb','/sri-bad.js','%s');sheet('cg','/sri-good.css','%s');sheet('cb','/sri-bad.css','%s');__httpsCheck('sri-events-ready',true)
 </script></body></html>"""%(token,token,css_token,css_token)).encode())
 content['/fragments-image-pending.html']=('text/html',b"<html><body><script>__httpsCheck('image-page-started',true)</script><img src='/fragments-image-slow.png' onload=\"__httpsCheck('retired-image-load',true)\" onerror=\"__httpsCheck('retired-image-error',true)\"></body></html>")
 content['/fragments-image-slow.png']=content['/photo.png']
 content['/cors-third-origin.html']=('text/html',("<html><head><script crossorigin src='https://10.0.2.2:%d/cors-cross-to-third'></script></head><body>Third origin</body></html>"%cfg['bad_port']).encode())
 content['/cors-taint.html']=('text/html',("<html><head><script crossorigin src='https://10.0.2.2:%d/cors-taint-allow'></script><script crossorigin src='https://10.0.2.2:%d/cors-taint-deny'></script><script>__httpsCheck('cors-taint',globalThis.taintAllowed===true && globalThis.taintDenied===undefined);</script></head><body>CORS taint</body></html>"%((cfg['bad_port'],)*2)).encode())
 content['/cors-null.js']=('text/javascript',b'globalThis.taintAllowed=true;')
 content['/cors-original.js']=('text/javascript',b'globalThis.taintDenied=true;')
 content['/cors-origin-hop.html']=('text/html',b"<html><head><script crossorigin src='/cors-same-allow'></script><script crossorigin src='/cors-same-deny'></script><script>__httpsCheck('cors-origin-hop',globalThis.crossAllowed===true && globalThis.crossDenied===undefined);</script></head><body>Cross-origin hop</body></html>")
 content['/cors-redirect.html']=('text/html',("<html><head><script crossorigin src='https://10.0.2.2:%d/cors-redir-deny'></script><script crossorigin src='https://10.0.2.2:%d/cors-redir-allow'></script><script>__httpsCheck('cors-redirect',globalThis.redirectDenied===undefined && globalThis.redirectAllowed===true);</script></head><body>Redirect checks</body></html>"%((cfg['bad_port'],)*2)).encode())
 content['/cors-redirected-deny.js']=('text/javascript',b'globalThis.redirectDenied=true;')
 content['/cors-redirected-allow.js']=('text/javascript',b'globalThis.redirectAllowed=true;')
 content['/cors-cross.html']=('text/html',("<html><head><link rel='stylesheet' crossorigin href='https://10.0.2.2:%d/cors-allow.css'><script crossorigin src='https://10.0.2.2:%d/cors-allow.js'></script><script crossorigin src='https://10.0.2.2:%d/cors-deny.js'></script><script crossorigin src='https://10.0.2.2:%d/cors-wrong.js'></script><script crossorigin='use-credentials' src='https://10.0.2.2:%d/cors-credential.js'></script><script src='https://10.0.2.2:%d/cors-no-cors.js'></script><script>__httpsCheck('cors-execution',globalThis.crossAllowed===true && globalThis.crossDenied===undefined && globalThis.crossWrong===undefined && globalThis.crossCredential===undefined && globalThis.crossNoCors===undefined);</script></head><body>CORS</body></html>"%((cfg['bad_port'],)*6)).encode())
 content['/cors-allow.css']=('text/css',b'body {color: rgb(20, 30, 40);}')
 content['/cors-allow.js']=('text/javascript',b'globalThis.crossAllowed=true;')
 content['/cors-deny.js']=('text/javascript',b'globalThis.crossDenied=true;')
 content['/cors-wrong.js']=('text/javascript',b'globalThis.crossWrong=true;')
 content['/cors-credential.js']=('text/javascript',b'globalThis.crossCredential=true;')
 content['/cors-no-cors.js']=('text/javascript',b'globalThis.crossNoCors=true;')
 content['/cors-image-allow.png']=content['/photo.png']
 content['/cors-image-deny.png']=content['/photo.png']
 content['/cors-image-wrong.png']=content['/photo.png']
 content['/cors-image-redirect-allow.png']=content['/photo.png']
 content['/cors-image-redirect-deny.png']=content['/photo.png']
 content['/cors-image-redirected-deny.png']=content['/photo.png']
 content['/cors-image-cache.html']=('text/html',("<html><body><img id='cors' crossorigin='anonymous' src='https://10.0.2.2:%d/cors-image-allow.png'><img id='no-cors' src='https://10.0.2.2:%d/cors-image-allow.png'><script>let a=document.getElementById('cors'),b=document.getElementById('no-cors');a.addEventListener('load',()=>__httpsCheck('cors-image-cache-allowed',a.naturalWidth>0));b.addEventListener('load',()=>__httpsCheck('cors-image-cache-no-cors',b.naturalWidth>0));</script></body></html>"%(cfg['good_port'],cfg['good_port'])).encode())
 content['/cors-images.html']=('text/html',("<html><body><img id='allow' crossorigin='anonymous' src='https://10.0.2.2:%d/cors-image-allow.png'><img id='deny' crossorigin src='https://10.0.2.2:%d/cors-image-deny.png'><img id='wrong' crossorigin src='https://10.0.2.2:%d/cors-image-wrong.png'><img id='credential' crossorigin='use-credentials' src='https://10.0.2.2:%d/cors-image-allow.png'><img id='plain' src='https://10.0.2.2:%d/cors-image-allow.png'><script>let ids=['allow','deny','wrong','credential','plain'];for(let id of ids){let i=document.getElementById(id);i.addEventListener('load',()=>__httpsCheck('cors-image-'+id,(id==='allow'||id==='plain')&&i.naturalWidth>0));i.addEventListener('error',()=>__httpsCheck('cors-image-'+id,id!=='allow'&&id!=='plain'&&i.complete&&i.naturalWidth===0));}</script></body></html>"%((cfg['good_port'],)*5)).encode())
 content['/cors-image-redirects.html']=('text/html',("<html><body><img id='redirect-allow' crossorigin='anonymous' src='https://10.0.2.2:%d/cors-image-redirect-allow.png'><img id='redirect-deny' crossorigin='anonymous' src='https://10.0.2.2:%d/cors-image-redirect-deny.png'><script>let a=document.getElementById('redirect-allow'),d=document.getElementById('redirect-deny');a.addEventListener('load',()=>__httpsCheck('cors-image-redirect-allowed',a.naturalWidth>0));d.addEventListener('error',()=>__httpsCheck('cors-image-redirect-denied',d.complete&&d.naturalWidth===0));</script></body></html>"%(cfg['bad_port'],cfg['bad_port'])).encode())
 content['/large-document.html']=('text/html',b"<html><head></head><body><!--"+b'x'*131072+b"--><script>__httpsCheck('large-document',true);</script><p>Large document</p></body></html>")
 content['/nodes-700.html']=('text/html',b"<html><head>"+b'<meta name=a>'*700+b"</head><body><script>__httpsCheck('nodes-700',document.getElementsByTagName('meta').length===700)</script>Node budget</body></html>")
 content['/nodes-1100.html']=('text/html',b"<html><head>"+b'<meta name=a>'*1100+b"</head><body>Over budget</body></html>")
 content['/nodes-1500.html']=('text/html',b"<html><head>"+b'<meta name=a>'*1500+b"</head><body><script>__httpsCheck('nodes-1500',document.getElementsByTagName('meta').length===1500)</script>Node budget</body></html>")
 content['/nodes-2200.html']=('text/html',b"<html><head>"+b'<meta name=a>'*2200+b"</head><body>Over budget</body></html>")
 content['/nodes-3000.html']=('text/html',b"<html><head>"+b'<meta name=a>'*3000+b"</head><body><script>__httpsCheck('nodes-3000',document.getElementsByTagName('meta').length===3000)</script>Node budget</body></html>")
 content['/nodes-4300.html']=('text/html',b"<html><head>"+b'<meta name=a>'*4300+b"</head><body>Over budget</body></html>")
 content['/boxes-2200.html']=('text/html',b"<html><head><style>body{margin:0}div{height:1px;background-color:#00ff00}#first{height:40px;background-color:#ff0000}</style></head><body><div id='first'></div>"+b'<div></div>'*2200+b"<script>__httpsCheck('boxes-2200',document.getElementsByTagName('div').length===2201)</script></body></html>")
 content['/text-3300.html']=('text/html',b"<html><head><style>body{margin:0}div{background-color:#e0f0e0;color:#102030}</style></head><body>"+b'<div><span>Text</span></div>'*1100+b"<script>__httpsCheck('text-3300',document.getElementsByTagName('div').length===1100&&document.getElementsByTagName('span').length===1100)</script></body></html>")
 content['/image-large.html']=('text/html',b"<html><head><style>body{margin:0}div{background-color:#e0f0e0}</style></head><body><div id='target'>Image</div><img id='image' src='/photo.png'><script>document.getElementById('image').addEventListener('load',()=>{let t=document.getElementById('target');t.setAttribute('style','background-color:rgb(0,255,0)');__httpsCheck('large-image-load',t.getAttribute('style')==='background-color:rgb(0,255,0)')})</script>"+b'<div><span>Text</span></div>'*1000+b"<script>__httpsCheck('large-image-page',document.getElementsByTagName('span').length===1000)</script></body></html>")
 content['/inline-event-load.html']=('text/html',b"""<html><body><img id='image' src='/photo.png' onload="__httpsCheck('inline-event-load',event.type==='load' && this.id==='image')"><script>__httpsCheck('inline-event-ready',true)</script></body></html>""")
 content['/csp-protected.html']=('text/html',b"<html><head><script>__httpsCheck('csp-inline-executed',true)</script><script src='/csp-forbidden.js'></script></head><body>Protected</body></html>")
 content['/csp-forbidden.js']=('text/javascript',b"__httpsCheck('csp-external-executed',true)")
 content['/mime-multiple-accept.html']=('application/octet-stream',b"<html><body><script>__httpsCheck('mime-multiple-accept',true)</script></body></html>")
 content['/mime-multiple-reject.html']=('text/html',b"<html><body><script>__httpsCheck('mime-multiple-reject-executed',true)</script></body></html>")
 content['/mime-subresources.html']=('text/html',b"""<html><head><link rel='stylesheet' href='/mime-good.css'><link rel='stylesheet' href='/mime-bad.css'><script src='/mime-good.js'></script><script src='/mime-bad.js'></script></head><body><img id='good' src='/mime-good.png'><img id='bad' src='/mime-bad.png'><script>let good=document.getElementById('good'), bad=document.getElementById('bad');good.addEventListener('load',()=>__httpsCheck('mime-image-good',true));bad.addEventListener('error',()=>__httpsCheck('mime-image-bad',true));window.addEventListener('load',()=>__httpsCheck('mime-resources',globalThis.mimeGood===true && globalThis.mimeBad===undefined && document.styleSheets.length===1));</script></body></html>""")
 content['/mime-good.js']=('application/javascript; charset=utf-8',b'globalThis.mimeGood=true;')
 content['/mime-bad.js']=('text/plain; charset=utf-8',b'globalThis.mimeBad=true;')
 content['/mime-good.css']=('text/css; charset=utf-8',b'body { color: #123456; }')
 content['/mime-bad.css']=('text/plain; charset=utf-8',b'body { color: #654321; }')
 content['/mime-good.png']=('image/png; test=one',content['/photo.png'][1])
 content['/mime-bad.png']=('text/plain; test=one',content['/photo.png'][1])
 content['/svg-image.html']=('text/html',b"<html><head><style>body{margin:0}</style></head><body><img id='logo' src='/svg-image.svg' width='32' height='32'><script>let image=document.getElementById('logo');image.addEventListener('load',()=>__httpsCheck('svg-image-load',image.naturalWidth===32&&image.naturalHeight===32));image.addEventListener('error',()=>__httpsCheck('svg-image-error',true));</script></body></html>")
 content['/svg-image.svg']=('image/svg+xml; charset=utf-8',b"<svg xmlns='http://www.w3.org/2000/svg' width='32' height='32' viewBox='0 0 32 32' id='logo' x='0' y='0' version='1.1' xml:space='preserve'><style>.mark{fill:#f0f}</style><path d='M2 2 H30 V30 H2 Z' fill='#00ff00'/><path d='M16 3 A13 13 0 1 1 15.99 3 Z' fill='#ff0000'/><path d='M3 3 Q7 2 8 7 T3 11 Z' fill='#0000ff'/><path d='M24 24 C26 22 29 24 29 27 S26 30 24 28 Z' fill='#ffff00'/><g fill='#f0a'><rect x='28' y='0' width='4' height='4'/><path d='M0 28 H4 V32 H0 Z' style='fill:#00f'/></g><path class='mark' d='M20 20 H24 V24 H20 Z'/></svg>")
 content['/svg-gradient.html']=('text/html',b"<html><head><style>body{margin:0}</style></head><body><img id='gradient' src='/svg-gradient.svg' width='32' height='32'><script>let image=document.getElementById('gradient');image.addEventListener('load',()=>__httpsCheck('svg-gradient-load',image.naturalWidth===32&&image.naturalHeight===32));image.addEventListener('error',()=>__httpsCheck('svg-gradient-load',false));</script></body></html>")
 content['/svg-gradient.svg']=('image/svg+xml; charset=utf-8',b"<svg xmlns='http://www.w3.org/2000/svg' width='32' height='32' viewBox='0 0 32 32'><defs><linearGradient id='warm-cool' x1='0%' y1='0%' x2='100%' y2='0%'><stop offset='0%' stop-color='#ff0000'/><stop offset='100%' stop-color='#0000ff'/></linearGradient></defs><path d='M0 0 H32 V32 H0 Z' fill='url(#warm-cool)'/></svg>")
 content['/svg-symbol.html']=('text/html',b"<html><head><style>body{margin:0}</style></head><body><img id='symbol' src='/svg-symbol.svg' width='80' height='80'><script>let image=document.getElementById('symbol');image.addEventListener('load',()=>__httpsCheck('svg-symbol-load',image.naturalWidth===80&&image.naturalHeight===80));image.addEventListener('error',()=>__httpsCheck('svg-symbol-load',false));</script></body></html>")
 content['/svg-symbol.svg']=('image/svg+xml',b"<svg xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink' width='80' height='80' viewBox='0 0 80 80'><defs><linearGradient id='a' x1='54.419' y1='9.758' x2='16.72' y2='75.055' gradientUnits='userSpaceOnUse'><stop offset='0' stop-color='#ff9640'/><stop offset='.6' stop-color='#fc4055'/><stop offset='1' stop-color='#e31587'/></linearGradient><linearGradient id='b' x1='54.419' y1='9.758' x2='16.72' y2='75.055' gradientUnits='userSpaceOnUse'><stop offset='0' stop-color='#fff36e' stop-opacity='.8'/><stop offset='.094' stop-color='#fff36e' stop-opacity='.699'/><stop offset='.752' stop-color='#fff36e' stop-opacity='0'/></linearGradient><linearGradient id='c' x1='35.583' y1='53.055' x2='67.226' y2='21.412' gradientUnits='userSpaceOnUse'><stop offset='0' stop-color='#0090ed'/><stop offset='.325' stop-color='#5b6df8'/><stop offset='.529' stop-color='#9059ff'/><stop offset='1' stop-color='#b833e1'/></linearGradient><linearGradient id='d' x1='46.271' y1='56.809' x2='51.587' y2='63.145' gradientUnits='userSpaceOnUse'><stop offset='0' stop-color='#960e18' stop-opacity='.6'/><stop offset='.75' stop-color='#ff3750' stop-opacity='0'/></linearGradient><linearGradient id='e' x1='60.476' y1='70.615' x2='74.703' y2='33.486' gradientUnits='userSpaceOnUse'><stop offset='0' stop-color='#054096' stop-opacity='.5'/><stop offset='1' stop-color='#592acb' stop-opacity='0'/></linearGradient><linearGradient id='f' x1='41.912' y1='5.95' x2='74.239' y2='33.449' gradientUnits='userSpaceOnUse'><stop offset='0' stop-color='#722291' stop-opacity='.5'/><stop offset='.5' stop-color='#722291' stop-opacity='0'/></linearGradient><symbol id='g' viewBox='0 0 74 79.866' data-name='Static icon'><path d='M69 16 L41 1 L32 1 L4 16 L0 24 L0 55 L4 63 L31 79 L37 77 L33 72 L9 57 L8 54 L8 26 L10 23 L36 9 L39 9 L65 23 L66 26 L66 54 L64 57 L55 62 L51 55 L44 60 L48 66 L54 64 L68 62 L74 55 L74 24 Z' fill='url(#a)'/><path d='M69 16 L41 1 L32 1 L4 16 L0 24 L0 55 L4 63 L31 79 L37 77 L33 72 L9 57 L8 54 L8 26 L10 23 L36 9 L39 9 L65 23 L66 26 L66 54 L64 57 L55 62 L51 55 L44 60 L48 66 L54 64 L68 62 L74 55 L74 24 Z' fill='url(#b)'/><path d='M41 6 L50 6 L69 17 L74 24 L74 55 L69 63 L64 66 L57 63 L66 54 L66 26 L64 23 L39 9 Z' fill='url(#c)'/><path d='M48 66 L44 60 L51 55 L55 62 Z' opacity='.9' fill='url(#d)'/><path d='M66 54 L64 57 L55 62 L57 65 L65 66 L70 63 L74 55 L74 39 L66 39 Z' opacity='.9' fill='url(#e)'/><path d='M69 16 L50 6 L41 6 L36 9 L39 9 L65 23 L66 26 L66 39 L74 39 L74 24 Z' fill='url(#f)'/></symbol></defs><use data-name='Static icon' width='74' height='79.866' transform='translate(3 .137)' xlink:href='#g'/></svg>")
 content['/svg-use-external.html']=('text/html',b"<html><body><img id='remote-use' src='/svg-use-external.svg'><script>let image=document.getElementById('remote-use');image.addEventListener('error',()=>__httpsCheck('svg-use-external-rejected',true));image.addEventListener('load',()=>__httpsCheck('svg-use-external-rejected',false));</script></body></html>")
 content['/svg-use-external.svg']=('image/svg+xml',b"<svg xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink' width='16' height='16'><defs><linearGradient id='paint'><stop offset='0' stop-color='#ff0000'/><stop offset='1' stop-color='#0000ff'/></linearGradient><symbol id='g' viewBox='0 0 16 16'><path d='M0 0H16V16Z' fill='url(#paint)'/></symbol></defs><use width='16' height='16' xlink:href='https://example.invalid/logo.svg#g'/></svg>")
 content['/svg-mozilla-asset.html']=('text/html',b"<html><head><style>body{margin:0}</style></head><body><img id='remote-svg' src='/svg-mozilla-real.svg'><script>let image=document.getElementById('remote-svg');image.addEventListener('load',()=>__httpsCheck('mozilla-monitor-svg',image.naturalWidth===80&&image.naturalHeight===80));image.addEventListener('error',()=>__httpsCheck('mozilla-monitor-svg',false));</script></body></html>")
 mozilla_svg=stage/'mozilla-monitor-logo.svg'
 if mozilla_svg.is_file():content['/svg-mozilla-real.svg']=('image/svg+xml',mozilla_svg.read_bytes())
 content['/svg-external-paint.html']=('text/html',b"<html><body><img id='paint' src='/svg-external-paint.svg'><script>let image=document.getElementById('paint');image.addEventListener('error',()=>__httpsCheck('svg-external-paint-rejected',true));image.addEventListener('load',()=>__httpsCheck('svg-external-paint-rejected',false));</script></body></html>")
 content['/svg-external-paint.svg']=('image/svg+xml',b"<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16'><rect x='0' y='0' width='16' height='16' fill='url(https://example.invalid/paint.svg#remote)'/></svg>")
 content['/svg-active.html']=('text/html',b"<html><body><img id='active' src='/svg-active.svg'><script>let image=document.getElementById('active');image.addEventListener('error',()=>__httpsCheck('svg-active-rejected',globalThis.svgPayload===undefined));image.addEventListener('load',()=>__httpsCheck('svg-active-rejected',false));</script></body></html>")
 content['/svg-active.svg']=('image/svg+xml',b"<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16'><script>globalThis.svgPayload=1</script></svg>")
 content['/svg-onload.html']=('text/html',b"<html><body><img id='event' src='/svg-onload.svg'><script>let image=document.getElementById('event');image.addEventListener('error',()=>__httpsCheck('svg-onload-rejected',globalThis.svgPayload===undefined));image.addEventListener('load',()=>__httpsCheck('svg-onload-rejected',false));</script></body></html>")
 content['/svg-onload.svg']=('image/svg+xml',b"<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16' onload = 'globalThis.svgPayload=1'><path d='M0 0H16V16Z' fill='#ff0000'/></svg>")
 content['/svg-external.html']=('text/html',b"<html><body><img id='external' src='/svg-external.svg'><script>let image=document.getElementById('external');image.addEventListener('error',()=>__httpsCheck('svg-external-rejected',true));image.addEventListener('load',()=>__httpsCheck('svg-external-rejected',false));</script></body></html>")
 content['/svg-external.svg']=('image/svg+xml',b"<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16'><image href='file:///private/fixture' width='16' height='16'/></svg>")
 content['/svg-large.html']=('text/html',b"<html><body><img id='large' src='/svg-large.svg'><script>let image=document.getElementById('large');image.addEventListener('load',()=>__httpsCheck('svg-size-bounded',image.naturalWidth===128&&image.naturalHeight===1));image.addEventListener('error',()=>__httpsCheck('svg-size-bounded',false));</script></body></html>")
 content['/svg-large.svg']=('image/svg+xml',b"<svg xmlns='http://www.w3.org/2000/svg' width='129' height='1'><rect x='0' y='0' width='129' height='1' fill='#ff0000'/></svg>")
 content['/css-charset.html']=('text/html',"<html><head><link rel='stylesheet' href='/css-charset.css'><script>window.addEventListener('load',()=>__httpsCheck('css-charset-ready',document.styleSheets.length===1));</script></head><body><div id='café'>Target</div></body></html>".encode())
 content['/css-charset.css']=('text/css; charset=windows-1252',b"body { margin: 0 } #caf\xe9 { width: 120px; height: 80px; background-color: #ff0000 }")
 content['/script-charset.html']=('text/html',"<html><head><script src='/script-charset.js'></script><script src='/script-bom.js'></script><script src='/script-utf8.js'></script><script>__httpsCheck('script-charset',globalThis.legacy==='café' && globalThis.bom==='café' && globalThis.utf8==='café');</script></head><body>Encodings</body></html>".encode())
 content['/script-charset.js']=('text/javascript; charset=windows-1252',b"globalThis.legacy='caf\xe9';")
 content['/script-bom.js']=('text/javascript; charset=windows-1252',b"\xef\xbb\xbf"+"globalThis.bom='café';".encode())
 content['/script-utf8.js']=('text/javascript',"globalThis.utf8='café';".encode())
 content['/script-charset-attribute.html']=('text/html; charset=utf-8',b"<html><head><script charset='windows-1252' src='/script-attr-legacy.js'></script><script charset='windows-1252' src='/script-attr-http.js'></script><script charset='not-an-encoding' src='/script-attr-invalid.js'></script><script>__httpsCheck('script-charset-attribute',globalThis.attrLegacy==='caf\\u00e9' && globalThis.attrHttp==='caf\\u00e9' && globalThis.attrInvalid==='caf\\u00e9');</script></head><body>Scripts</body></html>")
 content['/script-attr-legacy.js']=('text/javascript',b"globalThis.attrLegacy='caf\xe9';")
 content['/script-attr-http.js']=('text/javascript; charset=utf-8',"globalThis.attrHttp='café';".encode())
 content['/script-attr-invalid.js']=('text/javascript',"globalThis.attrInvalid='café';".encode())
 content['/script-charset-inflight.html']=('text/html; charset=utf-8',b"<html><head><script id='pending' async charset='windows-1252' src='/fragments-charset-slow.js'></script><script>window.addEventListener('keydown',()=>{let pending=document.getElementById('pending');pending.setAttribute('charset','utf-8');__httpsCheck('script-charset-mutated',pending.getAttribute('charset')==='utf-8')});__httpsCheck('script-charset-ready',true);</script></head><body>Pending</body></html>")
 content['/fragments-charset-slow.js']=('text/javascript',b"globalThis.inflight='caf\xe9';__httpsCheck('script-charset-inflight',globalThis.inflight==='caf\\u00e9');")
 html_encoding_fixture="<html><body><p id='café'>Text</p><script>__httpsCheck('html-charset',document.getElementById('café')!==null);</script></body></html>"
 content['/html-charset.html']=('text/html; charset=windows-1252',html_encoding_fixture.encode('cp1252'))
 content['/html-bom.html']=('text/html; charset=windows-1252',b'\xef\xbb\xbf'+html_encoding_fixture.replace('html-charset','html-bom').encode())
 content['/html-utf8.html']=('text/html',html_encoding_fixture.replace('html-charset','html-utf8').encode())
 dep_page="<html><head><link rel='stylesheet' href='/html-dependent-{suffix}.css'><script src='/html-dependent-{suffix}.js'></script><script>__httpsCheck('html-dependent-{suffix}',globalThis.dependent==='café');</script></head><body><div id='café'>Target</div></body></html>"
 content['/html-dependent-legacy.html']=('text/html; charset=windows-1252',dep_page.format(suffix='legacy').encode('cp1252'))
 content['/html-dependent-bom.html']=('text/html; charset=windows-1252',b'\xef\xbb\xbf'+dep_page.format(suffix='bom').encode())
 content['/html-dependent-legacy.js']=('text/javascript',b"globalThis.dependent='caf\xe9';")
 content['/html-dependent-bom.js']=('text/javascript',"globalThis.dependent='café';".encode())
 content['/html-dependent-legacy.css']=('text/css',b"body{margin:0} #caf\xe9{width:120px;height:80px;background-color:#ff0000}")
 content['/html-dependent-bom.css']=('text/css',"body{margin:0} #café{width:120px;height:80px;background-color:#ff0000}".encode())
 content['/html-dependent-meta.html']=('text/html',dep_page.format(suffix='meta').replace('<head>',"<head><meta charset='windows-1252'>").encode('cp1252'))
 content['/html-dependent-meta-bom.html']=('text/html',b'\xef\xbb\xbf'+dep_page.format(suffix='meta-bom').replace('<head>',"<head><meta charset='windows-1252'>").encode())
 content['/html-dependent-meta.js']=content['/html-dependent-legacy.js']
 content['/html-dependent-meta-bom.js']=content['/html-dependent-bom.js']
 content['/html-dependent-meta.css']=content['/html-dependent-legacy.css']
 content['/html-dependent-meta-bom.css']=content['/html-dependent-bom.css']
 meta_page="<html><head>{meta}</head><body><p id='café'>Text</p><script>__httpsCheck('{label}',document.getElementById('caf\\u00e9')!==null);</script></body></html>"
 content['/html-meta-charset.html']=('text/html',meta_page.format(meta="<meta charset='windows-1252'>",label='html-meta-charset').encode('cp1252'))
 content['/html-meta-pragma.html']=('text/html',meta_page.format(meta="<!-- <meta charset='utf-8'> --><meta http-equiv='content-type' content='text/html; charset=windows-1252'>",label='html-meta-pragma').encode('cp1252'))
 content['/html-meta-http-priority.html']=('text/html; charset=utf-8',meta_page.format(meta="<meta charset='windows-1252'>",label='html-meta-http-priority').encode())
 content['/document-body-children.html']=('text/html',b"<html><body><p id='first'>First</p><script>let b=document.body;let children=b.children;let valid=b!==null && children.length===2 && children[0].id==='first';let next=document.createElement('div');next.id='added';b.appendChild(next);__httpsCheck('document-body-children',valid && children.length===3 && children[2].id==='added');</script></body></html>")
 content['/adjacent-html.html']=('text/html',b"""<html><body><div id='target'><span id='original'>Original</span></div><script>let t=document.getElementById('target');t.insertAdjacentHTML('beforebegin','<p id="before">Before</p>');t.insertAdjacentHTML('afterbegin','<b id="inside-first">First</b>');t.insertAdjacentHTML('beforeend','<i id="inside-last">Last</i>');t.insertAdjacentHTML('afterend','<p id="after">After</p>');let bad=false;try{t.insertAdjacentHTML('invalid','<p></p>')}catch(e){bad=e.name==='SyntaxError'};let detached=document.createElement('div'),detachedBad=false;try{detached.insertAdjacentHTML('beforebegin','x')}catch(e){detachedBad=e.name==='NoModificationAllowedError'};t.insertAdjacentHTML('beforeend','<script>globalThis.adjacentExecuted=true</scr'+'ipt>');__httpsCheck('adjacent-invalid',bad);__httpsCheck('adjacent-detached',detachedBad);let insertedCount=t.children.length;__httpsCheck('adjacent-observed-count-'+insertedCount,true);__httpsCheck('adjacent-count-4',insertedCount===4);__httpsCheck('adjacent-original',document.getElementById('original')!==null);__httpsCheck('adjacent-first-present',document.getElementById('inside-first')!==null);__httpsCheck('adjacent-last-present',document.getElementById('inside-last')!==null);__httpsCheck('adjacent-before',document.getElementById('before')!==null);__httpsCheck('adjacent-after',document.getElementById('after')!==null);__httpsCheck('adjacent-inert',globalThis.adjacentExecuted===undefined);__httpsCheck('adjacent-html',bad&&detachedBad&&insertedCount===4&&document.getElementById('original')!==null&&document.getElementById('inside-first')!==null&&document.getElementById('inside-last')!==null&&document.getElementById('before')!==null&&document.getElementById('after')!==null&&globalThis.adjacentExecuted===undefined);</script></body></html>""")
 content['/inner-html.html']=('text/html',b"""<html><body><script>
let host=document.createElement('div'),present='innerHTML' in host&&typeof host.innerHTML==='string';
__httpsCheck('inner-html-present',present);
if(present){
 host.innerHTML='<i id=\"old\">old</i>';
 host.innerHTML='<span data-v=\"one\">hello <b>world</b></span><script>globalThis.innerHTMLScriptRan=true</scr'+'ipt>';
 let spans=host.getElementsByTagName('span'),span=spans.item(0),serialized=host.innerHTML;
 __httpsCheck('inner-html-replaces-children',spans.length===1&&host.getElementsByTagName('i').length===0&&host.getElementsByTagName('script').length===1&&!serialized.includes('old'));
 __httpsCheck('inner-html-parses-nested-markup',span!==null&&span.getAttribute('data-v')==='one'&&span.textContent==='hello world'&&span.getElementsByTagName('b').length===1);
 __httpsCheck('inner-html-serializes-fragment',serialized.includes('<span data-v=\"one\">hello <b>world</b></span>')&&serialized.includes('<script>globalThis.innerHTMLScriptRan=true</scr'+'ipt>'));
 __httpsCheck('inner-html-inserted-script-inert',globalThis.innerHTMLScriptRan===undefined);
 host.innerHTML=null;
 __httpsCheck('inner-html-null-clears',host.childNodes.length===0&&host.innerHTML==='');
}
</script></body></html>""")
 content['/parent-node-methods.html']=('text/html',b"""<html><body><script>
let host=document.createElement('div'),bold=document.createElement('b');bold.textContent='bold';
let present=typeof host.append==='function'&&typeof host.prepend==='function'&&typeof host.replaceChildren==='function';
if(present){
 host.append('tail',bold,'end');
 let appended=host.childNodes.length===3&&host.firstChild.nodeType===3&&host.firstChild.textContent==='tail'&&host.firstChild.nextSibling===bold&&bold.nextSibling.textContent==='end';
 host.prepend('head');
 let prepended=host.childNodes.length===4&&host.firstChild.textContent==='head'&&host.firstChild.nextSibling.textContent==='tail';
 host.replaceChildren('reset',bold);
 let replaced=host.childNodes.length===2&&host.firstChild.textContent==='reset'&&host.firstChild.nextSibling===bold&&bold.parentNode===host;
 __httpsCheck('parent-node-methods',appended&&prepended&&replaced&&host.textContent==='resetbold');
}else __httpsCheck('parent-node-methods',false);
</script></body></html>""")
 content['/child-node-methods.html']=('text/html',b"""<html><body><script>
let host=document.createElement('div'),target=document.createElement('p'),tail=document.createElement('i'),before=document.createElement('b'),after=document.createElement('b'),replacement=document.createElement('strong');
target.textContent='target';tail.textContent='tail';before.textContent='before-node';after.textContent='after-node';replacement.textContent='replacement';host.append(target,tail);
let present=typeof target.before==='function'&&typeof target.after==='function'&&typeof target.replaceWith==='function'&&typeof target.remove==='function';
if(present){
 target.before('left-',before);
 let beforeOk=host.childNodes.length===4&&host.firstChild.textContent==='left-'&&host.firstChild.nextSibling===before&&before.nextSibling===target;
 target.after('right-',after);
 let afterOk=target.nextSibling.textContent==='right-'&&target.nextSibling.nextSibling===after&&after.nextSibling===tail;
 target.replaceWith('new-',replacement);
 let replaceOk=target.parentNode===null&&replacement.parentNode===host&&replacement.previousSibling.textContent==='new-'&&replacement.nextSibling.textContent==='right-';
 tail.remove();
 let removeOk=tail.parentNode===null&&host.lastChild===after;
 let detached=document.createElement('em');detached.remove();detached.replaceWith('ignored');
 __httpsCheck('child-node-methods',beforeOk&&afterOk&&replaceOk&&removeOk&&detached.parentNode===null&&host.textContent==='left-before-nodenew-replacementright-after-node');
}else __httpsCheck('child-node-methods',false);
</script></body></html>""")
 content['/node-mixin-interfaces.html']=('text/html',b"""<!doctype html><html><body><script>
let documentMethods=typeof document.append==='function'&&typeof document.prepend==='function'&&typeof document.replaceChildren==='function';
let fragment=document.createDocumentFragment(),fragNode=document.createElement('b');fragNode.textContent='node';
let fragmentMethods=typeof fragment.append==='function'&&typeof fragment.prepend==='function'&&typeof fragment.replaceChildren==='function';
let doctype=document.childNodes.item(0),documentTypeMethods=doctype!==null&&doctype.nodeType===10&&typeof doctype.before==='function'&&typeof doctype.after==='function'&&typeof doctype.replaceWith==='function'&&typeof doctype.remove==='function';
if(documentTypeMethods){let beforeMarker=document.createComment('before-doctype');doctype.before(beforeMarker);let beforeOk=doctype.previousSibling===beforeMarker&&beforeMarker.parentNode===document;beforeMarker.remove();let afterMarker=document.createComment('after-doctype');doctype.after(afterMarker);let afterOk=doctype.nextSibling===afterMarker&&afterMarker.parentNode===document;afterMarker.remove();let replacement=document.createComment('doctype-replacement');doctype.replaceWith(replacement);let replaceOk=doctype.parentNode===null&&replacement.parentNode===document;replacement.remove();document.prepend(doctype);doctype.remove();let removeOk=doctype.parentNode===null&&document.documentElement!==null;__httpsCheck('document-type-child-node',beforeOk&&afterOk&&replaceOk&&removeOk)}else __httpsCheck('document-type-child-node',false);
if(documentMethods){
 let marker=document.createComment('document-parent');document.append(marker);let appendOk=document.lastChild===marker&&marker.parentNode===document;document.removeChild(marker);
 marker=document.createComment('document-prepend');document.prepend(marker);let prependOk=document.firstChild===marker&&marker.parentNode===document;document.removeChild(marker);
 let root=document.documentElement,replaceOk=false;try{document.replaceChildren();replaceOk=document.childNodes.length===0&&document.documentElement===null;document.append(root);replaceOk=replaceOk&&document.documentElement===root}catch(e){__httpsCheck('document-replace-error-'+e.name,true)}
 __httpsCheck('document-append',appendOk);__httpsCheck('document-prepend',prependOk);__httpsCheck('document-replaceChildren',replaceOk);
 __httpsCheck('document-parent-node',appendOk&&prependOk&&replaceOk);
}else __httpsCheck('document-parent-node',false);
if(fragmentMethods){
 fragment.append('tail',fragNode);let appendOk=fragment.childNodes.length===2&&fragment.firstChild.textContent==='tail'&&fragment.lastChild===fragNode;
 fragment.prepend('head');let prependOk=fragment.firstChild.textContent==='head'&&fragment.firstChild.nextSibling.textContent==='tail';
 fragment.replaceChildren('reset',fragNode);let replaceOk=fragment.childNodes.length===2&&fragment.firstChild.textContent==='reset'&&fragment.lastChild===fragNode&&fragNode.parentNode===fragment;
 __httpsCheck('document-fragment-parent-node',appendOk&&prependOk&&replaceOk);
}else __httpsCheck('document-fragment-parent-node',false);
let host=document.createElement('div'),text=document.createTextNode('target'),comment=document.createComment('remove-me');host.append(text,comment);
let characterDataMethods=typeof text.before==='function'&&typeof text.after==='function'&&typeof text.replaceWith==='function'&&typeof comment.remove==='function';
if(characterDataMethods){text.before('left');text.after('right');text.replaceWith('middle');comment.remove();__httpsCheck('character-data-child-node',host.textContent==='leftmiddleright'&&text.parentNode===null&&comment.parentNode===null)}else __httpsCheck('character-data-child-node',false);
</script></body></html>""")
 content['/session-storage.html']=('text/html',b"""<html><body><script>
__httpsCheck('secure-context',window.isSecureContext===true);
__httpsCheck('window-origin',typeof window.origin==='string'&&window.origin.startsWith('https://10.0.2.2:'));
let storage=window.sessionStorage,api=storage!==undefined&&storage!==null&&typeof storage.getItem==='function'&&typeof storage.setItem==='function'&&typeof storage.removeItem==='function'&&typeof storage.clear==='function'&&typeof storage.key==='function';
__httpsCheck('session-storage-api',api);
if(api){storage.clear();storage.setItem('alpha','one');storage.setItem('beta','two');let wrote=window.sessionStorage===storage&&storage.length===2&&storage.key(0)==='alpha'&&storage.key(1)==='beta'&&storage.getItem('alpha')==='one'&&storage.getItem('missing')===null;__httpsCheck('session-storage-write',wrote);storage.removeItem('beta');let removed=storage.length===1&&storage.getItem('beta')===null;storage.clear();let cleared=removed&&storage.length===0;storage.setItem('retained','same-tab');__httpsCheck('session-storage-remove-clear',cleared);}
else __httpsCheck('session-storage-write',false);
let local=window.localStorage,localPresent=local!==undefined&&local!==null;
__httpsCheck('local-storage-object',localPresent);
let localApi=localPresent&&typeof local.getItem==='function'&&typeof local.setItem==='function'&&typeof local.removeItem==='function'&&typeof local.clear==='function'&&typeof local.key==='function';
__httpsCheck('local-storage-methods',localApi);
__httpsCheck('local-storage-api',localApi);
if(localApi){local.clear();local.setItem('alpha','one');local.setItem('beta','two');let wrote=window.localStorage===local&&local.length===2&&local.key(0)==='alpha'&&local.key(1)==='beta'&&local.getItem('alpha')==='one'&&local.getItem('missing')===null;__httpsCheck('local-storage-write',wrote);local.removeItem('beta');let removed=local.length===1&&local.getItem('beta')===null;local.clear();let cleared=removed&&local.length===0;local.setItem('retained','local-origin');__httpsCheck('local-storage-remove-clear',cleared);}
else __httpsCheck('local-storage-write',false);
</script></body></html>""")
 content['/session-storage-next.html']=('text/html',b"""<html><body><script>
let storage=window.sessionStorage;
__httpsCheck('session-storage-navigation-retained',storage!==undefined&&storage.getItem('retained')==='same-tab');
let local=window.localStorage;
__httpsCheck('local-storage-navigation-retained',local!==undefined&&local.getItem('retained')==='local-origin');
</script></body></html>""")
 content['/session-storage-cross.html']=('text/html',b"""<html><body><script>
let storage=window.sessionStorage,isolated=storage!==undefined&&storage.getItem('retained')===null;
if(storage)storage.setItem('retained','cross-origin');
__httpsCheck('session-storage-origin-isolated',isolated);
let local=window.localStorage,localIsolated=local!==undefined&&local.getItem('retained')===null;
if(local)local.setItem('retained','cross-origin');
__httpsCheck('local-storage-origin-isolated',localIsolated);
</script></body></html>""")
 content['/session-storage-return.html']=('text/html',b"""<html><body><script>
let storage=window.sessionStorage;
__httpsCheck('session-storage-origin-restored',storage!==undefined&&storage.getItem('retained')==='same-tab');
let local=window.localStorage;
__httpsCheck('local-storage-origin-restored',local!==undefined&&local.getItem('retained')==='local-origin');
</script></body></html>""")
 content['/outer-html.html']=('text/html',b"""<html><body><div id='before'></div><div id='target'><span>old</span></div><div id='after'></div><script>
let target=document.getElementById('target'),present='outerHTML' in target&&typeof target.outerHTML==='string';
__httpsCheck('outer-html-present',present);
if(present){
 target.outerHTML='<section id="replacement" data-v="ok"><em>fresh</em></section><script>globalThis.outerHTMLScriptRan=true</scr'+'ipt>';
 let replacement=document.getElementById('replacement'),body=document.getElementsByTagName('body').item(0),serialized=replacement.outerHTML,bodyMarkup=body.innerHTML;
 __httpsCheck('outer-html-replaces-element',replacement!==null&&document.getElementById('target')===null&&bodyMarkup.indexOf('id="replacement"')>=0&&bodyMarkup.indexOf('id="after"')>bodyMarkup.indexOf('id="replacement"'));
 __httpsCheck('outer-html-nested-markup',replacement!==null&&replacement.getElementsByTagName('em').item(0).textContent==='fresh'&&replacement.getAttribute('data-v')==='ok');
 __httpsCheck('outer-html-serializes-element',serialized==='<section id="replacement" data-v="ok"><em>fresh</em></section>');
 __httpsCheck('outer-html-inserted-script-inert',globalThis.outerHTMLScriptRan===undefined);
 let detached=document.createElement('p');detached.outerHTML='<b id="detached-new">detached</b>';
 __httpsCheck('outer-html-detached-noop',detached.parentNode===null&&document.getElementById('detached-new')===null);
 let denied=false;try{document.documentElement.outerHTML='<html></html>'}catch(e){denied=e.name==='NoModificationAllowedError'}
 __httpsCheck('outer-html-document-parent-denied',denied);
 let empty=document.createElement('div');empty.id='empty-target';body.appendChild(empty);empty.outerHTML=null;
 __httpsCheck('outer-html-null-removes',document.getElementById('empty-target')===null);
}
</script></body></html>""")
 content['/image-large-pending.html']=('text/html',b"<html><body><img id='image' src='/fragments-large-image-slow.png'><script>let i=document.getElementById('image');i.addEventListener('load',()=>__httpsCheck('large-retired-load',true));i.addEventListener('error',()=>__httpsCheck('large-retired-error',true));__httpsCheck('large-pending-start',true)</script>"+b'<div><span>Text</span></div>'*1000+b"</body></html>")
 content['/fragments-large-image-slow.png']=content['/photo.png']
 prefix=b"<html><head></head><body><!--";suffix=b"--><script>__httpsCheck('boundary-document',true);</script></body></html>"
 limit=1048576 if os.getenv('LADYBIRD_TOKENIZER_1M_TEST') else 262144
 content['/boundary-document.html']=('text/html',prefix+b'x'*(limit-len(prefix)-len(suffix))+suffix)
 content['/oversized-document.html']=('text/html',b"<html><!--"+b'x'*limit+b"--></html>")
 prefix=b"<html><body><div id='large-attribute' data-oversized='";suffix=b"'></div><script>__httpsCheck('large-attribute',document.getElementById('large-attribute').getAttribute('data-oversized').length > 1000000);</script></body></html>"
 content['/large-attribute.html']=('text/html',prefix+b'x'*(1048576-len(prefix)-len(suffix))+suffix)
 cssprefix=b'/*';csssuffix=b'*/ body { color: rgb(20, 30, 40); }'
 content['/large-style.css']=('text/css',cssprefix+b'x'*(491520-len(cssprefix)-len(csssuffix))+csssuffix)
 content['/too-large-style.css']=('text/css',cssprefix+b'x'*524288+csssuffix)
 content['/large-css.html']=('text/html',b"<html><head><link rel='stylesheet' href='/large-style.css'><script>window.addEventListener('load',()=>__httpsCheck('large-css',document.styleSheets.length===1));</script></head><body><p>Large CSS fixture</p></body></html>")
 content['/too-large-css.html']=('text/html',b"<html><head><link rel='stylesheet' href='/too-large-style.css'><script>window.addEventListener('load',()=>__httpsCheck('too-large-css',document.styleSheets.length===0));</script></head><body><p>Oversized CSS fixture</p></body></html>")
 content['/large-script.js']=('text/javascript',b'/*'+b'x'*24576+b"*/globalThis.largeScriptLoaded=true;")
 content['/too-large-script.js']=('text/javascript',b'/*'+b'x'*70000+b"*/globalThis.oversizedScriptExecuted=true;")
 content['/large-script.html']=('text/html',b"<html><head><script src='/large-script.js'></script><script>__httpsCheck('large-script',globalThis.largeScriptLoaded===true)</script></head><body>Bounded large script</body></html>")
 content['/too-large-script.html']=('text/html',b"<html><head><script src='/too-large-script.js'></script><script>__httpsCheck('too-large-script',globalThis.oversizedScriptExecuted===undefined)</script></head><body>Oversized script rejection</body></html>")
 content['/element-global.html']=('text/html',b"<html><head></head><body>DOM constructors<script>let created=document.createElement('div'),body=document.body,bodyTags=document.getElementsByTagName('body'),selected=document.querySelector('body'),selectedAll=document.querySelectorAll('body');__httpsCheck('eventtarget-global',typeof EventTarget==='function');__httpsCheck('node-global',typeof Node==='function');__httpsCheck('element-global',typeof Element==='function');__httpsCheck('body-property-present',body!=null);__httpsCheck('body-tag',!!body&&body.tagName==='BODY');__httpsCheck('body-tags-count',bodyTags.length===1);__httpsCheck('body-tags-instanceof',bodyTags.item(0) instanceof Element);__httpsCheck('query-selector-identity',selected===body);__httpsCheck('query-selector-all-count',selectedAll.length===1);__httpsCheck('query-selector-all-instanceof',selectedAll.item(0) instanceof Element);__httpsCheck('created-instanceof-node',created instanceof Node);__httpsCheck('created-instanceof-element',created instanceof Element);__httpsCheck('body-instanceof-node',body instanceof Node);__httpsCheck('body-instanceof-element',body instanceof Element)</script></body></html>")
 content['/element-selectors.html']=('text/html',b"<html><body><div id='outer' class='group'><button id='target' class='target'>Open</button></div><script>let target=document.getElementById('target'),outer=document.getElementById('outer'),present=typeof target.matches==='function'&&typeof target.closest==='function';__httpsCheck('element-selector-methods-present',present);__httpsCheck('element-matches',present&&target.matches('button.target')&&!target.matches('div'));__httpsCheck('element-closest',present&&target.closest('.group')===outer&&target.closest('#missing')===null);let invalidMatches=false,invalidClosest=false;try{target.matches('div[')}catch(e){invalidMatches=e.name==='SyntaxError'}try{target.closest('div[')}catch(e){invalidClosest=e.name==='SyntaxError'}__httpsCheck('element-invalid-selector',invalidMatches&&invalidClosest);__httpsCheck('element-selector-after-error',target.matches('button.target')&&target.closest('.group')===outer)</script></body></html>")
 content['/class-collection.html']=('text/html',b"<html><body><main id='root'><p class='note chosen'>one</p><span class='note'>two</span></main><script>let root=document.getElementById('root'),doc=document.getElementsByClassName('note'),nested=root.getElementsByClassName('note'),multi=document.getElementsByClassName('note chosen'),empty=document.getElementsByClassName(''),chosen=doc.length===2&&doc[0].textContent==='one'&&doc.item(1).textContent==='two'&&nested.length===2&&multi.length===1&&multi[0]===doc[0]&&empty.length===0;root.firstChild.className='other';let live=doc.length===1&&doc[0].textContent==='two'&&nested.length===1&&nested.item(0)===doc.item(0);let added=document.createElement('b');added.className='note';root.appendChild(added);let addedLive=doc.length===2&&nested.length===2&&doc.item(1)===added;__httpsCheck('class-collection-live',chosen&&live&&addedLive)</script></body></html>")
 content['/element-tag-collection.html']=('text/html',b"<html><body><main id='root'><span id='first'>one</span><div id='nested'><span id='second'>two</span></div></main><script>let root=document.getElementById('root'),nested=document.getElementById('nested'),doc=document.getElementsByTagName('SPAN'),scoped=root.getElementsByTagName('SPAN'),all=root.getElementsByTagName('*'),initial=doc.length===2&&scoped.length===2&&doc[0].id==='first'&&scoped.item(1).id==='second'&&all.length===3;let added=document.createElement('span');added.id='third';nested.appendChild(added);let live=doc.length===3&&scoped.length===3&&doc.item(2)===added&&scoped[2]===added&&all.length===4;__httpsCheck('element-tag-collection-live',initial&&live)</script></body></html>")
 content['/namespace-tag-collection.html']=('text/html',b"<html><body><main id='root'><svg id='drawing' xmlns='http://www.w3.org/2000/svg'><g id='layer'><circle id='circle'></circle><rect id='rect'></rect></g></svg></main><script>let svg='http://www.w3.org/2000/svg',circle=document.getElementById('circle'),drawing=document.getElementById('drawing'),doc=document.getElementsByTagNameNS(svg,'circle'),scoped=drawing.getElementsByTagNameNS(svg,'circle'),wild=document.getElementsByTagNameNS('*','circle'),allSvg=drawing.getElementsByTagNameNS(svg,'*'),nullNs=document.getElementsByTagNameNS(null,'body'),initial=doc.length===1&&scoped.length===1&&wild.length===1&&allSvg.length===3&&nullNs.length===0&&doc[0]===circle;document.getElementById('layer').removeChild(circle);let removed=doc.length===0&&scoped.length===0&&wild.length===0;document.getElementById('layer').appendChild(circle);let restored=doc.length===1&&scoped.length===1&&wild.length===1&&doc.item(0)===circle;__httpsCheck('namespace-tag-collection-live',initial&&removed&&restored)</script></body></html>")
 content['/get-elements-by-name.html']=('text/html',b"<html><body><form id='form'><input id='first' name='recipient'><input id='second' name='recipient'><input id='case' name='Recipient'></form><script>let list=document.getElementsByName('recipient'),first=document.getElementById('first'),second=document.getElementById('second');__httpsCheck('get-elements-by-name-initial',list.length===2&&list.item(0)===first&&list[1]===second&&document.getElementsByName('Recipient').length===1);let form=document.getElementById('form');form.removeChild(second);__httpsCheck('get-elements-by-name-remove',list.length===1&&list[0]===first);first.setAttribute('name','changed');__httpsCheck('get-elements-by-name-rename',list.length===0);let added=document.createElement('input');added.setAttribute('name','recipient');form.appendChild(added);__httpsCheck('get-elements-by-name-insert',list.length===1&&list.item(0)===added)</script></body></html>")
 content['/document-collections.html']=('text/html',b"<html><body><form id='form'></form><a id='anchor' name='bookmark' href='#anchor'></a><a id='link' href='#target'></a><img id='image'><embed id='embed'><script>let applets=document.applets,anchors=document.anchors,images=document.images,embeds=document.embeds,plugins=document.plugins,links=document.links,forms=document.forms,scripts=document.scripts;__httpsCheck('document-collections-present',!!applets&&!!anchors&&!!images&&!!embeds&&!!plugins&&!!links&&!!forms&&!!scripts);__httpsCheck('document-collections-initial-applets',applets.length===0);__httpsCheck('document-collections-initial-anchors',anchors.length===1);__httpsCheck('document-collections-initial-images',images.length===1);__httpsCheck('document-collections-initial-embeds',embeds.length===1);__httpsCheck('document-collections-initial-plugins',plugins.length===1);__httpsCheck('document-collections-initial-links',links.length===2);__httpsCheck('document-collections-initial-forms',forms.length===1);__httpsCheck('document-collections-initial-scripts',scripts.length===1);__httpsCheck('document-collections-same-object',document.applets===applets&&document.anchors===anchors&&document.images===images&&document.embeds===embeds&&document.plugins===plugins&&document.links===links&&document.forms===forms&&document.scripts===scripts);let root=document.documentElement,form=document.createElement('form'),image=document.createElement('img'),embed=document.createElement('embed'),anchor=document.createElement('a');anchor.setAttribute('name','extra');anchor.setAttribute('href','#target');root.appendChild(form);root.appendChild(image);root.appendChild(embed);root.appendChild(anchor);__httpsCheck('document-collections-live-forms',forms.length===2);__httpsCheck('document-collections-live-images',images.length===2);__httpsCheck('document-collections-live-embeds',embeds.length===2&&plugins.length===2);__httpsCheck('document-collections-live-anchors',anchors.length===2);__httpsCheck('document-collections-live-links',links.length===3)</script></body></html>")
 content['/attribute-names.html']=('text/html',b"<html><body><main id='root' data-first='one' aria-label='label'></main><script>let root=document.getElementById('root'),names=root.getAttributeNames();__httpsCheck('attribute-names-initial',Array.isArray(names)&&names.length===3&&names[0]==='id'&&names[1]==='data-first'&&names[2]==='aria-label');root.removeAttribute('data-first');root.setAttribute('title','hello');let updated=root.getAttributeNames();__httpsCheck('attribute-names-current-order',updated.length===3&&updated[0]==='id'&&updated[1]==='aria-label'&&updated[2]==='title');__httpsCheck('attribute-names-fresh-sequence',names.length===3&&names[1]==='data-first'&&names!==updated);let empty=document.createElement('div').getAttributeNames();__httpsCheck('attribute-names-empty',Array.isArray(empty)&&empty.length===0)</script></body></html>")
 content['/element-attribute-methods.html']=('text/html',b"<html><body><svg id='root' data-x='1' xml:lang='en'></svg><script>let root=document.getElementById('root'),xml='http://www.w3.org/XML/1998/namespace';__httpsCheck('element-present',typeof root.hasAttributes==='function'&&typeof root.hasAttribute==='function'&&typeof root.getAttributeNS==='function'&&typeof root.hasAttributeNS==='function'&&typeof root.removeAttributeNS==='function'&&typeof root.toggleAttribute==='function');__httpsCheck('element-has-attributes',root.hasAttributes()===true&&document.createElement('div').hasAttributes()===false);__httpsCheck('element-has-attribute',root.hasAttribute('id')&&root.hasAttribute('data-x')&&!root.hasAttribute('missing'));__httpsCheck('element-get-attribute-ns',root.getAttributeNS(xml,'lang')==='en'&&root.getAttributeNS(null,'data-x')==='1'&&root.getAttributeNS(xml,'missing')===null);__httpsCheck('element-has-attribute-ns',root.hasAttributeNS(xml,'lang')&&root.hasAttributeNS(null,'data-x')&&!root.hasAttributeNS(xml,'missing'));root.removeAttributeNS(xml,'lang');__httpsCheck('element-remove-attribute-ns',!root.hasAttributeNS(xml,'lang')&&root.getAttributeNS(xml,'lang')===null);let first=root.toggleAttribute('data-active'),still=root.toggleAttribute('data-active',true),forcedOff=root.toggleAttribute('data-active',false);__httpsCheck('element-toggle-attribute',first===true&&still===true&&forcedOff===false&&!root.hasAttribute('data-active')&&root.toggleAttribute('title',false)===false&&!root.hasAttribute('title'));let invalid=false;try{root.toggleAttribute('bad name')}catch(error){invalid=error.name==='InvalidCharacterError'}__httpsCheck('element-toggle-attribute-invalid-name',invalid)</script></body></html>")
 content['/document-node-factories.html']=('text/html',b"<html><body><div id='mount'></div><script>let methods=typeof document.createDocumentFragment==='function'&&typeof document.createComment==='function';__httpsCheck('document-node-factories-present',methods);if(methods){let fragment=document.createDocumentFragment(),comment=document.createComment('native comment');__httpsCheck('document-node-factories-fragment-state',fragment.nodeType===11&&fragment.nodeName==='#document-fragment'&&fragment.firstChild===null);__httpsCheck('document-node-factories-comment-state',comment.nodeType===8&&comment.nodeName==='#comment'&&comment.textContent==='native comment'&&comment.parentNode===null);fragment.appendChild(comment);let mount=document.getElementById('mount');__httpsCheck('document-node-factories-fragment-children',fragment.firstChild===comment&&fragment.childNodes.length===1);mount.appendChild(fragment);__httpsCheck('document-node-factories-fragment-insertion',mount.firstChild===comment&&fragment.firstChild===null&&comment.isConnected===true)}</script></body></html>")
 content['/document-element-namespace.html']=('text/html',b"<html><body><script>let create=typeof document.createElementNS==='function';__httpsCheck('document-element-namespace-present',create);if(create){let svg='http://www.w3.org/2000/svg',el=null,creationError='';try{el=document.createElementNS(svg,'svg:rect')}catch(error){creationError=String(error);__httpsCheck('document-element-namespace-error-'+error.name+'-'+error.message,true)}__httpsCheck('document-element-namespace-creation',!creationError);__httpsCheck('document-element-namespace-metadata',!!el&&el.namespaceURI===svg&&el.prefix==='svg'&&el.localName==='rect'&&el.nodeName==='svg:rect');let noPrefix=document.createElementNS(svg,'circle'),plain=document.createElementNS(null,'plain'),generic=document.createElementNS('urn:test','t:node');__httpsCheck('document-element-namespace-null-prefix',noPrefix.namespaceURI===svg&&noPrefix.prefix===null&&noPrefix.localName==='circle');__httpsCheck('document-element-namespace-null-namespace',plain.namespaceURI===null&&plain.prefix===null&&plain.localName==='plain');__httpsCheck('document-element-namespace-generic',generic.namespaceURI==='urn:test'&&generic.prefix==='t'&&generic.localName==='node');let invalidNamespace=false;try{document.createElementNS(null,'svg:rect')}catch(error){invalidNamespace=error.name==='NamespaceError'}__httpsCheck('document-element-namespace-invalid-namespace',invalidNamespace)}</script></body></html>")
 content['/character-data-methods.html']=('text/html',b"<html><body><script>let text=document.createTextNode('abcdef');let methods=['substringData','appendData','insertData','deleteData','replaceData'].every(name=>typeof text[name]==='function');__httpsCheck('character-data-methods-present',methods);if(methods){let substring=text.substringData(1,3)==='bcd';text.appendData('g');let appended=text.data==='abcdefg';text.insertData(2,'XY');let inserted=text.data==='abXYcdefg';text.deleteData(1,2);let deleted=text.data==='aYcdefg';text.replaceData(2,2,'QR');let replaced=text.data==='aYQRefg';let badOffset=false;try{text.substringData(99,1)}catch(error){badOffset=error.name==='IndexSizeError'}__httpsCheck('character-data-methods-results',substring&&appended&&inserted&&deleted&&replaced);__httpsCheck('character-data-methods-index-error',badOffset)}</script></body></html>")
 content['/text-methods.html']=('text/html',b"<html><body><script>let root=document.createElement('div'),text=document.createTextNode('hello'),tail=document.createTextNode(' world');root.appendChild(text);root.appendChild(tail);let methods=typeof text.splitText==='function'&&'wholeText' in text;__httpsCheck('text-methods-present',methods);if(methods){let initial=text.wholeText==='hello world';let right=text.splitText(2);let split=text.data==='he'&&right.data==='llo'&&right.nextSibling===tail&&tail.previousSibling===right;let aggregate=right.wholeText==='hello world'&&tail.wholeText==='hello world';let badOffset=false;try{right.splitText(99)}catch(error){badOffset=error.name==='IndexSizeError'}__httpsCheck('text-methods-results',initial&&split&&aggregate);__httpsCheck('text-methods-index-error',badOffset)}</script></body></html>")
 content['/node-structural.html']=('text/html',b"<html><body><script>let root=document.createElement('div'),later=document.createElement('div'),methods=typeof root.isEqualNode==='function'&&typeof root.isSameNode==='function'&&typeof root.getRootNode==='function'&&typeof root.normalize==='function'&&typeof root.compareDocumentPosition==='function'&&typeof root.contains==='function'&&typeof root.lookupPrefix==='function'&&typeof root.lookupNamespaceURI==='function'&&typeof root.isDefaultNamespace==='function';__httpsCheck('node-structural-present',methods);if(methods){let a=document.createTextNode('a'),empty=document.createTextNode(''),b=document.createTextNode('b');root.appendChild(a);root.appendChild(empty);root.appendChild(b);let sameData=document.createTextNode('a');__httpsCheck('node-structural-equality',root.isSameNode(root)&&!root.isSameNode(sameData)&&a.isEqualNode(sameData)&&!a.isEqualNode(b)&&!a.isEqualNode(null));__httpsCheck('node-structural-root',a.getRootNode()===root&&root.getRootNode()===root);root.normalize();__httpsCheck('node-structural-normalize',root.childNodes.length===1&&root.firstChild.textContent==='ab');let body=document.getElementsByTagName('body').item(0);body.appendChild(root);body.appendChild(later);let rootToChild=root.compareDocumentPosition(root.firstChild),childToRoot=root.firstChild.compareDocumentPosition(root),sibling=root.compareDocumentPosition(later),nullPosition=root.compareDocumentPosition(null);__httpsCheck('node-structural-document-root',root.getRootNode()===document&&root.firstChild.getRootNode()===document);__httpsCheck('node-structural-position',root.compareDocumentPosition(root)===0&&(rootToChild&16)!==0&&(rootToChild&4)!==0&&(childToRoot&8)!==0&&(childToRoot&2)!==0&&(sibling&4)!==0&&(sibling&2)===0&&(nullPosition&33)===33);__httpsCheck('node-structural-contains',root.contains(root.firstChild)&&!root.firstChild.contains(root)&&!root.contains(root)&&!root.contains(null));let missingArgs=false;try{root.contains()}catch(error){missingArgs=error.name==='TypeError'}__httpsCheck('node-structural-required-arguments',missingArgs);let nsnode;try{nsnode=document.createElementNS(null,'node');__httpsCheck('node-structural-null-namespace-element',nsnode.namespaceURI===null)}catch(error){__httpsCheck('node-structural-ns-error-name-'+error.name,true);__httpsCheck('node-structural-ns-error-message-'+error.message,true);throw error}let foo;try{foo=document.createAttributeNS('http://www.w3.org/2000/xmlns/','xmlns:foo');__httpsCheck('node-structural-create-xmlns-attribute',true)}catch(error){__httpsCheck('node-structural-create-xmlns-attribute-error',error.name+': '+error.message);throw error}foo.value='urn:foo';try{nsnode.attributes.setNamedItemNS(foo);__httpsCheck('node-structural-set-xmlns-attribute',true)}catch(error){__httpsCheck('node-structural-set-xmlns-attribute-error',error.name+': '+error.message);throw error}let defaultNs=document.createAttributeNS('http://www.w3.org/2000/xmlns/','xmlns');defaultNs.value='urn:default';nsnode.attributes.setNamedItemNS(defaultNs);__httpsCheck('node-structural-namespace-prefix',nsnode.lookupNamespaceURI('foo')==='urn:foo');__httpsCheck('node-structural-namespace-default',nsnode.lookupNamespaceURI(null)==='urn:default');__httpsCheck('node-structural-namespace-lookup-prefix',nsnode.lookupPrefix('urn:foo')==='foo'&&nsnode.lookupPrefix('urn:missing')===null);__httpsCheck('node-structural-namespace-default-check',nsnode.isDefaultNamespace('urn:default')&&!nsnode.isDefaultNamespace(null))}</script></body></html>")
 content['/node-relations.html']=('text/html',b"<html><body><script>let root=document.createElement('div'),child=document.createElement('span'),first=document.createTextNode('a'),last=document.createTextNode('b'),body=document.getElementsByTagName('body').item(0),methods=('parentElement' in root)&&('lastChild' in root)&&('previousSibling' in root);root.appendChild(first);root.appendChild(child);root.appendChild(last);__httpsCheck('node-relations-present',methods);__httpsCheck('node-relations-parent-element-detached',child.parentElement===root&&root.parentElement===null&&first.parentElement===root);__httpsCheck('node-relations-last-child',root.lastChild===last&&root.lastChild.parentNode===root);__httpsCheck('node-relations-previous-sibling',last.previousSibling===child&&child.previousSibling===first&&first.previousSibling===null);body.appendChild(root);__httpsCheck('node-relations-connected',root.parentElement===body&&child.parentElement===root&&root.lastChild===last);</script></body></html>")
 content['/document-attributes.html']=('text/html',b"<html><body><script>let xml='http://www.w3.org/XML/1998/namespace',methods=typeof document.createAttribute==='function'&&typeof document.createAttributeNS==='function';__httpsCheck('document-create-attribute-present',methods);if(methods){let attr=document.createAttribute('DATA-NOTE');__httpsCheck('document-create-attribute-state',attr.name==='data-note'&&attr.localName==='data-note'&&attr.namespaceURI===null&&attr.prefix===null&&attr.value===''&&attr.ownerElement===null&&attr.specified===true);attr.value='draft';__httpsCheck('document-create-attribute-value',attr.value==='draft');let namespaced=document.createAttributeNS(xml,'xml:lang');__httpsCheck('document-create-attribute-ns-state',namespaced.name==='xml:lang'&&namespaced.prefix==='xml'&&namespaced.localName==='lang'&&namespaced.namespaceURI===xml&&namespaced.value===''&&namespaced.ownerElement===null);let invalidCharacter=false,invalidNamespace=false;try{document.createAttribute('bad name')}catch(error){invalidCharacter=error.name==='InvalidCharacterError'}try{document.createAttributeNS(null,'p:note')}catch(error){invalidNamespace=error.name==='NamespaceError'}__httpsCheck('document-create-attribute-invalid-character',invalidCharacter);__httpsCheck('document-create-attribute-invalid-namespace',invalidNamespace)}</script></body></html>")
 content['/named-node-map.html']=('text/html',b"<html><body><svg id='root' data-x='one' xml:lang='en'></svg><svg id='holder' xml:lang='fr'></svg><script>let root=document.getElementById('root'),attrs=root.attributes,xml='http://www.w3.org/XML/1998/namespace';__httpsCheck('named-node-map-present',!!attrs&&typeof attrs.item==='function'&&typeof attrs.getNamedItem==='function'&&typeof attrs.getNamedItemNS==='function');__httpsCheck('named-node-map-initial',attrs.length===3&&attrs.item(0).name==='id'&&attrs[1].name==='data-x'&&attrs.getNamedItem('data-x')===attrs[1]&&attrs.getNamedItemNS(xml,'lang').value==='en');__httpsCheck('named-node-map-same-object',root.attributes===attrs);__httpsCheck('named-node-map-legacy-properties',attrs[0]===attrs.item(0)&&attrs['data-x']===attrs.getNamedItem('data-x')&&attrs.id===attrs.getNamedItem('id'));root.setAttribute('data-x','two');root.removeAttribute('id');__httpsCheck('named-node-map-live-properties',attrs[0]===attrs.item(0)&&attrs['data-x']===attrs.getNamedItem('data-x')&&attrs.id===undefined);__httpsCheck('named-node-map-live',attrs.length===2&&attrs.item(0).name==='data-x'&&attrs.getNamedItem('data-x').value==='two'&&attrs.item(2)===null);let removers=typeof attrs.removeNamedItem==='function'&&typeof attrs.removeNamedItemNS==='function';__httpsCheck('named-node-map-removal-methods',removers);if(removers){let removed=attrs.removeNamedItem('data-x'),removedNs=attrs.removeNamedItemNS(xml,'lang'),missing=false;try{attrs.removeNamedItem('missing')}catch(error){missing=error.name==='NotFoundError'}__httpsCheck('named-node-map-removal',removed.name==='data-x'&&removed.value==='two'&&removedNs.name==='xml:lang'&&attrs.length===0&&missing);removed.value='two-edited';__httpsCheck('named-node-map-attr-value-setter',removed.value==='two-edited');__httpsCheck('named-node-map-attr-detached-state',removed.ownerElement===null&&removed.namespaceURI===null&&removed.localName==='data-x'&&removed.specified===true);__httpsCheck('named-node-map-ns-detached-state',removedNs.ownerElement===null&&removedNs.namespaceURI===xml&&removedNs.localName==='lang');let setters=typeof attrs.setNamedItem==='function'&&typeof attrs.setNamedItemNS==='function';__httpsCheck('named-node-map-set-methods',setters);if(setters){let prior=null,priorNs=null,setError='';try{prior=attrs.setNamedItem(removed)}catch(error){setError=error.name}__httpsCheck('named-node-map-set-name',!setError&&prior===null&&attrs.length===1&&attrs.getNamedItem('data-x')===removed);if(!setError)try{priorNs=attrs.setNamedItemNS(removedNs)}catch(error){setError=error.name}__httpsCheck('named-node-map-set-ns-no-error',!setError);__httpsCheck('named-node-map-set-ns-return',priorNs===null);__httpsCheck('named-node-map-set-ns-count',attrs.length===2);__httpsCheck('named-node-map-set-ns-lookup',!!attrs.getNamedItemNS(xml,'lang')&&attrs.getNamedItemNS(xml,'lang').value==='en');__httpsCheck('named-node-map-set-ns-attr',removedNs.name==='xml:lang'&&removedNs.value==='en');let holder=document.getElementById('holder'),fresh=holder.attributes.removeNamedItemNS(xml,'lang'),replaced=null,replaceError='';try{replaced=attrs.setNamedItemNS(fresh)}catch(error){replaceError=error.name}__httpsCheck('named-node-map-replace-ns-return',!replaceError&&replaced===removedNs);__httpsCheck('named-node-map-replace-ns-detached',removedNs.ownerElement===null);__httpsCheck('named-node-map-replace-ns-owner',fresh.ownerElement===root);__httpsCheck('named-node-map-replace-ns-count',attrs.length===2);__httpsCheck('named-node-map-replace-ns-value',attrs.getNamedItemNS(xml,'lang').value==='fr');let inUse=false;try{holder.attributes.setNamedItemNS(fresh)}catch(error){inUse=error.name==='InUseAttributeError'}__httpsCheck('named-node-map-set-in-use',inUse)}}</script></body></html>")
 content['/mutation-observer.html']=('text/html',b"""<html><body><script>
let present=typeof MutationObserver==='function';
__httpsCheck('mutation-observer-present',present);
if(present){
 let target=document.createElement('div'),calls=0,recordOk=false;
 let observer=new MutationObserver(records=>{
  calls++;
  recordOk=records.length===1&&records[0].type==='childList'&&records[0].target===target&&records[0].addedNodes.length===1&&records[0].addedNodes[0].nodeName==='SPAN';
  __httpsCheck('mutation-observer-callback',recordOk);
 });
 observer.observe(target,{childList:true});
 target.appendChild(document.createElement('span'));
 __httpsCheck('mutation-observer-deferred',calls===0);
 Promise.resolve().then(()=>{
  __httpsCheck('mutation-observer-microtask-order',calls===1&&recordOk);
  observer.disconnect();
  target.appendChild(document.createElement('i'));
  Promise.resolve().then(()=>__httpsCheck('mutation-observer-disconnect',calls===1));
 });
 let takeTarget=document.createElement('div'),takeCalls=0;
 let takeObserver=new MutationObserver(()=>takeCalls++);
 takeObserver.observe(takeTarget,{childList:true});
 takeTarget.appendChild(document.createElement('b'));
 let records=takeObserver.takeRecords();
 __httpsCheck('mutation-observer-take-records',records.length===1&&records[0].addedNodes.length===1);
 takeObserver.disconnect();
 Promise.resolve().then(()=>__httpsCheck('mutation-observer-take-records-no-callback',takeCalls===0));

 let root=document.createElement('section'),nested=document.createElement('span'),attributeCalls=0,attributeOk=false;
 nested.setAttribute('data-watch','before');root.appendChild(nested);
 let attributeObserver=new MutationObserver(records=>{
  attributeCalls++;
  attributeOk=records.length===1&&records[0].type==='attributes'&&records[0].target===nested&&records[0].attributeName==='data-watch'&&records[0].attributeNamespace===null&&records[0].oldValue==='before'&&records[0].addedNodes.length===0&&records[0].removedNodes.length===0;
  __httpsCheck('mutation-observer-attribute-record',attributeOk);
 });
 attributeObserver.observe(root,{attributeFilter:['data-watch'],attributeOldValue:true,subtree:true});
 nested.setAttribute('data-watch','after');nested.setAttribute('ignored','value');
 Promise.resolve().then(()=>{
  __httpsCheck('mutation-observer-attribute-filter-old-value',attributeCalls===1&&attributeOk);
  attributeObserver.disconnect();
 });

 let textTarget=document.createElement('div'),text=document.createTextNode('before'),characterCalls=0,characterOk=false;
 textTarget.appendChild(text);
 let characterObserver=new MutationObserver(records=>{
  characterCalls++;
  characterOk=records.length===1&&records[0].type==='characterData'&&records[0].target===text&&records[0].oldValue==='before'&&records[0].addedNodes.length===0&&records[0].removedNodes.length===0;
  __httpsCheck('mutation-observer-character-data-record',characterOk);
 });
 characterObserver.observe(textTarget,{characterData:true,characterDataOldValue:true,subtree:true});
 text.data='after';
 Promise.resolve().then(()=>__httpsCheck('mutation-observer-character-data-old-value',characterCalls===1&&characterOk));

 let invalidOptions=false,invalidAttributeOldValue=false,invalidCharacterOldValue=false;
 try{new MutationObserver(()=>{}).observe(document.createElement('div'),{})}catch(error){invalidOptions=error.name==='TypeError'}
 try{new MutationObserver(()=>{}).observe(document.createElement('div'),{attributes:false,attributeOldValue:true})}catch(error){invalidAttributeOldValue=error.name==='TypeError'}
 try{new MutationObserver(()=>{}).observe(document.createElement('div'),{characterData:false,characterDataOldValue:true})}catch(error){invalidCharacterOldValue=error.name==='TypeError'}
 __httpsCheck('mutation-observer-invalid-options',invalidOptions&&invalidAttributeOldValue&&invalidCharacterOldValue);

 let reentrantTarget=document.createElement('div'),reentrantCalls=0,reentrantOrder=[];
 let reentrantObserver=new MutationObserver(()=>{
  reentrantCalls++;reentrantOrder.push('observer-'+reentrantCalls);
  if(reentrantCalls===1)reentrantTarget.appendChild(document.createElement('b'));
 });
 reentrantObserver.observe(reentrantTarget,{childList:true});
 reentrantTarget.appendChild(document.createElement('i'));
 Promise.resolve().then(()=>{
  reentrantOrder.push('promise-1');
  Promise.resolve().then(()=>{
   __httpsCheck('mutation-observer-reentrant-microtask-order',reentrantCalls===2&&reentrantOrder.join(',')==='observer-1,promise-1,observer-2');
   reentrantObserver.disconnect();
  });
 });
}
</script></body></html>""")
 content['/node-clone.html']=('text/html',b"""<html><body><script>
let root=document.createElement('section');root.setAttribute('data-copy','yes');let child=document.createElement('span');child.textContent='original';root.appendChild(child);
let clone=typeof root.cloneNode==='function';__httpsCheck('node-clone-present',clone);
if(clone){let shallow=root.cloneNode(false),deep=root.cloneNode(true);
__httpsCheck('node-clone-shallow-distinct',shallow!==root);__httpsCheck('node-clone-shallow-type',shallow.nodeType===root.nodeType);__httpsCheck('node-clone-shallow-name',shallow.localName==='section');__httpsCheck('node-clone-shallow-attribute',shallow.getAttribute('data-copy')==='yes');__httpsCheck('node-clone-shallow-no-children',shallow.childNodes.length===0);__httpsCheck('node-clone-shallow-owner',shallow.ownerDocument===document);
__httpsCheck('node-clone-shallow',shallow!==root&&shallow.nodeType===root.nodeType&&shallow.localName==='section'&&shallow.getAttribute('data-copy')==='yes'&&shallow.childNodes.length===0&&shallow.ownerDocument===document);
__httpsCheck('node-clone-deep-distinct',deep!==root);__httpsCheck('node-clone-deep-attribute',deep.getAttribute('data-copy')==='yes');__httpsCheck('node-clone-deep-count',deep.childNodes.length===1);__httpsCheck('node-clone-deep-name',deep.firstChild.localName==='span');__httpsCheck('node-clone-deep-text',deep.firstChild.textContent==='original');__httpsCheck('node-clone-deep-child-distinct',deep.firstChild!==child);__httpsCheck('node-clone-deep-owner',deep.ownerDocument===document);
__httpsCheck('node-clone-deep',deep!==root&&deep.getAttribute('data-copy')==='yes'&&deep.childNodes.length===1&&deep.firstChild.localName==='span'&&deep.firstChild.textContent==='original'&&deep.firstChild!==child&&deep.ownerDocument===document);deep.firstChild.textContent='changed';__httpsCheck('node-clone-independent',child.textContent==='original'&&deep.firstChild.textContent==='changed'&&root.childNodes.length===1)}
</script></body></html>""")
 content['/url-search-params.html']=('text/html',b"""<html><head><script>
 let p=new URLSearchParams('a=1&a=2&space=hello+world');
 let initial=p.get('a')==='1'&&p.getAll('a').length===2&&p.get('space')==='hello world';
 p.append('b','x y');let appended=p.get('b')==='x y';p.set('a','3');let set=p.getAll('a').length===1&&p.get('a')==='3';p.delete('b');
 __httpsCheck('url-search-params',typeof URLSearchParams==='function'&&initial&&appended&&set&&!p.has('b')&&p.toString()==='a=3&space=hello+world');
 </script></head><body>URLSearchParams</body></html>""")
 content['/document-body-setter.html']=('text/html',b"""<html><body><main id='old-body'>old</main><script>
 let oldBody=document.body,nextBody=document.createElement('body');nextBody.id='new-body';nextBody.textContent='replacement body';
 document.body=nextBody;
 let replaced=document.body===nextBody&&oldBody.parentNode===null&&document.body.textContent==='replacement body';
 let invalidName='';try{document.body=document.createElement('div')}catch(e){invalidName=e.name}
 let nullName='';try{document.body=null}catch(e){nullName=e.name}
 let stable=document.body===nextBody&&document.body.textContent==='replacement body';
 __httpsCheck('document-body-setter',replaced&&invalidName==='HierarchyRequestError'&&nullName==='HierarchyRequestError'&&stable);
 </script></body></html>""")
 content['/realtime.html']=('text/html',b"""<html><head><script>
 let before=Date.now(), date=new Date(), valid=Number.isFinite(before)&&before>1577836800000&&before<4102444800000&&Math.abs(date.getTime()-before)<1000;
 setTimeout(()=>__httpsCheck('realtime-date-now',valid&&Date.now()>=before+1000),1300);
 </script></head><body>Realtime clock</body></html>""")
 rules=lambda n: b''.join((f'.rule-{i}{{color:rgb({i%256},30,40)}}'.encode() for i in range(n)))
 content['/rules-128.css']=('text/css',rules(127)+b'#rule-target{color:rgb(10,20,30)}')
 content['/rules-257.css']=('text/css',rules(257))
 content['/rules-1025.css']=('text/css',rules(1025))
 content['/rules-128.html']=('text/html',b"<html><head><link rel='stylesheet' href='/rules-128.css'><script>window.addEventListener('load',()=>__httpsCheck('rules-128',document.styleSheets.length===1));</script></head><body><p id='rule-target'>Styled target</p></body></html>")
 content['/rules-257.html']=('text/html',b"<html><head><link rel='stylesheet' href='/rules-257.css'></head><body><p>Too many rules</p></body></html>")
 content['/rules-1025.html']=('text/html',b"<html><head><link rel='stylesheet' href='/rules-1025.css'></head><body><p>Too many rules</p></body></html>")
 content['/display-flex.html']=('text/html',b"<html><head><style>.row{display:flex}.item{width:40px}</style></head><body><div class='row'><span class='item'>A</span><span class='item'>B</span></div></body></html>")
 content['/svg-path-probe.html']=('text/html',b"<html><body><p>SVG path fixture</p><script>window.addEventListener('load',()=>__httpsCheck('svg-path-fixture',true));</script></body></html>")
 content['/cookie-js.html']=('text/html',b"<html><body><script>document.cookie='nativejs=one; Path=/; Secure';document.cookie='pathonly=two; Path=/scoped; Secure';document.cookie='private=bad; HttpOnly; Path=/';__httpsCheck('cookie-js-write',document.cookie.includes('nativejs=one')&&!document.cookie.includes('pathonly=two')&&!document.cookie.includes('private=bad'));</script></body></html>")
 content['/cookie-response.html']=('text/html',b"<html><body><script>__httpsCheck('cookie-response',document.cookie.includes('servervisible=one')&&!document.cookie.includes('serverhidden=')&&!document.cookie.includes('foreignserver='));document.cookie='servervisible=x; Path=/; Max-Age=0';</script></body></html>")
 content['/cookie-vault-persist-first.html']=('text/html',b"<html><body><script>__httpsCheck('storage-cookie-first',document.cookie.includes('vaultpersistent=one')&&document.cookie.includes('vaultsession=one')&&!document.cookie.includes('vaulthidden='));</script></body></html>")
 content['/cookie-vault-origin.html']=('text/html',b"<html><body><script>__httpsCheck('storage-cookie-origin',document.cookie.includes('vaultpersistent=one')&&!document.cookie.includes('vaultsession=')&&!document.cookie.includes('vaulthidden='));</script></body></html>")
 content['/cookie-vault-persist-second.html']=('text/html',b"<html><body><script>__httpsCheck('storage-cookie-second',document.cookie.includes('vaultpersistent=one')&&!document.cookie.includes('vaultsession=')&&!document.cookie.includes('vaulthidden='));</script></body></html>")
 content['/cookie-send-start.html']=('text/html',b"<html><body><script>document.cookie='sendvisible=one; Path=/; Secure';__httpsCheck('cookie-send-start',document.cookie.includes('sendvisible=one'));</script></body></html>")
 content['/cookie-resources.html']=('text/html',b"<html><head><link rel='stylesheet' href='/cookie-resource.css'><script src='/cookie-resource.js'></script><script crossorigin src='/cookie-anonymous.js'></script><script crossorigin src='https://10.0.2.2:"+str(cfg['bad_port']).encode()+b"/cookie-cross.js'></script></head><body><p>Resource cookies</p><script>window.addEventListener('load',()=>__httpsCheck('cookie-resources',document.cookie.includes('resourcejs=one')&&!document.cookie.includes('anonreject=')&&!document.cookie.includes('crossreject=')&&globalThis.cookieResource===true&&globalThis.cookieAnonymous===true&&globalThis.cookieCross===true));</script></body></html>")
 content['/cookie-resource.css']=('text/css',b'p { color: #123456; }')
 content['/cookie-resource.js']=('text/javascript',b'globalThis.cookieResource=true;')
 content['/cookie-anonymous.js']=('text/javascript',b'globalThis.cookieAnonymous=true;')
 content['/cookie-cross.js']=('text/javascript',b'globalThis.cookieCross=true;')
 content['/cookie-resource-redirect.html']=('text/html',b"<html><head><script src='/cookie-resource-hop.js'></script><script crossorigin src='/cookie-anon-hop.js'></script></head><body><script>window.addEventListener('load',()=>__httpsCheck('cookie-resource-redirect',document.cookie.includes('resourcehop=one')&&!document.cookie.includes('anonhop=')&&globalThis.resourceHop===true&&globalThis.anonHop===true));</script></body></html>")
 content['/cookie-resource-after.js']=('text/javascript',b'globalThis.resourceHop=true;')
 content['/cookie-anon-after.js']=('text/javascript',b'globalThis.anonHop=true;')
 content['/cookie-error.html']=('text/html',b'<html><body>Unavailable</body></html>')
 content['/cookie-after-error.html']=('text/html',b"<html><body><script>__httpsCheck('cookie-after-error',document.cookie.includes('errorcookie=one'));</script></body></html>")
 content['/cookie-error-resource.html']=('text/html',b"<html><head><script src='/cookie-resource-404.js'></script><script crossorigin src='/cookie-anon-404.js'></script></head><body><script>window.addEventListener('load',()=>__httpsCheck('cookie-resource-error',document.cookie.includes('resourceerror=one')&&!document.cookie.includes('anonerror=')));</script></body></html>")
 content['/cookie-resource-404.js']=('text/javascript',b'not available')
 content['/cookie-anon-404.js']=('text/javascript',b'not available')
 content['/cookie-send-next.html']=('text/html',b"<html><body><script>__httpsCheck('cookie-send-next',true);</script></body></html>")
 content['/cookie-send-dest.html']=('text/html',b"<html><body><script>__httpsCheck('cookie-send-dest',true);</script></body></html>")
 content['/cookie-after-hop.html']=('text/html',b"<html><body><script>__httpsCheck('cookie-after-hop',document.cookie.includes('hopvisible=one')&&!document.cookie.includes('hophidden='));</script></body></html>")
 content['/scoped/cookie-js.html']=('text/html',b"<html><body><script>__httpsCheck('cookie-js-scoped',document.cookie.includes('nativejs=one')&&document.cookie.includes('pathonly=two'));document.cookie='nativejs=gone; Path=/; Max-Age=0';document.cookie='pathonly=gone; Path=/scoped; Max-Age=0';__httpsCheck('cookie-js-delete',!document.cookie.includes('nativejs=')&&!document.cookie.includes('pathonly='));</script></body></html>")
 content['/cookie-limits.html']=('text/html',b"<html><body><script>document.cookie='edge=1;'+'x'.repeat(8185);__httpsCheck('cookie-limit-edge',document.cookie.includes('edge=1'));document.cookie='oversized=1;'+'x'.repeat(8192);__httpsCheck('cookie-limit-size',!document.cookie.includes('oversized='));document.cookie='attrs=1'+';a=b'.repeat(64);__httpsCheck('cookie-limit-attrs-edge',document.cookie.includes('attrs=1'));document.cookie='many=1'+';a=b'.repeat(65);__httpsCheck('cookie-limit-attrs',!document.cookie.includes('many='));document.cookie='edge=x; Max-Age=0';document.cookie='attrs=x; Max-Age=0';__httpsCheck('cookie-limit-cleanup',!document.cookie.includes('edge=')&&!document.cookie.includes('attrs='));</script></body></html>")
 content['/cookie-capacity.html']=('text/html',b"<html><body><script>for(let i=0;i<64;i++)document.cookie='cap'+i+'=a; Path=/';let s=()=>document.cookie.split('; ');__httpsCheck('cookie-cap-filled',s().length===64);document.cookie='overflow=a; Path=/';__httpsCheck('cookie-cap-reject',!s().includes('overflow=a'));document.cookie='cap0=b; Path=/';__httpsCheck('cookie-cap-update',s().includes('cap0=b'));document.cookie='cap1=x; Path=/; Max-Age=0';__httpsCheck('cookie-cap-delete',!s().some(x=>x.startsWith('cap1=')));document.cookie='replacement=y; Path=/';__httpsCheck('cookie-cap-reuse',s().length===64&&s().includes('replacement=y'));for(let i=0;i<64;i++)document.cookie='cap'+i+'=x; Path=/; Max-Age=0';document.cookie='replacement=x; Path=/; Max-Age=0';</script></body></html>")
 content['/parser-adoption.html']=('text/html',b'<html><body>'+b'<b><i><p>x</b>y</i></p>'*50+b"<script>__httpsCheck('parser-adoption',true);</script></body></html>")
 content['/parser-table.html']=('text/html',b'<html><body>'+b'<table><b>text<tr><td>x</b>y</td></tr></table>'*35+b"<script>__httpsCheck('parser-table',true);</script></body></html>")
 content['/svg-dom-fixture.html']=('text/html',b"<html><body><div id='svg-good' data-path='M8 8 L56 8 L56 40 L8 40 Z'></div><div id='svg-arc' data-path='M0 0 A5 5 0 0 1 10 10'></div><div id='svg-circle' data-path='M32 8 A24 24 0 1 1 32 56 A24 24 0 1 1 32 8 Z'></div><div id='svg-arc-overflow' data-path='M4096 0 a1 1 0 0 1 1 1'></div><div id='svg-huge' data-path='"+b'x'*4097+b"'></div><div id='svg-many' data-path='M0 0 "+b'L1 1 '*257+b"'></div><div id='svg-range' data-path='M0 0 L5000 0'></div><script>window.addEventListener('load',()=>__httpsCheck('svg-dom-fixture',true));</script></body></html>")
 content['/svg-namespace.html']=('text/html',b"<html><body><svg id='svg-root' viewBox='0 0 24 24'><path id='svg-path' d='M1 1 L23 23'></path><circle id='svg-circle' cx='12' cy='12' r='4'></circle></svg><script>let svg=document.getElementById('svg-root'),paths=document.getElementsByTagName('path'),roots=document.getElementsByTagName('svg');__httpsCheck('svg-root-count',roots.length===1);__httpsCheck('svg-path-count',paths.length===1);__httpsCheck('svg-path-data',paths.item(0).getAttribute('d')==='M1 1 L23 23');__httpsCheck('svg-viewbox',svg.getAttribute('viewBox')==='0 0 24 24');__httpsCheck('svg-namespace',roots.length===1&&paths.length===1&&paths.item(0).getAttribute('d')==='M1 1 L23 23'&&svg.getAttribute('viewBox')==='0 0 24 24');</script></body></html>")
 content['/unsupported-math.html']=('text/html',b"<html><body><math><mi>x</mi></math></body></html>")
 ua='NetSurf-NexatrodeOS/0.1' if os.getenv('LADYBIRD_UA_LEGACY_TEST') else 'Ladybird-NexatrodeOS/0.1'
 content['/navigator.html']=('text/html',("<html><head></head><body><script>__httpsCheck('navigator-instance',typeof navigator==='object' && navigator===window.navigator);__httpsCheck('navigator-ua',navigator.userAgent==='"+ua+"');__httpsCheck('navigator-platform',navigator.platform==='NexatrodeOS');__httpsCheck('navigator-legacy',navigator.appName==='Netscape' && navigator.product==='Gecko');__httpsCheck('navigator-basic',typeof navigator==='object' && navigator===window.navigator && navigator.userAgent==='"+ua+"' && navigator.platform==='NexatrodeOS' && navigator.appName==='Netscape' && navigator.product==='Gecko');</script></body></html>").encode())
 content['/navigator-language.html']=('text/html',b"<html><body><script>__httpsCheck('navigator-language',navigator.language==='en' && Array.isArray(navigator.languages) && navigator.languages.length===1 && navigator.languages[0]===navigator.language && Object.isFrozen(navigator.languages));</script></body></html>")
 content['/search-input.html']=('text/html',b"<html><body><input id='search-field' type='search' value='seed'><script>let f=document.getElementById('search-field');__httpsCheck('search-ready',f.getAttribute('type')==='search' && f.value==='seed');f.setAttribute('type','text');f.setAttribute('type','search');f.addEventListener('input',()=>__httpsCheck('search-input',f.value==='seedx'));f.addEventListener('keyup',e=>{if(e.key==='Enter')__httpsCheck('search-enter',f.value==='seedx')});f.focus();</script></body></html>")
 content['/search-unsupported.html']=('text/html',b"<html><body><input type='radio'></body></html>")
 content['/radio-input.html']=('text/html',b"""<html><body><input id='a' type='radio' name='group' checked><input id='b' type='radio' name='group'><input id='other' type='radio' name='other' checked><script>let a=document.getElementById('a'),b=document.getElementById('b'),other=document.getElementById('other'),inputs=0,changes=0;__httpsCheck('radio-ready',a.checked&&!b.checked&&other.checked&&b.value==='on');b.addEventListener('input',()=>inputs++);b.addEventListener('change',()=>changes++);b.addEventListener('keyup',e=>{if(e.key===' '){__httpsCheck('radio-step-1',b.checked&&!a.checked&&other.checked&&inputs===1&&changes===1);a.focus()}});a.addEventListener('click',e=>e.preventDefault());a.addEventListener('keyup',e=>{if(e.key===' ')__httpsCheck('radio-step-2',b.checked&&!a.checked&&other.checked&&inputs===1&&changes===1)});b.focus();</script></body></html>""")
 content['/radio-dynamic.html']=('text/html',b"""<html><body><input id='a' type='radio' name='group' checked><input id='b' type='radio' name='group'><input id='c' type='radio' name='other' checked><input id='d' type='radio' name='group'><script>let a=document.getElementById('a'),b=document.getElementById('b'),c=document.getElementById('c'),d=document.getElementById('d');b.checked=true;__httpsCheck('radio-set-checked',b.checked&&!a.checked&&c.checked);c.setAttribute('name','group');__httpsCheck('radio-change-name',c.checked&&!b.checked);d.setAttribute('checked','');__httpsCheck('radio-change-default',d.checked&&!c.checked);</script></body></html>""")
 content['/radio-dirty.html']=('text/html',b"""<html><body><input id='a' type='radio' name='g' checked><input id='b' type='radio' name='g'><script>let a=document.getElementById('a'),b=document.getElementById('b');a.checked=true;a.removeAttribute('checked');__httpsCheck('radio-dirty-same-value',a.checked&&!a.defaultChecked);b.setAttribute('checked','');__httpsCheck('radio-dirty-group',b.checked&&!a.checked);b.checked=false;b.setAttribute('checked','');__httpsCheck('radio-dirty-false',!b.checked&&b.defaultChecked);</script></body></html>""")
 content['/radio-pointer.html']=('text/html',b"""<html><body><input id='radio-first' type='radio' name='g' checked><input id='radio-next' type='radio' name='g'><input id='radio-disabled' type='radio' name='g' disabled><script>let a=document.getElementById('radio-first'),b=document.getElementById('radio-next'),d=document.getElementById('radio-disabled'),n=0;b.addEventListener('input',()=>n++);b.addEventListener('change',()=>__httpsCheck('radio-pointer',b.checked&&!a.checked&&n===1));d.addEventListener('click',()=>__httpsCheck('radio-disabled-click',true));__httpsCheck('radio-pointer-ready',a.checked&&!b.checked&&!d.checked);</script></body></html>""")
 content['/label-dom.html']=('text/html',b"""<html><body><label id='explicit' for='choice'>Choose</label><input id='choice' type='radio'><label id='implicit'>Other <input id='nested' type='checkbox'></label><script>let e=document.getElementById('explicit'),i=document.getElementById('implicit'),c=document.getElementById('choice'),n=document.getElementById('nested');__httpsCheck('label-dom',e.control===c&&i.control===n);</script></body></html>""")
 content['/label-click.html']=('text/html',b"""<html><head><style>body{margin:0}label{display:block;height:36px}</style></head><body><label id='caption' for='choice'>Select this option</label><input id='choice' type='radio'><script>let l=document.getElementById('caption'),c=document.getElementById('choice'),n=0;l.addEventListener('click',()=>n++);c.addEventListener('change',()=>__httpsCheck('label-click',c.checked&&n===1));__httpsCheck('label-click-ready',l.control===c&&!c.checked);</script></body></html>""")
 content['/label-background.html']=('text/html',b"""<html><head><style>body{margin:0}label{display:block;width:300px;height:60px;background:#eeeeee}</style></head><body><label id='caption' for='choice'>Option</label><input id='choice' type='radio'><script>let l=document.getElementById('caption'),c=document.getElementById('choice');c.addEventListener('change',()=>__httpsCheck('label-background',c.checked));__httpsCheck('label-background-ready',l.control===c&&!c.checked);</script></body></html>""")
 content['/label-hidden.html']=('text/html',b"""<html><head><style>body{margin:0}label{display:block;height:36px;background-color:#ff0000;visibility:hidden}</style></head><body><label id='caption' for='choice'>Hidden option</label><input id='choice' type='radio'><script>let l=document.getElementById('caption'),c=document.getElementById('choice');l.addEventListener('click',()=>__httpsCheck('label-hidden-click',true));c.addEventListener('change',()=>__httpsCheck('label-hidden-change',true));__httpsCheck('label-hidden-ready',l.control===c&&!c.checked);</script></body></html>""")
 content['/visibility-inline.html']=('text/html',b"""<html><head><style>body{margin:0}</style></head><body><label id='caption' for='choice' style='display:block;height:36px;background-color:#ff0000;visibility:hidden'>Hidden inline</label><input id='choice' type='radio'><script>let l=document.getElementById('caption'),c=document.getElementById('choice');l.addEventListener('click',()=>__httpsCheck('visibility-inline-click',true));c.addEventListener('change',()=>__httpsCheck('visibility-inline-change',true));__httpsCheck('visibility-inline-ready',l.control===c&&!c.checked);</script></body></html>""")
 content['/visibility-child.html']=('text/html',b"""<html><head><style>body{margin:0}div{visibility:hidden;background-color:#ff0000}label{visibility:visible;display:block;width:300px;height:60px;background-color:#00ff00}</style></head><body><div><label id='caption' for='choice'>Visible child</label></div><input id='choice' type='radio'><script>let l=document.getElementById('caption'),c=document.getElementById('choice');c.addEventListener('change',()=>__httpsCheck('visibility-child-click',c.checked));__httpsCheck('visibility-child-ready',l.control===c&&!c.checked);</script></body></html>""")
 content['/visibility-toggle.html']=('text/html',b"""<html><head><style>body{margin:0}label{display:block;width:300px;height:60px;background-color:#ff0000}</style></head><body><label id='caption' for='choice'>Toggle visibility</label><input id='choice' type='radio'><script>let l=document.getElementById('caption'),c=document.getElementById('choice');document.addEventListener('keydown',e=>{if(e.key==='h'){l.setAttribute('style','visibility:hidden');__httpsCheck('visibility-toggle-hidden',!c.checked)}if(e.key==='v'){__httpsCheck('visibility-toggle-before-show',!c.checked);l.setAttribute('style','visibility:visible');__httpsCheck('visibility-toggle-visible',true)}});c.addEventListener('change',()=>__httpsCheck('visibility-toggle-click',c.checked));__httpsCheck('visibility-toggle-ready',l.control===c&&!c.checked);</script></body></html>""")
 content['/background-color-only.html']=('text/html',b"""<html><head><style>body{margin:0}#first{width:100px;height:40px;background:#ff0000}#second{width:100px;height:40px;background:rgb(0,255,0)}#third{width:100px;height:40px;background:#0000ff url('/background-unsupported.png')}</style></head><body><div id='first'></div><div id='second'></div><div id='third'></div><script>__httpsCheck('background-color-only-ready',true)</script></body></html>""")
 content['/visibility-focus.html']=('text/html',b"""<html><body><input id='hidden-control' type='checkbox' style='visibility:hidden'><input id='visible-control' type='checkbox'><script>let a=document.getElementById('hidden-control'),b=document.getElementById('visible-control'),phase=0;b.focus();a.focus();__httpsCheck('visibility-focus-ready',document.activeElement===b);b.addEventListener('keyup',e=>{if(e.key==='Tab'&&phase===0){phase=1;__httpsCheck('visibility-focus-skip',document.activeElement===b);a.setAttribute('style','visibility:visible')}else if(e.key==='Tab'&&phase===2)__httpsCheck('visibility-focus-after-hide',document.activeElement===b&&!a.checked)});a.addEventListener('keyup',e=>{if(e.key==='Tab'){phase=2;__httpsCheck('visibility-focus-restored',document.activeElement===a);a.setAttribute('style','visibility:hidden')}});a.addEventListener('change',()=>__httpsCheck('visibility-focus-hidden-change',true));</script></body></html>""")
 content['/label-link.html']=('text/html',b"""<html><head><style>body{margin:0}label{display:block;width:300px;height:60px}</style></head><body><label id='caption' for='choice'><a id='inner' href='#example'>Open details</a></label><input id='choice' type='radio'><script>let a=document.getElementById('inner'),c=document.getElementById('choice');a.addEventListener('click',e=>{e.preventDefault();setTimeout(()=>__httpsCheck('label-link',!c.checked),0)});c.addEventListener('change',()=>__httpsCheck('label-link-change',true));__httpsCheck('label-link-ready',!c.checked);</script></body></html>""")
 content['/label-cancel.html']=('text/html',b"""<html><head><style>body{margin:0}label{display:block;height:36px}</style></head><body><label id='caption' for='choice'>Cancel this option</label><input id='choice' type='radio'><script>let l=document.getElementById('caption'),c=document.getElementById('choice');l.addEventListener('click',e=>{e.preventDefault();setTimeout(()=>__httpsCheck('label-cancel',!c.checked),0)});c.addEventListener('change',()=>__httpsCheck('label-cancel-change',true));__httpsCheck('label-cancel-ready',l.control===c&&!c.checked);</script></body></html>""")
 content['/label-disabled.html']=('text/html',b"""<html><head><style>body{margin:0}label{display:block;height:36px}</style></head><body><label id='caption' for='choice'>Disabled option</label><input id='choice' type='radio' disabled><script>let l=document.getElementById('caption'),c=document.getElementById('choice');l.addEventListener('click',()=>setTimeout(()=>__httpsCheck('label-disabled',!c.checked),0));c.addEventListener('click',()=>__httpsCheck('label-disabled-control-click',true));__httpsCheck('label-disabled-ready',l.control===c&&!c.checked);</script></body></html>""")
 content['/label-nested.html']=('text/html',b"""<html><head><style>body{margin:0}label{display:block;height:36px}</style></head><body><label id='caption'>Nested option <input id='choice' type='checkbox'></label><script>let l=document.getElementById('caption'),c=document.getElementById('choice');c.addEventListener('change',()=>__httpsCheck('label-nested',c.checked));__httpsCheck('label-nested-ready',l.control===c&&!c.checked);</script></body></html>""")
 content['/checkbox-input.html']=('text/html',b"<html><body><input id='checkbox-field' type='checkbox' checked><script>let c=document.getElementById('checkbox-field'),clicks=0,inputs=0,changes=0;let initial=c.checked&&c.defaultChecked&&c.value==='on';c.checked=false;c.defaultChecked=false;c.defaultChecked=true;c.indeterminate=true;let scriptSet=!c.checked&&c.defaultChecked&&c.indeterminate;c.addEventListener('click',e=>{clicks++;if(clicks===2)e.preventDefault()});c.addEventListener('input',()=>inputs++);c.addEventListener('change',()=>changes++);c.addEventListener('keyup',e=>{if(e.key===' ')__httpsCheck('checkbox-step-'+clicks,c.checked && !c.indeterminate && inputs===1 && changes===1)});__httpsCheck('checkbox-ready',initial&&scriptSet);c.focus();</script></body></html>")
 content['/checkbox-pointer.html']=('text/html',b"<html><body><input id='checkbox-pointer' type='checkbox'><input id='checkbox-disabled' type='checkbox' disabled><script>let c=document.getElementById('checkbox-pointer'),d=document.getElementById('checkbox-disabled'),n=0;c.addEventListener('input',()=>n++);c.addEventListener('change',()=>__httpsCheck('checkbox-pointer',c.checked&&n===1));d.addEventListener('click',()=>__httpsCheck('checkbox-disabled-click',true));d.focus();__httpsCheck('checkbox-disabled-focus',document.activeElement!==d);</script></body></html>")
 content['/hidden-input.html']=('text/html',b"<html><body><input id='hidden-field' type='hidden' value='secret'><input id='visible-field' type='search' value='seed'><script>let h=document.getElementById('hidden-field'),f=document.getElementById('visible-field');let init=h.value==='secret';h.value='changed';let reflect=h.getAttribute('value')==='changed';h.focus();let nofocus=document.activeElement!==h;h.setAttribute('type','text');let shown=h.value==='changed';h.value='edited';h.setAttribute('type','hidden');let hidden=h.value==='edited' && h.getAttribute('value')==='edited';__httpsCheck('hidden-behavior',init && reflect && nofocus && shown && hidden);f.focus();f.addEventListener('input',()=>__httpsCheck('hidden-visible-input',f.value==='seedx'));</script></body></html>")
 content['/tag-collection.html']=('text/html',b"<html><head></head><body><div id='one'></div><script>let collection=document.getElementsByTagName('DiV');let before=collection.length===1 && collection[0].id==='one' && collection.item(0).id==='one';let other=document.createElement('div');let parent=document.getElementById('one').parentNode;parent.appendChild(other);let after=collection.length===2;parent.removeChild(other);__httpsCheck('tag-collection',before && after && collection.length===1 && document.getElementsByTagName('*').length>=4);</script></body></html>")
 content['/query-selector-all.html']=('text/html',b"<html><head></head><body><main id='root'><div class='item selected' id='first'></div><span class='item' id='second'></span></main><script>let doc=document.querySelectorAll('#root .item');let root=document.querySelector('#root');let nested=root.querySelectorAll('div.item');let initial=doc.length===2&&doc.item(0).id==='first'&&doc[1].id==='second'&&nested.length===1&&nested[0].className==='item selected';let added=document.createElement('div');added.className='item';root.appendChild(added);let stable=doc.length===2&&nested.length===1&&document.querySelectorAll('.item').length===3;__httpsCheck('query-selector-all',initial&&stable);</script></body></html>")
 content['/probe-exception.html']=('text/html',b"<html><head><script>throw new Error('nexatrode-diagnostic-fixture');</script></head><body>Exception probe</body></html>")
 content['/cors-clean.js']=('text/javascript',b'globalThis.corsModeFixtureLoaded=true;')
 content['/cors-mode.html']=('text/html',b"<html><head><link rel='stylesheet' href='/style.css' crossorigin><script src='/cors-clean.js' crossorigin></script></head><body>Mode test</body></html>")
 content['/cross-resource.html']=('text/html',b"<html><head><script src='/public-cross'></script></head><body>Resource redirect test</body></html>")
 class Handler(http.server.BaseHTTPRequestHandler):
  protocol_version='HTTP/1.1'
  def log_message(self,*args):pass
  def do_POST(self):
   if self.path=='/native-worker-fetch/echo.txt':
    length=int(self.headers.get('Content-Length','0'))
    if not 0<=length<=16384:self.send_error(400);return
    body=self.rfile.read(length)
    self.record_request('POST',body)
    status,mime,response,headers=sites_fixture.worker_fetch_fixture_response('POST',self.path,self.headers,body)
    self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(response)));self.send_header('Connection','close')
    for name,value in headers.items():self.send_header(name,value)
    self.end_headers();self.wfile.write(response);return
   if self.path!='/xhr-native-post.txt':
    self.send_error(405);return
   expected=b'xhr post body'
   if self.headers.get('Content-Length')!=str(len(expected)) or self.rfile.read(len(expected))!=expected:
    self.send_error(400);return
   response=b'XHR POST body accepted'
   self.send_response(200)
   self.send_header('Content-Type','text/plain')
   self.send_header('Content-Length',str(len(response)))
   self.send_header('Connection','close')
   self.end_headers()
   self.wfile.write(response)
  def record_request(self,method,body=b''):
   with lock:
    with log.open('a') as f:
     cookie=self.headers.get('Cookie','');pairs={p.strip() for p in cookie.split(';')}
     f.write(json.dumps(dict(method=method,path=self.path,port=self.server.server_port,time=time.time(),origin=self.headers.get('Origin'),user_agent=self.headers.get('User-Agent'),cookie=self.headers.get('Cookie'),authorization=self.headers.get('Authorization'),body=body.decode('utf-8','replace'),cookie_visible='sendvisible=one' in pairs,cookie_hidden='sendhidden=two' in pairs,hop_visible='hopvisible=one' in pairs,hop_hidden='hophidden=two' in pairs,resource_hop='resourcehop=one' in pairs,anon_hop='anonhop=bad' in pairs,vault_persistent='vaultpersistent=one' in pairs,vault_hidden='vaulthidden=one' in pairs,vault_session='vaultsession=one' in pairs))+'\n')
  def do_GET(self):
   self.read_only_request('GET')
  def do_HEAD(self):
   self.read_only_request('HEAD')
  def read_only_request(self,method):
   nonlocal retry_count,cookie_vault_first_served
   self.record_request(method)
   path=self.path.split('?',1)[0];status=200;headers={}
   # The shared XHR page also exercises custom headers, POST and timeout.
   if path=='/xhr-native-response.txt':headers['X-Nexa-Test']='xhr-header-ok'
   if path=='/xhr-native-slow.txt':time.sleep(3)
   sites_fixture.hold_worker_script(path,worker_navigation)
   sites_fixture.hold_resource_queue_fixture(path,resource_queue_releases)
   headers.update(sites_fixture.worker_fixture_policy_headers(path))
   if path=='/cookie-vault-persist-first.html':
    with lock:
     send_vault_cookies=not cookie_vault_first_served
     cookie_vault_first_served=True
   if path=='/csp-protected.html':
    headers['Content-Security-Policy']="script-src 'none'"
    headers['X-Ladybird-Header-Probe']='alpha, "beta,gamma", delta'
   if path=='/mime-multiple-accept.html':headers['Content-Type']='text/html; charset="utf-8"'
   if path=='/mime-multiple-reject.html':headers['Content-Type']='application/octet-stream'
   if path in ('/cors-allow.js','/cors-allow.css','/cors-credential.js','/cors-redir-allow','/cors-taint-allow','/cors-taint-deny','/cors-cross-to-third','/cors-redirected-deny.js','/cors-redirected-allow.js','/sri-cors-good.js','/sri-cors-bad.js','/sri-cors-good.css','/sri-cors-bad.css','/cors-image-redirect-allow.png'):headers['Access-Control-Allow-Origin']='*'
   if path=='/cors-image-allow.png':headers['Access-Control-Allow-Origin']='*'
   if path=='/cors-image-wrong.png':headers['Access-Control-Allow-Origin']='https://wrong.example'
   if path=='/cookie-cross.js':headers['Access-Control-Allow-Origin']='*'
   if path=='/cors-null.js':headers['Access-Control-Allow-Origin']='null'
   if path=='/cors-original.js':headers['Access-Control-Allow-Origin']='https://10.0.2.2:'+str(cfg['good_port'])
   if path=='/cors-wrong.js':headers['Access-Control-Allow-Origin']='https://wrong.example'
   if path.startswith('/sri-chain-hop-'):headers['Access-Control-Allow-Origin']='*'
   if path.startswith('/sri-chain-final-'):headers['Access-Control-Allow-Origin']='https://10.0.2.2:'+str(cfg['good_port']) if '-deny.' in path else 'null'
   if path=='/replace-slow.html':replacement.clear();replacement.wait(20);path='/index.html'
   if path=='/index.html':replacement.set()
   if path=='/loading-slow.html':time.sleep(8);path='/index.html'
   if path=='/slow.html':time.sleep(3);path='/index.html'
   if path=='/slow.css':time.sleep(3);path='/style.css'
   if path=='/retry.html':
    retry_count+=1
    if retry_count%2:status=503
   if path=='/status-304':status=304;headers['Location']='/index.html'
   if path=='/cookie-error.html':status=503
   if path in ('/cookie-resource-404.js','/cookie-anon-404.js'):status=404
   if path in ('/cors-taint-allow','/cors-taint-deny'):
    status=302;headers['Location']='https://10.0.2.2:%d/%s'%(cfg['good_port'],'cors-null.js' if path.endswith('allow') else 'cors-original.js');mime,body='text/plain',b'redirect'
   elif path.startswith('/sri-chain-hop-'):
    status=302;headers['Location']='https://10.0.2.2:%d%s'%(cfg['good_port'],path.replace('/sri-chain-hop-','/sri-chain-final-'));mime,body='text/plain',b'redirect'
   elif path in ('/sri-redirect-good.js','/sri-redirect-bad.js','/sri-redirect-good.css','/sri-redirect-bad.css'):
    status=302;headers['Location']=path.replace('/sri-redirect-','/sri-');mime,body='text/plain',b'redirect'
   elif path in ('/sri-cross-hop-good.js','/sri-cross-hop-bad.js','/sri-cross-hop-deny.js','/sri-cross-hop-good.css','/sri-cross-hop-bad.css','/sri-cross-hop-deny.css'):
    status=302;headers['Location']='https://10.0.2.2:%d%s'%(cfg['bad_port'],path.replace('/sri-cross-hop-','/sri-cors-'));mime,body='text/plain',b'redirect'
   elif path=='/cors-cross-to-third':
    status=302;headers['Location']='https://example.org/';mime,body='text/plain',b'redirect'
   elif path in ('/cors-same-allow','/cors-same-deny'):
    status=302;headers['Location']='https://10.0.2.2:%d/cors-%s.js'%(cfg['bad_port'],'allow' if path.endswith('allow') else 'deny');mime,body='text/plain',b'redirect'
   elif path in ('/cors-redir-deny','/cors-redir-allow'):
    status=302;headers['Location']='/cors-redirected-'+('deny' if path.endswith('deny') else 'allow')+'.js';mime,body='text/plain',b'redirect'
   elif path in ('/cors-image-redirect-allow.png','/cors-image-redirect-deny.png'):
    status=302;headers['Location']='/cors-image-'+('allow.png' if path.endswith('allow.png') else 'redirected-deny.png');mime,body='text/plain',b'redirect'
   elif path in ('/cookie-resource-hop.js','/cookie-anon-hop.js'):
    status=302;headers['Location']='/cookie-resource-after.js' if path=='/cookie-resource-hop.js' else '/cookie-anon-after.js';mime,body='text/plain',b'redirect'
   elif path=='/cookie-set-hop':
    status=302;headers['Location']='/cookie-after-hop.html';mime,body='text/plain',b'redirect'
   elif path=='/cookie-send-hop':
    status=302;headers['Location']='https://10.0.2.2:%d/cookie-send-dest.html'%cfg['bad_port'];mime,body='text/plain',b'redirect'
   elif path=='/public-cross':
    status=302;headers['Location']='https://example.org/';mime,body='text/plain',b'redirect'
   elif path=='/fragments-review-redirect':
    status=302;headers['Location']='/fragments-review-static.html';mime,body='text/plain',b'redirect'
   elif path in ('/redirect','/cross','/downgrade','/loop'):
    status=302;headers['Location']={'/redirect':'/index.html','/cross':f'https://10.0.2.2:{cfg["bad_port"]}/index.html','/downgrade':f'http://10.0.2.2:{cfg["good_port"]}/index.html','/loop':'/loop'}[path];mime,body='text/plain',b'redirect'
   elif (worker_fetch:=sites_fixture.worker_fetch_fixture_response(method,path,self.headers,slow_started=worker_fetch_slow)) is not None:
    status,mime,body,extra=worker_fetch;headers.update(extra)
   elif (destination:=sites_fixture.worker_fixture_redirect(path,cfg['bad_port'])) is not None:
    status=302;headers['Location']=destination;mime,body='text/plain',b'redirect'
   elif path=='/oversize':mime,body='text/html',b'x'*65537
   elif (pool := worker_pool.response(path)) is not None:status,mime,body=pool
   elif (parallel := worker_parallel.response(path)) is not None:status,mime,body=parallel
   elif path in content:mime,body=content[path]
   else:status=404;mime,body='text/plain',b'not found'
   try:
    self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Connection','close')
    for k,v in headers.items():self.send_header(k,v)
    if path=='/cookie-response.html':
     for value in ('servervisible=one; Path=/; Secure','serverhidden=two; Path=/; Secure; HttpOnly','foreignserver=bad; Domain=evil.test; Path=/'):self.send_header('Set-Cookie',value)
    if path=='/cookie-vault-persist-first.html' and send_vault_cookies:
     self.send_header('Set-Cookie','vaultpersistent=one; Path=/; Max-Age=86400; Secure')
     self.send_header('Set-Cookie','vaulthidden=one; Path=/; Max-Age=86400; Secure; HttpOnly')
     self.send_header('Set-Cookie','vaultsession=one; Path=/; Secure')
    if path=='/cookie-send-start.html':self.send_header('Set-Cookie','sendhidden=two; Path=/; Secure; HttpOnly')
    if path=='/cookie-resource.js':self.send_header('Set-Cookie','resourcejs=one; Path=/; Secure')
    if path=='/cookie-anonymous.js':self.send_header('Set-Cookie','anonreject=bad; Path=/; Secure')
    if path=='/cookie-cross.js':self.send_header('Set-Cookie','crossreject=bad; Path=/; Secure')
    if path=='/cookie-resource-hop.js':self.send_header('Set-Cookie','resourcehop=one; Path=/; Secure')
    if path=='/cookie-anon-hop.js':self.send_header('Set-Cookie','anonhop=bad; Path=/; Secure')
    if path=='/cookie-error.html':self.send_header('Set-Cookie','errorcookie=one; Path=/; Secure')
    if path=='/cookie-resource-404.js':self.send_header('Set-Cookie','resourceerror=one; Path=/; Secure')
    if path=='/cookie-anon-404.js':self.send_header('Set-Cookie','anonerror=bad; Path=/; Secure')
    if path=='/cookie-set-hop':
     self.send_header('Set-Cookie','hopvisible=one; Path=/; Secure')
     self.send_header('Set-Cookie','hophidden=two; Path=/; Secure; HttpOnly')
    self.end_headers()
    if method!='HEAD':self.wfile.write(body)
    worker_parallel.response_sent(path,status)
   except (BrokenPipeError,ConnectionResetError,ssl.SSLError):pass
 class Server(http.server.ThreadingHTTPServer):
  daemon_threads=True
  def handle_error(self,*a):pass
 try:
  trust_secondary=trusted_secondary or os.getenv('LADYBIRD_CORS_GOOD_SECONDARY') or os.getenv('LADYBIRD_SRI_TRUST_SECONDARY')
  for port,certdir in ((cfg['good_port'],stage/'test-fixture-tls'),(cfg['bad_port'],stage/('test-fixture-tls' if trust_secondary else 'bad-cert/test-fixture-tls'))):
   # QEMU user networking reaches host services through its synthetic
   # 10.0.2.2 gateway. A loopback-only listener is invisible to that path,
   # even though a host-side curl to 127.0.0.1 succeeds. The fixture uses
   # dynamically selected ports and is shut down by this context manager;
   # bind all interfaces so the disposable guest can reach its test origin.
   server=Server(('0.0.0.0',port),Handler);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(certdir/'server.pem',certdir/'server.key');server.socket=ctx.wrap_socket(server.socket,server_side=True);servers.append(server)
   t=threading.Thread(target=server.serve_forever,daemon=True);t.start();threads.append(t)
  yield cfg
 finally:
  gates.release_all()
  replacement.set()
  for s in servers:s.shutdown();s.server_close()
  for t in threads:t.join(timeout=2)

