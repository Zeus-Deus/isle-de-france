"""Measure bites on the actual mesh. Supply the output of check_rail_strike --samples.
All dimensions here are mm. This exercises the geometry behind the two small
moving actors, not Unreal material compilation or an end-user view.
"""
from pathlib import Path
import sys,json
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load


def turn(p,a,b,angle):
    out=p.copy()
    u,v=p[:,a],p[:,b]
    out[:,a]=u*np.cos(angle)-v*np.sin(angle)
    out[:,b]=u*np.sin(angle)+v*np.cos(angle)
    return out


def head(v,lookout,snap,breath):
    # The trunk's head weights interpolate into the neck. Use exact exported
    # weights and both articulations, in order, not a radius around the root.
    p=v[:,:3].astype(float)*1000
    drive=v[:,12].astype(float)
    pitch=.241*snap*drive
    yaw=.255*lookout*drive
    hinge=[11.9,0.,6.];pivot=[15.,0.,0.]
    q=turn(p-hinge,2,0,pitch)+hinge
    q=turn(q-pivot,0,1,yaw)+pivot
    q[:,2]+=(1-snap)*drive*(p[:,0]-15.)*(.029*abs(lookout)+.007*np.sin(breath+.35))
    return q


def inspect(folder,source):
    mesh,t=load(folder/'SM_Ornata.bin');prey,_=load(folder/'SM_RailAnt.bin')
    graph=next(a for a in json.loads((folder/'manifest.json').read_text())['materials'] if a['name']=='M_Ornata')
    bend=graph['blocks'][1]['code']
    assert all(s in bend for s in ('.241','.255','11.9','Strike','15.')), 'no matching muzzle articulation'
    muzzle=mesh[(mesh[:,13]==0)&(mesh[:,0]>.026)]
    ant=prey[:,:3].astype(float)*1000
    assert len(muzzle)>500 and len(ant)>400
    # Check the complete rig at the largest deflections. The change to the
    # head must not invert the thin folds at the lips, eyes or ear.
    select=(mesh[:,13]<1.5)&(mesh[:,0]>.010)
    ids=t[select[t].all(1)]
    inv=np.cumsum(select)-1
    part=mesh[select];base=part[:,:3].astype(float)*1000
    normals=part[:,3:6].astype(float)
    low=np.inf;reach=0.
    for k in np.linspace(0.,1.,9):
        for look in (-1.,0.,1.):
            q=head(part,look,k,0.)
            low=min(low,q[:,2].min());reach=max(reach,np.linalg.norm(q-base,axis=1).max())
            n=turn(turn(normals,2,0,.241*k*part[:,12]),0,1,.255*look*part[:,12])
            a,b,c=q[inv[ids]].transpose(1,0,2)
            assert (np.sum(np.cross(b-a,c-a)*n[inv[ids]].mean(1),axis=1)>0).all(), 'folded cheek'
    assert low>.25 and reach<6.5,(low,reach)
    hits=[];lost=[];raised=[]
    for row in source.read_text().splitlines():
        if not row.startswith('bite '):continue
        caught,x,y,body,look,breath,ax,ay,sign=map(float,row.split()[1:])
        course=np.arctan(.2562*np.cos(ax*.42+.28)+.1746*np.cos(.97*ax))+(np.pi if sign>0 else 0)
        world=turn(ant,0,1,course)+[10*(ax-x),10*(ay-y),0.]
        insect=cKDTree(turn(world,0,1,-body))
        def gap(k):return insect.query(head(muzzle,look,k,breath))[0].min()
        if caught:
            hits.append(gap(1.));raised.append(gap(0.))
        else:lost.append(gap(1.))
    assert len(hits)>=6 and lost and max(hits)<.5 and min(raised)>1.,(hits,raised)
    print('Sampled head envelope %.3f mm, board clearance %.3f mm.'%(reach,low))
    print('%d catches: largest nearest-vertex gap %.3f mm, raised control %.3f mm minimum; %d escapes.'%(len(hits),max(hits),min(raised),len(lost)))


if __name__=='__main__':inspect(Path(sys.argv[1]),Path(sys.argv[2]))
