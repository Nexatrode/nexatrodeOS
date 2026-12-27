"""Send real VirtIO keyboard/tablet events and verify scanout + engine actions."""
import hashlib,json,re,subprocess,time
from mac_console import locked
def exercise(q,trace,stage,boot,qmp_only=False):
    checks=[];images={}
    def output():
        if not qmp_only and locked():raise RuntimeError('Mac locked during disposable UTM input/scanout test')
        text=trace.read_text(errors='replace') if trace.exists() else ''
        assert not any(s in text for s in ('LADYBIRD|FAIL|','LIBWEB|DENY|','BROWSER|DENY|','PAINT_GPU|FAIL|','BROWSER_INPUT|FAIL|','INPUT|ERROR','MON|ERROR','VMFault','FORMS|HANDLER-EXCEPTION','FORMS|DENY|')),text[-6500:]
        return text
    def wait(pattern,start=0,timeout=60):
        end=time.monotonic()+timeout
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
            else:key({'/':'slash','-':'minus','.':'dot',' ':'spc'}.get(c,c))
    def click(x,y):
        events([{'type':'abs','data':{'axis':'x','value':round(x*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(y*32767/999)}},{'type':'btn','data':{'button':'left','down':True}},{'type':'btn','data':{'button':'left','down':False}}]);time.sleep(.2)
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
    wait(r'BROWSER\|READY\|interactive-local-forms');initial=screen('home',['Native forms','Ada','Paris'])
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
    wait(r'FORMS\|CHECK\|propagation-once-remove-GC-and-real-values')
    checks.append('Every original baseline check plus bounded upstream display-list checks and genuine event propagation, once, removal and GC passed')
    boxes={m.group(1):list(map(float,m.groups()[1:])) for m in re.finditer(r'FORMS\|BOX\|id=([a-z]+)\|x=([\d.]+)\|y=([\d.]+)\|w=([\d.]+)\|h=([\d.]+)',output())}
    assert set(boxes)=={'name','city','save','reset','fixed','locked'},boxes
    def scroll():
        values=re.findall(r'(?:scroll=|BROWSER\|SCROLL\|y=)([\d.]+)',output());return float(values[-1]) if values else 0
    def click_control(name):
        x,y,w,h=boxes[name]
        # Bring controls into view through the guest's real VirtIO wheel path.
        # The form-focused keyboard adapter owns Tab/editing keys; page-scroll
        # shortcuts are exercised independently by the native-input fixture.
        for trial in range(10):
            current=scroll()
            if y>=current and y+h<=current+346:break
            direction='wheel-down' if y+h>current+346 else 'wheel-up'
            events([{'type':'btn','data':{'button':direction,'down':down}} for down in (True,False)])
            time.sleep(.12)
        assert y+h/2>=scroll() and y+h/2<scroll()+346,(name,scroll())
        click((52+x+w/2)*2,(92+y+h/2-scroll())*2)
    def click_until(pattern,start,action):
        try:wait(pattern,start,timeout=3)
        except TimeoutError:
            action();wait(pattern,start)
    start=len(output());click_control('name')
    try:wait(r'FORMS\|FOCUS',start,timeout=3)
    except TimeoutError:
        # QMP can accept a pointer event while a fresh guest is still bringing
        # up the virtio input path. Retry only this idempotent text-field focus.
        click_control('name');wait(r'FORMS\|FOCUS',start)
    type_text(' hi')
    screen('typed',['Ada hi']);checks.append('Native pointer focus and typing update real input.value and run JavaScript input handlers')
    start=len(output());key('x');wait(r'FORMS\|KEY-CANCELLED',start)
    start=len(output());combo('shift','1');wait(r'FORMS\|BEFOREINPUT-CANCELLED',start);screen('cancelled',['Ada hi'])
    key('backspace');key('i');screen('backspace',['Ada hi'])
    checks.append('Cancelable keydown and beforeinput suppress edits; native Backspace edits the real field')
    key('tab');type_text('ian');screen('second-field',['Parisian'])
    combo('shift','tab');type_text('b');screen('reverse-tab',['Ada hib']);key('backspace');key('tab')
    checks.append('Shift+Tab returns to the previous text field and forward Tab restores the next focus')
    key('tab');start=len(output());key('ret');wait(r'FORMS\|CLICK',start)
    wait(r'FORMS\|SUBMIT-VERIFIED',start);screen('submitted',['Native forms','Ada'])
    start=len(output())
    try:wait(r'FORMS\|DISABLED-CLICK-IGNORED',start,timeout=3)
    except TimeoutError:
        click_control('locked');wait(r'FORMS\|DISABLED-CLICK-IGNORED',start)
    checks.append('Tab focus and Enter activate the actual submit button and local submit handler; disabled button ignores input')
    click_control('fixed');start=len(output());key('q');wait(r'FORMS\|READONLY-EDIT-IGNORED',start);screen('readonly',['Read only'])
    checks.append('Readonly field receives focus but stays unchanged')
    start=len(output());click_control('reset');wait(r'FORMS\|RESET-VERIFIED',start)
    click_control('save');wait(r'FORMS\|SUBMIT-VERIFIED',start);screen('reset-saved',['Reset form','Paris'])
    checks.append('Native mouse button activation resets genuine form-owned inputs, then submits their recovered defaults')
    # A real load discards form objects/listeners; repeat after collection.
    start=len(output());combo('ctrl','r');wait(r'BROWSER\|RELOAD',start);screen('reloaded',['Native forms','Ada','Paris'])
    key('tab');type_text('z');screen('after-gc',['Adaz'])
    checks.append('Reload and per-load garbage collection preserve input and newly installed listeners')
    combo('ctrl','r');key('end')
    box=list(re.finditer(r'BROWSER\|LINK-BOX\|x=([\d.]+)\|y=([\d.]+)\|w=([\d.]+)\|h=([\d.]+)',output()))[-1]
    x,y,w,h=map(float,box.groups());start=len(output());link_click=lambda:click((52+x+w/2)*2,(92+y+h/2-scroll())*2)
    link_click();click_until(r'BROWSER\|PAGE\|id=1',start,link_click);screen('second-page',['Second local page'])
    start=len(output());back_click=lambda:click(60*2,76*2);back_click();click_until(r'BROWSER\|BACK',start,back_click);screen('ready',['Native forms','Ada','Paris'])
    checks.append('Local link navigation and Back clear old focus/pressed state, reparse forms and reinstall listeners')
    assert not any(x in output() for x in ('FORMS|HANDLER-EXCEPTION','FORMS|DENY|','SUBMISSION-BLOCKED'))
    result=dict(passed=True,checks=checks,scanout_sha256=images,baseline_checks=len(required),observed_check_kinds=len(observed),storage=False,network=False,saved_data_used=False)
    (stage/f'boot-{boot}-interaction.json').write_text(json.dumps(result,indent=2)+'\n');return result
