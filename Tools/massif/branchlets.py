"""Nanite canopy detail. Keep the compact DEM scaffold independently rebuildable.

The first mesh follows actual rooted stand areas. On the native version generate
asymmetric growth from the sloping facets, with warm tips above dark interiors.
The 1 m scale edges break up the tree line when seen from the beach, ~700 m away.
"""
from pathlib import Path
import sys, shutil
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from generate import ATLAS_SIZE, noise, ramp, unit, write_mesh


def refine(cache):
    out=cache/'out'
    mesh=out/'SM_BrabantCanopy.npz'
    base=cache/'canopy-scaffold.npz'
    with np.load(mesh,allow_pickle=False) as q:
        if len(q['t'])==435000: shutil.copyfile(mesh,base)
    with np.load(base,allow_pickle=False) as q:
        p,t,n,c,uv=(q[k].copy() for k in ('p','t','n','c','uv'))
    assert len(t)==435000
    r=np.random.default_rng(74618)
    crowns=t.reshape(-1,60);count=len(crowns)
    roots=p[crowns];center=roots.mean(axis=1);x,y,z=center.T
    extent=.5*np.ptp(roots,axis=1)
    # The source mesh has UV splits. Map each split vertex back to its own bush.
    parent=np.zeros(len(p),dtype=np.int32)
    parent[t.ravel()]=np.repeat(np.arange(count),60)
    size=extent.mean(1)
    terrace=ramp(-1.05,1.3,noise(x,y,37,29,623)+.4*noise(x,y,13,16,167))
    ripeness=ramp(-1.2,1.75,noise(x,y,17,30,108)+r.normal(0,.42,count))
    # Below the exposed slopes, neighbouring crowns close over the gaps.
    # Vary clump width across a stand, not per leaf. Retain the projected
    # centre of every surveyed lobe and keep the high scree sparse.
    apron=ramp(206.,87.,z)*ramp(1195.,748.,y)
    span=ramp(1.7,5.3,size)
    scale=.98-.31*span
    width=apron*(.13+.87*span)*(.193+.35*terrace+.074*ripeness)
    shelter=.5+.5*np.cos(.067*x+.039*y+1.57*ripeness)
    shape=np.stack([scale+width,scale+width*(.63+.32*shelter),
                    np.minimum(.995,scale+apron*span*(.155+.172*ripeness))],axis=1)
    p=center[parent]+(p-center[parent])*shape[parent]
    n=unit(n/shape[parent])
    bark=c[crowns,:3].mean(axis=1)
    c[:,:3]*=np.array([.56,.702,.92])*(.79+.31*terrace[parent,None])
    distance=np.hypot(x,y)
    density=(.83+.34*terrace)*(.47+.53*ramp(1480,665,distance))
    multiplicity=np.clip(np.floor((2.2+1.23*np.minimum(4,size))*density+r.random(count)),1,7).astype(int)
    host=np.repeat(np.arange(count),multiplicity);number=len(host)
    # Root each branchlet on a particular barycentric site on its parent. Favour
    # the top-facing and windward sides, but don't leave a uniform lower skirt.
    facets=t.reshape(count,20,3)
    candidates=r.integers(0,20,(number,4));choices=facets[host[:,None],candidates]
    dirs=n[choices].mean(axis=2)
    rank=dirs[:,:,2]*.94-dirs[:,:,1]*.83+r.normal(0,.39,(number,4))
    face=choices[np.arange(number),np.argmax(rank,axis=1)]
    weights=r.dirichlet([1.13,1.24,1.03],number)
    site=np.einsum('ij,ijk->ik',weights,p[face])
    outward=unit(site-center[host]);sprawl=r.beta(1.24,1.64,number)
    rad=np.clip(size[host]*(.196+.287*sprawl)*(.97+.43*width[host]),.26,2.38)
    axes=rad[:,None]*r.uniform(.64,1.3,(number,3))
    emergent=r.random(number)<(.05+.13*terrace[host])
    axes[:,2]*=.48+.60*r.random(number)
    axes[emergent,2]*=1.69;axes[emergent,:2]*=.75
    phi=(1+np.sqrt(5))*.5
    octet=unit(np.array([np.roll([a,b*phi,0],j) for j in range(3) for a in (-1,1) for b in (-1,1)]))
    tri=ConvexHull(octet).simplices.copy();a,b,h=octet[tri].transpose(1,0,2)
    rev=np.einsum('ij,ij->i',np.cross(b-a,h-a),a)<0;tri[rev]=tri[rev,::-1]
    mat=Rotation.random(number,random_state=r).as_matrix()
    tips=(octet@mat)*r.uniform(.69,1.29,(number,12,1))
    orient=unit(tips/axes[:,None,:]);local=tips*axes[:,None,:]
    # Asymmetric wind raking at crown tips. Shear the texture basis the same way.
    local[:,:,1]-=.17*local[:,:,2]; orient[:,:,2]+=.17*orient[:,:,1];orient=unit(orient)
    local[:,:,2]=np.maximum(local[:,:,2],-.96*site[:,None,2]+.16)
    v=site[:,None,:]+local
    facing=np.clip(.53+.45*orient[:,:,2]-.16*orient[:,:,1],0,1)
    # Within a crown, nearby sprays share a pigment and value range. The
    # deep occlusion should come from adjacent trees, not a speckled tint.
    shade=(.718+.498*facing)*r.uniform(.814,1.218,(number,12))
    new=np.empty((number,12,4));hue=ripeness[host,None]
    pigments=bark[host]*(np.array([.55,.74,1.07])+hue*np.array([.42,.25,-.22]))
    new[:,:,:3]=np.clip(pigments[:,None,:]*shade[:,:,None],.003,.79)
    new[:,:,3]=r.uniform(.79,.95,(number,12))
    tex=np.stack([r.uniform(.018,.09,number)[:,None]+local[:,:,0]/ATLAS_SIZE,
        r.uniform(.025,.975,number)[:,None]-(.71*local[:,:,1]+local[:,:,2])/ATLAS_SIZE],axis=2)
    def stack(a,b):return np.vstack([a,b.reshape(-1,a.shape[-1])])
    write_mesh(out,'SM_BrabantCanopy',stack(p,v),stack(t,len(p)+tri+12*np.arange(number)[:,None,None]),
               stack(n,orient),stack(c,new),stack(uv,tex))
    print('Clusters:',count,'centres,',number,'new terminal sprays; radius p10,50,90',np.round(np.percentile(rad,[10,50,90]),2))

if __name__=='__main__':refine(Path(sys.argv[1]))
