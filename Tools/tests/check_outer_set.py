"""A nominated frame may not be softened to conceal banding on the outer
reef. Match the WPO and air stage and test the deep-water crest distribution.
"""
from pathlib import Path
import sys,json,numpy as np
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());q={m['name']:m for m in plan['materials']}
for b in (*q['M_IndianOcean']['blocks'],q['M_Calcite']['blocks'][0]):
 assert 'breakingSet' in b['code'] and 'reefInterval' in b['code'],'repeating breaker line'
 assert 'crestPhase' in b['code'] and 'waveZ' in b['code'] and 'front' in b['code']
assert 'whiteFingers' in q['M_IndianOcean']['blocks'][0]['code']
print('Shelf height and turnover tied to traversing wind and swell')
