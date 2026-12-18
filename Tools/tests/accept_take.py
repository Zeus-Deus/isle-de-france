"""Telemetry admission + frames, optional hardware render trace and original PCM checks."""
from pathlib import Path
import sys,json,subprocess,argparse
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('path',type=Path);ap.add_argument('--profile',action='store_true');ap.add_argument('--editor',action='store_true');ap.add_argument('--package',action='store_true');a=ap.parse_args()
p=a.path.absolute();q=Path(__file__).parent
m=json.loads((p/'take.json').read_text());assert (p.parent/(p.name+'.rc')).read_text().strip()=='0'

def check(name,*args):subprocess.run([sys.executable,'-I',str(q/('check_'+name+'.py')),*(args or [str(p)])],check=True)
check('shaders',str(p.parent/(p.name+'.log')))
check('route')
check('vram')
if 'bar_kb' in m:check('transient')
if a.package:assert m['packaged']==1
if a.editor:assert m['packaged']==0
if m['bench']:
    check('wall')
    check('perf')
else:
    if list(p.glob('view_*.bgra')):
        subprocess.run([sys.executable,str(q.parent/'editor/unpack.py'),str(p)],check=True)
        check('raw')
    check('run'); check('body'); check('steps'); check('clock');check('view',str(p/'view_00000.png'))
    if m['frames']>3:check('audio')
    if a.package:check('package_game')
    if m['working_hdr']:
        check('linear');check('live')
    if 'banks' in m and m['banks']:check('softstep')
    if m['route']=='input':check('walk');check('contact')
    if m['route']=='inspect':check('mouse_sweep');check('inspect');check('contact')
    if m['route']=='archive':check('archive')
    if m['route']=='notch':check('scramble')
    if m['route']=='clearing':check('sighting')
    if m['route']=='firstswim':check('first_swim');check('stream_view')
    if m['route']=='shoalstudy':check('school');check('stream_view')
    if m['route']=='fitting':check('rack_take');check('regulator');check('mask_seat');check('stream_view')
    if m['route']=='reeftrip':
        check('reef_trip');check('waterjoin');check('school');check('mask_seat');check('stream_view')
    if m['route']=='tideline':
        check('tideline');check('crest_take');check('mask_seat');check('stream_view')
        check('waterjoin');check('torch_wrist');check('gauge_take');check('wake_take');check('rim_take')
        check('seal_take');check('brow_take');check('enamel_take');check('pour_take')
        check('pool_glass');check('quay_view');check('shelf_take');check('gravity_take')
        check('worn_take');check('curl_take');check('sheltered_light');check('return_take');check('court_images')
    if m['route']=='coasting':
        check('coasting');check('deck_contacts');check('index');check('stream_view')
    if m['route']=='downwind':
        check('wing_input');check('wing_fitting');check('wing_body');check('stream_view')
        if m['frames']>m['rate']*44:check('sail_look')
        if m['frames']>m['rate']*180:check('air_ready');check('runout')
    if m['route']=='ramble':check('ramble');check('contact')
    if m['route']=='switch':check('switch')
    if m['route']=='relight':check('relight')
    if m['route']=='handover':check('handover')
    if m['route']=='sundial':check('sun')
    if m['route']=='sun':check('horizon',str(p/'view_00000.png'))
if a.profile:check('profile',str(p.parent/(p.name+'.log')))
print('Verified',p.name)
