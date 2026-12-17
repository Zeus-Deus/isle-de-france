"""Convert Poly Haven Y-up, +Z-camera glTF scans into authored UE centimetre packages."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
import mesh
from library import block,shader

SETS={'coast_rocks_03':'Reef','coast_land_rocks_02':'Basalt','coast_rocks_01':'Ledge','fern_02':'Fern','shrub_01':'Scrub','shrub_04':'Bush','periwinkle_plant':'Pervenche'}


def unpack(source,key):
    p=source/key
    j=json.loads((p/(key+'.gltf')).read_bytes()); raw=(p/(key+'.bin')).read_bytes()
    def read(i):
        a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];ct={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        count=a['count'];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        off=v.get('byteOffset',0)+a.get('byteOffset',0)
        size=np.dtype(ct).itemsize
        return np.ndarray((count,n),ct,buffer=raw,offset=off,strides=(v.get('byteStride',size*n),size)).copy()
    def rotate(x): return x[:,[0,2,1]]*np.array([1,-1,1],'f')
    for node in j['nodes']:
        if 'mesh' not in node: continue
        for prim in j['meshes'][node['mesh']]['primitives']:
            attr=prim['attributes'];pos=rotate(read(attr['POSITION']));n=rotate(read(attr['NORMAL']));uv=read(attr['TEXCOORD_0'])
            tri=read(prim['indices']).astype(np.int32).reshape(-1,3)
            if key.startswith('shrub'):
                x=np.unique(pos[:,0]);cuts=((x[1:]+x[:-1])*.5)[np.diff(x)>.022];groups=np.searchsorted(cuts,pos[:,0]);
                assert np.all(groups[tri]==groups[tri[:,0:1]])
                for g in np.unique(groups):
                    sel=groups==g; tt=np.cumsum(sel)-1;q=pos[sel].copy()
                    base=q[q[:,2]<q[:,2].min()+.014]
                    q[:,:2]-=base[:,:2].mean(0)
                    yield q,tt[tri[sel[tri[:,0]]]],n[sel],uv[sel]
            else: yield pos,tri,n,uv


def build(d,source):
    for k,label in SETS.items():
        veg=not k.startswith('coast_');p=source/k;stem='T_'+label
        rgb=Image.open(p/'Diffuse.jpg').convert('RGB')
        if veg:
            alpha=Image.open(p/('opacity.jpg' if k=='periwinkle_plant' else 'Alpha.jpg')).convert('L')
            rgb.putalpha(alpha)
        rgb.save(d/(stem+'.png'),compress_level=2)
        Image.open(p/'nor_dx.jpg').convert('RGB').save(d/(stem+'N.png'),compress_level=2)
        for i,(pos,t,n,uv) in enumerate(unpack(source,k)):
            file=d/f'SM_{label}{i}.bin'; h=pos[:,2];c=np.ones((len(pos),4),'f')
            if veg:
                c[:,3]=np.clip(h/h.max(),0,1)**1.28
                c[:,:3]=np.clip(.47+.6*c[:,3:4],.4,1.)
            elif label in ('Reef','Basalt'):
                from seat import seat
                pos,n=seat(pos,t,n,label)
            print(file.stem,mesh.encode(file,pos,t,n,uv,c=c),flush=True)


def materials(lib):
    for k,label in SETS.items():
        veg=not k.startswith('coast_');stem='T_'+label;master='M_'+label
        lib.texture(stem,'leaves' if veg else 'color');lib.texture(stem+'N','normal')
        if veg:
            lib.material(master,block('Understory / scattered light',shader('leaf'),'Albedo Cover LightThrough Nrm Rough Spec',TUV='UV',Tint='Vertex',Location='Object',Bough=stem,LeafN=stem+'N'),block('Gust',shader('gust'),'Bend',P='Original',Windage='Alpha',TimeSec='Time',Flex='S:2.4'),kind='leaves',mask=True,double=True,instance=True)
        else:
            lib.material(master,block('Basalt / wet line',shader('channels')+shader('basalt'),'Albedo Nrm Rough Spec',TUV='UV',P='World',WeatherTime='Time',WetContact='T_FootingWater',Basalt=stem,BasaltN=stem+'N',Breakup='T_Patch',Swash='T_Swash',Rinse='S:1',Channels='T_Channels',Crossflow='S:1'),instance=True,nanite=True)
        for f in sorted(lib.d.glob(f'SM_{label}[0-9]*.bin')):
            lib.mesh(f.stem,master,not veg,not veg)

if __name__=='__main__':
    import sys
    d=Path(sys.argv[1]);build(d/'compiled',d/'source')
