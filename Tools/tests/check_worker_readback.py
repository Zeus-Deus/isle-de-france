"""Read back the Workshop source streams and the compiled skeletal mesh sections."""
from pathlib import Path
import hashlib,json,sys,struct
import numpy as np


def verify(art,item,v):
    name=item['name']
    buf=(art/item['file']).read_bytes()
    magic,n,t,b=struct.unpack_from('<4sIII',buf)
    assert magic==b'WRK1' and len(buf)==16+b*48+n*60+t*12
    assert v['name']==name and v['rig']==item['rig'] and v['material']==item['mat']
    assert (v['vertices'],v['triangles'],v['bones'])==(n,t,b),name
    assert v['dye'] and v['built_uvs']==2 and v['built_bones']>=b-1,name
    assert .999*t<=v['built_triangles']<=t,(name,t,v['built_triangles'])
    # The package stores positions in cm, but keeps authoring normals,
    # dye, UV and roughness at their original precision. Bone translations
    # are local to the parent; the editor walks the chain back to metres.
    start=16+48*b;end=start+n*60
    body=np.frombuffer(buf[start:end],'<f4').reshape(n,15).copy()
    body[:,:3]*=np.float32(100.)
    for tag,payload in [('joints',buf[16:start]),('pattern',body.tobytes()),('faces',buf[end:])]:
        expected=hashlib.md5(payload).hexdigest()
        assert expected==v[tag+'_checksum'].lower(),(name,tag,'saved data differs')
    print(name,'reopened',b,'joints,',n,'points, topology, skin, normals, dye, both UV sets,',v['built_triangles'],'built triangles')


if __name__=='__main__':
    art=Path(sys.argv[1]);plan=json.loads((art/'manifest.json').read_text())
    report=json.loads((Path(sys.argv[2]) if len(sys.argv)>2 else art/'package-scan.json').read_text())
    records=report.get('figures',report);graphs=report.get('materials',report)
    assert plan.get('figures') and set(i['name']for i in plan['figures'])=={n for n in records if n.startswith('SK_')}
    for item in plan['figures']:
        assert graphs[item['mat']]['skeletal']
        verify(art,item,records[item['name']])
