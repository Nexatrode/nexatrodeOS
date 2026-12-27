# SPDX-License-Identifier: BSD-2-Clause
"""Controlled resources; expected layout numbers live independently in exercise.py."""
def add(content):
 def page(body,script=''):
  return ('text/html',("<html><head><link rel='stylesheet' href='/flex.css'><title>Native flex</title></head><body>"+body+"<script>"+script+";__httpsCheck('flex-ready',true)</script></body></html>").encode())
 content['/flex.css']=('text/css',b'body{margin:0;color:#ffffff;font-size:16px} .item{display:block;margin:0;height:40px;min-width:0} #item-a{background-color:#dd5533} #item-b{background-color:#22aa77} #item-c{background-color:#5577dd} .row{display:flex;width:300px;height:120px;gap:10px;align-items:flex-start} input,button{display:block;width:200px;height:32px;margin:0}')
 def item(name,style='',text=''):
  return f'<div id="item-{name}" class="item" style="{style}">{text}</div>'
 a=item('a','width:80px;height:30px');b=item('b','width:60px;height:40px')
 scenarios={
  'row':("class='row'",a+b),
  'column':("style='display:flex;flex-direction:column;width:300px;height:140px;gap:10px;align-items:flex-start'",a+b),
  'row-reverse':("style='display:flex;flex-direction:row-reverse;width:300px;height:120px;gap:10px;align-items:flex-start'",a+b),
  'column-reverse':("style='display:flex;flex-direction:column-reverse;width:300px;height:140px;gap:10px;align-items:flex-start'",a+b),
  'wrap':("style='display:flex;flex-wrap:wrap;width:180px;height:160px;gap:10px;align-content:flex-start;align-items:flex-start'",''.join(item(n,'width:80px;flex-shrink:0') for n in 'abc')),
  'grow':("style='display:flex;width:300px;height:100px'",item('a','flex-basis:50px;flex-grow:1')+item('b','flex-basis:50px;flex-grow:2')),
  'shrink':("style='display:flex;width:120px;height:100px'",item('a','width:80px')+item('b','width:80px')),
  'align':("style='display:flex;width:300px;height:120px;gap:10px;justify-content:center;align-items:center'",a+b),
  'order':("style='display:flex;width:300px;height:100px;gap:10px;align-items:flex-start'",item('a','width:80px;order:2')+item('b','width:60px;order:1')),
  'minmax':("style='display:flex;width:300px;height:100px'",item('a','flex:1 1 0px;max-width:100px')+item('b','flex:1 1 0px;min-width:150px')),
  'border':("class='row'",item('a','box-sizing:border-box;width:80px;height:40px;padding:5px;border-width:2px;border-style:solid;border-color:#ffffff')+b),
  'inline':("style='display:inline-flex;width:180px;height:60px;gap:10px;align-items:flex-start'",a+b),
  'intrinsic':("style='display:inline-flex;gap:10px;align-items:flex-start'",a+b),
  'percentage':("style='display:flex;width:300px;height:100px;align-items:flex-start'",item('a','width:50%')+item('b','width:25%')),
  'text':("class='row'",'Text'+a),
  'nested':("style='display:flex;width:300px;height:100px;gap:10px;align-items:flex-start'",'<div id="flex-inner" style="display:flex;flex-direction:column;width:120px;height:90px;gap:10px">'+a+b+'</div>'+item('c','width:50px;height:50px')),
 }
 for name,(attributes,body) in scenarios.items():
  extra="<button id='action' type='button'>Change width</button>" if name=='wrap' else ''
  script="document.getElementById('action').addEventListener('click',()=>{document.getElementById('flex-root').style.width='270px';__httpsCheck('flex-rewrap',true)})" if name=='wrap' else ''
  content['/flex-'+name+'.html']=page(f'<div id="flex-root" {attributes}>{body}</div>'+extra,script)
 api="let f=document.getElementById('flex-root'),s=f.style;let names=['flexDirection','flexWrap','flexGrow','flexShrink','flexBasis','alignItems','alignSelf','alignContent','justifyContent','gap','rowGap','columnGap','minWidth','minHeight','maxWidth','maxHeight','order','boxSizing'];for(let n of names)if(typeof s[n]!=='string')throw Error(n);s.flexDirection='row';s.gap='10px';let before=[s.gap,s.rowGap,s.columnGap].join('|'),t=s.cssText;s.cssText=t;let ok=s.flexDirection==='row' && s.gap==='10px' && s.rowGap==='10px' && s.columnGap==='10px';__httpsCheck('flex-api',ok,before+' -> '+[s.gap,s.rowGap,s.columnGap].join('|'));document.getElementById('action').addEventListener('click',()=>{s.flexDirection='column';s.setProperty('row-gap','15px');__httpsCheck('flex-api-mutated',s.flexDirection==='column' && s.rowGap==='15px')})"
 content['/flex-api.html']=page('<div id="flex-root" style="display:flex;width:300px;height:140px;align-items:flex-start">'+a+b+'</div><button id="action" type="button">Change direction</button>',api)
 content['/flex-image.html']=page('<div id="flex-root" class="row"><img id="item-a" src="/photo.png" style="width:80px;height:40px">'+b+'</div>',"window.addEventListener('load',()=>__httpsCheck('flex-image',true))")
 content['/flex-overlap.html']=page('<div id="flex-root" style="display:flex;width:200px;height:60px;align-items:flex-start"><button id="flex-front" type="button" style="width:100px;height:40px;flex-shrink:0;order:2;margin-left:-60px;background-color:#dd5533">A</button><button id="flex-back" type="button" style="width:100px;height:40px;flex-shrink:0;order:1;background-color:#22aa77">B</button></div><button id="action" type="button">Equal order</button>',"let a=document.getElementById('flex-front'),b=document.getElementById('flex-back');a.addEventListener('click',()=>__httpsCheck('flex-overlap-front',true));b.addEventListener('click',()=>__httpsCheck('flex-overlap-back',true));a.addEventListener('focus',()=>__httpsCheck('flex-focus-front',true));b.addEventListener('focus',()=>__httpsCheck('flex-focus-back',true));document.getElementById('action').addEventListener('click',()=>{a.style.order='0';b.style.order='0';a.style.marginLeft='0px';b.style.marginLeft='-60px';__httpsCheck('flex-overlap-tie',true)})")
 content['/flex-controls.html']=page('<div id="flex-root" style="display:flex;width:300px;height:100px;gap:10px;align-items:flex-start"><input id="flex-input" value=""><button id="flex-button" type="button" style="width:80px">Click</button></div>',"document.getElementById('flex-input').addEventListener('input',e=>{if(e.target.value==='flex')__httpsCheck('flex-typed',true,e.target.value)});document.getElementById('flex-button').addEventListener('click',()=>__httpsCheck('flex-clicked',true))")
 for depth in (8,9):
  content[f'/flex-depth-{depth}.html']=page(''.join(f'<div id="flex-level-{i}" style="display:flex;width:100px;height:40px;min-width:0">' for i in range(depth))+item('a','width:60px;height:30px')+'</div>'*depth)
 content['/flex-unsupported.html']=page('<div style="display:grid">Still unprovided</div>')
 return content
