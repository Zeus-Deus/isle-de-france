"""With 11 degree sun, fresh steep toe basins become black stripes. Check a softer
worn stamp with asymmetric wall collapse, still above the registration floor."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import old_tracks,footfall
xx,yy=np.mgrid[-.2:.2:.003,-.1:.1:.003]; a=footfall(xx,yy,1)
dr=np.hypot(*np.gradient(a,.003));steep=np.percentile(dr[np.abs(a)>.0005],90)
print('worn step: height range, 90th pct slope',a.min(),a.max(),steep)
assert .009<-a.min()<.015 and steep<.54,'fresh trench walls and deep heel'
assert np.max(a)>.0015 and np.min(a[(xx>.081)&(xx<.145)])<-.0025
b=np.array(list(old_tracks()));assert np.ptp(b[:53,-1])>.39 and b[:53,-1].mean()<.70
print('Shallow imprint retains a distinct toe and rim with variable weathering')
