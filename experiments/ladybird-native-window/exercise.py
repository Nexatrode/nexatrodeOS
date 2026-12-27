"""Send real VirtIO keyboard/tablet events and verify scanout + engine actions."""
import hashlib,json,re,subprocess,time
from mac_console import locked
def exercise(q,trace,stage,boot,qmp_only=False):
    checks=[];images={}
    def output():
        if not qmp_only and locked():raise RuntimeError('Mac locked during disposable UTM input/scanout test')
        text=trace.read_text(errors='replace') if trace.exists() else ''
        assert not any(s in text for s in ('LADYBIRD|FAIL|','LIBWEB|DENY|','BROWSER|DENY|','PAINT_GPU|FAIL|','BROWSER_INPUT|FAIL|','INPUT|ERROR','MON|ERROR','VMFault','FORMS|HANDLER-EXCEPTION','FORMS|DENY|','WINDOW|DENY|','WINDOW|HANDLER-EXCEPTION','WINDOW|JOB-EXCEPTION','WINDOW|STALE-CALLBACK|FAIL')),text[-6500:]
        return text
    def wait(pattern,start=0,timeout=60):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            m=re.search(pattern,output()[start:])
            if m:return m
            time.sleep(.08)
        raise TimeoutError('missing '+pattern+': '+output()[-4000:])
    def events(values):q.send('input-send-event',{'events':values})
    def key(name):
        # Wait until each transition has reached the browser's native input
        # entry point; host-side sleeps alone cannot prove guest delivery.
        for down in (True,False):
            start=len(output())
            events([{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}}])
            wait(r'BROWSER_INPUT\|ACK\|kind=3\|state='+str(int(down)),start)
    def combo(*names):
        # Preserve modifier edges and wait for guest acknowledgement for each.
        for down,sequence in ((True,names),(False,names[::-1])):
            for name in sequence:
                start=len(output())
                events([{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}}])
                wait(r'BROWSER_INPUT\|ACK\|kind=3\|state='+str(int(down)),start)
    def type_text(text):
        for c in text:
            start=len(output())
            if c==':':combo('shift','semicolon')
            else:key({'/':'slash','-':'minus','.':'dot',' ':'spc'}.get(c,c))
            # QMP can accept a burst while the guest is still handling the
            # previous key. Wait for Ladybird's actual input event before
            # sending the next character, so scanout checks don't race input.
            wait(r'FORMS\|EDIT',start)
    def click(x,y):
        # Tablet coordinates and button edges are separate input transitions.
        # Keep them out of one QMP batch so a loaded guest cannot collapse a
        # click into an already-released pointer state.
        start=len(output())
        events([{'type':'abs','data':{'axis':'x','value':round(x*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(y*32767/999)}}])
        wait(r'BROWSER_INPUT\|ACK\|kind=1\|x=\d+\|y=\d+',start)
        for down in (True,False):
            start=len(output())
            events([{'type':'btn','data':{'button':'left','down':down}}])
            wait(r'BROWSER_INPUT\|ACK\|kind=2\|state='+str(int(down)),start)
    objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[o['name'] for o in objects if 'virtio-gpu' in o.get('type','') or 'virtio-ramfb' in o.get('type','')];screen_device={'device':devices[0]} if len(devices)==1 else {}
    def screen(name,required):
        end=time.monotonic()+40;ocr=''
        while time.monotonic()<end:
            time.sleep(.25);p=stage/f'boot-{boot}-{name}.ppm';temporary=trace.parent/'input-screen.ppm';q.send('screendump',{'filename':str(temporary),**screen_device});raw=temporary.read_bytes();p.write_bytes(raw)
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
    wait(r'BROWSER\|READY\|interactive-local-forms')
    # No input has been sent: the timer notification must repaint the real DOM.
    wait(r'WINDOW\|CHECK\|timers-Promise-microtask-order-and-cancellation')
    initial=screen('home',['Native forms','Window timers and Promises passed','Ada','Paris'])
    checks.append('Without input, real Window timers, interval cancellation and Promise/microtask ordering update DOM, styles and scanout')
    runtime=output()
    required_checks={
        'real-embedded-TrueType-metrics','native-principal-realm-and-page',
        'upstream-Document-constructed-and-initialized','generated-Document-and-Node-properties',
        'Document-GC-and-limited-authority','native-HTML-task-loop',
        'real-empty-stylesheet-and-font-set-after-GC','HTML-parser-and-JavaScript-mutate-real-DOM',
        'mutated-upstream-DOM-survives-GC','real-removal-reinsertion-ID-cache-and-live-NodeList',
        'upstream-mutation-errors-and-unprovided-APIs','table-repair-and-detached-node-lifetime',
        'eight-real-parser-reloads-and-GC','CSS-selectors-specificity-source-order-important',
        'CSS-dom-version-recovery-after-dirty-flags-cleared',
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
    assert required_checks<=observed and observed<=required_checks|optional,(required_checks-observed,observed-required_checks)
    display_records=[int(x) for x in re.findall(r'LIBWEB\|CHECK\|upstream-display-list-recorded\|commands=(\d+)',runtime)]
    if 'upstream-display-list-recorded' in observed:assert display_records and all(0<x<32768 for x in display_records),display_records
    wait(r'FORMS\|CHECK\|propagation-once-remove-GC-and-real-values')
    checks.append('Original 26 baseline checks plus bounded upstream display-list checks and genuine event propagation, once, removal and GC passed')
    boxes={m.group(1):list(map(float,m.groups()[1:])) for m in re.finditer(r'FORMS\|BOX\|id=([a-z]+)\|x=([\d.]+)\|y=([\d.]+)\|w=([\d.]+)\|h=([\d.]+)',output())}
    assert set(boxes)=={'name','city','save','reset','fixed','locked'},boxes
    def scroll():
        values=re.findall(r'(?:scroll=|BROWSER\|SCROLL\|y=)([\d.]+)',output());return float(values[-1]) if values else 0
    def click_control(name):
        x,y,w,h=boxes[name]
        # Home/PageDown use real keyboard input; don't inject browser callbacks.
        for trial in range(10):
            current=scroll()
            if y>=current and y+h<=current+346:break
            start=len(output());key('pgdn' if y+h>current+346 else 'pgup')
            # Input completion is asynchronous under host load. Wait for this
            # scroll and its presentation before deriving the next hit point.
            moved=wait(r'BROWSER\|SCROLL\|y=[\d.]+',start)
            wait(r'PAINT\|FRAME\|[^\n]*scroll=[\d.]+',start+moved.end())
        assert y+h/2>=scroll() and y+h/2<scroll()+346,(name,scroll())
        click((52+x+w/2)*2,(92+y+h/2-scroll())*2)
    start=len(output());click_control('name');wait(r'FORMS\|FOCUS',start);type_text(' hi')
    screen('typed',['Ada hi']);checks.append('Native pointer focus and typing update real input.value and run JavaScript input handlers')
    start=len(output());key('x');wait(r'FORMS\|KEY-CANCELLED',start)
    start=len(output());combo('shift','1');wait(r'FORMS\|BEFOREINPUT-CANCELLED',start);screen('cancelled',['Ada hi'])
    key('backspace');key('i');screen('backspace',['Ada hi'])
    checks.append('Cancelable keydown and beforeinput suppress edits; native Backspace edits the real field')
    start=len(output());key('tab');wait(r'FORMS\|FOCUS',start);type_text('ian');screen('second-field',['Parisian'])
    start=len(output());combo('shift','tab');wait(r'FORMS\|FOCUS',start);type_text('b');screen('reverse-tab',['Ada hib']);key('backspace')
    start=len(output());key('tab');wait(r'FORMS\|FOCUS',start)
    checks.append('Shift+Tab returns to the previous text field and forward Tab restores the next focus')
    start=len(output());key('tab');wait(r'FORMS\|FOCUS',start);start=len(output());key('ret');wait(r'FORMS\|CLICK',start)
    click_control('locked');screen('submitted',['Saved Ada hi in Parisian']);wait(r'FORMS\|DISABLED-CLICK-IGNORED')
    checks.append('Tab focus and Enter activate the actual submit button and local submit handler; disabled button ignores input')
    click_control('fixed');start=len(output());key('q');wait(r'FORMS\|READONLY-EDIT-IGNORED',start);screen('readonly',['Read only'])
    checks.append('Readonly field receives focus but stays unchanged')
    click_control('reset');start=len(output());click_control('save');screen('reset-saved',['Saved Ada in Paris'])
    checks.append('Native mouse button activation resets genuine form-owned inputs, then submits their recovered defaults')
    # A real load discards form objects/listeners; repeat after collection.
    start=len(output());combo('ctrl','r');wait(r'BROWSER\|RELOAD',start);screen('reloaded',['Native forms','Ada','Paris'])
    start=len(output());key('tab');wait(r'FORMS\|FOCUS',start);type_text('z');screen('after-gc',['Adaz'])
    checks.append('Reload and per-load garbage collection preserve input and newly installed listeners')
    combo('ctrl','r');key('end')
    box=list(re.finditer(r'BROWSER\|LINK-BOX\|x=([\d.]+)\|y=([\d.]+)\|w=([\d.]+)\|h=([\d.]+)',output()))[-1]
    x,y,w,h=map(float,box.groups())
    for _ in range(10):
        current=scroll()
        if y>=current and y+h<=current+346:break
        start=len(output());key('pgup' if y<current else 'pgdn');moved=wait(r'BROWSER\|SCROLL\|y=[\d.]+',start);wait(r'PAINT\|FRAME\|[^\n]*scroll=[\d.]+',start+moved.end())
    assert y>=scroll() and y+h<=scroll()+346,(y,h,scroll())
    start=len(output());link_click=lambda:click((52+x+w/2)*2,(92+y+h/2-scroll())*2)
    link_click()
    try:wait(r'BROWSER\|PAGE\|id=1',start,timeout=3)
    except TimeoutError:link_click();wait(r'BROWSER\|PAGE\|id=1',start)
    screen('second-page',['Second local page'])
    start=len(output());back_click=lambda:click(60*2,76*2);back_click()
    try:wait(r'BROWSER\|BACK',start,timeout=3)
    except TimeoutError:back_click();wait(r'BROWSER\|BACK',start)
    screen('ready',['Native forms','Ada','Paris'])
    checks.append('Local link navigation and Back clear old focus/pressed state, reparse forms and reinstall listeners')
    assert not any(x in output() for x in ('FORMS|HANDLER-EXCEPTION','FORMS|DENY|','WINDOW|DENY|','WINDOW|HANDLER-EXCEPTION','WINDOW|JOB-EXCEPTION','WINDOW|STALE-CALLBACK|FAIL','SUBMISSION-BLOCKED'))
    start=len(output());key('f7');wait(r'WINDOW\|CLEANUP-ARMED',start)
    wait(r'WINDOW\|CHECK\|timers-Promise-microtask-order-and-cancellation',start)
    screen('retired-navigation',['Second local page','Window timers and Promises passed'])
    assert 'WINDOW|RETIRED-WORK-SUPPRESSED' in output()[start:]
    time.sleep(.4);output()
    key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
    checks.append('Same-turn navigation cancels old timeout/interval and suppresses queued microtask/Promise callbacks; retired real Window realms are garbage collected')
    start=len(output());combo('ctrl','r');wait(r'BROWSER\|RELOAD',start)
    wait(r'WINDOW\|CHECK\|timers-Promise-microtask-order-and-cancellation',start)
    screen('reload-timers',['Second local page','Window timers and Promises passed'])
    key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
    checks.append('Fresh Window timers and Promise jobs survive reload while the retired realm is collected')
    result=dict(passed=True,checks=checks,scanout_sha256=images,baseline_checks=26,storage=False,network=False,saved_data_used=False)
    (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
