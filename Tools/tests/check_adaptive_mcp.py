"""Exercise the player's sight/range checks, paced seek and adaptive use, not a debug camera."""
from pathlib import Path
import sys,asyncio,time,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player

async def test(code,seat):
    async with player(code,seat) as call:
        start=await call('observe');lease=start['lease'];assert start['driver']=='agent' and not start['goal']
        async def see():
            v=await call('observe');assert v.get('lease')==lease and v['rendering'] and not v['pending'];return v
        async def do(action,target='',deny=''):
            r=await call('act',bool(deny),action=action,lease=lease,**({'target':target} if target else {}))
            if deny:assert r['code']==deny,(action,r['code'])
            return r
        async def done(p):
            stop=time.monotonic()+22
            while time.monotonic()<stop:
                x=await call('progress',id=p['id'],timeout_ms=850)
                if x['state']!='running':return x
                await asyncio.sleep(.075)
            raise AssertionError('No plan conclusion')
        await do('return');await asyncio.sleep(.83);await do('approach','upper','unknown_target')
        await do('interact','upper','unknown_target');await do('face','41:80','invalid_target');await do('look','0:89','invalid_target')
        await do('look','-73:-4');await asyncio.sleep(.93)
        q=await see();assert abs(q['yaw']+73)<.5 and abs(q['pitch']+4)<.5
        assert any(it['id']=='shore' and it['in_range'] is False for it in q['entities'])
        await do('interact','shore','out_of_reach');assert (await see())['self']==q['self']
        d=await call('discover');assert 'shore' in str(d) and 'upper' not in [i['id'] for i in q['entities']]
        # Only the destination is provided. The broker decides to move, then
        # re-observes sight and reach before using this particular camera.
        p=await call('pursue',lease=lease,target='shore',use='interact',limit=3,timeout_ms=20000)
        await asyncio.sleep(.93);m=await see();assert m['goal']=='shore' and m['tick']>q['tick']+18
        distance=math.dist([q['self'][i] for i in 'xyz'],[m['self'][i] for i in 'xyz']);assert distance>31.
        finish=await done(p);assert finish['state']=='done' and finish['reason']=='target_used' and finish['completed']==2,(finish['state'],finish['reason'])
        v=await see();assert not v['goal'] and v['station']=='shore' and v['observations']==start['observations']
        print('Pursuit:',finish['reason'],'after',finish['completed'],'steps, moved',round(distance,1),'cm between observations, shutter still closed')
        await do('read');await asyncio.sleep(.85);await do('return');await asyncio.sleep(.8)
        plan=await call('plan',lease=lease,steps=[dict(action='face',target='feet')],timeout_ms=8500)
        # A queued receipt predates the broker's observe/authorize/act.
        # Witness the in-flight turn, not an arbitrary wall-clock delay.
        until=time.monotonic()+3.
        while time.monotonic()<until:
            m=await see()
            if m['goal']=='feet' and -82.<m['pitch']<-10.:break
            await asyncio.sleep(.024)
        assert m['goal']=='feet' and -82.<m['pitch']<-10.,(m['goal'],m['pitch'])
        await call('plan',lease=lease,append=plan['id'],offset=1,steps=[dict(action='face',target='sea')]);end=await done(plan)
        assert end['state']=='done' and end['completed']==2 and end['reason']=='queue_empty'
        e=await see();assert abs(e['yaw']+90)<.5 and abs(e['pitch']+6)<.5 and not e['goal']
        print('Refilled while turning; both face events, final bearing and uncontested seat verified.')
        await do('return');await asyncio.sleep(.75)
if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2])))
