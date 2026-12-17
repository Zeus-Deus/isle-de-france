"""The worn tread target is a real shape with lips and toe beds. Preserve exact
cast poses regardless of the weathered height/normal fields."""
from pathlib import Path
import sys,numpy as np,json,csv
r1,r2=[list(csv.DictReader((Path(n)/'route.csv').open())) for n in sys.argv[1:]]
assert r1 and r2
for x in ('x','y','eyex','eyey','eyez','yaw','pitch','roll','world','sun'):
    assert r1[0][x]==r2[0][x],(x,r1[0][x],r2[0][x])
print('First render: matched fixed camera, sun and game time')
