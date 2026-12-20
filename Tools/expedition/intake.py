"""Join the occupied intake to a prepared coast library, without editing a map.

Usage: intake.py NEW_DIR COAST FONTS PLATES FITTED
COAST is the prepared landscape incl drygarden, warmrail and cleaner. FITTED
holds both clothed figures from tailor.py. The handheld kit is regenerated
from the same fonts and four measured plates used on the beach.
"""
from pathlib import Path
import sys,json
from assets import Assets
import kit,grip,tripod,paper,workers,run_slips,dipper,sling,hoist


def assemble(out,coast,fonts,plates,fitted):
    groups=json.loads((coast/'manifest.json').read_text())
    names={item['name'] for group in groups.values() for item in group}
    required={'SM_MeasureStreet','SM_Charge','SM_Clockwork','M_MeterWater',
              'SM_DryGardenBody','SM_Cleaner','SM_Ornata','M_Spillway','T_Patch','T_StrideNormal',
              'SM_Undercroft','SM_FreightStair'}
    if required-names:raise ValueError('Prepare the updated coast first: '+str(sorted(required-names)))
    if names&{'M_SurveyMetal','SM_Carbon','SK_Neri','SK_Senn','T_Dispatches'}:
        raise ValueError('Use the landscape before fitting the field kit and figures')
    out.mkdir(parents=True,exist_ok=False)
    lib=Assets(out);lib.join(coast)
    tripod.metals(lib);tripod.tripod(lib);tripod.camera(lib)
    kit.packet(lib,fonts,plates);grip.grip(lib);kit.label_gear(lib)
    run_slips.build(lib,paper.Paper(fonts))
    workers.build(lib,fitted)
    dipper.build(lib);sling.build(lib);hoist.build(lib)
    lib.commit()


if __name__=='__main__':
    if len(sys.argv)!=6:raise SystemExit(__doc__)
    assemble(*(Path(v).resolve() for v in sys.argv[1:]))
