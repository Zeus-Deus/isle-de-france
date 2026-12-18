"""Use the installed PlayRelay checkout. PCM is a read operation, never an input."""
from pathlib import Path
import sys, json
r = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(r))
from protocol.operations import denial,tools_for
assert 'input' not in tools_for('player') and 'input' not in tools_for('spectator')
sample = dict(lease='example',keys=['up','interact'],dx=-91,dy=27,aux=3)
assert not denial('human','input',sample), 'first-person axes are not bound'
assert denial('human','input',sample|dict(audio=0))=='invalid_arguments'
for role in ('spectator','human'):
    assert not denial(role,'audio',{'after':0}) and not denial(role,'audio',{'after':(1<<53)-1})
    for bad in (-1,True,1.0,1<<53):assert denial(role,'audio',{'after':bad})=='invalid_arguments'
for role in ('player','inspector','developer'):assert denial(role,'audio',{'after':0})=='forbidden'
assert not denial('human','input',dict(lease='example',keys=[]))
for role in ('player','inspector','spectator','developer'):
    assert denial(role,'input',sample)=='forbidden'
for bad in (dict(lease=''),dict(keys=['up','up']),dict(keys=['console']),dict(dx=True),dict(dx=-2049),dict(dy=2049),dict(aux=65536),dict(audio=-3),dict(debug=1)):
    assert denial('human','input',sample|bad)=='invalid_arguments',bad
p=Path(__file__).resolve().parents[2]
plugin=next(x for x in json.loads((p/'Morne.uproject').read_text())['Plugins'] if x['Name']=='PlayRelay')
assert set(plugin['TargetConfigurationDenyList'])=={'Shipping','Test'}
assert 'PlayRelay' in (p/'Source/Morne/Morne.Build.cs').read_text()
print('Human-only bounded look, read-only viewer audio, existing key controls, non-retail dependency OK')
