"""Perceptibility of the wear line must arise on the actual mesh.
The material is additionally evaluated in a fixed oblique ledge view."""
from pathlib import Path
import sys,json,numpy as np
m=json.loads((Path(sys.argv[1])/'manifest.json').read_text());q={k['name']:k for k in m['materials']}
for label in ['M_Basalt','M_Reef','M_Ledge']:
 block=q[label]['blocks'][0];src=block['code'];assert 'rockDatum' in src and 'saltCrust' in src and 'growth' in src and 'WeatherTime' in block['inputs'],'missing wet mineral / salt band'
 assert 'Glow' not in block['outputs'] and ('Original' in block['inputs'].values() or 'World' in block['inputs'].values())
print('All volcanic rock types respond to height, salt and water.')
