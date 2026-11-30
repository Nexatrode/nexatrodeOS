# SPDX-License-Identifier: BSD-2-Clause
"""Development-only RED evidence from the immutable verified controls image."""
import importlib.util,json,os,re,shutil,subprocess,time,uuid
from pathlib import Path
from prepare import BASE,CONTROLS_SOURCE,HERE,STAGE,sha,validate_base
from fixture_server import serving
from input_keys import keys_for_character
from frame_sync import frame_pattern
spec=importlib.util.spec_from_file_location('selection_baseline_runtime',CONTROLS_SOURCE/'runtime_utm.py');runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)

def main():
 validate_base();run=STAGE/('baseline-'+time.strftime('%Y%m%d-%H%M%S'));run.mkdir()
 result=dict(development=True,baseline_loader_sha256=sha(BASE/'loader.img'),expected_red_observed=False,saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,cases=[])
 cfg=json.loads((STAGE/'fixture.json').read_text());origin='https://10.0.2.2:'+str(cfg['good_port'])
 launcher=BASE/'runtime-tools/QEMULauncher'
 try:
  with serving(STAGE):
   for case in ('api','surrogate','split'):
    directory=run/case;directory.mkdir();shutil.copy2(BASE/'normal-report.txt',directory/'normal-report.txt')
    tag=str(uuid.uuid4()).upper();assert not runtime.registry_has(tag);bundle=directory/('Runtime-'+tag);bundle.mkdir();data=bundle/'boot-1';data.mkdir();shutil.copy2(BASE/'loader.img',bundle/'loader.img')
    for suffix in ('.in','.out'):os.mkfifo(str(data/'monitor')+suffix,0o600)
    args=runtime.command(launcher,runtime.ENGINE,bundle,tag,1);runtime.validate_command(args,launcher,runtime.ENGINE,bundle,tag,1);(directory/'command.json').write_text(json.dumps(args,indent=2)+'\n')
    item=dict(case=case,uuid=tag,expected_red=False);q=None
    with (directory/'runtime.log').open('w') as log:
     p=subprocess.Popen(args,env=dict(os.environ,DYLD_FRAMEWORK_PATH=str(runtime.FRAMEWORKS)),stdout=log,stderr=subprocess.STDOUT)
     try:
      q=runtime.QmpPipe(data/'monitor');q.connect();trace=data/'trace.log'
      def text():return trace.read_text(errors='replace') if trace.exists() else ''
      def wait(pattern,start=0):
       deadline=time.monotonic()+55
       while time.monotonic()<deadline:
        match=re.search(pattern,text()[start:])
        if match:return start+match.end()
        time.sleep(.03)
       raise TimeoutError(pattern+': '+text()[-1400:])
      def keys(names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
      wait(r'BROWSER\|READY\|interactive-local-forms');wait(r'HISTORY\|SETTLED[^\r\n]*\n')
      start=len(text());keys(['ctrl','l']);cursor=wait(frame_pattern(),wait(r'BROWSER\|ADDRESS-FOCUS',start))
      for char in origin+'/selection-'+case+'.html':
       names=keys_for_character(char);keys(names)
       for _ in names:cursor=wait(frame_pattern().replace(r'PAINT\|FRAME\|',r'PAINT\|FRAME\|phase=100\|'),cursor)
      keys(['ret'])
      if case=='api':
       wait(r'NHTTPS\|CHECK\|selection-api-present\|ok=0',start);settled=wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);wait(frame_pattern(),settled)
       assert 'LADYBIRD|FAIL|' not in text()[start:]
      else:
       label='surrogate-preserved' if case=='surrogate' else 'prefix-pair-preserved'
       wait(r'NHTTPS\|CHECK\|selection-'+label+r'\|ok=1',start)
       wait(r'LADYBIRD\|FAIL\|VERIFY\|count>=0 && count<=16384',start)
      item['expected_red']=True;runtime.capture_failure(q,directory,1)
      print('Observed native baseline RED: '+case,flush=True)
     finally:
      if p.poll() is None:
       if q:
        try:q.send('quit')
        except Exception:pass
       try:p.wait(timeout=15)
       except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=10)
      if q:q.close()
      if (data/'trace.log').exists():shutil.copy2(data/'trace.log',directory/'guest.log')
      item.update(pid=p.pid,exit_code=p.returncode);runtime.clean_bundle(directory,bundle,tag,[p]);item['fixture_deleted']=not bundle.exists();result['cases'].append(item)
    assert p.returncode==0
  result['expected_red_observed']=all(c['expected_red'] for c in result['cases']) and len(result['cases'])==3
 finally:
  (run/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(str(run),flush=True)
if __name__=='__main__':main()
