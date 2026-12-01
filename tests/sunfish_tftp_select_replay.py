"""Compare complete affected Owner service replays with one explicit sample delta."""
import re,json
if not __debug__:
 raise RuntimeError("Replay proof requires non-optimized Python; acceptance checks must remain enabled")
SAMPLE=['Observe','Snapshot',*[f'Desc({n})'for n in range(8)],'Barrier(Acquire)','Observe']
def split_ops(text):
 assert text.startswith('[')and text.endswith(']')
 items=[];depth=0;start=1
 for i,ch in enumerate(text[1:-1],1):
  if ch in '[(':depth+=1
  elif ch in '])':depth-=1;assert depth>=0
  elif ch==','and depth==0:items.append(text[start:i].strip());start=i+1
 assert depth==0
 if text[start:-1].strip():items.append(text[start:-1].strip())
 return items
def rows(text):
 found={}
 for line in text.splitlines():
  if 'SELECT_BATCH_OWNER 'not in line:continue
  line=line[line.index('SELECT_BATCH_OWNER '):];m=re.fullmatch(r'SELECT_BATCH_OWNER wrap=(false|true) result=(.*?) raw=(.*?) packets=(.*?) io=(.*?) words=(.*?) inflight=(\d+) held=(\d+) retained=(true|false) server=(\d+)',line)
  assert m is not None and m[1]not in found
  assert m[2]=='Ok(ResponseQueued)'and m.groups()[6:] == ('0','1','true','1')
  found[m[1]]={'result':m[2],'raw':json.loads(m[3]),'packets':json.loads(m[4]),'io':split_ops(m[5]),'words':json.loads(m[6]),'state':m.groups()[6:]}
 assert set(found)=={'false','true'}
 return found
def compare(on,off):
 def summary(text):
  matches=re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed;[^\n]*$',text,re.M)
  assert len(matches)==1
  return tuple(map(int,matches[0]))
 assert summary(on)==(8,0)and summary(off)==(2,0)
 a,b=rows(on),rows(off);out={}
 for key in a:
  for field in ['result','raw','packets','words','state']:assert a[key][field]==b[key][field],(key,field)
  x,y=a[key]['io'],b[key]['io'];assert len(y)-len(x)==len(SAMPLE),'Expected one complete selection sample delta'
  positions=[i for i in range(len(y)-len(SAMPLE)+1)if y[i:i+len(SAMPLE)]==SAMPLE and y[:i]+y[i+len(SAMPLE):]==x]
  assert positions,'Non-sample or extra I/O difference';out[key]={'on_io_ops':len(x),'off_io_ops':len(y),'possible_sample_removal_positions':positions,'raw_bytes':len(a[key]['raw']),'qrtr_packets':len(a[key]['packets'])}
 return out
