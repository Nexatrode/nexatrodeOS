# SPDX-License-Identifier: BSD-2-Clause
from pathlib import Path
HERE=Path(__file__).resolve().parent

def add(content):
 def page(body,head='',script=''):
  return ('text/html',('<html><head>'+head+'</head><body>'+body+('<script>'+script+'</script>' if script else '')+'</body></html>').encode())
 content['/review-box.html']=page("<div id='box' style='display:block;width:100px;height:40px;padding-top:4px;border-top-width:2px;border-top-style:solid;border-top-color:#336699;background-color:#123abc;color:#ffffff'><span id='child'>Box</span></div><button id='action' type='button'>Update box model</button>","<style></style><link rel='stylesheet' href='/review-controls.css'>",(HERE/'fixtures/review-box.js').read_text())
 content['/review-controls.css']=('text/css',b'button{display:block;width:240px;height:32px}')
 style='display:block;width:100px;height:40px;background-color:#225588;color:#ffffff;'
 for side,value in zip(('top','right','bottom','left'),(7,9,11,13)):style+=f'margin-{side}:{value}px !important;'
 for side,value in zip(('top','right','bottom','left'),(3,5,7,9)):style+=f'padding-{side}:{value}px;'
 for side in ('top','right','bottom','left'):style+=f'border-{side}-width:2px;border-{side}-style:solid;border-{side}-color:#336699;'
 content['/review-roundtrip.html']=page(f'<div id="box" style="{style}"><span id="child">Round trip</span></div>',script=(HERE/'fixtures/review-roundtrip.js').read_text())
 deep='('*2000+'1px'+')'*2000
 content['/review-depth-attribute.html']=page(f'<div style="width:{deep}">Deep attribute</div>')
 body="<div id='box' style='width:120px;height:80px;background-color:#cc3344'>Bounded CSS</div>"
 for kind,script in {
  'css-text':"document.getElementById('box').style.cssText='width:'+'('.repeat(2000)+'1px'+')'.repeat(2000)",
  'value':"document.getElementById('box').style.setProperty('width','('.repeat(2000)+'1px'+')'.repeat(2000))",
 }.items():content['/review-depth-'+kind+'.html']=page(body,script=script)
 content['/review-depth-stylesheet.html']=page(body,"<link rel='stylesheet' href='/review-depth.css'>")
 content['/review-depth.css']=('text/css',('@unknown {'+deep+'}').encode())
 content['/review-depth-literals.html']=page(body,script="let s=document.getElementById('box').style;s.fontFamily='\\\"'+'('.repeat(1000)+'\\\"';s.setProperty('width','120px/*'+'('.repeat(1000)+'*/');__httpsCheck('inline-review-depth-literals',s.width==='120px' && s.fontFamily.length>=1000)")
 return content
