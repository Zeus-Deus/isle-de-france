"""Preflight staged or installed local evaluation package. Protect against
cross-project leakage and stale launches; ignore user-saved output created
later by a running development game. Never alter the input folder."""
from pathlib import Path
import hashlib,sys,json,subprocess,re
root=Path(sys.argv[1]).resolve();project=Path(__file__).resolve().parents[2]
assert (root/'Morne.sh').is_file() and (root/'Morne/Binaries/Linux/Morne').stat().st_size>50000000
assert len(list((root/'Morne/Content/Paks').glob('*Linux*.ucas')))==1
assert len(list((root/'Morne/Content/Paks').glob('*Linux*.utoc')))==1
assert (root/'Morne/Content/Paks/Morne-Linux.pak').is_file()
for rel in ['CREDITS.md','PLAY.md','FIELD-NOTES.md']:
 assert (root/rel).is_file()and(root/rel).read_bytes()==(project/rel).read_bytes(),rel+' missing or stale in the playable build'
assert (root/'Notices/WorldDEM-30-Licence.txt').read_bytes()==(project/'Tools/massif/WorldDEM-30-Licence.txt').read_bytes()
for folder in ('filao','stride','massif','wrack'):
 assert (root/'Notices'/(folder+'.md')).read_bytes()==(project/'Tools'/folder/'CREDITS.md').read_bytes()
nonufs=(root/'Manifest_NonUFSFiles_Linux.txt').read_text(); ufs=(root/'Manifest_UFSFiles_Linux.txt').read_text();text=nonufs+'\n'+ufs
for rel in ['Field/Swash.pcm','Field/Filao.pcm','Field/Wade.pcm','Field/Grit.pcm','Field/Runup.hgt']:
 assert rel in text,rel
assert not re.search(r'(/home/|/run/media/|\.hermes/|/Config/DefaultEditorPerProjectUserSettings.ini)',text), 'private inputs staged'
assert set(re.findall(r'^([^\t\n]+\.uproject)\t',text,re.M))=={'Morne/Morne.uproject'}, 'foreign project in UFS manifest'
assert not any(f.is_symlink()or f.suffix in('.pyc','.log','.pdb','.uasset','.umap')for f in root.rglob('*')if 'Saved'not in f.parts)
print('Runnable Linux tree, 5 field resources, player guide, field notes, credits and notices.')
