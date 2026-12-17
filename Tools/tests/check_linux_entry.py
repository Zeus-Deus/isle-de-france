"""A per-launch buffer choice must travel with the game. Exercise the
working launcher and revocable stock fallback with a child that reports
config only; the rendered-launch tests are separate, mandatory gates."""
from pathlib import Path
import sys, tempfile, subprocess, os, shutil, json
p=Path(sys.argv[1]); manifest=p/'Uploads/VK_LAYER_MORNE_uploads.json'
assert manifest.is_file() and (manifest.parent/'libMorneUploads.so').is_file(), 'missing local small-BAR launch support'
assert json.loads(manifest.read_text())['layer']['library_path']=='./libMorneUploads.so'
with tempfile.TemporaryDirectory() as d:
 q=Path(d)/'island with spaces';q.mkdir()
 shutil.copy2(p/'Morne.sh',q/'Morne.sh');shutil.copytree(p/'Uploads',q/'Uploads');stub=q/'Morne/Binaries/Linux/Morne';stub.parent.mkdir(parents=True)
 stub.write_text('#!/usr/bin/env python3\nimport sys, json, os\nprint(json.dumps([sys.argv[1:],*[os.environ.get(x, "") for x in ("VK_LAYER_PATH","VK_INSTANCE_LAYERS")]]))\n');stub.chmod(0o755)
 for mode in ('auto','stock','coherent','missing'):
    if mode=='missing':(q/'Uploads/libMorneUploads.so').unlink()
    r=subprocess.check_output([q/'Morne.sh','-MorneStudy','-ExecCmds=r.ScreenPercentage 100'],cwd=d,env={'PATH':os.environ['PATH'],'MORNE_UPLOADS':'auto'if mode=='missing'else mode,'VK_LAYER_PATH':'/unrelated/place','VK_INSTANCE_LAYERS':'VK_LAYER_already_requested'})
    args,path,layers=json.loads(r)
    assert args==['Morne','-MorneStudy','-ExecCmds=r.ScreenPercentage 100']
    assert path.split(':')[-1]=='/unrelated/place' and layers.split(':')[-1]=='VK_LAYER_already_requested'
    if mode in ('auto','coherent'):
        assert path.split(':')[0]==str(q/'Uploads') and layers.split(':')[0]=='VK_LAYER_MORNE_uploads'
    else:assert path=='/unrelated/place' and layers=='VK_LAYER_already_requested'
print('Bundled explicit layer; preserved arguments, prior layer list, fallback and opt-out.')
