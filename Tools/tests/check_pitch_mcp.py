"""At a surveyed rest, try the line through the normal player role, not the recorder."""
from pathlib import Path
import sys,asyncio,time,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player

async def test(code,seat):
    async with player(code,seat) as call:
        q=await call('observe');lease=q['lease'];shots=q['observations']
        async def see():
            v=await call('observe');assert v.get('lease')==lease and not v['pending'] and v['observations']==shots
            return v
        async def act(a,t=None):return await call('act',action=a,lease=lease,**({'target':t} if t else {}))
        assert 479<q['progress']<482.2 and not q['rope']
        await act('look','80:13');await asyncio.sleep(.8);await act('use');await asyncio.sleep(2.4);s=await see()
        print('Clip',q['progress'],s['progress'],s['rope'],s['stage'],s['self'],flush=True)
        assert s['rope'] and s['stage']=='scramble','the first working hand line cannot be engaged'
        assert not s['ui']['menu'] and not s['goal']
        async def move(way,dt):
            await act('walk',way);await asyncio.sleep(dt);await call('cancel',lease=lease);await asyncio.sleep(.68);return await see()
        up=await move('forward',3.3);assert up['rope'] and up['self']['z']>q['self']['z']+44
        await asyncio.sleep(.98);stop=await see();assert math.dist(list(up['self'].values()),list(stop['self'].values()))<1.1
        await act('look','67:-65');await asyncio.sleep(1.38);down=await move('back',1.45)
        print('Load, stop, look down, downclimb',up['self'],stop['self'],down['pitch'],down['self'],flush=True)
        assert down['rope'] and down['self']['z']<up['self']['z']-24 and down['pitch']<-48
        await act('look','80:24');await asyncio.sleep(1.58)
        for _ in range(14):
            r=await move('forward',2.24)
            if not r['rope']:break
        assert not r['rope'] and r['progress']>485.8 and r['self']['z']>q['self']['z']+500
        print('Top',r['progress'],r['self'],flush=True)
        await act('look','-100:-35');await asyncio.sleep(2.61);await act('use');await asyncio.sleep(1.95);s=await see();assert s['rope']
        for _ in range(14):
            r=await move('back',2.24)
            if not r['rope']:break
        assert not r['rope'] and abs(r['progress']-q['progress'])<1.3 and abs(r['self']['z']-q['self']['z'])<20
        print('Lower rest regained; no free observation',r['progress'],r['self'],flush=True)
if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2])))
