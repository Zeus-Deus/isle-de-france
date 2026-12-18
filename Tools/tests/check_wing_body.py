"""Check loaded anatomy throughout the carry and the bank; never extend
bones, drag the cuff through the pack, or put the elbow into the lens."""
from pathlib import Path
import sys,csv,numpy as np
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'wing.csv').open()))
assert any(r['phase']=='free' for r in q)
x=lambda k:np.array([float(r[k])for r in q]);active=(x('pickup')+x('sail'))>0
print('Maximum loaded span cm',x('reach')[active].max());assert 11.<x('reach')[active].min()<=x('reach')[active].max()<59.9,'shoulder-to-wrist stretch'
assert 'cuff_gap' in q[0] and 'head_gap' in q[0],'no moving cuff clearance recorded'
gap=x('cuff_gap')[x('pickup')>0];near=x('head_gap')[active];print('Wrist / arm shaft to bag, shaft to lens cm',np.min(gap),np.min(near))
assert np.min(gap)>.1 and np.min(near)>11.
