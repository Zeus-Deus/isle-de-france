"""The bare forearm, thenar pad and digits need a single, outward skin.
A separate thumb tube can look good in shadow and still leave a crescent
on the lit side. Test surface topology, size, taper and nail contact.
"""
from pathlib import Path
import sys,numpy as np,trimesh
from scipy.spatial import cKDTree
p=Path(sys.argv[1]);f=p/'SM_ShadowArm.bin';_,n,t,_=map(int,np.fromfile(f,'<u4',4));v=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18));tris=np.memmap(f,'<u4',mode='r',offset=16+n*72,shape=(t,3))
id=np.rint(v[:,12]);surf=tris[id[tris[:,0]]==5];arm=trimesh.Trimesh(vertices=v[:,:3].astype(float)*1000,faces=surf,process=False);arm.remove_unreferenced_vertices();print('Skin bodies, closed, orientation, Euler:',arm.body_count,arm.is_watertight,arm.is_winding_consistent,arm.euler_number)
assert arm.is_watertight and arm.body_count==1 and arm.is_winding_consistent and arm.euler_number==2,'thumb seam or disconnected finger roots'
print('Skin volume cc / area cm²',round(arm.volume/1000.,2),round(arm.area/100.,2));assert 392.<arm.volume/1000.<1200. and 520.<arm.area/100.<1340. and arm.is_volume
pt=arm.vertices;tree=cKDTree(pt);nails=v[id==6,:3].astype(float)*1000;dist=tree.query(nails)[0];print('Dist to sampled skin at nails mm',np.percentile(dist,[10,50,95,100]).round(4));assert np.percentile(dist,95)<2.7 and dist.max()<4.,'floating nails'
# At the tips only four disconnected finger surfaces should remain.
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
keep=pt[:,2]<-650;edges=arm.edges;edges=edges[keep[edges].all(1)];g=coo_matrix((np.ones(len(edges)),edges.T),shape=(len(pt),len(pt))).tocsr();num,label=connected_components(g[keep][:,keep],directed=False)
sets=[pt[keep][label==i]for i in range(num)];print('Independent digit ends',sorted((len(i),i[:,2].min().round(1))for i in sets));assert num==4 and min(map(len,sets))>70 and np.ptp([q[:,2].min() for q in sets])>16.,'mitten'
assert np.ptp(v[id==5,14])>.132 and np.ptp(v[id==5,17])>.054,'wax skin'
print('Continuous thumb web and four distinct free fingers; appearance requires a new capture.')
