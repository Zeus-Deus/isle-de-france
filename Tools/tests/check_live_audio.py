"""Check UE's live SDL disk device after regular play, not a recorder WAV.
The private display can have no speaker. Keep real mixer output separate
from the stereo movie stream, including silent surround channels if present.
"""
from pathlib import Path
import sys,re,numpy as np
base=Path(sys.argv[1]);log=base.with_suffix('.log').read_text(errors='replace')
assert base.with_suffix('.rc').read_text().strip()=='0' and 'LogExit: Exiting.' in log
assert 'SHORE sound live loaded stereo 48 kHz' in log and 'audio device 1 render mode: realtime' in log.lower()
assert 'LogAudioMixerSDL: Error:' not in log and 'Failed to allocate Device Memory' not in log
path=base.with_suffix('.raw')
spec=re.search(r'Writing to file \[(.+?)\], format=F32LE channels=(\d+) freq=48000',log)
assert spec and Path(spec[1]).resolve()==path.resolve(),'no bound audio sink'
x=np.fromfile(path,'<f4').reshape(-1,int(spec[2]));assert x.shape[1]>=2 and np.isfinite(x).all()
rms=np.sqrt(np.mean(x[:,:2]**2,axis=1));assert np.any(rms>.00015)
active=np.flatnonzero(rms>.00015);sig=x[active[0]:active[-1]+1,:2];peak=np.abs(sig).max();print('Seconds with signal',round(len(sig)/48000,2),'peak',round(float(peak),5),'L/R RMS',np.sqrt(np.mean(sig**2,axis=0)))
assert len(sig)>3*48000 and .02<peak<.999 and np.min(np.sqrt(np.mean(sig**2,axis=0)))>.0005
assert np.std(sig[:,0]-sig[:,1])>.0001,'identical channels'
print('Live UE mixer → SDL disk; no physical speaker measurement')
