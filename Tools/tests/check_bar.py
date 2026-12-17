"""Qualify the selected transient allocation size without conflating BAR1
and VRAM. Check the original log and the value actually read at map load.
"""
from pathlib import Path
import sys,json,re
for tag in sys.argv[1:]:
    p=Path(tag);m=json.loads((p/'take.json').read_text());txt=(p.parent/(p.name+'.log')).read_text(errors='replace');assert m['engine'].startswith('5.9.')
    flags=re.findall(r'5: Flags [^\n]+?- Heap\s+(\d+) - (VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT\|VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT[^\n]+)',txt)
    assert flags and m['hw_lumen'] and m['ray_tracing'] and m['packaged']
    print(p.name,'KB at map load',m['bar_kb'],'hybrid heap',flags[0][0],'frame count',m['frames'])
    assert m['bar_kb']==1024 and 'r.Vulkan.TempBlockSizeKB:1024' in txt,'transient settings still select large blocks'
    assert not re.search('Failed to allocate Device Memory|Out of memory on Vulkan|VK_ERROR|GPU Crashed',txt,re.I),'host-visible device heap allocation failed'
