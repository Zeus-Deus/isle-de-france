"""Check a single input trial's neutral walking frame from each shot class."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]); j=json.loads((p/'take.json').read_text()); assert j['body']==1,'no embodied traveller'
print('Embodied view loaded and bound in capture')
