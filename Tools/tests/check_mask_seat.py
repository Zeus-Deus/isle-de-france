"""The glass has to follow both hands, not float halfway between them."""
from pathlib import Path
import sys,csv,numpy as np
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'outfit.csv').open()))
assert 'cheek_l' in q[0],'no measured cheek contact on mask lift'
f=lambda k:np.asarray([float(i[k])for i in q]);t=f('time');d=f('exhaust');h=(t>=.775)&(t<=3.83)
assert np.count_nonzero(h)>111
for key in ('cheek_l','cheek_r'):
    g=f(key);a=h&((t<=2.43)|(t>=3.08));print(key,'carrying',a.sum(),'largest gap cm',g[a].max(),'hardest frame',np.flatnonzero(a)[g[a].argmax()]);assert np.isfinite(g).all() and g[a].min()>=0 and g[a].max()<.16
assert max(np.minimum(f('cheek_l'),f('cheek_r'))[h])<.17,'both hands off the plate during turn'
assert np.max(f('reach')[h])<59.8 and min(f('head')[h])>10.9
print('Continuous two-sided lift, rolling hand support and face seal.')
