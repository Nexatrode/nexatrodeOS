# SPDX-License-Identifier: BSD-2-Clause
import json,os,subprocess,shutil
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha,validate_base
from fingerprint import validate as validate_compilation
from inline_profile import validate as validate_generated
from contract import SYSTEM,POLL_SYSTEM,validate
from network import NETWORK_IMAGES,validate_donor

def files(root):return {str(p):sha(p) for p in root.rglob('*') if p.is_file() and '__pycache__' not in str(p)}
def main():
 m=validate_base();donor=validate_donor();validate_compilation(HERE,STAGE);validate_generated(STAGE)
 for name in NETWORK_IMAGES:
  if name=='dhcp_client.elf':
   profile=json.loads((STAGE/'dhcp-network-profile.json').read_text())
   assert profile=={'browser_channel':8,'browser_slot':4,'private_pages':True,'desktop_browser_network':True}
   assert b'browser_tcp_page' in (STAGE/name).read_bytes()
  else:assert sha(STAGE/name)==donor['artifacts'][name]
 sdk=next(Path(p).parent.parent for p in m['inputs'] if p.endswith('/bin/microkit'))
 for label,system,image in (('normal',SYSTEM,'loader.img'),('poll',POLL_SYSTEM,'loader-poll.img')):
  validate(system,label=='poll');path=STAGE/('input.system' if label=='normal' else 'poll.system');path.write_text(system)
  with (STAGE/(label+'-compose.log')).open('w') as out:subprocess.run([str(sdk/'bin/microkit'),str(path),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/image),'-r',str(STAGE/(label+'-report.txt'))],env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=out,stderr=subprocess.STDOUT,check=True)
 inputs=dict(m['inputs']);inputs[str(BASE/'build.json')]=sha(BASE/'build.json');inputs[str(STAGE/'build-mode.json')]=sha(STAGE/'build-mode.json')
 inputs[str(STAGE/'compile-fingerprints.json')]=sha(STAGE/'compile-fingerprints.json');inputs[str(STAGE/'generated-inputs.json')]=sha(STAGE/'generated-inputs.json')
 for name in ('fixture.json','fixture_config.h','test-fixture-tls/ca.der'):inputs[str(STAGE/name)]=sha(STAGE/name)
 for arg in json.loads((STAGE/'link-command.json').read_text()):
  p=Path(arg)
  if p.is_absolute() and p.is_file() and p.suffix in ('.o','.a','.ld'):inputs[str(p)]=sha(p)
 sources=dict(m['port_sources']);sources.update(files(HERE))
 names=('https-worker.elf',*NETWORK_IMAGES,'libweb_probe.elf','display.elf','input_driver.elf','router.elf','ticker.elf','loader.img','input.system','loader-poll.img','poll.system')
 result=dict(m,scope='Native upstream inline CSS and JavaScript CSSOM',inputs=inputs,port_sources=sources,artifacts={name:sha(STAGE/name) for name in names},licenses=files(STAGE/'licenses'),fixture=json.loads((STAGE/'fixture.json').read_text()))
 (STAGE/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS inline CSS disposable image and exact generated/compiled fingerprints')
if __name__=='__main__':main()
