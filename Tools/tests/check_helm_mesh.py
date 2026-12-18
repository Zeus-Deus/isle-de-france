"""RT proxy policy before and after the workshop interpreted the hand, wrist and linen."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);q=json.loads(p.read_text())
for m in ('SM_HelmHand','SM_RailHand','SM_DepthBody','SM_SailSpent','SM_SailCords'):
    assert len(q[m]['render_triangles'])==2,m
    assert .01<q[m]['switch_size']<.04,m
print('Wrist, grip and spent sail resident proxies read from the reopened packages.')
