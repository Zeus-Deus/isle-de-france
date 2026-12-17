"""A compact, high-resolution collision-only twin for the walkable portion of the berm."""
from pathlib import Path
import sys
import mesh,terrain,geology
import numpy as np


def build(d):
    p,t,uv,aux=terrain.shore_mesh(np.linspace(-57,57,1521),np.linspace(-12,25,495),False,tracks=False)
    p[:,2]+=geology.dune(p[:,0],p[:,1])*terrain.smooth(.6,3,aux[:,0])*(1-terrain.smooth(7,13,aux[:,0]))
    import collars
    collars.redistribute(d,p)
    print('Contact',mesh.encode(Path(d)/'SM_Contact.bin',p,t,uv=uv,uv1=aux))

if __name__=='__main__':build(sys.argv[1])
