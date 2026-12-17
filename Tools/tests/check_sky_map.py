"""The active capture must follow the actual map setting on a cold reopen,
not just the C++ camera initialisation on one successful recording.
"""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);m=json.loads((p/'reopen.json').read_text());print('Saved sky method and resolution',m.get('live_sky'),m.get('cube_resolution'))
assert m.get('live_sky') is True and m.get('cube_resolution')==512 and m['sun_function']=='M_Cumulus','one-shot or unverified sky in saved map'
