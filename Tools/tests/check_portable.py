"""Portable validation of unmapped source paths and project content hotlinks."""
from pathlib import Path
import os,sys,re
root=Path(__file__).resolve().parents[2];n=0
for folder in ('Config','Source','Tools'):
    for p in (root/folder).rglob('*'):
        if p.suffix.lower() not in ('.ini','.cpp','.h','.cs','.sh','.py','.hlsl','.md'):continue
        n+=1;text=p.read_text();assert not any(k in text for k in (str(Path.home())+'/',str(root)+'/','/mnt/horde/' if p.name!='check_portable.py' else '\x00')),p
        assert not re.search(r'\b(?:token|secret|password)\s*=\s*[\"\'][A-Za-z0-9_]{14,}',text,re.I),p
        assert not p.is_symlink(),p
for p in (root/'Content').rglob('*'):assert not p.is_symlink(),p
print('No local home, project, secret literal or symlink in',n,'source or config files')
