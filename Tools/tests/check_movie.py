"""Detect crop rejection, repeated frames and hard cuts in an exported walkthrough.
Decode all frames; no smoothing or rewriting. This supplements visual review."""
from pathlib import Path
import sys,json,subprocess,csv,hashlib,cv2,numpy as np
video=Path(sys.argv[1]);p=Path(sys.argv[2]);meta=json.loads((p/'take.json').read_text());fps=int(meta['rate']);src=list(csv.DictReader((p/'route.csv').open()));assert not meta['bench']
stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)]))
s,a=stream['streams'];assert s['codec_name']=='h264' and a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='48000'
assert s['color_space']=='bt709' and s['color_primaries']=='bt709' and s['color_transfer']=='bt709' and s['pix_fmt']=='yuv420p'
assert abs(float(s['duration'])-len(src)/fps)<.002 and abs(float(s['duration'])-float(a['duration']))<.03
cap=cv2.VideoCapture(str(video));i=0;prior=None;cut=[];dist=[];lum=[];err=[];pts=[]
while True:
    ok,x=cap.read()
    if not ok:break
    assert x.shape==(meta['h'],meta['w'],3)
    pts.append(cap.get(cv2.CAP_PROP_POS_MSEC));cur=cv2.resize(x,(320,180),interpolation=cv2.INTER_AREA).astype('f')
    if prior is not None:
        d=abs(prior-cur);dist.append(d.mean());cut.append(float((d.max(axis=2)>90).mean()))
    lum.append(cur.mean())
    if i%fps==0 or i==len(src)-1:
        f=cv2.imread(str(p/f'view_{i:05d}.png'));ref=cv2.resize(f,(320,180),interpolation=cv2.INTER_AREA).astype('f');err.append((i,abs(cur-ref).mean()))
    prior=cur;i+=1
cap.release();assert len(src)==i==meta['frames'];assert np.max(abs(np.diff(pts)-1000./fps))<.2
stats={'frames':i,'rate':fps,'source_seconds':i/fps,'A_V_ms':(float(s['duration'])-float(a['duration']))*1000.,'max_thumbnail_error':float(max(e for _,e in err)),'max_discontinuity_fraction':float(max(cut)),'largest_change':int(np.argmax(dist)+1),'avg_luma_bounds':[float(min(lum)),float(max(lum))],'identical_decoded_pairs':int((np.array(dist)==0.).sum()),'frame_change_p005_50_99_max':np.percentile(dist,[.05,50,99,100]).tolist(),'sha256':hashlib.file_digest(video.open('rb'),'sha256').hexdigest()}
print(stats)
assert min(lum)>17 and max(lum)<245 and stats['max_thumbnail_error']<4.2 and stats['identical_decoded_pairs']==0
if meta['route']=='ramble':assert max(cut)<.25 and max(dist)<43.0
(video.with_suffix('.review.json')).write_text(json.dumps(stats,indent=2))
