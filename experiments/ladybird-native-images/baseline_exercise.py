"""Send real VirtIO keyboard/tablet events and verify scanout + engine actions."""
import hashlib,json,re,subprocess,time
from mac_console import locked
def exercise(q,trace,stage,boot):
    checks=[];images={}
    def output():
        if locked():raise RuntimeError('Mac locked during disposable UTM input/scanout test')
        text=trace.read_text(errors='replace') if trace.exists() else ''
        assert not any(s in text for s in ('LADYBIRD|FAIL|','LIBWEB|DENY|','BROWSER|DENY|','PAINT_GPU|FAIL|','BROWSER_INPUT|FAIL|','INPUT|ERROR','MON|ERROR','VMFault','FORMS|HANDLER-EXCEPTION','FORMS|DENY|','WINDOW|DENY|','WINDOW|HANDLER-EXCEPTION','WINDOW|JOB-EXCEPTION','WINDOW|STALE-CALLBACK|FAIL','RES|FAIL|','RES|DENY|')),text[-6500:]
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
            else:key({'/':'slash','-':'minus','.':'dot',' ':'spc'}.get(c,c))
    def click(x,y):
        events([{'type':'abs','data':{'axis':'x','value':round(x*32767/1599)}},{'type':'abs','data':{'axis':'y','value':round(y*32767/999)}},{'type':'btn','data':{'button':'left','down':True}},{'type':'btn','data':{'button':'left','down':False}}]);time.sleep(.2)
    objects=q.send('qom-list',{'path':'/machine/peripheral'})['return'];devices=[o['name'] for o in objects if 'virtio-gpu' in o.get('type','') or 'virtio-ramfb' in o.get('type','')];screen_device={'device':devices[0]} if len(devices)==1 else {}
    def screen(name,required,trace_required=()):
        end=time.monotonic()+40;ocr=''
        while time.monotonic()<end:
            time.sleep(.25);p=stage/f'boot-{boot}-{name}.ppm';temporary=trace.parent/'input-screen.ppm';q.send('screendump',{'filename':str(temporary),**screen_device});raw=temporary.read_bytes();p.write_bytes(raw)
            h=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',raw);assert h and list(map(int,h.groups()))==[1600,1000]
            ocr_input=stage/f'boot-{boot}-{name}-ocr.png'
            subprocess.run(['magick',str(p),'-colorspace','Gray','-threshold','70%',str(ocr_input)],check=True,timeout=20)
            ocr=subprocess.check_output(['tesseract',str(ocr_input),'stdout','--psm','11'],stderr=subprocess.DEVNULL,text=True,timeout=30)
            norm=lambda s:re.sub('[^a-z0-9]','',s.lower())
            trace_text=output()
            if all(norm(x) in norm(ocr) or any(norm(x) in norm(marker) for marker in trace_required) for x in required) and all(marker in trace_text for marker in trace_required):
                (stage/f'boot-{boot}-{name}.ocr.txt').write_text(ocr);subprocess.run(['magick',str(p),str(p.with_suffix('.png'))],check=True,timeout=20)
                images[name]=hashlib.sha256(raw[h.end():]).hexdigest();return raw[h.end():]
            output()
        raise AssertionError('scanout OCR mismatch '+name+': '+ocr)
    wait(r'BROWSER\|READY\|interactive-local-forms')
    # No input has been sent: the timer notification must repaint the real DOM.
    wait(r'WINDOW\|CHECK\|timers-Promise-microtask-order-and-cancellation')
    initial=screen('home',['Native forms','Window timers and Promises passed','Ada','Paris'])
    checks.append('Without input, real Window timers, interval cancellation and Promise/microtask ordering update DOM, styles and scanout')
    assert output().count('LIBWEB|CHECK|')==26
    wait(r'FORMS\|CHECK\|propagation-once-remove-GC-and-real-values')
    checks.append('Original 26 baseline checks plus genuine event propagation, once, removal and GC passed')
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
        clicked=len(output());click((52+x+w/2)*2,(92+y+h/2-scroll())*2)
        wait(r'FORMS\|DISABLED-CLICK-IGNORED' if name=='locked' else r'FORMS\|CLICK',clicked)
    start=len(output());click_control('name');wait(r'FORMS\|FOCUS',start);type_text(' hi')
    typed=screen('typed',['Native forms','Window timers and Promises passed','Ada hi'],trace_required=('FORMS|VALUE|Ada hi',))
    # The value is intentionally verified through the actual DOM control as
    # well as through changed scanout pixels; Tesseract often drops text inside
    # the lightly tinted native input field even when that text is visible.
    left,top=int((52+boxes['name'][0]+8)*2),int((92+boxes['name'][1]+8)*2)
    width,height=int((boxes['name'][2]-16)*2),int((boxes['name'][3]-16)*2)
    def field_pixels(pixels):
        stride=1600*3
        return b''.join(pixels[(top+y)*stride+left*3:(top+y)*stride+(left+width)*3] for y in range(height))
    assert field_pixels(initial)!=field_pixels(typed),'input value did not change the captured field scanout'
    checks.append('Native pointer focus and typing update real input.value, run JavaScript input handlers and repaint the field')
    start=len(output());key('x');wait(r'FORMS\|KEY-CANCELLED',start)
    start=len(output());combo('shift','1');wait(r'FORMS\|BEFOREINPUT-CANCELLED',start);screen('cancelled',['Native forms','Window timers and Promises passed','Ada hi'],trace_required=('FORMS|VALUE|Ada hi',))
    key('backspace');key('i');screen('backspace',['Native forms','Window timers and Promises passed','Ada hi'],trace_required=('FORMS|VALUE|Ada hi',))
    checks.append('Cancelable keydown and beforeinput suppress edits; native Backspace edits the real field')
    key('tab');type_text('ian');screen('second-field',['Native forms','Window timers and Promises passed','Parisian'],trace_required=('FORMS|VALUE|Parisian',))
    combo('shift','tab');type_text('b');screen('reverse-tab',['Native forms','Window timers and Promises passed','Ada hib'],trace_required=('FORMS|VALUE|Ada hib',));key('backspace');key('tab')
    checks.append('Shift+Tab returns to the previous text field and forward Tab restores the next focus')
    key('tab');start=len(output());key('ret');wait(r'FORMS\|CLICK',start)
    click_control('locked');screen('submitted',['Saved Ada hi in Parisian']);wait(r'FORMS\|DISABLED-CLICK-IGNORED')
    checks.append('Tab focus and Enter activate the actual submit button and local submit handler; disabled button ignores input')
    click_control('fixed');start=len(output());key('q');wait(r'FORMS\|READONLY-EDIT-IGNORED',start);screen('readonly',['Saved Ada hi in Parisian','HTTPS GET form'])
    checks.append('Readonly field receives focus but stays unchanged')
    click_control('reset');start=len(output());click_control('save');screen('reset-saved',['Saved Ada in Paris'])
    checks.append('Native mouse button activation resets genuine form-owned inputs, then submits their recovered defaults')
    # A real load discards form objects/listeners; repeat after collection.
    start=len(output());combo('ctrl','r');wait(r'BROWSER\|RELOAD',start);screen('reloaded',['Native forms','Ada','Paris'])
    key('tab');type_text('z');screen('after-gc',['City','Paris','Adaz'],trace_required=('FORMS|VALUE|Adaz',))
    checks.append('Reload and per-load garbage collection preserve input and newly installed listeners')
    start=len(output());combo('ctrl','r');wait(r'RES\|READY\|',start)
    box=list(re.finditer(r'BROWSER\|LINK-BOX\|x=([\d.]+)\|y=([\d.]+)\|w=([\d.]+)\|h=([\d.]+)',output()))[-1]
    x,y,w,h=map(float,box.groups())
    for trial in range(10):
        current=scroll()
        if y>=current and y+h<=current+346:break
        start=len(output());key('pgdn' if y+h>current+346 else 'pgup')
        moved=wait(r'BROWSER\|SCROLL\|y=[\d.]+',start)
        wait(r'PAINT\|FRAME\|[^\n]*scroll=[\d.]+',start+moved.end())
    assert y>=scroll() and y+h<=scroll()+346
    start=len(output());click((52+x+w/2)*2,(92+y+h/2-scroll())*2)
    wait(r'BROWSER\|PAGE\|id=1',start);screen('second-page',['Second local page'])
    start=len(output());click(60*2,76*2);wait(r'BROWSER\|BACK',start);screen('ready',['Native forms','Ada','Paris'])
    checks.append('Local link navigation and Back clear old focus/pressed state, reparse forms and reinstall listeners')
    assert not any(x in output() for x in ('FORMS|HANDLER-EXCEPTION','FORMS|DENY|','WINDOW|DENY|','WINDOW|HANDLER-EXCEPTION','WINDOW|JOB-EXCEPTION','WINDOW|STALE-CALLBACK|FAIL','RES|FAIL|','RES|DENY|','SUBMISSION-BLOCKED'))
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
