"""Wet prints and retained cloth after walking clear of the lagoon. Same
clock, soles and sunlight, on dry ground, with only wicking disabled.
"""
from pathlib import Path
import sys,json,csv,numpy as np,cv2
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(p,q)]
assert m['route']==n['route']=='emerge' and m['w']==n['w']==1344 and m['wicking']==1 and n['wicking']==0,'no beach return pair'
r=list(csv.DictReader((p/'route.csv').open()));legs=list(csv.DictReader((p/'footing.csv').open()));assert (p/'footing.csv').read_bytes()==(q/'footing.csv').read_bytes()
assert float(r[0]['z'])< -12. and float(r[-1]['z'])>16. and float(r[-1]['pitch'])< -77.
assert int(r[-1]['steps'])>5 and m['prints']>2 and m['ripples']>1
end=legs[-2:];depth=np.array([float(i['damp'])for i in end]);assert np.min(depth)>4 and np.max(depth)<22
frames=[]
for j in range(len(r)-24,len(r),4):
    a,b=[cv2.imread(str(path/f'view_{j:05d}.png')).astype('f')for path in(p,q)]
    assert float(r[j]['z'])>12.
    diff=(b-a).mean(2);legs=diff[345:711,470:872];sky=diff[:245]
    frames.append([np.mean(legs>13),np.mean(abs(sky)>11),np.percentile(legs,98)])
result=np.median(frames,0);print('After leaving the water, wet height cm, darkened shoe area, distance control and delta p98',depth.round(2),np.round(result,5))
assert .025<result[0]<.52 and result[1]<.002 and result[2]>18.,'no readable damp sole and cuff on land'
