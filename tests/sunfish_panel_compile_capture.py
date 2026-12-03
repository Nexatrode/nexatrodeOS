"""Archive the final generated Rust panel source at the compiler boundary."""
from pathlib import Path
import hashlib,json,os
if not __debug__:raise RuntimeError('optimized verification refused')

def capture_final(args):
 if not args or args[0]!='rustc' or not os.getenv('SUNFISH_BURST_CAPTURE'):return
 source=next(Path(x)for x in args if str(x).endswith('/panel.rs'))
 d=Path(os.environ['SUNFISH_BURST_CAPTURE']).resolve();d.mkdir(parents=True,exist_ok=True)
 content=source.read_bytes();archived=d/'panel.rs';archived.write_bytes(content)
 witness={'compiler_input_path':str(source.resolve()),'archived_source':str(archived),'bytes':len(content),'sha256':hashlib.sha256(content).hexdigest(),'compiler_args':[str(x)for x in args]}
 (d/'compiled-source.json').write_text(json.dumps(witness,indent=2)+'\n')
 assert source.read_bytes()==content,'panel source changed before compiler invocation'

def resolve_archived_input(source,directory):
 source=Path(source).resolve();d=Path(directory).resolve();proof=d/'compiled-source.json';w=json.loads(proof.read_text());archived=d/'panel.rs'
 assert w['compiler_input_path']==str(source),'compiler input identity mismatch'
 assert w['archived_source']==str(archived),'archive path mismatch'
 assert w['compiler_args'][0]=='rustc'
 inputs=[Path(x).resolve()for x in w['compiler_args']if str(x).endswith('/panel.rs')];assert inputs==[source]
 content=archived.read_bytes();assert len(content)==w['bytes']and hashlib.sha256(content).hexdigest()==w['sha256'],'archived compiler source changed'
 return archived,proof
