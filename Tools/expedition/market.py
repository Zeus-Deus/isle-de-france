"""Glass Row's market, its two people and what changed at the launch.

usage: market.py EMPTY_OUTPUT SURI_DIR TAVI_DIR COAST_DIR

SURI_DIR and TAVI_DIR are the results of stallkeeper.py and porter.py. COAST_DIR
holds the T_Patch.png of the coast preparation. Writes
only the pieces listed in BUILDING.md; join them to the rest of the library.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets
import glass_row
import bakery_end
import lifebuoy
import market_spill
import market_stock
import measure_flow
import pecked
import roll
import spillway
import workers

# The weir's four openings and its sump, in street metres.
WEIR = (-6.197, -5.854, -5.511, -5.168)
SUMP = (105.978, -4.718)


def build(lib, suri, tavi, patch):
    spillway.surface(lib)
    glass_row.surface(lib)
    measure_flow.water(lib, WEIR, SUMP)
    market_stock.build(lib)
    market_spill.build(lib, patch)
    pecked.build(lib)
    bakery_end.build(lib)
    body, lid = roll.Bench(), roll.Bench()
    roll.case(body, lid)
    lid.write(lib, 'SM_CaseLid')
    lifebuoy.build(lib)
    workers.build(lib, suri, ('Suri',))
    workers.build(lib, tavi, ('Tavi',))


if __name__ == '__main__':
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise SystemExit('Start from an empty output directory.')
    lib = Assets(out)
    patch = np.asarray(Image.open(Path(sys.argv[4])/'T_Patch.png').convert('RGB'), float)/255
    build(lib, Path(sys.argv[2]), Path(sys.argv[3]), patch)
    lib.commit()
