"""Local 1000-nit Rec.2100 PQ master from ShoreLinear FP16 only, never SDR."""
from pathlib import Path
import hashlib, json, subprocess, sys, tempfile
import numpy as np


def _grade(rgb):
    # Exposed linear Rec.709 (D65). Roll the luminance, then compress chroma
    # towards neutral only where needed to fit the 1000-nit BT.2020 volume.
    lum = np.maximum(rgb @ np.array([.212639, .715169, .072192], 'f'), 0.)
    cd = -1000. * np.expm1(-.238 * lum)
    mapped = rgb * (cd / np.maximum(lum, 1.e-12))[..., None]
    wide = mapped @ np.array([[.627404, .069097, .016391], [.329282, .919540, .088013],
                              [.043314, .011362, .895595]], 'f')
    peak = np.maximum(np.maximum(wide[..., 0], wide[..., 1]), wide[..., 2])
    scale = np.minimum((1000. - cd) / np.maximum(peak - cd, 1.e-7), 1.)
    wide = cd[..., None] + (wide - cd[..., None]) * scale[..., None]
    f = np.clip(wide * .0001, 0., .1) ** (2610./16384.)
    pq = ((3424./4096. + 2413./128.*f) / (1. + 2392./128.*f)) ** (2523./32.)
    return pq, cd, np.minimum(peak, 1000.)


def mapframe(rgb, exposure):
    pq, cd, _ = _grade(rgb * exposure)
    return np.uint16(pq*65535. + .5), float(cd.mean()), float(cd.max())


def yuv420(pq):
    # BT.2020 non-constant luminance, limited range, left-sited chroma.
    # 1000 nits is code 722.6005; 723 already represents 1004.2 nits.
    y = pq @ np.array([.2627, .6780, .0593], 'f')
    luma = np.minimum(np.rint(64. + 876.*y), 722.)

    def chroma(channel, factor):
        c = (channel - y) * (896. / factor)
        c = .5 * (c[::2] + c[1::2])
        left, right = c[:, ::2], c[:, 1::2]
        # [1 2 1]/4 horizontally with replicated left edge, centred vertically.
        sample = .5 * left + .25 * right
        sample[:, 1:] += .25 * right[:, :-1]
        sample[:, 0] += .25 * left[:, 0]
        return np.rint(sample)

    u, v = chroma(pq[..., 2], 1.8814), chroma(pq[..., 0], 1.4746)
    # A saturated neighbour can tint a white glint *after* 4:2:0 upsampling.
    # Limit only shared chroma whose bilinear footprint crosses the ceiling.
    m = np.maximum(luma[:, ::2], luma[:, 1::2])
    m[:, 1:] = np.maximum(m[:, 1:], luma[:, 1:-1:2])
    high = np.maximum(m[::2], m[1::2])
    high[1:] = np.maximum(high[1:], m[1:-1:2])
    high[:-1] = np.maximum(high[:-1], m[2::2])
    r, b = v*(1.4746*876/896), u*(1.8814*876/896)
    spread = np.maximum(np.maximum(r, b), -(.2627*r + .0593*b)/.678)
    # Reserve one code for rounding only on affected samples.
    scale = np.where(high + spread > 722.6, np.maximum(721.6 - high, 0.) / np.maximum(spread, .01), 1.)
    return tuple(a.astype('<u2') for a in (luma, 512 + np.rint(u*scale), 512 + np.rint(v*scale)))


def source_frames(p, sess, digest):
    h, w, n = sess['h'], sess['w'], sess['frames']
    manifest = (p/'linear.jsonl').read_bytes()
    rows = manifest.splitlines()
    if n < 1 or len(rows) != n or len(list(p.glob('linear_*.rgba16f'))) != n or h%2 or w%2:
        raise ValueError('incomplete or invalid FP16 take')
    digest.update(manifest)
    for i, row in enumerate(rows):
        m = json.loads(row)
        if (m['frame'], m['w'], m['h']) != (i, w, h) or not 0 < m['pre_exposure'] < float('inf'):
            raise ValueError(f'bad linear metadata at frame {i}')
        raw = (p/f'linear_{i:05d}.rgba16f').read_bytes()
        digest.update(raw)
        # ShoreLinear already stores scene RGB * pre_exposure. Equivalent to
        # linear.scene(p,i) * pre_exposure, without the divide/multiply roundtrip.
        rgb = np.frombuffer(raw, '<f2').reshape(h, w, 4)[..., :3].astype('f')
        if not np.isfinite(rgb).all():
            raise ValueError(f'non-finite scene colour at frame {i}')
        pq, cd, peak = _grade(rgb)
        yield yuv420(pq), (float(cd.mean()), float(cd.max()), float(peak.max()), float(peak.mean(dtype='d')))


def encode(p, out):
    if out.exists():
        raise FileExistsError(out)
    sess = json.loads((p/'take.json').read_text())
    h, w, rate, n = sess['h'], sess['w'], sess['rate'], sess['frames']
    digest = hashlib.sha256()
    expected = hashlib.sha256()
    report = []
    # HDR10 SEI precedes the first frame. Spool once (3 bytes/pixel) beside
    # the output to measure real pre-encode MaxRGB MaxCLL/MaxFALL, not Y'.
    with tempfile.TemporaryFile(dir=out.parent) as spool:
        for planes, stats in source_frames(p, sess, digest):
            report.append(stats)
            for plane in planes:
                expected.update(plane)
                spool.write(plane)
        spool.seek(0)
        mean, peak, cll, fall = np.max(report, axis=0)
        # Also declare the raw input: otherwise FFmpeg may auto-convert the
        # already BT.2020 codes a second time from an assumed SD matrix.
        colour = ['-colorspace', 'bt2020nc', '-color_trc', 'smpte2084', '-color_primaries', 'bt2020',
                  '-color_range', 'tv', '-chroma_sample_location', 'left']
        cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-n', '-f', 'rawvideo', '-pix_fmt', 'yuv420p10le',
               '-s', f'{w}x{h}', '-r', str(rate), *colour, '-i', '-']
        if (p/'shore.wav').exists():
            cmd += ['-i', str(p/'shore.wav'), '-c:a', 'aac', '-b:a', '224k']
        # Local master: bypass lossy transform ringing, not the 4:2:0 conversion.
        params = ('pools=4:frame-threads=2:log-level=error:lossless=1:colorprim=bt2020:'
                  'transfer=smpte2084:colormatrix=bt2020nc:chromaloc=0:hdr10=1:'
                  'master-display=G(8500,39850)B(6550,2300)R(35400,14600)WP(15635,16450)L(10000000,1):'
                  f'max-cll={round(cll)},{round(fall)}')
        cmd += [*colour, '-c:v', 'libx265', '-preset', 'superfast',
                '-tag:v', 'hvc1', '-x265-params', params, '-metadata', 'comment=ShoreLinear SHA256 '+digest.hexdigest(),
                '-movflags', '+faststart', str(out)]
        subprocess.run(cmd, stdin=spool, check=True)
    data = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-threads', '3', '-count_frames',
                                               '-show_streams', '-of', 'json', str(out)]))
    v = data['streams'][0]
    assert (v['pix_fmt'], v['color_primaries'], v['color_transfer'], int(v['nb_read_frames'])) == ('yuv420p10le', 'bt2020', 'smpte2084', n)
    check = ['ffmpeg', '-v', 'error', '-xerror', '-threads', '3', '-i', str(out), '-map', '0:v:0',
             '-fps_mode', 'passthrough', '-f', 'hash', '-hash', 'sha256', '-']
    if (p/'shore.wav').exists():
        check += ['-map', '0:a:0', '-f', 'null', '-']
    if subprocess.check_output(check, text=True).strip() != 'SHA256='+expected.hexdigest():
        raise ValueError('decoded video differs from mapped Y/Cb/Cr')
    print(n, rate, v['pix_fmt'], v['color_primaries'], v['color_transfer'], 'peak frame-mean and peak target nits',
          mean, peak, 'source MaxCLL/MaxFALL', round(cll), round(fall))


if __name__ == '__main__':
    encode(Path(sys.argv[1]), Path(sys.argv[2]))
