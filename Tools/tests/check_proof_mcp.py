"""An ordinary walk from the return bars, after Oren's answer.

Use separate books for the two choices. Repeat in a new game with --resume
and the same outcome. For --missing omit the carrier glass in a private copy;
keep the bread, the west crossing and the way home. Never set story state.
"""
from pathlib import Path
import argparse,asyncio,math,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_glass_mcp import GlassWalk,player


class NightWatch(GlassWalk):
    missing=resume=backwards=glass_first=False
    deliver='print'

    async def see(self):
        q=await super().see()
        bench='copy_angle' in q
        counter='watch_busy' in q
        if self.missing or not q.get('glass_row'):
            assert not any(k.startswith(('copy_','watch_')) for k in q)
        if bench:
            assert not counter and 48.<q['chain']<49.1
            assert -.001<=q['copy_angle']<=180.001 and 0.<=q['copy_reach']<=1.
            if q['copy_moving']:
                assert not q['copy_reading'] and not q['copy_ready']
            if q['copy_ready']:assert q['copy_pin'] and not q['copy_busy']
        if counter:
            assert 96.7<q['chain']<98.32 and 0.<=q['watch_reach']<=1.
            if q.get('watch_ready'):
                assert not q['watch_busy'] and abs(q['watch_mark'])==1. and 'Mum' in q['watch_words']
        return q

    async def target(self,point):
        # The boot and the eye are not coincident. Re-aim from the last eye
        # after the weight shift, as the visitor looks down at the impression.
        x,y,z=point
        for _ in range(3):
            q=await self.see()
            dx=x-q['chain'];dy=y-q['across'];dz=z-(q['eye_z']*.01+12.50)
            await self.look(math.degrees(math.atan2(dy,dx)),math.degrees(math.atan2(dz,math.hypot(dx,dy))))
        return await self.see()

    async def read_bench(self,number):
        await self.target((48.57+(.143 if number else -.143),-10.928,1.485))
        first=await self.until('still glass',lambda p:p.get('copy_reading'))
        assert abs(first['copy_angle']-(180. if number else 0.))<.02 and not first['copy_moving']
        later=await self.until('study both impressions',lambda p:p['tick']>first['tick']+60)
        assert later['copy_reading'] and not later['copy_busy'] and not later['copy_pin']
        await self.act('use',deny='out_of_reach')
        print('Read the carrier at',later['copy_angle'],'degrees',flush=True)

    async def pin(self):
        await self.target((48.923,-11.074-.01266*.848048096,1.485+.01266*.529919264))
        return await self.until('pin within reach',lambda q:q.get('copy_ready'),4.)

    async def release_glass(self):
        a=await self.pin();assert a['copy_angle']<.01 and a['copy_mm']<0.
        await self.act('use')
        reached=await self.until('a reaching hand',lambda p:p.get('copy_busy') and p['copy_reach']>.02,2.,.012)
        assert reached['copy_reach']<.95 and reached['copy_mm']<0.
        await self.halt()
        await self.look(90.,-6.)
        await self.pin()
        quiet=await self.see()
        assert not quiet['copy_busy'] and not quiet['copy_moving'] and quiet['copy_mm']<0. and quiet['copy_angle']<.01
        await self.act('use')
        await self.act('follow','shore','busy')
        stroke=await self.until('hand on pin',lambda q:q.get('copy_moving'),2.,.012)
        assert stroke['copy_reach']>.98 and 0.<=stroke['copy_mm']<=.25 and stroke['copy_angle']<.01
        motion=[]
        def landed(p):
            assert not p['copy_reading'] and p['copy_mm']==stroke['copy_mm']
            assert not motion or p['copy_angle']+.001>=motion[-1]
            motion.append(p['copy_angle'])
            return not p['copy_moving'] and not p['copy_busy']
        await self.until('on the brass stop',landed,3.,.018)
        assert len([a for a in motion if 1.<a<179.])>=4 and abs(motion[-1]-180.)<.01
        print('One retracted reach, then a seated pin, mm',stroke['copy_mm'],'samples',len(motion),flush=True)

    async def bench(self,turn):
        await self.through((48.57,-11.85),(48.70,-11.76))
        away=await self.look(-90.,-7.);assert 'copy_angle' not in away
        await self.act('use',deny='out_of_reach')
        if self.missing:
            await self.target((48.923,-11.085,1.492));await self.act('use',deny='out_of_reach')
            await self.target((48.427,-10.928,1.485));await self.act('use',deny='out_of_reach')
            return
        if turn:await self.release_glass()
        await self.read_bench(turn)

    async def paper(self,word):
        await self.through((97.75,-14.92))
        face=await self.target((98.4-.016*.92718385,-14.92,1.485+.016*.37460659))
        if self.missing:
            assert 'watch_busy' not in face
            return await self.act('use',deny='out_of_reach')
        q=await self.until('read '+word,lambda p:word in p.get('watch_words',''))
        assert not q['watch_ready'] and q['watch_mark']==0.
        print('At the roll:',q['watch_from'],q['watch_words'],flush=True)
        return q

    async def ask(self,word):
        # Let the current load finish. One question at a time; don't
        # address the loaf, and don't look away until she has answered.
        await self.through((97.74,-14.15))
        for _ in range(11):
            face=await self.look(30.,-6.)
            if face.get('oven_ready'):break
            assert 'oven_listening' in face
            await self.until('household before visitor',lambda p:p['tick']>face['tick']+88)
        assert face.get('oven_ready')
        await self.act('use')
        heard=await self.until('Iri looks up',lambda p:p.get('oven_listening'),2.,.024)
        await self.until('time to hear',lambda p:p['tick']>heard['tick']+48,3.,.04)
        return await self.paper(word)

    async def choose(self):
        choice=1 if self.deliver=='print' else -1
        def dark_box(side):
            return (98.4-.016*.92718385-.115*.37460659,-14.92+.12*side,1.485+.016*.37460659-.115*.92718385)
        middle=await self.target(dark_box(0))
        assert middle['watch_mark']==0. and not middle['watch_ready']
        await self.act('use',deny='out_of_reach')
        old=await self.target(dark_box(-choice));assert old['watch_mark']==-choice
        await self.until('other box',lambda p:p.get('watch_ready'))
        await self.act('use')
        early=await self.until('not a signature',lambda p:p.get('watch_busy') and p['watch_reach']>.01,2.,.012)
        assert early['watch_reach']<.94 and early['watch_mm']<0.
        await self.halt()
        q=await self.target(dark_box(choice))
        assert q['watch_mm']<0. and q['watch_mark']==choice
        await self.until('one box',lambda p:p.get('watch_ready') and p['watch_mark']==choice)
        await self.act('use')
        press=await self.until('second copy',lambda p:p.get('watch_mm',-1.)>=0.,2.,.015)
        assert press['watch_reach']>.98 and press['watch_mm']<=.25 and 'watch_words' not in press
        await self.until('roller stops',lambda p:p.get('watch_busy') is False and p.get('watch_from')=='MY COUNTERFOIL')
        print('Window contact mm',press['watch_mm'],flush=True)

    async def street(self):
        await self.through((97.74,-14.15),(97.74,-11.85),(79.48,-11.85),(56.,-11.85))

    async def back(self):
        await self.through((48.57,-11.85),(56.,-11.85),(79.48,-11.85),(97.74,-11.85),(97.74,-14.15))

    async def market(self,low):
        await self.steps()
        await self.through((97.74,-11.85),(97.74,-14.15))
        await self.light(False)
        final='window' if self.deliver=='print' else 'blank'
        if self.resume:
            q=await self.paper(final if self.deliver!='silent' else 'Mum')
            assert q['watch_mm']<0. and q['watch_from']==('IRI' if self.deliver=='silent' else 'MY COUNTERFOIL')
            await self.act('use',deny='out_of_reach')
        elif not self.glass_first:
            await self.paper('socks')
            await self.through((97.74,-14.15))
            await self.kitchen();await self.paper('Two dents')
        await self.street()
        await self.through((56.,-10.10),(46.19,-10.10),(46.19,-13.80),(28.18,-13.80),
                           (28.18,-11.85),(23.60,-11.85),(28.18,-11.85))
        await self.bench(not self.backwards and not self.resume)
        await self.back()
        if self.resume:
            await self.paper(final if self.deliver!='silent' else 'Mum')
        elif self.missing:
            await self.paper('');await self.through((97.74,-14.15));await self.kitchen()
        else:
            if self.glass_first:
                await self.paper('seen the copy');await self.through((97.74,-14.15));await self.kitchen()
            if self.backwards:
                await self.paper('other side');await self.ask('mirror')
                await self.street();await self.bench(True);await self.back()
            await self.paper('Both dents');await self.ask('night')
            q=await self.ask('Mum');assert q['watch_from']=='IRI'
            if self.deliver!='silent':
                await self.choose();receipt=await self.paper(final)
                assert receipt['watch_from']=='MY COUNTERFOIL' and 0.<=receipt['watch_mm']<=.25
                await self.act('use',deny='out_of_reach')
        await self.through((97.74,-14.15),(97.74,-11.85),(101.16,-11.85))
        await self.light(True);await self.steps(True)
        returned=await self.through((104.70,-9.55),(104.70,-8.86))
        assert returned['freight_level']=='laundry' and returned['glass_available']
        assert returned['ward_answer'] and not returned['ward_hits']


async def test(a):
    async with player(a.code,a.seat) as call:
        w=NightWatch(call)
        w.glass_first=a.glass_first;w.backwards=a.backwards
        w.deliver=a.deliver;w.resume=a.resume;w.missing=a.missing
        await w.visit_row(a.route,a.entry,False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('code',type=Path);p.add_argument('seat',type=Path)
    p.add_argument('--route',choices=['high','revisit'],required=True)
    p.add_argument('--entry',choices=['names','sealed'],required=True)
    p.add_argument('--deliver',choices=['blank','print','silent'],required=True)
    p.add_argument('--glass-first',action='store_true');p.add_argument('--backwards',action='store_true')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--resume',action='store_true');mode.add_argument('--missing',action='store_true')
    asyncio.run(test(p.parse_args()))
