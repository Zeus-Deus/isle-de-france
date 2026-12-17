"""Deeply submerged rock surfaces remain soaked through a dry interval.
The true duty cycle of the adjacent water, not the top of a dark silhouette,
distinguishes the persistently wet faces from those reached only on uprush.
"""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in plan['materials']}
for key in ('M_Basalt','M_Reef','M_Ledge'):
 b=mats[key]['blocks'][0];assert 'sourceCell.b' in b['code'] and 'tidalDuty' in b['code'],'a soaked toe dries out like a high shoulder'
 assert 'tidalDuty' in b['code'][b['code'].index('float rinseMix'):]
mask=cv2.imread(str(p/'T_FootingWater.png'),-1);part=mask[:,:,0][mask[:,:,3]>105]*np.float32(1/255.)
lo,hi=np.percentile(part,[10,95]);print('Duty of independently resolved wet contacts p10/95',lo,hi);assert lo<.5 and hi>.75
