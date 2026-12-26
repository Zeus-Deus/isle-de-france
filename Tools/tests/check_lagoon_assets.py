"""Check focused or joined expedition art. --shaders compiles expressions only.
--plate PATH writes side and oblique CPU projections for silhouette review.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load


def warped(v,jack,stroke,effort):
    s,tag = v[:,12:14].astype(float).T
    tag -= jack*10
    beat = 2*np.pi*stroke
    q = np.clip((s-.32)/.68,0,1)
    wave = np.sin(beat-(3.46-.61*jack)*q)
    amp = (.027+.079*effort)*q*q
    fan = np.where((abs(tag)>=1) & (abs(tag)<=2),abs(tag)-1,0.)
    scull = (.016-.008*effort)*fan*np.sin(beat+.86)
    delta = np.column_stack((.19*amp*q*wave*wave,amp*wave+np.sign(tag)*scull,
                             .011*fan*np.cos(beat+.86)))
    return v[:,:3]+delta*(.125,.545)[jack]


def shaders(mat):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from check_cleaner_shaders import VERTEX
    pixel = """
Texture2D Scales, Relief;
SamplerState ScalesSampler, ReliefSampler;
#define Texture2DSample(T,S,C) T.Sample(S,C)
float3 skin(float2 Chart,float3 Tissue,float Film,out float3 Nrm,out float Rough,out float Spec)
{
%s
}
float4 main(float2 st:TEXCOORD0,float4 tint:COLOR0):SV_Target
{
    float3 n;float r,s;
    float3 pigment=skin(st,tint.rgb,tint.a,n,r,s);
    return float4(pigment+n*s,r);
}
"""
    with tempfile.TemporaryDirectory() as work:
        for stage,body,node in zip(('frag','vert'),(pixel,VERTEX),mat['blocks']):
            name = 'lagoon.'+stage+'.hlsl'
            (Path(work)/name).write_text(body % node['code'])
            subprocess.run(['glslangValidator','-D','-V','-S',stage,'-e','main',name,'-o','lagoon.spv'],
                           cwd=work,check=True)
            subprocess.run(['spirv-val','lagoon.spv'],cwd=work,check=True)


def inspect(folder):
    assert (folder/'manifest.json').exists(), 'no importable lagoon fish'
    data = json.loads((folder/'manifest.json').read_text())
    def one(name,group):
        item, = (i for i in data[group] if i['name']==name)
        return item
    mat = one('M_LagoonFish','materials')
    assert mat['kind']=='surface' and mat['double'] and mat['instance'] and not mat['mask']
    paint,motion = mat['blocks']
    assert paint['outputs']==['Albedo','Nrm','Rough','Spec'] and motion['outputs']==['Bend']
    assert motion['inputs']==dict(Rig='UV1', Stroke='S:0', Effort='S:0')
    assert paint['inputs']==dict(Chart='UV',Tissue='Vertex',Film='Alpha',
                                 Scales='T_LagoonFish',Relief='T_LagoonFishN')
    for node in mat['blocks']:
        assert all(k in node['code'] for k in node['inputs']) and 'return ' in node['code']
    assert 'GetLocalToWorld3x3(Parameters)' in motion['code']
    maps = []
    for name,mode in [('T_LagoonFish','color'),('T_LagoonFishN','normal')]:
        tex = one(name,'textures')
        assert tex['mode']==mode
        image = np.array(Image.open(folder/tex['file']))
        assert image.shape==(2048,2048,3) and np.ptp(image)>20
        maps.append(image)
    assert np.max(abs(np.linalg.norm(maps[1]/127.5-1.,axis=2)-1.))<.009
    shapes = []
    for jack,name in enumerate(('SM_Hardyhead','SM_Bluefin')):
        item = one(name,'meshes')
        assert not item['nanite'] and not item['collision'] and item['mat']==mat['name']
        v,t = load(folder/item['file'])
        assert len(t)<(11000 if jack else 4700) and np.isfinite(v).all() and len(np.unique(t))==len(v)
        p,n,tangent = (v[:,i:i+3].astype(float) for i in (0,3,6))
        assert np.allclose(np.linalg.norm(n,axis=1),1) and np.allclose(np.linalg.norm(tangent,axis=1),1)
        assert abs((n*tangent).sum(1)).max()<1.e-4
        assert np.all((v[:,10:12]>0) & (v[:,10:12]<1))
        assert np.all((v[:,14:]>=0) & (v[:,14:]<=1))
        u = v[t,10:12].astype(float)
        assert abs(np.linalg.det(u[:,1:]-u[:,:1])).min()>1.e-11, 'collapsed chart'
        a,b,c = p[t].transpose(1,0,2)
        face = np.cross(b-a,c-a)
        assert np.linalg.norm(face,axis=1).min()>1.e-12
        assert ((face*n[t].mean(axis=1)).sum(1)>0).all(), 'folded fin or winding'
        edges = np.concatenate([t[:,[i,(i+1)%3]] for i in range(3)])
        assert len(np.unique(edges,axis=0))==len(edges)
        graph = coo_matrix((np.ones(len(edges)),edges.T),shape=(len(v),)*2)
        count,part = connected_components(graph,directed=False)
        assert count==11, 'body, two corneas, paired fins, two dorsals, anal and caudal'
        body = part==part[np.argmax(p[:,0])]
        shell = np.sort(edges[body[edges[:,0]]],axis=1)
        assert (np.unique(shell,axis=0,return_counts=True)[1]==2).all()
        length = (.125,.545)[jack]
        x,y,z = p.T/length
        s,tag = v[:,12:14].astype(float).T
        tag = tag-10*jack
        assert np.allclose(s,.5-x,atol=1.e-6) and abs(np.ptp(x)-1.)<.003
        assert (tag[body]==0.).all() and np.ptp(y[body])>.074
        assert (.225<np.ptp(z[body])<.34 if jack else .15<np.ptp(z[body])<.20)
        assert np.ptp(z[tag==5])>(.29 if jack else .15)
        assert np.min(s[(tag==5) & (abs(z)<.012)])<.84 and np.max(s[(tag==5) & (abs(z)<.012)])<.95
        for side in (-1,1):
            eye = (tag==4)&(side*y>0)
            assert .04<np.ptp(x[eye])<.10 and v[eye,17].min()<.15
            assert np.count_nonzero(tag*side==2)>=12
        print(name,len(v),'vertices',len(t),'triangles',count,'islands',np.round(np.ptp(p,axis=0)*1000,2),'mm')
        for phase in np.arange(24)/24.:
            for effort in (0.,.6,1.):
                bent = warped(v,jack,phase,effort)
                assert np.linalg.norm(bent-p,axis=1).max()<.11*length
                assert np.linalg.norm(bent-p,axis=1)[tag==4].max()==0.
                a,b,c = bent[t].transpose(1,0,2)
                assert (np.cross(b-a,c-a)*face).sum(1).min()>0., 'stroke inverts tissue'
        shapes.append((v,t))
    return shapes,maps,mat


def plate(path,shapes,maps):
    # Orthographic CPU z-buffer with a single soft key. This shows shape,
    # UV placement and one stroke, not engine colour, optics or lighting.
    canvas = np.zeros((1450,1720,3),'u1')
    canvas[:] = [27,54,60]
    depth = np.full(canvas.shape[:2],-np.inf)
    for jack,(v,t) in enumerate(shapes):
        for oblique in (False,True):
            tilt = 1.12 if oblique else 0.
            c,s = np.cos(tilt),np.sin(tilt)
            view = np.array([[1.,0,0],[0.,s,-c],[0.,c,s]])
            zoom = (1450 if jack else 1090)/(.545 if jack else .125)
            p = warped(v,jack,.17 if oblique else .45,.82 if oblique else 0.)
            q = p@view.T*zoom+[860,((144,360),(755,1185))[jack][oblique],0]
            for tri in t:
                pts = q[tri]
                x0,y0 = np.floor(pts[:,:2].min(0)).astype(int)
                x1,y1 = np.ceil(pts[:,:2].max(0)).astype(int)
                assert x0>=0 and y0>=0 and x1<canvas.shape[1] and y1<canvas.shape[0]
                y,x = np.mgrid[y0:y1+1,x0:x1+1]
                a,b,d = pts[:,:2]
                dx,dy = b-a
                ex,ey = d-a
                det = dx*ey-dy*ex
                if abs(det)<1.e-9:
                    continue
                u = ((x-a[0])*ey-(y-a[1])*ex)/det
                w = ((y-a[1])*dx-(x-a[0])*dy)/det
                inside = (u>=0)&(w>=0)&(u+w<=1.)
                if not inside.any():
                    continue
                bary = np.column_stack(((1.-u-w)[inside],u[inside],w[inside]))
                x,y = x[inside],y[inside]
                z = bary@pts[:,2]
                near = z>depth[y,x]
                if not near.any():
                    continue
                x,y = x[near],y[near]
                depth[y,x] = z[near]
                data = bary[near]@v[tri]
                normal = data[:,3:6]@view.T
                light = .51+.62*abs(normal@[.25,-.6,.76])
                ix,iy = (data[:,10:12]*2048).astype(int).T
                rgb = maps[0][iy,ix]*(data[:,14:17]*light[:,None])**.455
                canvas[y,x] = np.clip(rgb,0,255).astype('u1')
    Image.fromarray(canvas).save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--shaders',action='store_true')
    parser.add_argument('--plate',type=Path)
    args = parser.parse_args()
    shapes,maps,mat = inspect(args.folder)
    if args.shaders:
        shaders(mat)
    if args.plate:
        plate(args.plate,shapes,maps)


if __name__=='__main__':
    main()
