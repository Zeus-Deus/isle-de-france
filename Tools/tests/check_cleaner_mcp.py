"""Start at the beach, take the short course without photos and watch the crown.

Only normal PlayRelay actions. The named bearings are for QA, not guidance
or a scenario in the game. A NullRHI pass proves play, not appearance.
"""
from pathlib import Path
import sys,asyncio,time,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player


def fish(q):
    return [e for e in q['entities'] if e['kind'] in ('cleaner_wrasse','surgeonfish')]


def position(q):
    return q['self']['x']*.01,q['self']['y']*.01


async def test(code,out):
    async with player(code,out) as call:
        info=await call('describe');actions={a['name'] for a in info['actions']}
        assert info['game']=='LEMURIA' and 'checkpoint' not in info['capabilities']
        assert {'walk','look','use','follow','dive','gauge'}<=actions and 'teleport' not in actions
        lease=(await call('observe'))['lease'];await call('discover')
        start=time.monotonic();tick=-1
        async def see(dt=0.):
            nonlocal tick
            if dt:await asyncio.sleep(dt)
            q=await call('observe');assert q['lease']==lease and not q['pending'] and q['tick']>=tick
            tick=q['tick'];assert not q['observations'] and not q['ui']['menu'] and not q.get('grounded')
            assert all(math.isfinite(q['self'][k]) for k in 'xyz')
            for e in fish(q):
                assert q['swim'] and q['immersed'] and q['cleaner_available'] and .0<e['distance']<=375.
                assert not e['in_range'] and all(math.isfinite(e[k]) for k in 'xyz')
            return q
        async def until(label,check,limit=10.,dt=.115):
            stop=time.monotonic()+limit
            while time.monotonic()<stop:
                q=await see(dt)
                if check(q):
                    if label:print(label,round(time.monotonic()-start,1),q['tick'],q['launch'],q['steps'],flush=True)
                    return q
            raise AssertionError((label,q['launch'],q['goal'],position(q),q['yaw'],q['pitch'],q.get('depth')))
        async def act(name,t=''):
            if name=='cancel':return await call('cancel',lease=lease)
            result=await call('act',action=name,lease=lease,**({'target':t} if t else {}))
            assert result['kind'] in ('started','applied'),name
        async def leg(t,limit=30.):
            before=await see();assert not before['goal']
            await act('follow',t)
            q=await until('',lambda v:v['tick']>before['tick'] and v['goal'],3.,.05)
            assert q['goal']==t,(t,q['goal'])
            return await until(t,lambda v:v['tick']>q['tick'] and not v['goal'],limit,.33 if limit>90. else .13)
        async def aim(yaw,pitch):
            await act('look',f'{yaw:.2f}:{pitch:.2f}')
            return await until('',lambda v:abs(math.remainder(v['yaw']-yaw,360.))<1. and abs(v['pitch']-pitch)<1.,5.,.07)
        q=await see();assert q['launch']=='foot' and not fish(q) and not q['by_boat']
        print('Shore, rendering',q['rendering'],flush=True)
        q=await leg('boat',80.);assert q['by_boat']
        await aim(-108.,-10.);await see(.63);await act('use');await until('boarding',lambda v:v['launch']=='boarding')
        await until('on deck',lambda v:v['launch']=='deck',16.)
        await leg('wheel');await see(.47);await act('use');await until('helm',lambda v:v['launch']=='helm')
        q=await leg('reef',315.);assert not q['charted'] and q['boat_distance']>620.
        await until('quiet',lambda v:abs(v['way'])<.4,16.)
        await see(.75);await act('use');q=await until('stopped',lambda v:v['launch']=='deck' and v['fold']==0.,18.)
        assert q['deep_rail'] and math.hypot(q['boat_x']+414.,q['boat_y']+568.)<6.
        await leg('bottle');await see(.54);await act('use');await until('straps',lambda v:v['fitting'])
        await until('sealed',lambda v:v['equipped'] and not v['fitting'],22.)
        await see(.9);await leg('rail');await see(.65);await act('use');q=await until('in water',lambda v:v['swim'],16.)
        assert q['equipped'] and not fish(q);await see(1.)
        q=await leg('reef',42.);assert math.dist(position(q),(-422.,-580.))<.8 and not fish(q)
        await act('dive');await until('below',lambda v:v['immersed'] and not v['goal'] and v['eye_z']<-165.)
        await act('dive');await until('trim',lambda v:v['eye_z']<-338. or not v['goal'],5.,.05)
        await act('cancel');q=await see(.3)
        assert q['cleaner_available'] and q['immersed'] and not q['goal'] and not fish(q)
        post=(-420.56,-573.94);crown=(-419.57,-572.56)
        async def face(q,target,tip):
            x,y=position(q);return await aim(math.degrees(math.atan2(target[1]-y,target[0]-x)),tip)
        async def move(q,target,tolerance):
            for _ in range(6):
                q=await face(q,target,-5.)
                if math.dist(position(q),target)<=tolerance:break
                await act('walk','forward');await see(.13)
                q=await until('',lambda v:not v['goal'] or math.dist(position(v),target)<=tolerance,4.,.05)
                if q['goal']:await act('cancel');q=await see(.16)
            assert math.dist(position(q),target)<tolerance+.12,(position(q),target)
            return q
        q=await move(q,post,.14);q=await face(q,crown,-7.)
        print('Watch',tuple(round(v,2) for v in position(q)),round(q['eye_z']*.01,2),round(q['yaw'],1),flush=True)
        q=await until('resident',lambda v:any(e['kind']=='cleaner_wrasse' for e in fish(v)),7.)
        q=await aim(q['yaw']-141.,-5.);assert not fish(q),'entity outside the mask'
        q=await face(q,crown,-6.)
        await act('gauge');q=await until('gauge raised',lambda v:v['wrist']>.7);assert not fish(q)
        q=await until('gauge stowed',lambda v:not v['goal'] and v['wrist']<.01)
        stop=time.monotonic()+100.;samples=[];seen=set();phases=set();best=0;run=0
        while time.monotonic()<stop:
            if math.dist(position(q),post)>.48:
                q=await move(q,post,.14);q=await face(q,crown,-6.);run=0
            q=await see(.135);assert q['immersed'] and q['reserve']>.65
            found=fish(q);active={e['activity'] for e in found};phases.update(active)
            if 'inspecting' in active and 'nose_up' in active:
                a=next(e for e in found if e['kind']=='cleaner_wrasse')
                b=min((e for e in found if e['activity']=='nose_up'),key=lambda e:e['distance'])
                gap=math.dist([a[k] for k in 'xyz'],[b[k] for k in 'xyz'])
                if gap<11. and q['tick'] not in seen:
                    samples.append((q['tick'],gap,b['id']));seen.add(q['tick']);run+=1;best=max(best,run)
                else:run=0
            else:run=0
            if best>=5 and 'withdrawing' in active:break
        print('Observed',sorted(phases),'paired ticks',len(seen),'longest run',best,'closest pivots cm',round(min((p[1] for p in samples),default=-1.),2),flush=True)
        assert best>=5 and 'withdrawing' in phases
        # Interrupt another approach by swimming into the gap, never by
        # manipulating the simulation. Continue all the way to the ladder.
        q=await move(q,crown,.26);assert q['reserve']>.60
        for _ in range(6):
            q=await see(.15);assert 'inspecting' not in {e['activity'] for e in fish(q)}
        q=await leg('rail',65.);assert not q['immersed'] and not fish(q) and q['swum']>20.
        await see(.96);await act('use');await until('back aboard',lambda v:v['launch']=='deck',18.)
        await leg('bottle');await see(.6);await act('use');q=await until('stowed',lambda v:not v['equipped'] and not v['fitting'],22.)
        assert not fish(q) and not q['charted'] and not q['observations'] and not q.get('field_note')
        print('Same survey, blank book, both exposures still available.',flush=True)

if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2])))
