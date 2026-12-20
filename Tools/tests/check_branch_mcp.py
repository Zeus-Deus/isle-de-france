"""Play at the far receiver in a private game. No spawn, state edits or debug APIs.

Use a new branch for each of --route high, drain and salt. Restart the latter
slots and approach the bars again with --route revisit to check restored art.
"""
import argparse
import asyncio
import math
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player


class Passage:
    def __init__(self,call):
        self.call=call
        self.tick=-1

    async def open(self):
        contract=await self.call('describe')
        assert contract['game']=='LEMURIA' and 'checkpoint' not in contract['capabilities']
        actions={a['name'] for a in contract['actions']}
        assert {'follow','use','look','walk'}<=actions and 'teleport' not in actions
        self.lease=(await self.call('observe'))['lease']
        await self.call('discover')
        return await self.see()

    async def see(self):
        q=await self.call('observe')
        assert q.get('lease')==self.lease and q['driver']=='agent' and not q['pending']
        assert q['tick']>=self.tick and q['observations']==2
        if q.get('garden_available'):
            assert abs(q['garden_lift']+q['garden_span']-2.93)<.001, 'disconnect at the lift shoe'
        self.tick=q['tick']
        return q

    async def act(self,name,target='',deny=''):
        opts={'target':target} if target else {}
        r=await self.call('act',bool(deny),action=name,lease=self.lease,**opts)
        if deny:assert r['code']==deny,(name,r['code'],deny)
        else:assert r['kind']==('applied' if name=='use' else 'started'),name

    async def until(self,what,predicate,timeout=6.,period=.05):
        limit=time.monotonic()+timeout
        while time.monotonic()<limit:
            q=await self.see()
            if predicate(q):return q
            await asyncio.sleep(period)
        raise AssertionError((what,self.tick,q['goal'],q.get('garden_state'),q.get('garden_refusal')))

    async def aisle(self,x,y,low):
        start=await self.see()
        await self.act('follow','inland')
        await self.until('start walk',lambda q:q['goal']=='line' and q['tick']>start['tick'])
        q=await self.until('finish walk',lambda q:not q['goal'],34.,.16)
        assert q['standing'] and q['garden'] and q['steps']>start['steps']
        assert math.hypot(q['local_x']-x,q['local_y']-y)<.11,(q['local_x'],q['local_y'])
        assert q['garden_state']==start['garden_state'] and q['garden_crossing']==low
        print('Walked to',round(q['local_x'],2),round(q['local_y'],2),q['garden_state'],flush=True)
        await asyncio.sleep(.8)

    async def abort(self):
        q=await self.see()
        assert q['garden_state']=='closed' and not q['garden_busy']
        await self.act('use')
        loaded=await self.until('gripped spindle',lambda v:v['garden_held'] and v['garden_angle']>4.,period=.012)
        assert loaded['garden_busy'] and 0.<=loaded['garden_gap_mm']<1.2
        await self.call('cancel',lease=self.lease)
        still=await self.until('hand released',lambda v:not v['garden_busy'] and v['tick']>loaded['tick'])
        await asyncio.sleep(.8)
        after=await self.see()
        assert after['tick']>still['tick'] and not after['garden_held']
        assert not after['garden_progress'] and after['garden_state']=='closed' and not after['garden_wet']
        assert abs(after['garden_angle'])<.01,('detached lever still wound',after['garden_angle'])
        print('Abandoned a loaded turn; the barrel and supply both reset.',flush=True)

    async def turn(self,lever,after,angle,wet):
        start=await self.see();assert not start['garden_busy']
        await self.act('use')
        await self.until('take hold',lambda q:q['garden_busy'])
        await self.act('follow','inland','busy')
        travel=[];gaps=[];unlock=False
        end=time.monotonic()+5.
        while True:
            assert time.monotonic()<end,'never let go'
            q=await self.see()
            if not q['garden_busy']:break
            assert q['garden_handle']==lever and q['garden_state']==start['garden_state']
            if q['garden_held']:
                assert not unlock and 0.<=q['garden_gap_mm']<1.2
                travel.append(q['garden_angle']);gaps.append(q['garden_gap_mm'])
            elif travel:unlock=True
            await asyncio.sleep(.012)
        assert q['garden_state']==after and not q['garden_refusal'],(q['garden_state'],q['garden_refusal'])
        assert len(travel)>=3 and max(travel)-min(travel)>11. and unlock,(travel,unlock)
        assert not q['garden_held'] and abs(q['garden_angle']-angle)<.01
        print(lever,after,len(gaps),'grip samples, worst gap mm',round(max(gaps),4),flush=True)
        if after=='drained':
            assert not q['garden_crossing'] and q['garden_lift']<.1
            await self.until('fall before lift',lambda s:s['garden_water']<.48 and s['garden_lift']<.33)
            rising=await self.until('weighted bars moving',lambda s:s['garden_lift']>.48)
            assert not rising['garden_crossing'] and rising['garden_water']<.44
            through=await self.until('full clearance',lambda s:s['garden_crossing'])
            assert through['garden_lift']>=2.30 and through['garden_water']<.31
        await self.until('material response',lambda s:abs(s['garden_wet']-wet)<.001)

    async def start(self):
        q=await self.see()
        assert q['standing'] and q['mask_lift']==1. and not q['goal'] and q['equipped']
        assert q['garden_available'] and not q['garden'] and q['local_x']>99.47
        await self.act('use',deny='out_of_reach')
        return await self.until('contact dial',lambda s:s['answered'])

    async def supply(self):
        await self.turn('bypass','trickle',22.,.62)
        await self.turn('bypass','closed',0.,0.)
        await self.turn('bypass','trickle',22.,.62)

    async def lower(self,salt):
        await self.aisle(98.25,-4.85,False)
        await self.turn('sluice','drained',22.,.24)
        assert (await self.see())['garden_crust']==0.
        if salt:
            await self.turn('sluice','salted',44.,.08)
            await self.until('salt accretion',lambda q:q['garden_crust']>.995,9.)
            await self.act('use',deny='salted')
        await self.aisle(101.41,-2.,True)

    async def visit(self,route):
        q=await self.start()
        if route=='revisit':
            assert q['garden_state'] in ('drained','salted') and q['garden_crossing']
            assert q['garden_lift']>2.48 and q['garden_water']<.26
            salted=q['garden_state']=='salted'
            assert abs(q['garden_wet']-(.08 if salted else .24))<.001
            assert abs(q['garden_crust']-int(salted))<.001
            await self.aisle(98.25,1.20,True)
            await self.act('use',deny='salted' if salted else 'no_bypass')
            await self.aisle(98.25,-4.85,True)
            await self.aisle(101.41,-2.,True)
        else:
            assert q['garden_state']=='closed' and not q['garden_crossing'] and q['garden_lift']<.01
            await self.aisle(98.25,1.20,False)
            if route=='high':
                await self.aisle(98.25,-4.85,False)
                await self.act('use',deny='no_flow')
                await self.aisle(101.41,-6.32,False)
            else:
                await self.abort()
                await self.supply()
                await self.lower(route=='salt')
        print('Through the',route,'route. Still in the same game, ready for the return.',flush=True)


async def test(code,seat,route):
    async with player(code,seat) as call:
        walk=Passage(call);await walk.open();await walk.visit(route)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('code',type=Path);parser.add_argument('seat',type=Path)
    parser.add_argument('--route',choices=['high','drain','salt','revisit'],required=True)
    args=parser.parse_args()
    asyncio.run(test(args.code,args.seat,args.route))
