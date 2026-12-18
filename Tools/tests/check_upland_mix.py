"""A climbing mix must include the current woodland and ridge wind, not surf at altitude.
Match against the authentic PCM by correlation, independent of other simultaneous sounds.
"""
from pathlib import Path
import sys,wave,numpy as np
from scipy.signal import correlate
p=Path(sys.argv[1]);field=Path(sys.argv[2])
with wave.open(str(p/'shore.wav')) as w:
    assert w.getframerate()==48000 and w.getnchannels()==2
    raw=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('f').reshape(-1,2)/32768.
assert len(raw)>=48000*20 and np.abs(raw).max()<.89
x=raw[48000*4:48000*20,0]
for name,low,high in [('Copse',.096,.274),('Updraft',.336,.563)]:
    s=np.fromfile(field/(name+'.pcm'),'<i2').reshape(-1,2)[:,0].astype('f')/32768.
    lag=correlate(np.r_[s,s[:len(x)]],x,mode='valid',method='fft')
    i=np.argmax(lag);y=np.r_[s,s[:len(x)]][i:i+len(x)];gain=y@x/(y@y)
    print(name,'peak phase',i,'linear',gain);assert low<gain<high,'wrong altitude mix'
for name,bins,length,need in [('Ledge',8,24000,3),('Rig',8,48000,1)]:
    src=np.fromfile(field/(name+'.pcm'),'<i2').astype('f').reshape(bins,length,2)/32768.
    results=[]
    for i,slot in enumerate(src):
        x=slot.mean(1);peaks=correlate(raw.mean(1),x,mode='valid',method='fft')/(x@x)
        results.append(round(float(np.max(peaks)),3))
    print(name,'cue gains',results);assert np.sum(np.array(results)>.15)>=need
