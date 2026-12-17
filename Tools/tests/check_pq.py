"""Check the local PQ master against every original ShoreLinear frame, including chroma."""
from pathlib import Path
from fractions import Fraction
import hashlib, json, subprocess, sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'editor'))  # also under python -I
from pq import source_frames

p, s = map(Path, sys.argv[1:3])
meta = json.loads((s/'take.json').read_text())


def probe(*args):
    return json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-threads', '3', *args, '-of', 'json', str(p)]))


info = probe('-show_streams', '-show_format', '-count_frames')
v, audio = info['streams']
assert (v['codec_name'], v['profile'], v['pix_fmt'], v['color_range'], v['color_transfer'], v['color_primaries'],
        v['color_space'], v['chroma_location']) == ('hevc', 'Main 10', 'yuv420p10le', 'tv', 'smpte2084', 'bt2020', 'bt2020nc', 'left')
assert (audio['codec_name'], audio['channels'], audio['sample_rate']) == ('aac', 2, '48000')
assert int(v['nb_read_frames']) == meta['frames'] and Fraction(v['avg_frame_rate']) == meta['rate']
h, w = v['height'], v['width']
assert (h, w) == (meta['h'], meta['w']) and h >= 720 and w/h == 16/9
frames = probe('-read_intervals', '%+#1', '-select_streams', 'v', '-show_frames')['frames']
side = {t['side_data_type']: t for t in frames[0]['side_data_list']}
md = side['Mastering display metadata']
assert Fraction(md['max_luminance']) == 1000 and Fraction(md['min_luminance']) == Fraction(1, 10000)
for name, x, y in [('red', 35400, 14600), ('green', 8500, 39850), ('blue', 6550, 2300), ('white_point', 15635, 16450)]:
    assert (Fraction(md[name+'_x']), Fraction(md[name+'_y'])) == (Fraction(x, 50000), Fraction(y, 50000))

# ST 2084 applied to decoded neutral Y' codes, not measured display luminance.
c = np.clip((np.arange(1024)-64)/876, 0., 1.)**(32/2523)
nits = 10000.*(np.maximum(c-3424/4096, 0.)/(2413/128-2392/128*c))**(16384/2610)
cmd = ['ffmpeg', '-v', 'error', '-xerror', '-threads', '3', '-i', str(p), '-map', '0:v:0',
       '-fps_mode', 'passthrough', '-pix_fmt', 'yuv420p10le', '-f', 'rawvideo', '-']
digest = hashlib.sha256()
stat = []
with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
    for i, (planes, target) in enumerate(source_frames(s, meta, digest)):
        raw = proc.stdout.read(h*w*3)
        assert len(raw) == h*w*3, f'truncated frame {i}'
        l = np.frombuffer(raw, '<u2', count=h*w)
        assert l.min() >= 64 and l.max() <= 722 and np.std(l) > 4, f'frame {i}: Y range {l.min()}..{l.max()}'
        assert raw == b''.join(planes), f'frame {i}: decoded Y/Cb/Cr differs from mapped FP16 source'
        stat.append((nits[l.max()], nits[l[::48]].mean(), len(np.unique(l[::40])), *target[2:]))
    assert not proc.stdout.read(1) and proc.wait() == 0
assert len(stat) == meta['frames']
assert info['format']['tags']['comment'] == 'ShoreLinear SHA256 '+digest.hexdigest(), 'different raw frame or linear metadata'
a = np.asarray(stat)
cll, fall = np.rint(a[:, 3:].max(axis=0)).astype(int)
light = side['Content light level metadata']
assert (light['max_content'], light['max_average']) == (cll, fall)
peak, average, codes = a[:, 0].max(), a[:, 1].mean(), np.median(a[:, 2])
print(p.name, len(stat), 'frames, H.265 Main 10, BT.2020 PQ, 1000 nit metadata, AAC stereo.',
      'All mapped Y/Cb/Cr codes match. Source MaxCLL/MaxFALL', cll, fall,
      'Neutral-equivalent peak, average Y display target, median distinct codes/frame', np.round([peak, average, codes], 2))
# Hero presentation requirements are additional to fidelity: never boost a dim take to pass.
assert peak > 770 and average > 18 and codes > 200, 'insufficient hero peak / average / code diversity'
