"""Leeward patches of woodland continuous with the three-dimensional sand spit.
Fictional shore, art-directed openings on the flats. Not for navigation.
"""
from pathlib import Path
import sys,json
import numpy as np
from sounding import west,point_z,smooth
from pack import layout


def plant(out,bed,forest):
    out.mkdir(exist_ok=False,parents=True)
    native=json.loads((forest/'placement.json').read_text());g={}
    r=np.random.default_rng(90755)
    def grow(key,rows):
        g[key]=dict(mesh=key,folder='Headland',poses=np.round(rows,5).tolist(),cull=234000,shadow=True,trace=False,collision=False)
    # The low points have a clear outer margin. Thin the crown locally for
    # the storm-cut gaps between old, parallel ridges of the beach.
    x,y=r.uniform([193.,-395.],[1277.,89.],(5450,2)).T;d=y-west(x)
    lane=.5*np.cos(.036*x+.033*y)+.27*np.cos(.071*x-.068*y)+.23*np.sin(.137*y+.067*x)
    thicket=(d>21.+13.*lane)&(r.random(len(x))<.827+.34*lane)
    base=point_z(x,d)-8.*smooth(58.,155.,y)
    xx,yy,z,m=[q[thicket]for q in (x,y,base,lane)]
    a=r.uniform(.76,1.56,len(xx))*(1.+.23*m)
    h=r.uniform(.68,1.143,len(z))*a
    rows=np.column_stack([100.*xx,100.*yy,100.*(z-.45*h),r.uniform(-179,179,len(z)),r.uniform(-7.,7.,len(z)),r.uniform(-6.,6.,len(z)),a,a*r.uniform(.94,1.41,len(z)),h])
    species=r.integers(0,4,len(rows))
    for i in range(4):grow('SM_Islet%d'%i,rows[species==i])
    x=r.uniform(210.,1201.,465);dist=r.uniform(13.,47.,len(x))+3.4*np.sin(.028*x)
    y=west(x)+dist;z=point_z(x,dist)-8.*smooth(58.,155.,y)
    keep=(y<65.)&(r.random(len(x))<.66+.36*np.cos(.052*x))
    a=r.uniform(.62,1.34,len(z))
    rows=np.column_stack([100.*x,100.*y,100.*(z-.34*a),r.uniform(-175.,171.,len(z)),r.uniform(-13.,-2.,len(z)),r.uniform(-8.,8.,len(z)),a,a,a])[keep]
    for suffix in ['Bark','Leaf']:grow('SM_FilaoFar'+suffix,rows)
    native['stands'].extend(g.values());(out/'placement.json').write_text(json.dumps(native,separators=(',',':')))
    layout(out,bed,[out])

if __name__=='__main__':plant(*map(Path,sys.argv[1:]))
