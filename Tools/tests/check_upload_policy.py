"""With the application-only Linux preference enabled, Unreal must pick a
supported, coherent upload heap without even trying a constrained BAR. Retain
all warnings, exit and real GPU requirements; do not filter or rewrite logs.
"""
from pathlib import Path
import sys, re, subprocess, json
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());q=p.parent
assert m['engine'].startswith('5.9.') and m['hw_lumen'] and m['bar_kb']==1024 and m['ray_tracing'] and m['pending']==0
log=(q/(p.name+'.stdout')).read_text(errors='replace')
marks=re.findall(r'MorneUploads: dedicated=(\d+)KiB eligible=(0x[\da-f]+) coherent=(0x[\da-f]+) small_bar=(0x[\da-f]+) selected=(0x[\da-f]+)',log)
assert marks,'application-local upload policy not used'
for size,eligible,coherent,bar,chosen in marks:
 old,regular,small,new=map(lambda x:int(x,16),(eligible,coherent,bar,chosen))
 assert int(size)==1024 and old & small and new & regular and not (new & small) and new==old & ~small
bindings=re.findall(r'MorneUploads: bound coherent type=(\d+)',log)
assert len(bindings)==len(marks), 'mismatch between selected upload buffers and confirmed bindings'
assert all((1<<int(i)) & int(marks[0][2],16) for i in bindings), 'not using the reported coherent type'
assert 'MorneUploads: invalid backing' not in log
print('Selected supported system-coherent upload memory on',len(marks),'requests. No change to device buffers or images.')
subprocess.run([sys.executable,'-I',str(Path(__file__).with_name('check_vram.py')),p],check=True)
