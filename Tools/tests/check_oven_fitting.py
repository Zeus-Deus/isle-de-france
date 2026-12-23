"""Exercise the full fitting route and the four workers' narrowed shelf.

Usage: check_oven_fitting.py INPUT NEW_OUTPUT [PREVIOUS_FITTING]. INPUT is
what tailor.py --acquire prepares. Never require the old fitting to exist.
"""
from pathlib import Path
import json
import sys

import numpy as np

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Tools/expedition'))
from assets import Assets
import tailor
import workers


def test(source, output, previous=None):
    expected = ('Senn', 'Neri', 'Oren', 'Iri')
    assert workers.CAST == expected, 'no oven worker in the ordinary workshop build'
    assert not output.exists()
    fit = output/'fit'
    tailor.build(source, fit)
    files = {f.name for f in fit.iterdir()}
    assert files == {file for name in expected for file in (name+'.npz', 'T_'+name+'.png')}
    assets = output/'kit'
    assets.mkdir()
    lib = Assets(assets)
    workers.build(lib, fit)
    lib.commit()
    plan = json.loads((assets/'manifest.json').read_bytes())
    assert [v['name'] for v in plan['figures']] == ['SK_'+name for name in expected]
    for key in expected:
        name = 'SK_'+key
        entry, = [e for e in plan['figures'] if e['name'] == name]
        assert entry == dict(name=name, mat='M_'+key, rig='Rig_'+key, file=name+'.bin')
        assert (assets/entry['file']).stat().st_size > 10000
        if previous is None or key == 'Iri':
            continue
        tex = 'T_'+key+'.png'
        assert (previous/tex).read_bytes() == (assets/tex).read_bytes()
        with np.load(fit/(key+'.npz'), allow_pickle=False) as fresh, \
             np.load(previous/(key+'.npz'), allow_pickle=False) as old:
            assert fresh.files == old.files
            for field in old.files:
                assert np.array_equal(fresh[field], old[field]), (key, field)
    print('Ordinary tailor and workshop output fitted four distinct rigs and coats.')


if __name__ == '__main__':
    test(*map(Path, sys.argv[1:]))
