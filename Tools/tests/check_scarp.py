"""Measure horizontal massing on saved west-facing basalt. Keep the
source survey footprint, two joined meshes and the summit elevation envelope.
Real shelves must occlude rock below them from the low west; not dark paint."""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1]);ps=[];normals=[]
for k in ['North','South']:
 with np.load(p/f'SM_Brabant{k}.npz') as obj:
  t=obj['t'];v=obj['p'];q=v[t];o=q.mean(1);m=(o[:,0]>-120)&(o[:,0]<445)&(o[:,1]<1000)&(o[:,2]>184)&(o[:,2]<485);g=q[m];n=np.cross(g[:,1]-g[:,0],g[:,2]-g[:,0]);size=np.linalg.norm(n,axis=1);assert size.min()>1e-6
  ps.append(o[m]);normals.append(n/size[:,None])
  assert (np.einsum('ij,ij->i',n,obj['n'][t[m]].mean(1))>0.).all()
v=np.vstack(normals);xyz=np.vstack(ps)
# Undercut, shelf top and lateral faces; distinguish genuine horizontal
# structure from more erosion noise across the ridges.
lip=np.mean(v[:,2]<-.25);top=np.mean((v[:,2]>.69)&(v[:,1]<0));fold=np.mean(v[:,1]>0.)
print('West sample, undercut, bench, reverse, lateral sigma',len(v),np.round([lip,top,fold,v[:,0].std()],4));assert .023<lip<.082 and .171<top<.34 and fold<.19 and .46<v[:,0].std()<.695,'need physical shelves, not just vertical fins'
