"""Verify the launch samples the topmost of the actual rendered, indexed beds.
Build this chart from the transfer meshes; never substitute image brightness for depth.
"""
from pathlib import Path
import sys,struct,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p,bed,shelf=map(Path,sys.argv[1:]);assert p.is_file(),'no physical survey to steer by'
raw=p.read_bytes();magic,nx,ny,dx,x0,y0,scale,n=struct.unpack_from('<4sIIffffI',raw)
assert magic==b'SHO2' and nx>1000 and ny>1000 and 0<dx<=.61 and 0<scale<=.005
assert n==nx*ny and len(raw)==32+n*2 and len(raw)<22000000
z=16.-np.frombuffer(raw,'<u2',offset=32).reshape(ny,nx)*scale
assert z.min()<-190. and z.max()<6. and z.max()>.5
from scipy.ndimage import map_coordinates

rng=np.random.default_rng(202642)
# At mooring, across the join, through the channel and well off the shelf.
a,t=load(bed/'SM_Strand.bin');b,u=load(shelf/'SM_OuterBank.bin')
for origin,radius,tolerance in [((45.75,-7.2),4.,.038),((34.,-8.84),4.,.038),((41.,-12.),4.,.038),((4.,-73.),8.,.065),((-365.,-614.),96.,.13),((-445.,-761.),58.,.52),((-451.,-902.),46.,.56),((-480.,-996.),36.,.56)]:
    q=np.array(origin)+rng.uniform(-radius,radius,(2000,2));x,y=q.T
    data=map_coordinates(z,[(y-y0)/dx,(x-x0)/dx],order=1,mode='constant',cval=500.)
    values=[]
    for v,tri in ((a,t),(b,u)):
        keep=(np.abs(v[:,0]-origin[0])<radius+30)&(np.abs(v[:,1]-origin[1])<radius+30)
        f=tri[keep[tri].all(1)]
        if not len(f):continue
        # Ray/triangle in sparse buckets, independent of production baking.
        from scipy.spatial import cKDTree
        corners=v[f,:3].astype('d');xy=corners[:,:,:2];tree=cKDTree(xy.mean(1));jj=tree.query(q,k=min(len(f),220))[1];near=xy[jj]
        e=near[:,:,1]-near[:,:,0];g=near[:,:,2]-near[:,:,0];r=q[:,None,:]-near[:,:,0]
        det=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
        s=det(r,g)/det(e,g);h=det(e,r)/det(e,g);o=corners[jj,:,2];heights=((1-s-h)*o[:,:,0]+s*o[:,:,1]+h*o[:,:,2]);heights[(s<0)|(h<0)|(s+h>1)]=-999.
        # A long needle-shaped cell at the grid join can have many closer
        # centroids. Never score a miss there as a valid hit on the lower bed.
        if origin[1]>-90 and v is a:assert (heights.max(1)>-999.).all(),'shortlist missed a strand triangle'
        values.append(heights.max(1))
    truth=np.maximum.reduce(values);assert truth.min()>-450
    err=np.abs(truth-data);print('Sounding',origin,'depth / p95 p99 max error m',np.round([-np.median(truth),*np.percentile(err,[95,99,100])],4))
    assert np.percentile(err,99)<tolerance and np.max(err)<2.1*tolerance
