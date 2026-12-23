"""Exercise the data boundary used by the Workshop, not just the offline fitting array."""
from pathlib import Path
import sys,struct,json
import numpy as np
from PIL import Image,ImageChops

art=Path(sys.argv[1]);source=Path(sys.argv[2])
book=json.loads((art/'manifest.json').read_text())
figures={s['name']:s for s in book.get('figures',[])}
assert len(book['figures'])==6 and set(figures)=={'SK_Senn','SK_Neri','SK_Oren','SK_Iri','SK_Suri','SK_Tavi'},'incomplete weighted cast in the studio handoff'

for name,item in figures.items():
    key=name[3:]
    material=next(m for m in book['materials'] if m['name']==item['mat'])
    node,=material['blocks']
    assert material['skeletal'] and material['kind']=='surface' and not material['double']
    assert node['inputs']['Dye']=='T_'+key and 'Glow' not in node['outputs']
    assert node['inputs']['Loom']=='UV1' and node['inputs']['Body']=='Vertex' and node['inputs']['Seat']=='UV'
    with Image.open(art/('T_'+key+'.png')) as dst,Image.open(source/('T_'+key+'.png')) as origin:
        assert not ImageChops.difference(dst,origin).getbbox() and dst.mode=='RGB'
    with np.load(source/(key+'.npz'),allow_pickle=False)as data:
        buf=(art/item['file']).read_bytes()
        magic,n,m,b=struct.unpack_from('<4sIII',buf)
        assert (magic,n,m,b)==(b'WRK1',len(data['p']),len(data['tri']),len(data['bones']))
        assert len(buf)==16+b*48+n*60+m*12
        rig=np.frombuffer(buf,np.dtype([('label','S32'),('parent','<i4'),('pivot','<3f4')]),b,16)
        assert np.array_equal(data['bones'],rig['label'].astype(str)) and np.array_equal(data['parent'],rig['parent'])
        assert np.array_equal(data['pivot'],rig['pivot'])
        dtype=np.dtype([('p','<3f4'),('n','<3f4'),('uv','<2f4'),('albedo','<3f4'),('rough','<f4'),('surface','<u4'),('joint','4u1'),('weight','4u1')])
        v=np.frombuffer(buf,dtype,n,16+b*48)
        for k in dtype.names:assert np.array_equal(v[k],data[k]),(key,k)
        assert np.array_equal(np.frombuffer(buf,'<u4',offset=16+b*48+n*60).reshape(-1,3),data['tri'])
        print(key,n,'vertices,',m,'triangles,',b,'joints. All packed fields and atlas pixels match.')
