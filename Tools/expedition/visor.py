"""What the wearer sees of the launch's own mask: its rim, out of focus at the edge of sight.

Each eye loses the far side of the frame behind the nose, and the other eye
has it, so only what is hidden from both is dark. Drawn once from the mesh.
"""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, label
from assets import Assets, block
import secondstage

# The map is as wide as the view, and tall enough to hold the lower rim,
# which passes the eyes when the mask is drawn down. The eyes: millimetres behind the middle of the
# mask, half the gap between them, and the pupil that softens the edge.
SIZE, FOV = (480, 720), 88.
BACK, APART, PUPIL = 12., 32., 2.6


def frame():
    """Triangles of everything but the two panes."""
    k = secondstage.Yard()
    secondstage.mask(k)
    kept, panes = [], 0
    for p, t, *_ in k.parts:
        # A pane bulges less than a millimetre off one sloping plane.
        plane = p[:, 0]+.142*abs(p[:, 1])-.057*p[:, 2]
        if len(p) > 40 and np.ptp(plane) < 2 and p[:, 0].min() > 12 and np.ptp(p[:, 1]) > 3 and abs(p[:, 1]).max() < 70:
            panes += 1
            continue
        kept.append(p[np.asarray(t)-np.asarray(t).min()])
    assert panes >= 4, 'the panes were not found and would black out the view'
    return np.concatenate(kept)


def shade(tri, eye, near=.4):
    """What stands between one point and the view."""
    w, h = SIZE
    im = Image.new('L', SIZE)
    pen = ImageDraw.Draw(im)
    f = w/2/np.tan(np.radians(FOV/2))
    for q in tri-eye:
        if q[:, 0].max() < near:
            continue
        if q[:, 0].min() < near:
            cut = []
            for a, b in zip(q, np.roll(q, -1, 0)):
                if a[0] >= near:
                    cut.append(a)
                if (a[0] >= near) != (b[0] >= near):
                    cut.append(a+(b-a)*(near-a[0])/(b[0]-a[0]))
            q = np.array(cut)
        s = np.c_[w/2+f*q[:, 1]/q[:, 0], h/2-f*q[:, 2]/q[:, 0]]
        if (s.max(0) < 0).any() or (s.min(0) > SIZE).any():
            continue
        pen.polygon([tuple(v) for v in np.clip(s, -4000, 4000)], fill=1)
    return np.asarray(im, float)


def rim():
    tri = frame()
    ring = [(0., 0.)]+[(PUPIL*r*np.cos(a), PUPIL*r*np.sin(a)) for r, n in ((.5, 6), (1., 10)) for a in np.arange(n)*2*np.pi/n]
    eyes = [np.mean([shade(tri, np.array([-BACK, side*APART+a, b])) for a, b in ring], 0) for side in (-1, 1)]
    both = np.minimum(*eyes)
    both = (both+both[:, ::-1])/2
    # Slits between the nose pocket and the cheek seal are pressed shut on a
    # face, soft edges and all. Only the opening one looks through is left.
    piece, n = label(both < .999)
    size = np.bincount(piece.ravel(), minlength=n+1)
    size[0] = 0
    both[piece != size.argmax()] = 1.
    both = gaussian_filter(both, 3., mode='nearest')
    return (both+both[:, ::-1])/2


def build(lib):
    grey = np.round(255*rim()).astype('uint8')
    Image.fromarray(np.repeat(grey[..., None], 3, 2)).save(lib.d/'T_MaskRim.png')
    lib.texture('T_MaskRim', 'cascade')
    body = (Path(__file__).parent/'shaders'/'visor.hlsl').read_text(encoding='ascii')
    lib.material('M_Visor', block('The rim of the mask, worn', body, 'Glow', Air='SceneInput', Rim='T_MaskRim',
                                  Above='S:6', Reach='S:1'), kind='visor')


if __name__ == '__main__':
    output = Assets(sys.argv[1])
    build(output)
    output.commit()
