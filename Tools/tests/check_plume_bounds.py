"""Bound every local rotation in the flight shader, plus a real frustum-edge case."""
from pathlib import Path
import argparse,json,re
import numpy as np

project=Path(__file__).resolve().parents[2]


def box(points):
    # The authoring pass expands local bounds, before UE transforms the box.
    source=(project/'Source/MorneWorkshop/ShoreWorkshop.cpp').read_text()
    author=source.split('UShoreWorkshop::BuildMesh(')[1].split('Mesh->PostEditChange()')[0]
    bird=re.search(r'if\s*\(Name==TEXT\("SM_Tropicbird"\)\)\s*\{([^}]+)\}',author)
    def extension(side):
        if not bird:return np.zeros(3)
        arg=re.search('Set'+side+r'BoundsExtension\(FVector\(([^)]+)\)\)',bird[1])
        return np.array([float(i) for i in arg[1].split(',')])
    return points.min(0)-extension('Negative'),points.max(0)+extension('Positive')


def verify(v,low,high):
    runtime=(project/'Source/Morne/TropicLife.cpp').read_text()
    scale=float(re.search(r'Bird->SetBoundsScale\(([0-9.]+)f\)',runtime)[1])
    assert 1. <= scale < 1.5, 'do not inflate the entire wingspan for vertical clearance'
    p=v[:,:3].astype(float)*100.
    side=np.sign(v[:,13]); tag=abs(v[:,13]); reach=v[:,12]
    wings=np.isin(tag,[5,6,9]);tail=np.isin(tag,[7,8])
    assert set(tag)==set(range(1,10)) and np.all(side[wings]*p[wings,1]>0.)
    pivot=np.zeros_like(p)
    pivot[tag<=3]=[7.5,0.,2.];pivot[tail]=[-12.,0.,1.]
    pivot[wings]=[.6,3.8,1.3];pivot[:,1]*=side
    hinge=pivot.copy();hinge[wings]=[4.,22.,2.1];hinge[wings,1]*=side[wings]
    # Measured low flight, 60 Hz. A plane between the rest box and the
    # raised wing used to clip the tip even with the whole mesh scaled up.
    roll,pitch=.02611070,-.02121951
    row=np.array([np.sin(pitch),-np.sin(roll)*np.cos(pitch),np.cos(roll)*np.cos(pitch)])*1.00527887
    q=p[wings]-hinge[wings];hand=np.clip((reach[wings]-18.)/8.,0.,1.);hand=hand*hand*(3.-2.*hand)
    def rotate(i,j,a):
        c=np.cos(a);s=np.sin(a);q[:,i],q[:,j]=q[:,i]*c-q[:,j]*s,q[:,j]*c+q[:,i]*s
    rotate(0,2,hand*-.10370268);rotate(0,1,side[wings]*hand*.10370268*.77)
    rotate(1,2,-side[wings]*hand*.25023513);q+=hinge[wings]-pivot[wings]
    rotate(1,2,side[wings]*.73465184+.042*roll);q+=pivot[wings]
    ceiling=(high+low)@row*.5+scale*((high-low)@abs(row))*.5
    tip=(q@row).max();assert 23.<tip<25.
    assert tip<ceiling, f'wing at {tip:.2f} cm above world box ceiling {ceiling:.2f} cm'
    # Orthogonal twists preserve lengths. The sum of both segments bounds
    # each point about its own pivot regardless of phase, roll or blend.
    radius=np.linalg.norm(p-hinge,axis=1)+np.linalg.norm(hinge-pivot,axis=1)
    margin=np.minimum((pivot-radius[:,None]).min(0)-low,high-(pivot+radius[:,None]).max(0))
    assert (margin>.1).all(),('insufficient local clearance (cm)',margin)
    assert ((high-low)<[110.,101.,96.]).all(), 'keep culling tight'
    print(len(v),'vertices, minimum clearance (cm)',np.round(margin,3),'flight tip/ceiling',round(tip,2),round(ceiling,2))


def check(root,reopened):
    mesh,=[m for m in json.loads((root/'manifest.json').read_text())['meshes'] if m['name']=='SM_Tropicbird']
    file=root/mesh['file'];count=int.from_bytes(file.read_bytes()[4:8],'little')
    v=np.memmap(file,'<f4',mode='r',offset=16,shape=(count,18))
    low,high=box(v[:,:3].astype(float)*100.)
    if reopened:
        info=json.loads((root/'package-scan.json').read_text())['meshes'][mesh['name']]
        native=np.array(info['flight_bounds_cm']).reshape(2,3)
        assert np.allclose(native,[low,high],atol=.01,rtol=0.),native
        low,high=native
    verify(v,low,high)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('library',type=Path);cli.add_argument('--reopened',action='store_true')
    args=cli.parse_args();check(args.library,args.reopened)
