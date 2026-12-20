"""Exercise the two dry floors via ordinary PlayRelay controls. Start at the
return bars in a private game with an existing receipt. Don't move a spawn,
set the water, sign again or bypass the lock. See check_branch_mcp.py.
"""
from pathlib import Path
import argparse,asyncio,math,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_branch_mcp import Passage,player


def delta(degrees):return (degrees+180.)%360.-180.


class Freight(Passage):
    signals={'hatch_lift','freight_load','freight_z'}
    def __init__(self,call,record=None):
        super().__init__(call)
        self.record=record
        self.air=None

    async def see(self):
        q=await super().see()
        if self.record:self.record(q)
        assert q['inside'] and q['standing'] and q['mask_lift']==1 and not q['immersed']
        assert q['wet_mix']==0. and q['dial_m']<.01 and q['equipped']
        if self.air is None:self.air=q['reserve']
        assert q['reserve']==self.air and self.air>.3
        if q.get('freight_level') in ('laundry','flight'):
            assert not q['intake'] and 'register_face' not in q and 'recipient' not in q
        if q.get('freight_level')!='laundry':assert not self.signals.intersection(q)
        return q

    async def halt(self):
        previous=self.tick
        r=await self.call('cancel',lease=self.lease)
        assert r['kind']=='cancelled'
        return await self.until('release',lambda s:s['tick']>previous and not s['goal'])

    async def planted(self):
        # A cancelled walk stops the body, not the boot already in flight.
        # Require a full quiet interval before handing off to another reader.
        stop=await self.see();last=stop
        def rested(p):
            nonlocal last
            assert math.hypot(p['local_x']-stop['local_x'],p['local_y']-stop['local_y'])<.003
            assert p['steps']>=last['steps']
            if p['goal'] or p['steps']!=last['steps'] or abs(delta(p['yaw']-last['yaw']))>.02:
                last=p
                return False
            return p['tick']-last['tick']>=60
        return await self.until('boots at rest',rested,7.,.054)

    async def sideways(self):
        # Allow the body to catch up with the head, then sample another
        # two seconds. A sideways stop used to trigger repeated landings.
        first=await self.see()
        def held(p):
            assert p['freight_level']=='flight' and not p['goal']
            assert abs(delta(p['yaw']+158.))<.32 and abs(p['pitch']+48.)<.32
            assert math.hypot(p['local_x']-first['local_x'],p['local_y']-first['local_y'])<.003
            return p['tick']-first['tick']
        still=await self.until('body turn',lambda p:held(p)>=120,6.,.06)
        def quiet(p):
            assert p['steps']==still['steps'],'continuing footfalls on an idle tread'
            return held(p)>=240
        return await self.until('side stance',quiet,6.,.06)

    async def look(self,yaw,pitch):
        wanted=delta(yaw-158.)
        await self.act('look',f'{wanted:.5f}:{pitch:.5f}')
        await self.until('turn',lambda s:abs(delta(s['yaw']-wanted))<.32 and abs(s['pitch']-pitch)<.32)
        await asyncio.sleep(.43)
        return await self.see()

    async def walk(self,x,y):
        # Short steps on foot, interrupted by actual position. A changing
        # camera offset alone cannot meet this test.
        for _ in range(14):
            q=await self.see();assert not q['goal']
            a=x-q['local_x'];b=y-q['local_y'];d=math.hypot(a,b)
            if d<.049:return q
            await self.look(math.degrees(math.atan2(b,a)),-9.)
            await self.act('walk','forward')
            def reached(p):
                left=((x-p['local_x'])*a+(y-p['local_y'])*b)/d
                return left<.019 or (p['tick']>q['tick']+8 and not p['goal'])
            await self.until('pace',reached,4.,.016)
            await self.halt()
        raise AssertionError(('blocked step',x,y,q['local_x'],q['local_y']))

    async def take(self,back=False):
        before=self.tick
        await self.act('follow','shore' if back else 'inland')
        goal='return' if back else 'line'
        return await self.until('start',lambda q:q['tick']>before and q['goal']==goal)

    async def descend(self):
        await self.take()
        middle=await self.until('mid-flight',lambda p:p.get('freight_level')=='flight' and p['local_y']<3.6,58.,.066)
        assert middle['goal']=='line'
        held=await self.halt()
        await self.walk(109.29,3.51)
        await self.look(0.,-48.)
        await self.sideways()
        await self.look(90.,19.)
        up=await self.walk(109.29,4.52)
        assert up['freight_level']=='flight' and up['eye_z']>held['eye_z']+15.
        await self.look(-90.,-27.);await self.take()
        bottom=await self.until('under the gallery',lambda q:not q['goal'],37.,.075)
        assert bottom['freight_level']=='laundry' and abs(bottom['eye_z']+1440.)<8.
        assert math.hypot(bottom['local_x']-105.06,bottom['local_y']+2.22)<.15
        await self.walk(104.99,-4.)
        below=await self.look(0.,-29.)
        assert below['freight_level']=='laundry' and not self.signals.intersection(below)
        await self.act('use',deny='out_of_reach')
        print('Below the desk, no knock through stone.',flush=True)

    async def receiver(self,count):
        await self.walk(104.93,5.98)
        away=await self.look(180.,-20.)
        assert not self.signals.intersection(away)
        await self.look(0.,-20.)
        await self.act('gauge')
        wrist=await self.until('needle',lambda p:p['wrist']>.9)
        assert not self.signals.intersection(wrist)
        await self.until('put away',lambda p:not p['goal'] and p['wrist']==0.)
        # Distinguish the downward travel, the load, one stroke of the
        # heat shutter and the empty ascent. Never infer absence as zero.
        start=time.monotonic();state=0;last=0.;marks=[];stroke=None
        while time.monotonic()-start<113.:
            q=await self.see()
            z=q.get('freight_z');load=q.get('freight_load');lift=q.get('hatch_lift')
            if load is not None:assert load in (0,count)
            if z is not None:assert -2.515<=z<=-1.419
            if lift is not None:assert -.001<=lift<=.206
            # A missed handoff can't be completed with the next delivery.
            if state and (z is None or time.monotonic()-stroke>16.):state=0
            if state==0 and z is not None and -2.28<z< -1.60:
                last=z;stroke=time.monotonic();state=1
            elif state==1 and z is not None and z<last-.08:state=2
            elif state==2 and load==count:state=3
            elif state==3 and lift is not None and lift>.19:state=4
            elif state==4 and lift is not None and lift<.01:state=5
            elif state==5 and lift is not None and lift>.19:state=6
            elif state==6 and load==0:state=7
            elif state==7 and z is not None and z> -2.23:state=8
            if not marks or marks[-1][0]!=state:marks.append((state,q['tick']))
            if state==8:
                print('Loaded, shielded, empty and rising',count,marks,flush=True)
                return
            await asyncio.sleep(.059)
        raise AssertionError(('no complete delivery observed',marks))

    async def climb(self):
        await self.take(True)
        landing=await self.until('up to landing',lambda p:p.get('freight_level')=='flight' and p['local_y']>8.46,58.,.075)
        assert landing['goal']=='return' and abs(landing['eye_z']+1056.)<8.
        await self.halt();await self.walk(109.29,9.02)
        await self.walk(104.75,9.02);await self.walk(104.75,5.18)

    async def shuttered(self):
        # Stop exactly at the disabled entrance, then walk back to a live
        # bench. A successful response from follow is not evidence of travel.
        await self.act('follow','inland','out_of_reach')
        await self.walk(104.75,9.02);await self.walk(107.29,9.02)
        await self.look(0.,-8.);await self.act('walk','forward')
        await self.until('at stop',lambda p:p['local_x']>107.49)
        wall=await self.until('still stopped',lambda p:not p['goal'])
        assert wall['intake'] and 107.49<wall['local_x']<=107.531
        assert not wall['freight_available'] and 'freight_level' not in wall
        await self.walk(104.75,9.02);await self.walk(104.75,-4.)
        q=await self.look(0.,-29.)
        assert q['register_words'] and not q['register_busy']
        print('Closed bay; upper press remains readable.',flush=True)

    async def check(self,route,entry,missing):
        await self.open();await self.visit(route)
        await self.aisle(104.75,-5.60,route=='revisit')
        before=await self.see()
        assert before['intake'] and before['freight_available']!=missing
        assert before['entry']==entry and not before['register_hits'] and not before['awaiting']
        if missing:await self.shuttered()
        else:
            await self.descend()
            await self.receiver(2 if entry=='names' else 1)
            await self.climb()
        q=await self.planted()
        assert q['intake'] and q['entry']==entry and not q['register_hits'] and not q['awaiting']
        assert q['steps']>before['steps'] and not q['goal']
        print('Upper floor regained, unchanged entry:',entry,flush=True)
        return q


async def test(options):
    async with player(options.code,options.seat)as call:
        await Freight(call).check(options.route,options.entry,options.missing)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('code',type=Path);parser.add_argument('seat',type=Path)
    parser.add_argument('--route',choices=['high','revisit'],required=True)
    parser.add_argument('--entry',choices=['names','sealed'],required=True)
    parser.add_argument('--missing',action='store_true')
    asyncio.run(test(parser.parse_args()))
