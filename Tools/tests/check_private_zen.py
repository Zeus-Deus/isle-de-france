"""A 5.9 workspace should not contend with other projects' Zen servers.
Check the actual runtime-selected store and a complete application life cycle.
This check is separate from the optional non-Zen file-store experiment.
"""
from pathlib import Path
import sys,re
for f in sys.argv[1:]:
    p=Path(f);r=p.read_text(errors='replace')
    bad=[i for i in r.splitlines() if re.search(r'different data directory|Requesting shut down of zenserver process|Unable to reach Local Unreal Zen|Cache put found non-deterministic|NaniteStreaming:.*(DDC request failed|Retrying Nanite)',i)]
    assert not bad,(len(bad),'cache clash/read interruption')
    ports=re.findall(r'LogZenServiceInstance:.*Desired port (\d+) from data path .*\(bDesiredPortFromDataPath\)',r)
    assert ports and len(set(ports))==1 and 8560<=int(ports[0])<=8999,'no isolated workspace DDC'
    assert re.search(r'ZenLocal: Using .*Status: OK!',r) or re.search(r'ZenLocal: Using .+namespace',r),'no healthy Zen read'
    assert 'LogExit: Exiting.' in r and p.with_suffix('.rc').read_text().strip()=='0','no clean shutdown'
    print(p.name,'5.9 store selected by path, no conflicting editor or lost mesh pages')
