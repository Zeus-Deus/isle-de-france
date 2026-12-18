"""A low-pass of the offshore wind field must not tilt the whole ocean.
Use each *actual* base texture's coarsest mip and the emitted expression.
"""
from pathlib import Path
import sys,json,re,numpy as np
from PIL import Image
survey,base=map(Path,sys.argv[1:]);m=json.loads((survey/'manifest.json').read_text());o=next(k for k in m['materials'] if k['name']=='M_WestPass')['blocks'][0]
code=o['code'];expr=code.split('float2 relief=',1)[1].split(';',1)[0];res=np.zeros(2)
for v,source,pair in [('wideSea','Chop','xy'),('gale','Rafts','rg'),('backwash','Films','br')]:
 sample=np.asarray(Image.open(base/(o['inputs'][source]+'.png'))).mean((0,1))/255.
 values=sample[['rgba'.index(c)for c in pair.replace('x','r').replace('y','g')]]
 match=re.search(r'([.\d]+)\*\('+v+r'\.'+pair+r'-(?:float2\()?([.\d]+)(?:,([.\d]+))?',expr);assert match,v
 a,x,y=match.groups();res+=float(a)*(values-np.array([float(x),float(y or x)]))
print('Average tangent tilt in degrees',np.rad2deg(np.arctan(res)).round(3));assert np.linalg.norm(res)<.001,'biased foam channels used as normals'
