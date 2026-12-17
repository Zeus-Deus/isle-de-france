"""A regression for old footprints, a less regular sand micro-height and proxy matching."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
import terrain as s,geology
x,y=np.meshgrid(np.linspace(-4.3,4,832),np.linspace(3.2,8.2,500));a=geology.dune(x,y)
assert a.min()<-.0016 and a.max()>.0016 and a.std()>.0007
ps=np.abs(np.fft.rfft2(a))**2; peaks=np.sort(ps.flatten())[-10:].sum()/ps.sum()
print('Ten strongest terrain harmonics',peaks);assert peaks<.16,peaks
assert np.percentile(abs(np.diff(a,axis=1)),99)<.0027
assert abs(a).max()<.014
print('Irregular low relief, bounded. Verify with check_sand on the 1080p down frame.')
