#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build public OSM address/POI pages, without inference or online geocoding.
Host-only dependency: pyosmium. Input PBF SHA256 is mandatory, no latest URL.
Map coordinates are representative points (way bounding-box centres), not entrances.
"""
import argparse,hashlib,json,math,struct
from pathlib import Path
HEADER=32768;PAGE=16384;MAX_ROWS=30720
RECORD=struct.Struct('<96s96s32sffIIQQ');assert RECORD.size==256

def fold(text):
 out='';space=False
 for c in text:
  c=next((to for chars,to in [('ÀÁÂÃÄÅàáâãäå','a'),('Çç','c'),('ÈÉÊËèéêë','e'),('ÌÍÎÏìíîï','i'),('Ññ','n'),('ÒÓÔÕÖòóôõö','o'),('ÙÚÛÜùúûü','u')] if c in chars),c)
  if c in ' \t,/-':space=bool(out);continue
  if space:out+=' ';space=False
  out+=c.lower() if 'A'<=c<='Z' else c
 return out

def txt(value,n):
 raw=value.encode('utf8');return raw[:n-1].decode('utf8',errors='ignore').encode('utf8').ljust(n,b'\0')
def build(rows,path):
 assert 0<len(rows)<=MAX_ROWS,'address index capacity exceeded; split this region'
 rows=sorted(rows,key=lambda r:(fold(r['name']),r['osm_id']))
 header=bytearray(HEADER);struct.pack_into('<8s6I',header,0,b'NXADDR01',1,len(rows),(len(rows)+63)//64,256,PAGE,HEADER)
 with path.open('wb') as f:
  f.write(header)
  for i in range(0,len(rows),64):
   page=bytearray(PAGE);bloom=bytearray(32)
   for j,r in enumerate(rows[i:i+64]):
    RECORD.pack_into(page,j*256,txt(r['name'],96),txt(r['address'],96),txt(r['category'],32),r['x'],r['y'],r['kind'],0,r['osm_id'],0)
    fields=[v.split(b'\0')[0].decode('utf8') for v in RECORD.unpack_from(page,j*256)[:3]]
    text=fold(' '.join(fields)).encode('utf8')
    for k in range(len(text)-2):bit=(text[k]*31+text[k+1]*17+text[k+2])&255;bloom[bit//8]|=1<<(bit%8)
   f.write(page);struct.pack_into('<32s32s',header,64+(i//64)*64,hashlib.sha256(page).digest(),bloom)
  f.seek(0);f.write(header)
 return dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),header_sha256=hashlib.sha256(header).hexdigest(),records=len(rows),pages=(len(rows)+63)//64,page_bytes=PAGE)

def extract(source,profile):
 import osmium
 origin=profile['origin'];bounds=profile['bounds'];rows=[]
 class Reader(osmium.SimpleHandler):
  def add(self,obj,lon,lat,kind):
   t=dict(obj.tags);x=lon;y=math.degrees(math.asinh(math.tan(math.radians(lat))))
   if not(bounds[0]<=x<=bounds[2] and bounds[1]<=y<=bounds[3]):return
   number=t.get('addr:housenumber','');street=t.get('addr:street',t.get('addr:place',''))
   address=' '.join(v for v in (street,number,t.get('addr:postcode',''),t.get('addr:city','')) if v)
   category=next((t[k].replace('_',' ') for k in ('amenity','shop','tourism','leisure','railway','healthcare') if k in t),'')
   name=t.get('name:en',t.get('name',''))
   is_address=bool(number and street)
   if category and name:record_kind=3
   elif is_address:record_kind=2;name=street+' '+number
   elif t.get('highway') and name:record_kind=1;category='Road'
   elif t.get('place') and name:record_kind=0;category='Place'
   else:return
   rows.append(dict(name=name,address=address,category=category or 'Address',x=x-origin[0],y=y-origin[1],kind=record_kind,osm_id=obj.id*4+kind))
  def node(self,n):self.add(n,n.location.lon,n.location.lat,1)
  def way(self,w):
   if not any(k in w.tags for k in ('addr:housenumber','amenity','shop','tourism','leisure','railway','healthcare','highway','place')):return
   try:
    points=[(n.lon,n.lat) for n in w.nodes]
    if points:self.add(w,(min(p[0] for p in points)+max(p[0] for p in points))/2,(min(p[1] for p in points)+max(p[1] for p in points))/2,2)
   except osmium.InvalidLocationError:raise ValueError('missing way node locations')
 Reader().apply_file(str(source),locations=True,idx='flex_mem')
 return rows

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--sha256',required=True);p.add_argument('--profile',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 assert hashlib.sha256(a.source.read_bytes()).hexdigest()==a.sha256
 profile=json.loads(a.profile.read_text());rows=extract(a.source,profile);info=build(rows,a.output)
 info.update(source_sha256=a.sha256,license='ODbL-1.0',attribution='© OpenStreetMap contributors',source='https://download.geofabrik.de/europe/liechtenstein-261101.osm.pbf',kind_counts={str(k):sum(r['kind']==k for r in rows) for k in range(4)},examples=[r for r in rows if r['kind']==2][:5]+[r for r in rows if r['kind']==3][:5])
 a.output.with_suffix('.json').write_text(json.dumps(info,indent=2)+'\n');print(json.dumps(info,indent=2))
if __name__=='__main__':main()
