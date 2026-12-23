"""Send the dressed, weighted figures to the workshop, without a DCC import path.

Usage: workers.py OUTPUT FITTED [EXISTING_LIBRARY]. See tailor.py for the
fitting recipe. WRK1 stores absolute rest pivots in metres, local X forward,
Y right, Z up. Only the editor converts units and builds the parent chain.
"""
from pathlib import Path
import re,shutil,struct,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import Assets,block


CAST=('Senn','Neri','Oren','Iri','Suri','Tavi')
BONE=np.dtype([('label','S32'),('parent','<i4'),('pivot','<3f4')])
POINT=np.dtype([('p','<3f4'),('n','<3f4'),('uv','<2f4'),('albedo','<3f4'),
                ('rough','<f4'),('surface','<u4'),('joint','4u1'),('weight','4u1')])


def encode(target,data):
    n,m,b=len(data['p']),len(data['tri']),len(data['bones'])
    if not (0<n<=200000 and 0<m<=400000 and 0<b<256):raise ValueError('Figure budget')
    labels=data['bones'].tolist()
    if not all(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,30}',k) for k in labels):raise ValueError('Joint name')
    if len({k.lower()for k in labels})!=b or labels[0]!='Root':raise ValueError('Joint identity')
    bones=np.empty(b,BONE);bones['label']=labels
    bones['parent']=data['parent'];bones['pivot']=data['pivot']
    if bones['parent'][0]!=-1 or (bones['parent'][1:]<0).any() or (bones['parent']>=np.arange(b)).any():
        raise ValueError('Not a single rooted skeleton')
    points=np.empty(n,POINT)
    for key in POINT.names:
        raw=data[key]
        if raw.shape!=points[key].shape or not np.isfinite(raw).all():raise ValueError(key)
        points[key]=raw
        if not np.array_equal(points[key],raw):raise ValueError('Loss packing '+key)
    if not np.isfinite(bones['pivot']).all() or not (points['weight'].sum(1)==255).all() or points['joint'].max()>=b:
        raise ValueError('Influences')
    tri=data['tri']
    if tri.shape!=(m,3) or tri.dtype!='<u4' or tri.max()>=n:raise ValueError('Face indices')
    with target.open('wb') as stream:
        stream.write(struct.pack('<4sIII',b'WRK1',n,m,b))
        bones.tofile(stream);points.tofile(stream);tri.tofile(stream)
    print(target.stem,n,m,b)


def build(lib,fitted,cast=CAST):
    shader=(Path(__file__).parent/'shaders'/'worker.hlsl').read_text(encoding='ascii')
    for key in cast:
        name='SK_'+key;mat='M_'+key;texture='T_'+key
        if name in lib.figures or texture in lib.textures or mat in lib.materials:raise ValueError('Duplicate '+key)
        image=fitted/(texture+'.png')
        if image.resolve()!=(lib.d/image.name).resolve():shutil.copyfile(image,lib.d/image.name)
        lib.texture(texture)
        lib.material(mat,block('Working clothes / glass, skin and spun fibre',shader,
            'Albedo Nrm Rough Spec Metal',Seat='UV',Loom='UV1',Body='Vertex',Dye=texture,Wet='S:0'))
        lib.materials[mat]['skeletal']=True
        with np.load(fitted/(key+'.npz'),allow_pickle=False)as data:encode(lib.d/(name+'.bin'),data)
        lib.figures[name]=dict(name=name,mat=mat,rig='Rig_'+key,file=name+'.bin')


if __name__=='__main__':
    if len(sys.argv) not in (3,4):raise SystemExit('workers.py OUTPUT FITTED [EXISTING_LIBRARY]')
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=len(sys.argv)==4)
    lib=Assets(out)
    if len(sys.argv)==4:lib.join(Path(sys.argv[3]))
    build(lib,Path(sys.argv[2]));lib.commit()
