"""Decode the deliverable (including audio) and sample the encoded frames, not the editor."""
from pathlib import Path
import cv2,sys,subprocess,json,numpy as np
from proof import contact

def inspect(video,indices,name):
    p=Path(video);root=Path(name).parent/(p.stem+'-decoded');root.mkdir(exist_ok=True)
    cv2.setNumThreads(1);c=cv2.VideoCapture(str(p));frames=[];diff=[];last=None;i=0;fps=c.get(cv2.CAP_PROP_FPS)
    while True:
        ok,b=c.read()
        if not ok:break
        a=cv2.resize(b,(208,117),interpolation=cv2.INTER_AREA).astype('f')
        if i in indices:
            path=root/f'{i:05d}.png';assert cv2.imwrite(str(path),b);frames.append((path,f'{i:04d}     {i/fps:.2f} s'))
        if last is not None:diff.append(np.abs(a-last).mean())
        last=a; i+=1
    c.release();assert len(frames)==len(indices) and last is not None
    contact(frames,name,488,3)
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(p)]));v=info['streams'][0];assert int(v['nb_frames'])==i
    wav=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','f32le','-ac','2','-ar','48000','-vn','-'])
    wave=np.frombuffer(wav,dtype='<f4').reshape(-1,2)
    assert np.abs(len(wave)/48000-i/fps)<.05 and wave.std()>.004 and np.max(np.abs(wave))<=1.
    print(i,'decoded frames at',fps,'mean abs deltas p0/50/100',np.percentile(diff,[0,50,100]),'peak frame',int(np.argmax(diff)+1),'audio peak/rms',np.max(abs(wave)),wave.std())

if __name__=='__main__': inspect(sys.argv[1],list(map(int,sys.argv[3:])),sys.argv[2])
