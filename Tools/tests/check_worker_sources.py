"""Building a figure must work from an offline, digest-pinned art tree.
Do not require someone else's generated manifest, code or local paths.
"""
import json,sys,hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
import tailor

root=Path(sys.argv[1]);book=Path(tailor.__file__).with_name('worker_sources.json')
plan=json.loads(book.read_bytes())
with TemporaryDirectory()as tmp:
    local=Path(tmp)
    (local/'scaffold').symlink_to((root/'scaffold').resolve(),target_is_directory=True)
    try:files=tailor.load(local)
    except FileNotFoundError as e:
        assert Path(e.filename).name!='binding1.json','depends on a private acquisition receipt'
        raise
    assert len(files)==len(plan['grant']+plan['art'])
    assert all(hashlib.sha256(files[Path(s['path']).name].read_bytes()).hexdigest()==s['sha'] for s in plan['grant']+plan['art'])
print('All source items are pinned in the portable recipe, no private manifest needed.')
