"""Check actual Editor packages produced by a manifest, without trusting the author log."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);q=Path(__file__).resolve().parents[2]/'Content/LeMorne'
a=json.loads((p/'manifest.json').read_text());targets={k:[q/k.capitalize()/(s['name']+'.uasset') for s in v] for k,v in a.items()}
if a.get('figures'):targets['rigs']=[q/'Figures'/(s['rig']+'.uasset')for s in a['figures']]
for k,v in targets.items():
    for f in v:
        assert f.is_file() and f.stat().st_size>1000,f
        with f.open('rb') as raw:assert raw.read(4)==b'\xc1\x83*\x9e',f
    print(len(v),k,'verified native package files')
assert (q/'WestShore.umap').stat().st_size>50000
