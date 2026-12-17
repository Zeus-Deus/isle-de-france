"""Summarize physical sampling and the percentile span without using tone-mapped colours."""
from pathlib import Path
import sys,numpy as np,json
from linear import scene

def measure(d,index=0):
    rgb,m=scene(d,index); y=rgb@np.array([.212639,.715169,.072192],dtype='f');assert np.isfinite(y).all()
    v=np.percentile(y,[.1,1,25,50,90,99,99.9,99.99,100])
    stats={'frame':index,'operator':'UE scene-linear Y after pre-exposure removal, Rec.709 working primaries',
           'y_percentiles':dict(zip(['0.1','1','25','50','90','99','99.9','99.99','100'],[float(x) for x in v])),
           'log2_y_p999_over_p01':float(np.log2(v[6]/v[1])) if v[1]>0 else None,
           'max_to_median_stops':float(np.log2(v[-1]/v[3])), 'pre_exposure':m['pre_exposure']}
    return stats
if __name__=='__main__':
    for path in sys.argv[1:]:
        d=Path(path);s=measure(d);print(d.name,json.dumps(s));(d/'luminance.json').write_text(json.dumps(s,indent=2))
