"""Exercise the procedural mix rendered from game events, not an added music track."""
from pathlib import Path
import sys,json,wave
import numpy as np
p=Path(sys.argv[1]);assert (p/'shore.wav').exists(),'missing run mix'
meta=json.loads((p/'take.json').read_text())
with wave.open(str(p/'shore.wav')) as f:
    assert f.getframerate()==48000 and f.getsampwidth()==2 and f.getnchannels()==2
    assert abs(meta['frames']*48000/meta['rate']-f.getnframes())<2
    x=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype('f').reshape(-1,2)/32768
    assert np.abs(x).max()<.99 and np.std(x)>.01 and np.std(x[:,0]-x[:,1])>.001
    print('Stereo PCM 48 kHz: seconds, peak dBFS, RMS dBFS, correlation',len(x)/48000,20*np.log10(abs(x).max()),20*np.log10(x.std()),np.corrcoef(x.T)[0,1])
