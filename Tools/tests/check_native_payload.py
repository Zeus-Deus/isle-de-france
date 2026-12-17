"""Compare reopened native buffers, not merely their triangle or texel counts.
FMD5 is used here as a local transport checksum, never as a release signature.
"""
from pathlib import Path
import sys,json,hashlib,numpy as np,cv2,struct
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());s=json.loads((p/'package-scan.json').read_text());n=0;total=0
for desc in m['meshes']:
 name=desc['name'];mesh=s['meshes'][name];assert 'position_checksum' in mesh,'editor has no source positions check: '+name
 f=p/desc['file'];_,nv,nt,_=struct.unpack('<4I',f.open('rb').read(16));v=np.memmap(f,'<f4',mode='r',offset=16,shape=(nv,18))
 cm=np.ascontiguousarray(v[:,:3]*np.float32(100.),dtype='<f4');assert mesh['position_checksum'].lower()==hashlib.md5(cm).hexdigest(),name
 n+=1;total+=nv
print('Reopened',n,'meshes:',total,'source positions in centimetres, byte-exact')
count=0
for desc in m['textures']:
 if desc['mode']=='hdr':continue
 key=desc['name'];r=s['textures'][key];q=cv2.imread(str(p/desc['file']),-1)
 assert q.dtype==np.uint8,(key,q.dtype)
 if q.ndim==2:q=cv2.cvtColor(q,cv2.COLOR_GRAY2BGRA)
 elif q.shape[2]==3:q=cv2.cvtColor(q,cv2.COLOR_BGR2BGRA)
 assert r.get('pixel_checksum','').lower()==hashlib.md5(q).hexdigest(),key
 count+=1
print('Verified all',count,'non-HDR source images BGRA8 against the reopened native texture sources')
