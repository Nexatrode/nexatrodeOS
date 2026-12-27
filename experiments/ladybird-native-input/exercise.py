"""Send real VirtIO keyboard/tablet events and verify scanout + engine actions."""
import hashlib,json,re,subprocess,time
def exercise(q,trace,stage,boot):
    checks=[];images={}
    def output():
        text=trace.read_text(errors='replace') if trace.exists() else ''
        assert not any(s in text for s in ('LADYBIRD|FAIL|','LIBWEB|DENY|','BROWSER|DENY|','PAINT_GPU|FAIL|','BROWSER_INPUT|FAIL|','INPUT|ERROR','MON|ERROR','VMFault')),text[-6500:]
        return text
    def wait(pattern,start=0):
        end=time.monotonic()+60
        while time.monotonic()<end:
            m=re.search(pattern,output()[start:])
            if m:return m
            time.sleep(.08)
        raise TimeoutError('missing '+pattern+': '+output()[-4000:])
    def events(values):q.send('input-send-event',{'events':values})
    def key(name):events([{'type':'key','data':{'down':v,'key':{'type':'qcode','data':name}}} for v in (True,False)]);time.sleep(.08)
    def combo(*names):events([{'type':'key','data':{'down':v,'key':{'type':'qcode','data':name}}} for v,seq in ((True,names),(False,names[::-1])) for name in seq]);time.sleep(.1)
    def type_text(text):
        for c in text:
            if c==':':combo('shift','semicolon')
            else:key({'/':'slash','-':'minus','.':'dot'}.get(c,c))
    def click(x,y):
        events([{'type':'abs','data':{'axis':'x','value':round(x*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(y*32767/999)}},{'type':'btn','data':{'button':'left','down':True}},{'type':'btn','data':{'button':'left','down':False}}]);time.sleep(.2)
    objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[o['name'] for o in objects if 'virtio-gpu' in o.get('type','') or 'virtio-ramfb' in o.get('type','')];screen_device={'device':devices[0]} if len(devices)==1 else {}
    def capture_screen(temporary):
        last_error=None
        for attempt in range(3):
            try:
                q.send('screendump',{'filename':str(temporary),**screen_device})
                return temporary.read_bytes()
            except RuntimeError as error:
                if 'QMP command timed out: screendump' not in str(error):raise
                last_error=error
                time.sleep(.2*(attempt+1))
        raise TimeoutError('QMP screendump remained unavailable after retries') from last_error
    def screen(name,required):
        end=time.monotonic()+40;ocr=''
        while time.monotonic()<end:
            time.sleep(.25);p=stage/f'boot-{boot}-{name}.ppm';temporary=trace.parent/'input-screen.ppm';raw=capture_screen(temporary);p.write_bytes(raw)
            h=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert h and list(map(int,h.groups()))==[1600,1000]
            ocr_input=stage/f'boot-{boot}-{name}-ocr.png'
            subprocess.run(['magick',str(p),'-colorspace','Gray','-threshold','70%',str(ocr_input)],check=True,timeout=20)
            ocr=subprocess.check_output(['tesseract',str(ocr_input),'stdout','--psm','11'],stderr=subprocess.DEVNULL,text=True,timeout=30)
            norm=lambda s:re.sub('[^a-z0-9]','',s.lower())
            if all(norm(x) in norm(ocr) for x in required):
                (stage/f'boot-{boot}-{name}.ocr.txt').write_text(ocr);subprocess.run(['magick',str(p),str(p.with_suffix('.png'))],check=True,timeout=20)
                images[name]=hashlib.sha256(raw[h.end():]).hexdigest();return raw[h.end():]
            output()
        raise AssertionError('scanout OCR mismatch '+name+': '+ocr)
    wait(r'BROWSER\|READY\|interactive-local-pages');initial=screen('home',['A page you can use','Open the second local page'])
    runtime=output()
    required={
        'real-embedded-TrueType-metrics','native-principal-realm-and-page',
        'upstream-Document-constructed-and-initialized','generated-Document-and-Node-properties',
        'Document-GC-and-limited-authority','native-HTML-task-loop',
        'real-empty-stylesheet-and-font-set-after-GC','HTML-parser-and-JavaScript-mutate-real-DOM',
        'mutated-upstream-DOM-survives-GC','real-removal-reinsertion-ID-cache-and-live-NodeList',
        'upstream-mutation-errors-and-unprovided-APIs','table-repair-and-detached-node-lifetime',
        'eight-real-parser-reloads-and-GC','CSS-selectors-specificity-source-order-important',
        'CSS-inheritance-and-initial-values','JS-class-and-attribute-style-updates',
        'JS-reparent-text-and-style-GC','eight-JS-style-recompute-and-GC-rounds',
        'CSS-invalid-declaration-recovery-and-no-import-fetch',
        'native-OpenType-glyph-run-and-UTF16-clusters','upstream-basic-HTML-element-cells',
        'real-local-browsing-context-and-viewport','upstream-block-positions-and-inline-wrapping',
        'viewport-resize-reflows-real-layout','JS-class-change-event-turn-relayout',
        'six-text-relayout-and-GC-rounds',
    }
    observed={line.split('|CHECK|',1)[1].split('|',1)[0]
              for line in runtime.splitlines() if line.startswith('LIBWEB|CHECK|')}
    optional={'upstream-paintable-tree-committed','upstream-display-list-recorded'}
    assert required<=observed and observed<=required|optional,(required-observed,observed-required)
    if 'upstream-paintable-tree-committed' in observed:
        display_records=[int(x) for x in re.findall(r'LIBWEB\|CHECK\|upstream-display-list-recorded\|commands=(\d+)',runtime)]
        assert display_records and all(0<x<32768 for x in display_records),display_records
    checks.append('All 26 baseline checks and real upstream Anchor href binding passed')
    box=list(re.finditer(r'BROWSER\|LINK-BOX\|x=([\d.]+)\|y=([\d.]+)\|w=([\d.]+)\|h=([\d.]+)',output()))[-1]
    x,y,w,h=map(float,box.groups());start=len(output());click((52+x+w/2)*2,(92+y+h/2)*2)
    wait(r'BROWSER\|PAGE\|id=1\|generation=',start);screen('link-second',['The click opened another packaged HTML document'])
    checks.append('Real tablet click on layout-derived anchor area navigates to the second local document')
    start=len(output());click(60*2,76*2);wait(r'BROWSER\|BACK',start);returned=screen('back',['A page you can use'])
    def page_pixels(rgb):return b''.join(rgb[(row*1600+104)*3:(row*1600+1496)*3] for row in range(184,876))
    assert page_pixels(initial)==page_pixels(returned)
    checks.append('Native Back restores identical initial page pixels')
    start=len(output());events([{'type':'btn','data':{'button':'wheel-down','down':down}} for down in (True,False)])
    wait(r'BROWSER\|SCROLL\|y=[1-9]',start);wheel=screen('wheel',['Use the mouse wheel']);assert page_pixels(wheel)!=page_pixels(returned)
    key('end');screen('bottom',['You reached the bottom of the local page'])
    key('home');home=screen('scroll-home',['A page you can use']);assert page_pixels(home)==page_pixels(returned)
    key('pgdn');key('pgup');key('home');screen('page-keys',['A page you can use'])
    checks.append('Wheel, End/Home and Page Down/Up operate through the real VirtIO keyboard/tablet path')
    start=len(output());combo('ctrl','l');wait(r'BROWSER\|ADDRESS-FOCUS',start);combo('ctrl','a')
    type_text('nexatrode://local/second-pagx');key('backspace');key('e');start=len(output());key('ret');wait(r'BROWSER\|PAGE\|id=1\|generation=',start)
    second=screen('typed-second',['The click opened another packaged HTML document']);checks.append('Address focus, typing, Ctrl+A, Backspace and Enter navigate using native keys')
    start=len(output());combo('ctrl','r');wait(r'BROWSER\|RELOAD',start);reloaded=screen('reload-key',['The click opened another packaged HTML document']);assert page_pixels(second)==page_pixels(reloaded)
    start=len(output());click(108*2,76*2);wait(r'BROWSER\|RELOAD',start);screen('reload-click',['The click opened another packaged HTML document'])
    checks.append('Keyboard and mouse Reload rebuild the document after GC without changing its page pixels')
    combo('ctrl','l');combo('ctrl','a');type_text('https://example.invalid/');start=len(output());key('ret');wait(r'BROWSER\|BLOCKED\|unprovided-local-address',start)
    screen('blocked',['Only the two packaged local pages are available']);assert 'example.invalid' not in output()
    key('esc');start=len(output());combo('alt','left');wait(r'BROWSER\|BACK',start);screen('alt-back',['A page you can use'])
    checks.append('Unprovided URL is blocked without network access or typed-text logging; Escape and Alt+Left recover')
    for index in range(2):
        combo('ctrl','l');combo('ctrl','a');type_text('nexatrode://local/second-page');start=len(output());key('ret');wait(r'BROWSER\|PAGE\|id=1',start)
        start=len(output());combo('alt','left');wait(r'BROWSER\|PAGE\|id=0',start)
    key('home');screen('ready',['A page you can use','Open the second local page'])
    checks.append('Repeated local navigation, Back and per-load garbage collection keep input and links working')
    result=dict(passed=True,checks=checks,scanout_sha256=images,baseline_checks=len(required),observed_check_kinds=len(observed),storage=False,network=False,saved_data_used=False)
    (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
