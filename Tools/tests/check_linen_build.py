"""Exercise the additive recipe on the stock expedition library, before import."""
from pathlib import Path
import sys

EXPEDITION = Path(__file__).resolve().parents[1] / 'expedition'
sys.path.insert(0, str(EXPEDITION))
from assets import Assets, load


def author(out):
    lib = Assets(out)
    if (EXPEDITION / 'linen.py').is_file():
        # assets prepends coast/, where the shirt also owns a linen.py.
        sys.path.insert(0, str(EXPEDITION.parent))
        from expedition import linen
        assert Path(linen.__file__).resolve() == EXPEDITION / 'linen.py'
        linen.build(lib)
    lib.commit()
    assert set(lib.meshes) == {'SM_FreightDryer', 'SM_FreightHorse', 'SM_FreightLinen'}, \
        'the cupboard needs separate stationary, pull-out and cloth geometry'
    for row in lib.meshes.values():
        _, faces = load(out / row['file'])
        assert len(faces)


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    author(out)
