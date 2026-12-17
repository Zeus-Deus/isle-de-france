"""Lossless parallel transcode of native BGRA frames; only full, closed takes are accepted."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2,numpy as np,json,sys

def convert(p):
    m=json.loads((p/'take.json').read_text()); fs=sorted(p.glob('view_*.bgra')); assert len(fs)==m['frames'] and not m['bench']
    cv2.setNumThreads(1)
    def decode(pair):
        i,f=pair
        assert f.name==f'view_{i:05d}.bgra' and f.stat().st_size==m['h']*m['w']*4
        raw=np.memmap(f,'u1',mode='r',shape=(m['h'],m['w'],4))
        png=f.with_suffix('.png'); assert np.all(raw[:,:,3]==255)
        if not png.exists():
            target=f.with_suffix('.part.png')
            assert cv2.imwrite(str(target),raw,[cv2.IMWRITE_PNG_COMPRESSION,1,cv2.IMWRITE_PNG_STRATEGY,cv2.IMWRITE_PNG_STRATEGY_RLE]);target.rename(png)
        assert np.array_equal(cv2.imread(str(png),cv2.IMREAD_UNCHANGED),raw)
    with ThreadPoolExecutor(5) as pool:list(pool.map(decode,enumerate(fs)))
    print(len(fs),'lossless BGRA frames -> RGBA PNG verified by full decode')

if __name__=='__main__':convert(Path(sys.argv[1]))
