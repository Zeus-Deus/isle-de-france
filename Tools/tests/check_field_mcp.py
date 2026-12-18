"""A player journey, not a debug-state writer. Start from the shore on a clean slot."""
from pathlib import Path
import sys,asyncio,time,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player
async def test(code,out,stay=False):
 async with player(code,out) as call:
    info=await call('describe');actions={a['name'] for a in info['actions']}
    assert {'read','use','approach','look'}<=actions and 'teleport' not in actions
    async def look():
        o=await call('observe');assert o['pending']==0 and o.get('lease')==lease;return o
    async def until_seen(predicate,seconds=6.):
        # Page turns, viewfinder settle and lowering the camera use the
        # motion clock. Acknowledging a key is not seeing the next image.
        stop=time.monotonic()+seconds
        while time.monotonic()<stop:
            state=await look()
            if predicate(state):return state
            await asyncio.sleep(.075)
        raise AssertionError(('no transition',state['page'],state['station'],state['goal'],state['tick']))
    lease=(await call('observe'))['lease']
    async def act(name,t=None,deny=''):
        q=await call('act',bool(deny),action=name,lease=lease,**({'target':t}if t else {}))
        if deny:assert q['code']==deny,(q['code'],deny)
        return q
    if not stay:
        await act('return');await asyncio.sleep(.8)
    q=await look();assert not q['observations'] and not q['ui']['menu'] and not q['station']
    await act('approach','upper','unknown_target');await act('use',deny='out_of_reach')
    await act('read');await asyncio.sleep(1.05);q=await look();assert q['ui']['menu'] and q['page']==1
    await act('use');q=await until_seen(lambda v:v['page']==2 and v['ui']['menu'])
    await act('read');await asyncio.sleep(.7);await act('look','-73:-4')
    q=await until_seen(lambda v:not v['ui']['menu'] and abs(v['yaw']+73)<.5 and abs(v['pitch']+4)<.5 and v['entities'])
    assert 'shore' in [item['id']for item in q['entities']];print('Visible shore camera',q['self'],flush=True)
    begin=await act('approach','shore');assert begin['kind']=='started'
    await asyncio.sleep(.85);q=await look();assert q['goal']=='shore' and q['steps']>0
    until=time.monotonic()+14
    while q['goal'] and time.monotonic()<until:await asyncio.sleep(.14);q=await look()
    assert not q['goal'] and q['entities'][0]['in_range'],(q['self'],q['goal'])
    await act('use');await asyncio.sleep(1.4);q=await look();assert q['station']=='shore'
    await act('look','-74:-21');await until_seen(lambda v:abs(v['pitch']+21)<.5 and not v['steady'])
    await act('use',deny='not_aligned');assert (await look())['observations']==0
    await act('look','-74:-2');q=await until_seen(lambda v:v['steady'] and abs(v['pitch']+2)<.5)
    await act('use');q=await until_seen(lambda v:v['observations']==1 and v['page']==3 and v['ui']['menu'] and not v['station'])
    print('Made frame A from the rig.',q['steps'],'steps, z cm',q['self']['z'],'open',q['ui']['menu'],'objective',q['objective'])
    here=q['self']
    await act('read' if stay else 'return');await asyncio.sleep(.9);q=await look();assert q['observations']==1 and not q['ui']['menu']
    if stay:
        assert math.dist([here[k] for k in 'xyz'],[q['self'][k] for k in 'xyz'])<2.
        assert q['progress']<1. and q['offset']<.25 and not q['goal']
if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2]),'--stay' in sys.argv))
