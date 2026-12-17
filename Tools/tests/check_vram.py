"""A successful final presentation must not depend on allocation retries.
Check the entire process from device initialization, not just the admitted interval.
"""
from pathlib import Path
import sys,json,re
for arg in sys.argv[1:]:
 p=Path(arg);r=(p.parent/(p.name+'.log')).read_text(errors='replace');m=json.loads((p/'take.json').read_text());assert m['engine'].startswith('5.9.') and m['hw_lumen']
 fail=[s[:220]for s in r.splitlines() if re.search(r'Failed to allocate Device Memory|GPU Crashed|Device Removed|VK_ERROR_DEVICE_LOST|GPU timeout|Out of memory on Vulkan|pool over budget|Out of video memory|Fatal error:',s,re.I)]
 assert not fail,(len(fail),fail[:3])
 assert (p.parent/(p.name+'.rc')).read_text().strip()=='0' and 'LogExit: Exiting.' in r
 print(p.name,'no allocation failures from startup to teardown')
