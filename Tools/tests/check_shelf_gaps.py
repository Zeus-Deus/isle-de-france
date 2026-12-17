"""Break the outer line with uneven rock head depth and persistent channels.
Gaps in the hard reef are world features. A veil across the horizon or an
offset calculated from the spectator screen is not a substitute for open water.
"""
from pathlib import Path
import sys,json,numpy as np
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in plan['materials']}
for b in (*mats['M_IndianOcean']['blocks'],mats['M_Calcite']['blocks'][0]):
    c=b['code']; assert 'reefNotch' in c and 'lipEnergy' in c,'all water at the same shelf depth'
    pre=c[c.index('float reefInterval'):c.index('float heave')]; assert 'Observer' not in pre and 'Camera' not in pre and 'Screen' not in pre
    assert 'xy.x' in pre and 'Clock' in pre and 'front' in pre
    assert 'lipEnergy' in c[c.index('float heave'):c.index('float waveZ')]
assert 'lipEnergy' in mats['M_IndianOcean']['blocks'][0]['code'].split('float surf =')[1]
print('Same submerged gaps for vertical motion and air entrainment')
