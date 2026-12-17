"""Encode only the game frames with the originating timebase. Decode every frame again."""
from pathlib import Path
import subprocess,sys,json,hashlib
from fractions import Fraction
p=Path(sys.argv[1]);out=Path(sys.argv[2]);meta=json.loads((p/'take.json').read_text());fps=int(meta['rate'])
assert not out.exists(),f'preserve {out}'
assert len(list(p.glob('view_*.png')))==meta['frames'] and not meta['bench']
audio=p/'shore.wav'
cmd=['ffmpeg','-nostdin','-v','error','-framerate',str(fps),'-start_number','0','-i',str(p/'view_%05d.png')]
if audio.exists():cmd+=['-i',str(audio),'-c:a','aac','-b:a','224k']
cmd+=['-c:v','libx264','-preset','medium','-crf','15','-vf','scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1','-movflags','+faststart',str(out)]
subprocess.run(cmd,check=True)
j=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-count_frames','-of','json',str(out)]))
s=next(s for s in j['streams'] if s['codec_type']=='video');assert (int(s['nb_read_frames']),s['width'],s['height'],Fraction(s['avg_frame_rate']))==(meta['frames'],meta['w'],meta['h'],fps)
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True)
print(out,s['width'],s['height'],s['nb_read_frames'],s['avg_frame_rate'],s['duration'],[s['codec_name'] for s in j['streams']],hashlib.sha256(out.read_bytes()).hexdigest())
