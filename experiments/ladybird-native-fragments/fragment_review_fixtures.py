# SPDX-License-Identifier: BSD-2-Clause
"""Small native regressions for the single final review's accepted findings."""
def add(content):
 body='''<h1>Fragment review</h1><a id="fragment-link-one" href="#one">One</a><p><a id="fragment-link-cancel" href="#one">Cancel</a></p><p><a id="fragment-link-rewrite" href="#one">Rewrite</a></p><p><a id="fragment-link-retire" href="#one">Replace</a></p><button id="review-focus" type="button">Reveal</button><button id="review-two" type="button">Two</button><input id="reveal"><div class="gap"></div><h2 id="one">One</h2><input id="far"><div class="gap"></div><h2 id="two">Two</h2><input name="named-input"><a name="legacy">Legacy</a><div class="gap"></div>'''
 script='''document.getElementById('fragment-link-cancel').addEventListener('click',e=>{e.preventDefault();__httpsCheck('review-cancel-click',e.isTrusted)});document.getElementById('fragment-link-rewrite').addEventListener('click',e=>{e.currentTarget.href='#two';__httpsCheck('review-rewrite-click',true)});document.getElementById('fragment-link-retire').addEventListener('click',()=>{__completionAction('navigate');__httpsCheck('review-replace-click',true)});document.getElementById('review-focus').addEventListener('click',()=>{location.hash='reveal';document.getElementById('reveal').focus();__httpsCheck('review-sync-target',document.activeElement===document.getElementById('reveal'))});document.getElementById('review-two').addEventListener('click',()=>{location.hash='two';__httpsCheck('review-trusted-hash',true)});__httpsCheck('review-ready',true);'''
 def page(extra='',js=script):return ('<!doctype html><html><head><style>h1,h2,p,div,button,input{display:block}.gap{height:750px}#reveal{display:none}#reveal:target{display:block}</style></head><body>'+body+extra+'<script>'+js+'</script></body></html>').encode()
 content['/completion-fragments-review.html']=('text/html',page())
 content['/fragments-review-static.html']=('text/html',page(js=''))
 content['/fragments-review-initial.html']=('text/html',page(js="document.getElementById('far').focus();__httpsCheck('review-parser-focus',document.activeElement===document.getElementById('far'));").replace(b'<div class="gap"></div>',b'<div class="gap" style="display:block;height:750px"></div>'))
 content['/fragments-review-held.html']=('text/html',page('<img src="/fragments-review.png">'))
 content['/fragments-review-parser.html']=('text/html',page('<img src="/fragments-review.png">',"location.hash='one';location.hash='two';__httpsCheck('review-parser-hashes',true);"))
 content['/fragments-review-replacement.html']=('text/html',page())
 content['/fragments-review-backslash.html']=('text/html',page(js="location.hash='a'+String.fromCharCode(92)+'b';"))
 content['/fragments-review.png']=content['/photo.png']
 return content
