"""Generate local-space Casuarina equisetifolia meshes and texture tiles."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image


def bark(out):
    root = Path(__file__).parent
    rgb = np.asarray(Image.open(root / 'bark_brown_02_diff_2k.jpg'), np.float32)
    grey = (rgb * [.27, .61, .12]).sum(-1, keepdims=True)
    # Salt bleaching: retain some of the warmth in the clefts.
    aged = .39*rgb + .61*grey + np.array([4, 1, 3])
    Image.fromarray(aged.clip(17, 230).astype('uint8')).save(out/'T_FilaoBark.png', compress_level=2)
    Image.open(root / 'bark_brown_02_nor_dx_2k.jpg').save(out/'T_FilaoBarkN.png', compress_level=2)


from sprays import sprays

from wood import wood

from crown import variants

BUILD = {'bark': bark, 'sprays': sprays, 'wood': wood, **variants}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--only', choices=BUILD)
    parser.add_argument('--native',action='store_true',help='Resolve the lower bole and root surfaces at a 23.5 mm pitch for close inspection')
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for key, producer in BUILD.items():
        if key == args.only or not args.only and key != 'wood':
            if key in variants:producer(args.out,native=args.native)
            else:producer(args.out)
