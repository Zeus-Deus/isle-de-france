"""Check production texture synthesis, mesh inventory and spec closure before touching UE."""
from pathlib import Path
import sys,json,numpy as np,struct
p=Path(sys.argv[1]); plan=p/'manifest.json'
assert plan.is_file(),'no generated beach manifest'
m=json.loads(plan.read_text());tex={t['name'] for t in m['textures']};mat={t['name'] for t in m['materials']}
assert {'M_Calcite','M_IndianOcean','M_Sky'}<=mat
assert {'T_Sand','T_Sky','T_Chop','T_Caustic'}<=tex
for item in m['materials']:
    for block in item['blocks']:
        assert block['code'] and 'return ' in block['code']
        assert not {x for x in block['inputs'].values() if x.startswith('T_')}-tex
for item in m['textures']: assert (p/item['file']).stat().st_size>10000
tris=0
for item in m['meshes']:
    assert item['mat'] in mat
    path=p/item['file']
    with path.open('rb') as f: magic,n,t,_=struct.unpack('<4I',f.read(16))
    assert magic==0x314d5349 and 0<n and 0<t and path.stat().st_size==16+72*n+12*t
    if item['name']=='SM_Beach':
        a=np.memmap(path,dtype='<f4',mode='r',offset=16,shape=(n,18))
        assert np.mean(a[:,5]>.7)>.95 and item['collision']
    tris+=t
assert {'SM_Beach','SM_Sea','SM_Dome'}<={i['name'] for i in m['meshes']}
print(len(tex),'textures,',len(mat),'materials,',len(m['meshes']),'meshes,',tris,'unique triangles')
