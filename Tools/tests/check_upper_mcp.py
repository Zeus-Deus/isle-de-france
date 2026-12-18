"""Complete the high-station exercise on a live, normally approached instrument.
Begin at B after the real walk. Relay never has access to a clock or shutter tweak.
"""
from pathlib import Path
import sys,asyncio,time,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player

async def test(code,out):
 async with player(code,out) as call:
    info=await call('describe');actions={a['name'] for a in info['actions']}
    assert {'read','use','approach','look'}<=actions and 'teleport' not in actions
    q=await call('observe');lease=q['lease'];assert q['driver']=='agent' and not q['pending']
    assert q['observations']==1 and q['progress']>1306.5 and q['belt'] and not q['rope']
    async def look():
        o=await call('observe');assert o['pending']==0 and o.get('lease')==lease;return o
    async def act(name,t=None,deny=''):
        q=await call('act',bool(deny),action=name,lease=lease,**({'target':t}if t else {}))
        if deny:assert q['code']==deny,(q['code'],deny)
        return q
    await act('look','-100:-11');await asyncio.sleep(1.75);q=await look()
    assert any(e['id']=='upper' and e['in_range'] for e in q['entities'])
    await act('use');await asyncio.sleep(1.52);q=await look();assert q['station']=='upper'
    await act('look','-103:-20');await asyncio.sleep(1.0);await act('use',deny='not_aligned')
    assert (await look())['observations']==1
    await act('look','-100.57:-8.89');await asyncio.sleep(1.24);q=await look();assert q['steady']
    end=time.monotonic()+32.;attempts=0
    while time.monotonic()<end:
        attempts+=1
        try:r=await act('use')
        except RuntimeError as err:
            if not str(err).endswith('not_yet'):raise
            q=await look();assert q['observations']==1 and q['station']=='upper' and q['steady']
            await asyncio.sleep(.8);continue
        assert r['kind']=='applied';break
    else:raise AssertionError('Could not see a clearing')
    await asyncio.sleep(2.64);q=await look();assert q['observations']==2 and q['page']==4 and q['ui']['menu'] and not q['station']
    print('Made B; shots',q['observations'],'tries',attempts,'steps',q['steps'],'objective',q['objective'],flush=True)
    await act('read');await asyncio.sleep(.93);q=await look();assert not q['ui']['menu'] and q['observations']==2
if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2])))
