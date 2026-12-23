"""Glass Row's market, its two people and what changed at the launch.

usage: market.py EMPTY_OUTPUT SURI_DIR TAVI_DIR

SURI_DIR and TAVI_DIR are the results of stallkeeper.py and porter.py. Writes
only the pieces listed in BUILDING.md; join them to the rest of the library.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets
import glass_row
import lifebuoy
import market_stock
import measure_flow
import roll
import spillway
import workers

# The weir's four openings and its sump, in street metres.
WEIR = (-6.197, -5.854, -5.511, -5.168)
SUMP = (105.978, -4.718)


def build(lib, suri, tavi):
    spillway.surface(lib)
    glass_row.surface(lib)
    measure_flow.water(lib, WEIR, SUMP)
    market_stock.build(lib)
    body, lid = roll.Bench(), roll.Bench()
    roll.case(body, lid)
    lid.write(lib, 'SM_CaseLid')
    lifebuoy.build(lib)
    workers.build(lib, suri, ('Suri',))
    workers.build(lib, tavi, ('Tavi',))


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise SystemExit('Start from an empty output directory.')
    lib = Assets(out)
    build(lib, Path(sys.argv[2]), Path(sys.argv[3]))
    lib.commit()
