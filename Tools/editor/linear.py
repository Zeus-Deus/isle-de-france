"""Write portable scene-referred OpenEXRs from 5.9's measured half-float viewport."""
from pathlib import Path
import sys,json,numpy as np,OpenEXR

def scene(d,i=0):
    info=json.loads((d/'linear.jsonl').read_text().splitlines()[i])
    assert info['frame']==i
    return np.fromfile(d/f'linear_{i:05d}.rgba16f','<f2').reshape(info['h'],info['w'],4)[:,:,:3].astype('f')/info['pre_exposure'],info


def save(d,file,i=0):
    rgb,m=scene(d,i); assert np.isfinite(rgb).all()
    header={'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage,
        'comments':'Le Morne | Unreal Engine, scene linear Rec.709 (D65); original pre-exposure removed, before bloom and film curve.',
        'chromaticities':(.64,.33,.30,.60,.15,.06,.3127,.329),'uePreExposure':float(m['pre_exposure'])}
    with OpenEXR.File(header,{'RGB': np.ascontiguousarray(rgb)}) as exr: exr.write(str(file))
    with OpenEXR.File(str(file)) as read:
        check=read.channels()['RGB'].pixels
        assert np.array_equal(check,rgb)
    print(file,tuple(rgb.shape),m, 'RGB p50, p99, max',np.percentile(rgb,[50,99,100]))
if __name__=='__main__':save(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 0)
