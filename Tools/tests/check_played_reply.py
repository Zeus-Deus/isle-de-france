"""Match the physical reply in an isolated Chromium sink, independently of native audio.

Usage: check_played_reply.py VISIT. Run with check_return_journey.py; see its
stages, swim telemetry and 48 kHz stereo s16le monitor format. A non-silent
room or a moving needle is not evidence that the player heard the reply.
"""
from pathlib import Path
import sys,json
import numpy as np
from scipy.signal import correlate

RATE=48000
# Seconds in each source recording, and in the combined response.
PROBES=[(0,t,t) for t in (.222,.463,1.203)]+[(1,t-2.44,t) for t in (2.601,2.896,3.719)]+[(2,t-5.12,t) for t in (5.95,6.47,7.23)]

def match(bank,played,anchor):
    assert bank.shape==(3,4*RATE,2) and played.ndim==2 and played.shape[1]==2
    assert RATE<anchor and anchor+10*RATE<=len(played),'incomplete listening interval'
    results=[]
    for slot,offset,when in PROBES:
        start=round(offset*RATE);length=round((.076 if slot<2 else .143)*RATE)
        center=anchor+round(when*RATE);lo=center-round(.21*RATE);hi=center+round(.43*RATE)
        # Difference in floating point before correlating. Otherwise a shared
        # continuous low-frequency room tone can swamp the short transients.
        ref=np.diff(bank[slot,start:start+length].astype(float),axis=0);n=len(ref)
        sound=np.diff(played[lo:hi+length].astype(float),axis=0)
        sums=np.vstack([np.zeros((1,2)),np.cumsum(sound**2,axis=0)])
        norm=np.sqrt((sums[n:]-sums[:-n])*np.sum(ref*ref,axis=0))
        dots=np.stack([correlate(sound[:,c],ref[:,c],mode='valid',method='fft') for c in (0,1)],axis=1)
        # Both channels must agree at the SAME lag. No separate fitting of ears.
        score=(dots/np.maximum(norm,1)).min(axis=1);best=int(np.argmax(score));lag=1000*(best+lo-center)/RATE
        results.append((slot,float(score[best]),lag))
        print(slot,when,'weaker channel',round(float(score[best]),4),'delay ms',round(lag,2))
    for j in range(3):
        good=[lag for slot,strength,lag in results if slot==j and strength>.42]
        assert len(good)>=2,(j,'no clear stereo match for this part of the call and reply')
        assert np.ptp(good)<185.,(j,'playout jitter',good)
    return results

def check(root,visit):
    marks=json.loads((visit/'stages.json').read_text());ev=dict(marks)
    assert len(marks)==len(ev) and ev['grate']['standing'] and not ev['grate']['answered']
    assert ev['listen']['time']-ev['grate']['time']>9.15 and ev['listen']['vane']< -47.9
    assert ev['end']['driver']=='agent' and not ev['end']['goal']
    rows=[json.loads(line) for line in (visit/'swim.jsonl').read_text().splitlines()]
    assert all(a['pcm']<=b['pcm'] and a['tick']<=b['tick'] for a,b in zip(rows,rows[1:]))
    window=[v for v in rows if ev['grate']['time']<=v['time']<=ev['listen']['time']]
    assert window and all(q['standing'] and not q['immersed'] and q['driver']=='human' and not q['pending'] for q in window)
    response=[q for q in window if q['answered']]
    assert response and max(q['vane']for q in response)>0. and min(q['vane']for q in response)<-47.
    start=response[0]['pcm'];assert ev['grate']['pcm']<start<ev['listen']['pcm']-9.15*RATE
    bank=np.fromfile(root/'Content/Field/Reply.pcm',dtype='<i2').reshape(3,RATE*4,2)
    played=np.memmap(visit/'monitor.pcm',dtype='<i2',mode='r').reshape(-1,2)
    assert ev['end']['pcm']<=len(played) and not played[-19200:].any(),'missing samples or sound after handback'
    match(bank,played,start)
    print('Contact, downstream answer and pressure wash each matched both channels. Handback silent.')

if __name__=='__main__':
    check(Path(__file__).resolve().parents[2],Path(sys.argv[1]))
