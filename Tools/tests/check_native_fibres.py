"""Capture the *other* physical asset stream. Identical vertex positions do
not qualify an update to a pigment, footing tag or a second light field.
Check the exact UV1 and packed wind masks of the foliage and bark geometry.
"""
from pathlib import Path
import sys,hashlib,numpy as np,json
p=Path(sys.argv[1]);s=json.loads((p/'package-scan.json').read_text());count=0
for key in sorted(s['meshes']):
    if not key.startswith('SM_Filao'):continue
    mesh=s['meshes'][key];assert 'uv_aux_checksum' in mesh and 'tint_checksum' in mesh,'MCP readback only tested geometric positions'
    f=p/(key+'.bin');_,nv,nt,_=map(int,np.fromfile(f,'<u4',4));v=np.memmap(f,'<f4',mode='r',offset=16,shape=(nv,18))
    for tag,a in [('uv_aux_checksum',v[:,12:14]),('tint_checksum',v[:,14:18])]:
        expected=hashlib.md5(np.ascontiguousarray(a,dtype='<f4')).hexdigest();assert expected==mesh[tag].lower(),(key,tag,expected,mesh[tag])
    count+=1
assert count==10;print(count,'trees / components with registered UV and wind inputs in reopened native assets')
