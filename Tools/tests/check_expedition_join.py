"""Merging a real packet into the coast must carry every file, including the second texture."""
from pathlib import Path
import sys,tempfile,json
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import Assets

src=Path(sys.argv[1]);recipe=json.loads((src/'manifest.json').read_text())
assert len(recipe['textures'])>=2 and recipe['meshes'] and recipe['materials']
with tempfile.TemporaryDirectory() as work:
    out=Path(work);dest=Assets(out);dest.join(src);dest.commit()
    assert json.loads((out/'manifest.json').read_text())==recipe
    same=Assets(out);same.join(out);same.commit()
    assert json.loads((out/'manifest.json').read_text())==recipe
    for group in ('textures','meshes'):
        for row in recipe[group]:assert (src/row['file']).read_bytes()==(out/row['file']).read_bytes()
    print('Multi-file merge and in-place manifest extension preserved the inventory and bytes.')
