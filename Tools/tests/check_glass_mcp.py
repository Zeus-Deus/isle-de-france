"""Get to the market on foot from an earned entry. No warp, inventory or time edits.
Start at the return bars with both photographs, and a settled receipt. Use
separate games for a high walk home, a low retrace, and the sealed alternates.
"""
from pathlib import Path
import argparse,asyncio,math,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_portage_mcp import Porter,player


class GlassWalk(Porter):
    without=''

    async def see(self):
        q=await super().see()
        if q.get('glass_row'):
            assert q['glass_floor'] and q['glass_light'] and q['booted']
            assert not {'intake','register_ready','ward_hits','spare_available','garden_handle',
                        'freight_level','hearth_rate','glass_available'}.intersection(q)
            assert q['depth']<-.06 and q['launch']=='court' and not q.get('answered')
            x,y=q['local_x'],q['local_y']
            if x<102.22:assert y< -9. and abs(q['eye_z']+1056.)<8.
            if y> -11.42 and x>103.:assert abs(q['eye_z']+1440.)<8.
        else:
            assert not {'glass_floor','glass_light','booted'}.intersection(q)
            assert not any(key.startswith(('oven_','wind_')) for key in q)
        if self.without=='baker':assert not any(key.startswith('oven_') for key in q)
        if self.without=='dryer':assert not any(key.startswith('wind_') and key!='wind_available' for key in q)
        if 'wind_drawer_x' in q:
            assert q['wind_available'] and q['wind_supported']
            assert 74.589<q['wind_drawer_x']<82.481 and 1.384<q['wind_drawer_z']<2.613
            if q['wind_drawer_x']>75.031:assert abs(q['wind_drawer_z']-2.612)<.001
        if q.get('oven_mark'):
            assert .29<q['oven_lift']<.36 and not q['oven_ready']
        if q.get('oven_ready'):assert 'oven_listening' in q
        return q

    async def through(self,*corners):
        # walk() steers with real press/release strokes. Split long straight
        # reaches so a timeout can't disguise a stop at an intermediate jamb.
        for x,y in corners:
            before=await self.see();a,b=before['local_x'],before['local_y']
            pieces=max(1,math.ceil(math.hypot(x-a,y-b)/10.))
            for i in range(1,pieces+1):
                now=await self.walk(a+(x-a)*i/pieces,b+(y-b)*i/pieces)
            assert math.hypot(x-now['local_x'],y-now['local_y'])<.05
            if math.hypot(x-a,y-b)>1.5:assert now['steps']>before['steps']
            print('On foot',round(now['local_x'],2),round(now['local_y'],2),now['steps'],flush=True)
        return now

    async def closed(self):
        await self.look(-90.,-11.)
        await self.act('walk','forward')
        stop=await self.until('closed wall',lambda q:q['local_y']< -9.91)
        await self.until('stay at wall',lambda q:q['tick']>stop['tick']+63)
        await self.halt();wall=await self.planted()
        assert not wall['glass_available'] and wall['freight_level']=='laundry'
        assert -9.931<wall['local_y']< -9.91
        await self.act('use',deny='out_of_reach')
        await self.through((104.70,-8.19),(104.94,-8.19))
        await self.look(0.,-28.)
        quiet=await self.until('working side',lambda q:'hearth_turn' in q)
        assert quiet['spare_available'] and not quiet['glass_available'] and quiet['ward_answer']
        print('Old south wall, working household side.',flush=True)

    async def steps(self,back=False):
        route=[(104.70,-9.60),(104.70,-12.60),(107.10,-12.60),(109.69,-12.60),
               (109.69,-14.15),(106.48,-14.15),(101.16,-14.15),(101.16,-11.85)]
        for x,y in reversed(route) if back else route:
            await self.through((x,y))
            if x in (106.48,107.10):
                await self.look(90. if back else -90.,-59.)
                q=await self.planted();assert q['glass_row'] and -1440.<q['eye_z']< -1056.
                await self.until('quiet tread',lambda p:p['tick']>=q['tick']+80 and p['steps']==q['steps'])
                # Retrace one step facing back up the stair, then recover in place.
                await self.through((x+(.51 if y< -13. else -.51),y),(x,y))

    async def kitchen(self):
        # A courtesy is addressed to the baker, not to the bread. Turn
        # down in time to see the stamp, without holding her gaze for her.
        await self.through((97.74,-14.15))
        away=await self.look(180.,-8.)
        assert not any(k.startswith('oven_') for k in away)
        await self.act('use',deny='out_of_reach')
        await self.look(30.,-6.)
        if self.without=='baker':
            await self.act('use',deny='out_of_reach')
            print('Quiet board. The passage remains open.',flush=True)
            return
        # A delivery can be in progress on arrival. Let it finish. A fresh
        # look keeps control active without restarting the household clock.
        for _ in range(7):
            face=await self.look(30.,-6.)
            if face.get('oven_ready'):break
            assert 'oven_listening' in face
            await self.until('watch her work',lambda q:q['tick']>face['tick']+90,8.)
        assert face.get('oven_ready'), 'no free moment at the counter'
        await self.act('use')
        await self.act('use',deny='busy')
        hello=await self.until('a returned glance',lambda q:q.get('oven_listening') and not q['oven_ready'],2.,.026)
        assert hello['tick']>face['tick'] and not hello.get('oven_mark')
        await self.look(9.,-21.)
        lift=await self.until('lift before turn',lambda q:.01<q.get('oven_lift',0.)<.28,7.,.025)
        assert not lift['oven_mark']
        read=await self.until('two dents and nick',lambda q:q.get('oven_mark'),5.,.025)
        stop=await self.until('stamp turns away',lambda q:'oven_mark' in q and not q['oven_mark'],4.,.025)
        assert stop['tick']-read['tick']>10 and stop['oven_lift']>.05
        await self.look(0.,-33.)
        table=await self.until('same round seated',lambda q:abs(q.get('oven_lift',1.))<.00001)
        assert not table['oven_mark'] and not table['oven_ready']
        await self.act('use',deny='out_of_reach')
        print('Face, lift, imprint and return:',*[q['tick'] for q in (hello,lift,read,stop,table)],flush=True)

    async def drawer(self,detour):
        # Stand clear of the track. Verify the flap against the moving
        # drawer, not an invisible clock or a second version of its pose.
        q=await self.look(0.,29.)
        assert q['wind_available']==(self.without!='dryer')
        if self.without=='dryer':return
        assert abs(q['wind_intake'])<=.05201
        if detour:
            def open_air(p):
                return p.get('wind_intake',0.)>.05199 and p.get('wind_drawer_x',0.)>82.47
            first=await self.until('take the long way',open_air,240.,.108)
            assert .30<abs(first['wind_cuff'])<.64
            await self.until('moving linen',lambda p:open_air(p) and abs(p['wind_cuff']-first['wind_cuff'])>.025,3.,.05)
            await self.until('draught dies',lambda p:abs(p['wind_intake'])<.0001 and abs(p['wind_cuff'])<.0001,30.,.072)
            print('Damp fruit took the east draught. The hem rose and fell.',flush=True)
        else:
            # Stand a little east of the window, not directly under it. A
            # walk and two about-faces can outlast the entire delivery.
            await self.through((79.48,-14.71),(77.90,-14.71))
            await self.look(170.,0.)
            seat=await self.until('in the guides',lambda p:'wind_sail' in p and p.get('wind_drawer_z',2.)<1.386,34.,.10)
            await self.until('wheel in motion',lambda p:abs(p['wind_sail']-seat['wind_sail'])>.26,46.,.095)
            raised=await self.until('clear of the rails',lambda p:p.get('wind_drawer_z',0.)>2.59,68.,.058)
            await self.look(180.,24.)
            def at_table(p):
                assert p['steps']==raised['steps'] and p['wind_supported'] and p['wind_drawer_z']>2.59
                return abs(p['wind_drawer_x']-77.09)<.002
            served=await self.until('at the table',at_table,8.,.06)
            await self.until('held at the table',lambda p:at_table(p) and p['tick']>served['tick']+30,2.,.058)
            print('Warm fruit reached the table via the west lift.',flush=True)

    async def coast(self):
        await self.through((28.18,-11.85),(28.18,-12.60))
        await self.look(90.,-6.);await self.act('walk','forward')
        edge=await self.until('step into crossing',lambda p:p['local_y']> -11.76,3.,.009)
        # Don't cancel or release here. The original stall only happened
        # on a reversal from a moving walk, with the unfitted line active.
        await self.take(True)
        clear=await self.until('clear near pier',lambda p:p['local_x']>29.10,3.,.03)
        assert clear['glass_row'] and clear['goal']=='return' and clear['steps']>edge['steps']
        assert clear['local_y']<=-11.70
        print('Moving return across market',edge['local_y'],clear['tick']-edge['tick'],flush=True)

    async def market(self,low):
        if low:await self.steps()
        else:
            await self.take()
            await self.until('first lamps',lambda q:q.get('glass_row') and q['local_x']>106.,18.)
            await self.halt();await self.planted();await self.take()
            arch=await self.until('head of the stair',lambda q:not q['goal'],37.)
            assert arch['glass_row'] and math.hypot(arch['local_x']-101.16,arch['local_y']+11.85)<.12
        await self.through((101.16,-11.85),(97.74,-11.85),(97.74,-14.15),(97.96,-14.15))
        await self.look(0.,-39.);await self.planted();await self.light(False)
        await self.act('use',deny='out_of_reach')
        await self.kitchen()
        await self.through((97.74,-14.15),(97.74,-11.85),(81.92,-11.85),(81.92,-14.71))
        await self.drawer(self.detour)
        await self.through((79.48,-14.71),(79.48,-11.85))
        await self.look(180.,-77.)
        start=await self.planted();await self.act('dive')
        dry=await self.until('downstroke ends on dry land',lambda q:q['tick']>start['tick']+45 and not q['goal'])
        assert dry['glass_row'] and math.hypot(dry['local_x']-start['local_x'],dry['local_y']-start['local_y'])<.008
        await self.through((79.48,-14.71),(77.09,-14.71),(77.09,-11.85),(56.,-11.85))
        await self.through((56.,-10.10),(46.19,-10.10),(46.19,-13.80),(34.63,-13.80),
                           (34.63,-10.10),(28.18,-10.10),(28.18,-11.85),(23.60,-11.85))
        await self.look(0.,-25.);await self.planted()
        await self.act('follow','inland','out_of_reach')
        await self.act('gauge');await self.until('needle',lambda q:q['wrist']>.9)
        west=await self.until('put away',lambda q:not q['goal'] and not q['wrist'])
        assert west['glass_row'] and west['local_x']<24. and not west['lamp']
        await self.act('use',deny='out_of_reach');await self.light(True)
        if low:
            await self.through((28.18,-11.85),(28.18,-13.84),(56.,-13.84),(56.,-11.85),(101.16,-11.85))
            await self.steps(True)
        else:
            await self.coast()
            cross=await self.until('race on the other side',lambda q:q['local_x']>60.,65.,.114)
            assert cross['glass_row'] and cross['goal']=='return'
            await self.halt();await self.through((65.,-11.85));await self.take(True)
            down=await self.until('back under the ward',lambda q:q.get('freight_level')=='laundry',110.,.099)
            assert down['goal']=='return' and down['glass_available']
            await self.halt()
        below=await self.through((104.70,-9.55),(104.70,-8.86))
        assert below['freight_level']=='laundry' and below['glass_available']
        print('West market and both landings, back below the counter.',flush=True)

    async def visit_row(self,route,entry,missing):
        await self.open();await self.visit(route)
        low=route=='revisit'
        await self.aisle(104.75,-5.60,low)
        old=await self.see();assert old['entry']==entry and old['freight_available'] and not old['register_hits']
        await self.light(True);await self.descend()
        # Inspect the actual support before leaving the room. Absence of
        # a field at the distant sill cannot tell us whether it was fitted.
        await self.through((105.06,-8.86),(105.455,-8.86))
        seat=await self.face(True)
        assert seat['spare_fitted']==seat['spare_supported'] and not seat['spare_held']
        self.detour=entry=='sealed' and not seat['spare_fitted']
        sill=await self.through((104.70,-8.86),(104.70,-9.54))
        assert sill['glass_available']==(not missing) and sill['spare_available']
        if missing:await self.closed()
        else:await self.market(low)
        await self.climb();home=await self.planted()
        assert home['entry']==entry and home['intake'] and not home['register_hits'] and not home['spare_held']
        assert home['steps']>old['steps'] and home['swum']-old['swum']>(42. if missing else 225.)
        return home


async def test(options):
    async with player(options.code,options.seat)as call:
        visitor=GlassWalk(call);visitor.without=options.without
        await visitor.visit_row(options.route,options.entry,options.missing)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('code',type=Path);p.add_argument('seat',type=Path)
    p.add_argument('--route',choices=['high','revisit'],required=True)
    p.add_argument('--entry',choices=['names','sealed'],required=True)
    p.add_argument('--missing',action='store_true')
    p.add_argument('--without',choices=['baker','dryer'],default='')
    asyncio.run(test(p.parse_args()))
