"""Write a CPU-readable height chart from the exact authored water field.
The walking code must not stall rendering to fetch a GPU texel. Keep all 512
phases; average 2x2 contiguous spatial cells per sample, never across frames.
"""
from pathlib import Path
import sys,struct,cv2,numpy as np


def export(src,out):
    chart=cv2.imread(str(src/'T_Channels.png'),cv2.IMREAD_UNCHANGED)
    if chart is None or chart.shape!=(4096,8192,4) or chart.dtype!=np.uint8:
        raise ValueError('Missing two-dimensional swash: run coast/flume first')
    red=chart[:,:,2].reshape(32,128,16,512).transpose(0,2,1,3)
    samples=red.reshape(512,64,2,256,2).sum((2,4),dtype='u2')
    path=out/'Runup.hgt';out.mkdir(parents=True,exist_ok=True)
    with path.open('wb') as f:
        f.write(struct.pack('<4sIIIff',b'SEA1',256,64,512,24.,.125))
        ((samples+2)//4).astype('u1').tofile(f)
    print(path.name, samples.shape, 'cell-centred mean surface, metres; loop in seconds')


if __name__=='__main__':
    export(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parents[2]/'Content'/'Field')
