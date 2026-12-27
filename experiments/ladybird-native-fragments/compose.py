# SPDX-License-Identifier: BSD-2-Clause
import json,os,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha,validate_base
from fingerprint import validate as validate_compile
from contract import validate
def main():
 m=validate_base();validate_compile(HERE,STAGE)
 assert '-DNATIVE_FRAGMENTS_TEST_INPUT_ACK' in json.loads((STAGE/'painter.command.json').read_text())
 sdk=next(Path(p).parent.parent for p in m['inputs'] if p.endswith('/bin/microkit'))
 system=(BASE/'input.system').read_text();validate(system);(STAGE/'input.system').write_text(system)
 with (STAGE/'normal-compose.log').open('w') as out:subprocess.run([str(sdk/'bin/microkit'),str(STAGE/'input.system'),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/'loader.img'),'-r',str(STAGE/'normal-report.txt')],env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=out,stderr=subprocess.STDOUT,check=True)
 inputs=dict(m['inputs'])
 # Bind the runtime image to the exact source/dependency closure consumed by
 # this overlay. In particular, shared native-sites files can advance between
 # parent-image builds; this strict candidate recompiles every affected owned
 # object and therefore supersedes the parent's older digest for those inputs.
 compile_record=json.loads((STAGE/'compile-fingerprints.json').read_text())
 inputs.update(compile_record['inputs'])
 inputs[str(BASE/'build.json')]=sha(BASE/'build.json');inputs[str(STAGE/'compile-fingerprints.json')]=sha(STAGE/'compile-fingerprints.json')
 for name in ('fixture.json','fixture_config.h','test-fixture-tls/ca.der'):inputs[str(STAGE/name)]=sha(STAGE/name)
 for arg in json.loads((STAGE/'link-command.json').read_text()):
  p=Path(arg)
  if p.is_absolute() and p.is_file() and p.suffix in ('.o','.a','.ld'):inputs[str(p)]=sha(p)
 sources=dict(m['port_sources'])
 for path,digest in compile_record['inputs'].items():
  if path in sources:sources[path]=digest
 sources.update({str(p):sha(p) for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in str(p)})
 artifacts={name:sha(STAGE/name) for name in m['artifacts'] if name not in ('loader-poll.img','poll.system')}
 result=dict(m,test_input_ack=True,scope='Native same-page fragment navigation',inputs=inputs,port_sources=sources,artifacts=artifacts)
 (STAGE/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS composed normal native fragment image with exact fingerprints')
if __name__=='__main__':main()
