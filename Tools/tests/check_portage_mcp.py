"""Carry a spare through both landings by hand, or let the neighbours do the work.
Begin at the return bars with a real, settled water entry. Reopen the result
of --case install for --case fitted. No spawn, stock setter or clock control.
"""
from pathlib import Path
import argparse,asyncio,math,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_freight_mcp import Freight,player


class Porter(Freight):
    async def see(self):
        q=await super().see()
        if 'hearth_rate' in q:
            assert q['freight_level']=='laundry' and 0.<=q['hearth_rate']<=5.401
            assert -math.pi<=q['hearth_turn']<=math.pi
        if q.get('spare_held'):
            assert q['spare_available'] and not q['lamp'] and q['wrist']==0.
            assert q['spare_left']==q['spare_right']==4 and 0.<=q['spare_gap']<=.65
            assert not q.get('register_ready') and not q.get('ward_ready')
            if not q['spare_busy']:assert not q['spare_supported']
        if 'spare_action' in q:
            assert q['spare_action'] in ('','take','return','fit')
            if not q['spare_held'] and not q['spare_busy']:
                if q['spare_supported']:
                    lower=q['freight_level']=='laundry'
                    assert abs(q['spare_z']-(-2.50 if lower else 1.34))<.001
                    assert bool(q.get('spare_fitted'))==lower
                else:
                    assert not {'spare_z','spare_contact','spare_landing'}.intersection(q)
                    assert q['spare_gap']==-1.
            if q['spare_action']:
                assert not q['spare_busy'] and not q['lamp']
                assert (q['spare_action']=='take')!=q['spare_held']
        return q

    async def light(self,on):
        q=await self.see()
        if q['lamp']!=on:
            r=await self.call('act',False,action='lamp',lease=self.lease)
            assert r['kind']=='applied'
        changed=await self.until('lamp',lambda v:v['lamp']==on and abs(v['lamp_power']-int(on))<.001)
        # The glass goes dark before the barrel is back in its clip.
        await self.until('hand free',lambda v:v['tick']>=changed['tick']+49)

    async def face(self,low):
        await self.look(0.,-58.)
        await self.planted()
        q=await self.until('both posts in sight',lambda s:'spare_action' in s,6.)
        assert q['freight_level']==('laundry' if low else 'hall')
        return q

    async def denied(self):
        first=await self.see();assert first['spare_held'] and not first['spare_busy']
        for name,target in (('lamp',''),('gauge',''),('read',''),('rise',''),('dive',''),
                            ('follow','shore'),('follow','inland'),('follow','reef')):
            await self.act(name,target,'under_load')
        stop=await self.see()
        assert not stop['goal'] and stop['spare_held'] and not stop['lamp'] and stop['wrist']==0.
        assert math.hypot(first['local_x']-stop['local_x'],first['local_y']-stop['local_y'])<.002

    async def stroke(self,what,withdraw=False):
        take=what=='take';low=what=='fit'
        before=await self.until('offer '+what,lambda s:s.get('spare_action')==what,60.,.05)
        assert before['spare_supported']==take
        await self.act('use')
        start=await self.until('begin '+what,lambda s:s['spare_busy'],2.,.01)
        assert start['spare_held']!=take and 'spare_contact' not in start
        if withdraw:
            if take:
                # Wait until one hand actually curls, then release the input.
                reached=await self.until('grip',lambda s:0<s.get('spare_right',0)<4,1.3,.008)
                assert not reached['spare_held'] and reached['spare_supported']
                await self.halt()
            else:
                # The tray is still in hand. Looking away cannot deposit it.
                await self.look(98.,-13.)
            end=await self.until('reverse',lambda s:not s['spare_busy'],3.)
            assert end['spare_held']!=take and 'spare_contact' not in end
            if low:assert not (await self.face(True))['spare_fitted']
            else:assert end['spare_left']==end['spare_right']==0
            return
        engaged=await self.until('loaded pads',lambda s:s['spare_busy'] and s.get('spare_held')==take,3.,.011)
        assert 0.<=engaged['spare_contact']<=.65 and 0.<=engaged['spare_landing']<=.25
        done=await self.until('complete '+what,lambda s:not s['spare_busy'],3.,.016)
        assert done['spare_held']==take and done['spare_supported']!=take
        if take:assert abs(done['spare_z']-1.48)<.001
        else:
            assert abs(done['spare_z']-(-2.50 if low else 1.34))<.001
            assert done['spare_left']==done['spare_right']==0
            if low:assert done['spare_fitted'] and not done['spare_action']
        print(what,'pad and seat mm',engaged['spare_contact'],engaged['spare_landing'],flush=True)

    async def carry(self):
        await self.stroke('take',True)
        await self.stroke('take');await self.denied()
        await self.stroke('return');await self.stroke('take')
        start=await self.see()
        await self.walk(104.74,.12);await self.walk(104.74,9.02)
        await self.walk(109.29,9.02);await self.walk(109.29,3.54)
        mid=await self.look(0.,-48.)
        assert mid['freight_level']=='flight' and mid['spare_held'] and -1440.<mid['eye_z']< -1056.
        await self.sideways();await self.denied()
        await self.walk(109.29,4.52);await self.walk(109.29,-2.22)
        await self.walk(105.06,-2.22);await self.walk(105.06,-8.86)
        await self.walk(105.455,-8.86)
        low=await self.face(True)
        assert not low['spare_fitted'] and low['spare_held'] and low['steps']>start['steps']
        assert low['swum']-start['swum']>30. and abs(low['spare_z']+2.36)<.001
        await self.stroke('fit',True);await self.stroke('fit')
        await self.act('use',deny='out_of_reach')

    async def wind(self):
        await self.walk(104.94,-8.19)
        away=await self.look(-148.,-17.)
        assert 'hearth_rate' not in away
        await self.look(0.,-28.)
        first=await self.until('house gets a turn',lambda s:s.get('hearth_rate',0.)>4.6,72.,.068)
        other=await self.until('mounted wheel moved',lambda s:'hearth_turn' in s and s['tick']>first['tick']+9,3.,.042)
        assert abs(math.remainder(other['hearth_turn']-first['hearth_turn'],math.tau))>.3
        print('Fan in motion',first['hearth_rate'],other['hearth_rate'],flush=True)

    async def visit_bench(self,route,entry,case):
        await self.open();await self.visit(route)
        await self.aisle(104.75,-5.60,route=='revisit')
        q=await self.see();assert q['entry']==entry and q['freight_available'] and not q['register_hits']
        await self.light(True)
        await self.walk(104.74,.12);await self.walk(105.135,.12)
        await self.look(0.,-58.);lit=await self.planted()
        assert lit['spare_available']==(case!='missing') and not lit.get('spare_action')
        await self.act('use',deny='out_of_reach');await self.light(False)
        if case!='missing':
            top=await self.face(False)
            assert not top['spare_held'] and not top['spare_busy']
        if case=='install':
            assert entry=='sealed'
            await self.carry()
        else:
            if case=='paired':assert entry=='names'
            if case!='missing':assert not top['spare_action'] and not top['spare_supported']
            await self.act('use',deny='out_of_reach')
            await self.walk(104.74,.12);await self.descend()
            await self.walk(105.06,-8.86);await self.walk(105.455,-8.86)
            if case!='missing':
                below=await self.face(True)
                assert not below['spare_action'] and not below['spare_held'] and not below['spare_busy']
                assert below['spare_fitted']==below['spare_supported']==(case=='fitted')
                if case=='fitted':assert abs(below['spare_z']+2.50)<.001 and 'spare_contact' not in below
            else:
                empty=await self.look(0.,-58.)
                assert not empty['spare_available'] and 'spare_held' not in empty and 'hearth_rate' not in empty
            await self.act('use',deny='out_of_reach')
        if case!='missing':await self.wind()
        await self.light(True);await self.climb()
        above=await self.planted()
        assert above['entry']==entry and not above['register_hits'] and not above.get('spare_held')
        assert not above.get('spare_busy') and not above['goal'] and above['steps']>q['steps']
        return above


async def test(options):
    async with player(options.code,options.seat)as call:
        await Porter(call).visit_bench(options.route,options.entry,options.case)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('code',type=Path);p.add_argument('seat',type=Path)
    p.add_argument('--route',choices=['high','revisit'],required=True)
    p.add_argument('--entry',choices=['names','sealed'],required=True)
    p.add_argument('--case',choices=['install','fitted','paired','missing'],required=True)
    asyncio.run(test(p.parse_args()))
