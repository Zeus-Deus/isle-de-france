"""Exercise the *same* CPU kernel that feeds the UE water material. Test
standing water, translated sources, an independently moving wave train after
contact, cadence sensitivity, reset, source removal and a complete fade.
"""
from pathlib import Path
import numpy as np,sys,os,subprocess,tempfile,shutil
root=Path(__file__).resolve().parents[2];runtime=root/'Source/Morne'
assert (runtime/'StepBath.h').exists(),'no persistent free-surface state driven by shoe volume'
cc=shutil.which('clang++') or shutil.which('g++');assert cc
with tempfile.TemporaryDirectory() as name:
    exe=Path(name)/'basin'
    subprocess.run([cc,'-std=c++20','-Wall','-Werror','-O2','-I'+str(runtime),str(Path(__file__).with_name('step_bath.cc')),'-o',str(exe)],check=True)
    frames=[np.frombuffer(subprocess.check_output([exe,str(rate)]),'<f4').reshape(-1,128,128) for rate in [24,30,60,120]]
    assert all(x.shape==(21,128,128) and np.isfinite(x).all() for x in frames)
    ref=frames[-1];assert abs(ref[:3]).max()==0 and np.abs(ref[-1]).max()<.00017,'stationary source or failure to decay'
    print('Initial and radiated min/max cm',np.round([[100*f.min(),100*f.max()] for f in ref[3:12:2]],3))
    assert -.064<ref.min()<-.003 and .004<ref.max()<.064
    # The driver stops at 0.8 s, world x=.2, y=0. Sample outward propagation.
    yy,xx=np.mgrid[:128,:128];dist=np.hypot((xx+.5-64)*.02-.2,(yy+.5-64)*.02)
    def radius(f):return np.sum(np.square(f)*dist)/np.sum(np.square(f))
    print('Mean radius of wave energy near release / after 0.4 s',np.round([radius(ref[8]),radius(ref[12])],4))
    assert radius(ref[12])>radius(ref[8])+.095 and abs(ref[12][dist>.32]).max()>.0004,'pressure follows the limb instead of propagating'
    for f in frames[:-1]:
        error=np.linalg.norm(f[3:13]-ref[3:13])/np.linalg.norm(ref[3:13]);print('Cadence relative L2',round(error,4));assert error<.19
