"""Locate the UV breaks of a tree collar and store feathered repair weights.
The original surface, its paint, the index buffer and the intact cylindrical
islands stay untouched. Coordinates in metres, not asset-relative percent.
"""
from pathlib import Path
import sys,numpy as np
from scipy.spatial import cKDTree
import mesh


def smooth(x):
    v=np.clip(x,0.,1.);return v*v*(3.-2.*v)


def seam_field(p,t,uv):
    v,first,inv=np.unique(p,axis=0,return_index=True,return_inverse=True)
    inv=inv.ravel();delta=uv-uv[first[inv]]
    # Integer UV wraps are not real breaks in the bark. Other duplicated
    # corners need to evaluate the same grain irrespective of island ID.
    exposed=(abs(delta-np.round(delta)).max(axis=1)>.001)
    junction=np.unique(inv[exposed]);assert len(junction)>0
    dist=cKDTree(v[junction]).query(v,distance_upper_bound=.132)[0]
    collar=1.-smooth((dist-.009)/.106)
    # Detect stretching by triangle area in both parameter space and metres.
    sides=np.diff(p[t],axis=1);model_area=np.linalg.norm(np.cross(sides[:,0],sides[:,1]),axis=1)
    island_area=abs(np.linalg.det(np.diff(uv[t],axis=1)))
    stretch=1.-smooth((island_area/np.maximum(model_area,1.e-10)-.27)/.54)
    # Area-weighted average across a *welded* one-ring, not across UV wedges.
    ids=inv[t.ravel()];weights=np.repeat(model_area,3)
    density=np.bincount(ids,weights=weights*np.repeat(stretch,3),minlength=len(v))/np.maximum(np.bincount(ids,weights=weights,minlength=len(v)),1.e-12)
    return np.column_stack((collar,density))[inv].astype('f')


def convert(src,target):
    with np.load(src,allow_pickle=False)as data:
        args={k:data[k]for k in ('p','t','uv','n','c')}
    args['uv1']=seam_field(args['p'],args['t'],args['uv'])
    return mesh.encode(target,**args)


if __name__=='__main__':
    origin,out=map(Path,sys.argv[1:]);
    for tag in 'ABCD':
        name='SM_Filao'+tag+'Bark';print(name,convert(origin/(name+'.npz'),out/(name+'.bin')))
