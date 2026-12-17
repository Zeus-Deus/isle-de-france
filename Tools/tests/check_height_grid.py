"""Runtime depth sample grid is a decimation of the actual 2D chart,
not an amplitude guess. Keep spatial registration and periodic phase exact.
"""
import sys,cv2,numpy as np,struct
from pathlib import Path
src=Path(sys.argv[1]);field=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parents[2]/'Content'/'Field'
f=field/'Runup.hgt';assert f.is_file(),'no physical shoreline depth available for walking'
with f.open('rb') as file:
    header=file.read(24);magic,w,h,n,period,dx=struct.unpack('<4sIIIff',header);assert magic==b'SEA1' and (w,h,n,period,dx)==(256,64,512,24.,.125)
    frames=np.frombuffer(file.read(),dtype='u1').reshape(n,h,w)
img=cv2.imread(str(src/'T_Channels.png'),-1);red=img.reshape(32,128,16,512,4).transpose(0,2,1,3,4).reshape(512,128,512,4)[:,:,:,2]
mean=red.reshape(512,h,2,w,2).mean((2,4));assert np.max(abs(frames-mean))<=.5
assert f.stat().st_size==24+256*64*512
print('512 matching 2D runup states (R8), max rounding error in mm',np.max(abs(frames-mean))*.5/255.*1000)
