"""Reject partially recovered/corrupt mesh caches independently of shader
status or an otherwise clean recording. A complete isolated DDC run must use
a file store, not a local Zen connection sharing the realm's lifetime.
"""
from pathlib import Path
import sys,re
for path in sys.argv[1:]:
 p=Path(path);s=p.read_text(errors='replace');bad=[v for v in s.splitlines() if re.search('NaniteStreaming:.*(DDC request failed|Retrying Nanite)|Cache put found non-deterministic|Unable to reach Local Unreal Zen',v)]
 assert not bad,(len(bad),'cache missing/changed during execution')
 labels=[v.split('LogDerivedDataCache:')[-1] for v in s.splitlines() if 'LogDerivedDataCache:' in v and ('Using Local data cache' in v or 'Local: Using data cache' in v or 'Local: Performance' in v or 'Using cache store' in v)]
 assert not any('LogDerivedDataCache:' in l and 'ZenLocal: Using' in l for l in s.splitlines()),'still using a shared Zen endpoint'
 assert 'LocalDataCachePath=' in s and labels,'not a filesystem cache'
 assert 'LogExit: Exiting.' in s and (p.parent/(p.stem+'.rc')).read_text().strip()=='0','no exit evidence'
 print(p.name,'readable file DDC, no Nanite retries or changed cache records, clean exit')
