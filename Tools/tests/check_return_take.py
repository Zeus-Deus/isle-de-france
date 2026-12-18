"""Clue on the bars: a six-strike response, heard and seen on one recorded clock."""
from pathlib import Path
import sys,csv,wave,json,numpy as np
p=Path(sys.argv[1]);root=Path(__file__).parents[2];m=json.loads((p/'take.json').read_text())
rows=list(csv.DictReader((p/'gate.csv').open()));assert len(rows)==m['frames'] and m['route']=='tideline'
assert 'sample_at' in rows[0], 'no recorded pickup'
col=lambda k:np.array([float(i[k])for i in rows]);s=col('sample_at');deg=col('vane_deg')
assert np.isfinite(s+deg).all() and deg.min()>=-48.01 and deg.max()<=48.
starts=np.flatnonzero(s==0);assert len(starts)==1
first=int(starts[0]);active=np.flatnonzero(s>=0);assert active[0]==first and np.all(np.diff(active)==1)
assert np.all(col('stand')[active]) and np.all(col('x')[active]>99.4) and np.all(col('stage')[active]==8)
assert np.all(col('sensor')[active]) and np.max(col('pivot_mm')[active])<.02
assert np.max(abs(deg[s<0]+48.))<.01
rate=int(m['rate']);assert 48000%rate==0
assert np.array_equal(s[active],np.arange(0,437760,48000//rate))
knocks=np.array([.222,.463,1.203,2.601,2.896,3.719]);peak=[]
for j,t in enumerate(knocks):
    ids=np.flatnonzero((s>=48000*t)&(s<=48000*(t+.14)))
    at=ids[np.argmax(deg[ids])];peak.append(deg[at]+48.)
    assert 0.<s[at]/48000.-t<.12 and peak[-1]>19.
assert max(peak[:3])*1.35<max(peak[3:]) and np.max(deg[s>4.9*48000])< -47.9
pcm=lambda n:np.fromfile(root/('Content/Field/'+n+'.pcm'),dtype='<i2').reshape(-1,2).astype(float)
voices=pcm('Reply').reshape(3,192000,2);room=pcm('Court');start=first*48000//rate
with wave.open(str(p/'shore.wav'))as w:
    assert w.getframerate()==48000 and w.getnchannels()==2 and w.getsampwidth()==2
    w.setpos(start);actual=np.frombuffer(w.readframes(437760),dtype='<i2').reshape(-1,2).astype(float)
expected=room[np.arange(start,start+437760)%len(room)]*.31
for offset,part in zip((0,117120,245760),voices):expected[offset:offset+192000]+=.215*part
err=np.abs(actual-expected);print('Receiver first draw',first,'needle peaks',np.round(peak,2),'max absolute error L/R (LSB)',err.max(0))
assert err.max()<2.1,'silent, clipped, shifted or restarted contact track'
print('All six contacts and the pressure tail over the unbroken 37-second court loop.')
