"""The trail must not be hidden by dunes behind the gate; support field stays intact."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from grove import Field
from traverse import Thread
from tideline import Ground
f=Field(Path(sys.argv[1]));g=Ground(Path(sys.argv[2]));t=Thread()
i=np.arange(np.searchsorted(t.s,20.),np.searchsorted(t.s,39.))
m=(t.plan[i,None,:]+t.right[i,None,:]*np.linspace(-5.,5.,39)[None,:,None]).reshape(-1,2)
z=f.surface(m)[0];diff=z-g.height(*m.T);k=m[:,1]>26.
print('Soil margin quantiles (cm)',np.round(np.percentile(diff[k]*100,[0,1,25,50,80,99,100]),1))
assert min(diff[k])>.017,'white pocket breaking through the dark approach'
print('Beyond the gate, exposed grains are part of the substrate, not a clash')
