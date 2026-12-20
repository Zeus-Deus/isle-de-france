"""A new face on the old fixed rail, made in its own local frame.

+X along the timber, +Z out to sea, metres. Local zero is the broad contact
plane; the weather cheeks fold round old mortises, leaving a hollow behind.
"""
from pathlib import Path
import sys
import numpy as np
from assets import Assets
from hardware import Kit
import belay,ornata


def rail(lib):
    k=Kit();rng=np.random.default_rng(5153)
    wood=('826e52',.83,.0,2.);heart=('44362c',.85,0.,2.)
    # The grain runs across the face. Keep the centre board dead flat for
    # the pads. Use the same wood, spun zinc and salt wear as the field gate.
    k.box((0.,0.,-.020),(.993,.207,.04),.0042,wood,N=4)
    for p,t,uv,aux,c in k.parts:
        uv[:]=np.stack((p[:,1]/.48,p[:,0]/1.28),-1)+[.179,.482]
        shelter=np.clip((abs(p[:,0])-.27)*16,0,1)
        lip=np.clip((abs(p[:,1])-.095)*110,0,1)
        c[:,:3]*=(1.-.33*shelter+.13*lip)[:,None]
    for side in (-1,1):
        x=side*.391
        # Open to the timber at the inner ends, visibly crimped over the
        # far corners. The brighter joint on the left has been patched.
        patina=('635440',.62,.49,.59) if side>0 else ('4a564d',.56,.61,.41)
        k.box((x,0.,.024),(.202,.208,.006),.002,patina)
        k.box((.49*side,0.,-.006),(.008,.209,.061),.0024,belay.IRON)
        for top in [-1,1]:
            v=top*.0992
            k.box((x,v,-.003),(.197,.007,.055),.002,patina)
            k.box((x,v,.025),(.207,.012,.007),.0023,belay.IRON,N=3)
            # Flattened ends retain thin daylight at the opening.
            k.box((side*.294,v*.49,.026),(.008,.102,.008),.002,patina,N=3)
            for i in range(3):
                u=x+side*(i-1)*.075
                belay.fastener(k,(u,.076*top,.028),belay.Z,.0066,old=side>0 or i==1)
        # Two pressed beads on the worn sheet, interrupted by the join.
        for i in range(3):
            y=(i-1)*.043
            k.box((x+side*.014,y,.027),(.135,.006,.0038),.0014,patina,N=3)
    # A broken chamfer and the narrow remnants of the old ochre stripe on
    # the underside. Keep splinters out of the walk and the turn pockets.
    for i in range(21):
        x=-.267+i*.0263
        if i in (0,2,7,10,14,15,16):continue
        k.box((x,.098,.00035),(rng.uniform(.009,.025),rng.uniform(.0028,.006),.0012),
              .0004,belay.AMBER if i%3 else heart,N=2)
    k.write(lib,'SM_WarmRail',belay.TIMBER)


def ant(lib):
    k=Kit();case=('483127',.35,.04,.48);foot=('723d29',.61,0.,.41)
    # Three tapered shells and the node of the waist. The small animal is
    # deliberately a silhouette at normal standing distance, not a marker.
    for x,z,w,h in [(-.0021,.00141,.00169,.00103),(-.00037,.0014,.00047,.00041),
                    (.00052,.00139,.00088,.00076),(.00196,.00136,.00088,.00085)]:
        profile=[(w*t,h*r)for t,r in [(-1.,.04),(-.84,.48),(-.45,.89),(.18,1.),(.74,.67),(1.,.04)]]
        k.lathe([x,0.,z],belay.X,profile,case if x<0 or x>.001 else foot,seg=9)
    for s in (-1.,1.):
        for i in range(3):
            x=.00062+.000315*(i-1);dx=(i-1)*.00168
            heel=(x+dx*.87,s*.00202,.000125)
            k.cord([(x,0.,.00138),(x+dx*.33,s*.00145,.00187),heel],.000068,foot,n=5,s=4)
            k.shaft(heel,(x+dx,s*.0024,.000065),.000068,foot,n=5)
        k.cord([(.00224,s*.00041,.0018),(.00296,s*.00108,.00219),
                (.00417,s*.00137,.00161)],.000045,foot,n=5,s=4)
    k.write(lib,'SM_RailAnt',belay.TIMBER)


def build(lib):
    ornata.build(lib);rail(lib);ant(lib)


if __name__=='__main__':
    if len(sys.argv) not in (2,3):raise SystemExit('usage: warmrail.py OUTPUT [EXISTING_MANIFEST_DIR]')
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=len(sys.argv)==3)
    library=Assets(out)
    if len(sys.argv)==3:
        library.join(Path(sys.argv[2]))
        if belay.TIMBER not in library.materials:belay.grain(library)
    build(library);library.commit()
