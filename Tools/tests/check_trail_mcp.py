"""Exercise the shared player through PlayRelay, not a director or a teleport.
Begin from the spawn; normal walking input must also cross the original inland edge.
"""
from pathlib import Path
import sys,asyncio,math,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player

async def test(code,seat):
    async with player(code,seat) as call:
        initial=await call('observe');lease=initial['lease']
        async def see():
            q=await call('observe');assert q.get('lease')==lease and not q['pending']
            return q
        async def act(name,t=None):return await call('act',action=name,lease=lease,**({'target':t} if t else {}))
        await act('return');await asyncio.sleep(.8);q=await see();assert not q['ui']['menu']
        # Clear the leaning filao before turning inland. Stop short of the gate.
        for x,y in [(-265,1260),(-128,1665),(-8,2310)]:
            q=await see();p=q['self'];angle=math.degrees(math.atan2(y-p['y'],x-p['x']))
            await act('look','%.3f:-5'%angle);await asyncio.sleep(1.95);q=await see();assert abs(q['yaw']-angle)<2
            while math.dist([p['x'],p['y']],[x,y])>22:
                await act('walk','forward');await asyncio.sleep(min(2.2,math.dist([p['x'],p['y']],[x,y])/133))
                await call('cancel',lease=lease);await asyncio.sleep(.31);p1=(await see())['self']
                if math.dist([p['x'],p['y']],[x,y])-math.dist([p1['x'],p1['y']],[x,y])<10:break
                p=p1
            print('approach',p,flush=True)
        await call('cancel',lease=lease);await asyncio.sleep(.66);q=await see();print('Manual entrance',q['self'],q['steps'],flush=True)
        assert q['self']['y']>2130,'blocked by the original grove boundary'
        d=await call('describe');actions={a['name'] for a in d['actions']}
        assert 'follow' in actions and 'teleport' not in actions
        assert (await act('follow','inland'))['kind']=='started'
        t0=time.monotonic();await asyncio.sleep(1.05);q=await see();assert q['goal']=='inland'
        while time.monotonic()-t0<25 and q['self']['y']<4050:
            await asyncio.sleep(.45);q=await see()
            assert q['goal']=='inland'
        assert q['self']['y']>4050 and q['self']['z']>139.
        await call('cancel',lease=lease);await asyncio.sleep(.68);q=await see();assert not q['goal']
        await asyncio.sleep(.6);last=await see();assert abs(q['self']['y']-last['self']['y'])<2
        print('Followed and stopped',q['self'],q['steps'],'height',q['eye_height'],'heading',q['yaw'],flush=True)
        assert (await act('follow','shore'))['kind']=='started'
        await asyncio.sleep(4.5);q=await see();assert q['self']['y']<last['self']['y']-180
        await call('cancel',lease=lease);await act('return');await asyncio.sleep(.84);q=await see();assert not q['goal']
        assert abs(q['self']['y']-1155)<1 and initial['observations']==q['observations']
        print('Shopworn track in both directions, dry-foot return')
if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2])))
