# SPDX-License-Identifier: BSD-2-Clause
import json,os,subprocess,shutil
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha,validate_base
from fingerprint import validate as validate_compilation
from contract import SYSTEM,POLL_SYSTEM,validate
from network import NETWORK_IMAGES,validate_donor

def files(root):return {str(p):sha(p) for p in root.rglob('*') if p.is_file() and '__pycache__' not in str(p)}
def main():
 m=validate_base();donor=validate_donor();validate_compilation(HERE,STAGE)
 # The native-sites prerequisite supplies the shared upstream mobile window
 # binary; the history experiment owns navigation wiring and candidate tests.
 assert m.get('native_history_api_candidate') is True
 assert sha(BASE/'ladybird_mobile.elf')==m['artifacts']['ladybird_mobile.elf']
 shutil.copyfile(BASE/'ladybird_mobile.elf',STAGE/'ladybird_mobile.elf')
 for name in NETWORK_IMAGES:
  if name=='dhcp_client.elf':continue
  assert sha(STAGE/name)==donor['artifacts'][name],name
 # Keep the phone worker paired with the native-sites HTTPS fixture CA. The
 # history-specific desktop worker remains separately built for its own VM
 # fixture, while the mobile profile can run the complete shared phone suite.
 assert sha(BASE/'https-worker-mobile.elf')==m['artifacts']['https-worker-mobile.elf']
 shutil.copyfile(BASE/'https-worker-mobile.elf',STAGE/'https-worker-mobile.elf')
 dhcp_profile=json.loads((STAGE/'dhcp-network-profile.json').read_text())
 assert dhcp_profile=={'browser_channel':8,'browser_slot':4,'private_pages':True,'desktop_browser_network':True}
 sdk=next(Path(p).parent.parent for p in m['inputs'] if p.endswith('/bin/microkit'))
 for label,system,image in (('normal',SYSTEM,'loader.img'),('poll',POLL_SYSTEM,'loader-poll.img')):
  validate(system,label=='poll');path=STAGE/('input.system' if label=='normal' else 'poll.system');path.write_text(system)
  with (STAGE/(label+'-compose.log')).open('w') as out:subprocess.run([str(sdk/'bin/microkit'),str(path),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/image),'-r',str(STAGE/(label+'-report.txt'))],env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=out,stderr=subprocess.STDOUT,check=True)
 inputs=dict(m['inputs']);inputs[str(BASE/'build.json')]=sha(BASE/'build.json');inputs[str(STAGE/'build-mode.json')]=sha(STAGE/'build-mode.json')
 inputs[str(STAGE/'compile-fingerprints.json')]=sha(STAGE/'compile-fingerprints.json')
 for name in ('fixture.json','fixture_config.h','test-fixture-tls/ca.der'):inputs[str(STAGE/name)]=sha(STAGE/name)
 for arg in json.loads((STAGE/'link-command.json').read_text()):
  p=Path(arg)
  if p.is_absolute() and p.is_file() and p.suffix in ('.o','.a','.ld'):inputs[str(p)]=sha(p)
 sources=dict(m['port_sources']);sources.update(files(HERE))
 names=('https-worker.elf','https-worker-mobile.elf','ladybird_mobile.elf',*NETWORK_IMAGES,'libweb_probe.elf','display.elf','input_driver.elf','router.elf','ticker.elf','loader.img','input.system','loader-poll.img','poll.system')
 base_mode=json.loads((BASE/'build-mode.json').read_text())
 result=dict(m,scope='Native bounded Back/Forward history and offscreen focus reveal',native_fetch_https_probe_candidate=bool(base_mode.get('fetch_https_probe_candidate',False)),inputs=inputs,port_sources=sources,artifacts={name:sha(STAGE/name) for name in names},licenses=files(STAGE/'licenses'),fixture=json.loads((STAGE/'fixture.json').read_text()))
 (STAGE/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS history disposable image and exact prerequisite/owned fingerprints')
if __name__=='__main__':main()
