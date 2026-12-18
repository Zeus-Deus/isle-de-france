"""Lightweight in-world goals for the field playthrough, independent of movement logic."""
from pathlib import Path
import sys,math,json,numpy as np
from scipy.interpolate import CubicHermiteSpline,PchipInterpolator
from scipy.spatial import cKDTree

# Metres in West Shore coordinates. The western shoulder is an invented
# ridge. No coordinates here should be interpreted as a real hiking trail.
NODES=[
 (-4.55,6.37,.581),(-2.87,12.25,.84),(-1.33,16.9,1.08),(-.49,20.72,1.16),(.01,24,1.24),(-.08,28.3,1.38),(-1.74,33.2,1.59),
 (-2.03,39.3,1.94),(1.2,47.8,2.4),(1.04,54.1,2.89),(-4.37,63.4,3.04),(-4.4,72.7,3.91),
 (1.3,80.8,4.7),(1.7,89.2,5.04),(-4.3,99.6,6.09),(-18.5,110.3,6.35),(-21.7,117.6,7.45),
 (-17.7,130.3,8.36),(-21.1,138.6,10.03),(-27.9,141.9,10.42),(-34.2,146.8,10.75),
 (-37.8,155.,11.25),(-45.8,159.1,11.74),(-56.8,160.2,11.97),(-67.4,170.8,11.75),(-69.,179.8,10.59),
 (-73.8,189.5,10.39),(-84.7,197.5,11.54),(-90.7,209.6,13.),(-84.2,224.9,15.75),(-86.5,233.1,17.1),
 (-101.1,246.7,20.3),(-108.8,247.8,21.5),(-123.4,243.3,22.58),(-130.9,246.2,24.3),(-137.2,260.3,26.83),
 (-146.8,266.7,28.14),(-150.9,283.1,29.3),(-143.2,297.2,31.43),(-139.2,312.9,32.19),(-145.7,321.3,34.4),
 (-166.6,330.7,37.05),(-177.3,339.7,39.22),(-180.6,347.,39.82),(-179.02,356.,39.8),(-177.9,362.42,39.9),
 (-177.3,365.86,45.55),(-176.67,369.47,45.88),(-176.4,376.5,46.21),(-185.6,387.6,50.02),(-185.1,394.75,52.4),
 (-174.3,409.24,56.35),(-172.1,421.2,59.67),(-176.2,430.2,62.15),(-193.6,443.7,67.1),(-215.5,445.7,70.67),
 (-226.6,456.3,73.74),(-228.6,468.8,76.21),(-222.5,479.2,79.8),(-214.2,484.3,81.29),(-207.8,492.1,83.8),
 (-210.2,501.4,86.9),(-223.1,514.9,91.57),(-225.5,523.9,94.08),(-215.1,539.8,97.42),(-219.2,548.2,99.55),
 (-242.2,550.7,105.5),(-250.4,559.1,108.27),(-252.1,568.9,108.41),(-248.9,575.,108.6),(-239.,582.2,111.97),
 (-219.7,584.4,117.1),(-210.3,592.1,120.9),(-212.4,601.4,124.01),(-224.7,604.2,126.3),(-245.3,602.4,132.05),
 (-257.6,610.1,135.17),(-257.87,618.7,136.4),(-252.8,624.4,138.73),(-241.8,631.1,142.8),(-232.3,642.7,145.8),
 (-229.,657.1,149.02),(-218.6,666.8,152.6),(-194.25,671.24,157.58),(-187.1,677.6,160.03),(-185.43,685.,160.22),
 (-185.43,689.32,160.38),(-185.43,695.71,171.8),(-185.43,699.48,172.01),(-187.2,705.87,172.6),
 (-198.2,707.8,176.1),(-215.1,706.9,181.),(-223.8,712.,183.97),(-226.1,720.6,186.),(-222.8,728.8,188.4),
 (-208.11,733.13,192.05),(-200.1,744.8,195.63),(-190.,749.02,198.81),(-168.55,747.1,205.2),
 (-153.4,753.8,210.4),(-150.42,760.8,211.76),(-153.6,767.1,213.69),(-172.3,774.06,219.69),(-187.,785.,225.61),
 (-190.4,793.4,227.92),(-189.7,802.2,230.45),(-185.04,808.5,231.3),(-181.81,810.61,231.5),
 (-179.4,812.19,236.61),(-174.2,815.59,236.82),(-166.62,819.47,237.12),(-156.71,820.46,238.04),(-148.43,819.46,240.9),
 (-144.6,813.41,242.63),(-146.34,808.17,244.5),(-154.28,803.75,246.18),(-154.6,800.16,246.31),(-154.54,796.41,246.31)]

# Pairs of close-to-straight crack lines between flat rests.
PITCHES=[(362.42,365.86),(689.32,695.71),(810.61,812.19)]
REST_Y=[24,110.3,189.5,356.,369.47,568.9,685.,699.48,808.5,815.59,800.16]

def sample(step=.208):
    n=np.asarray(NODES,dtype=float);xy=n[:,:2];h=n[:,2]
    dxy=np.diff(xy,axis=0);length=np.linalg.norm(dxy,axis=1);dist=np.r_[0,np.cumsum(length)]
    def index(y):return int(np.flatnonzero(n[:,1]==y)[0])
    pitches=[(index(i),index(j))for i,j in PITCHES]
    stops=[index(v) for v in REST_Y]
    tang=dxy/length[:,None];directions=np.vstack((tang[0],(tang[1:]+tang[:-1])*.5,tang[-1]))
    for i,j in pitches:directions[i:j+1]=tang[i]
    xyline=CubicHermiteSpline(dist,xy,directions)
    dh=PchipInterpolator(dist,h)(dist,1)
    for s in stops:dh[s]=0.
    for i,j in pitches:dh[i:j+1]=0.
    spline=CubicHermiteSpline(dist,h,dh)
    intervals=np.ceil(length/step).astype(int);ends=np.r_[0,np.cumsum(intervals)]
    t=np.concatenate([np.linspace(dist[i],dist[i+1],k,endpoint=False)for i,k in enumerate(intervals)]+[[dist[-1]]])
    line=np.c_[xyline(t),spline(t)]
    return line,ends[np.array(pitches)],ends[stops],ends

class Thread:
    def __init__(self):
        self.points,self.pitches,self.rest,self.nodes=sample();self.plan=self.points[:,:2]
        self.kd=cKDTree(self.plan);v=np.gradient(self.points,axis=0)
        self.d=v/np.linalg.norm(v[:,:2],axis=1)[:,None]
        self.right=np.c_[-self.d[:,1],self.d[:,0]]
        self.s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(self.plan,axis=0),axis=-1))]
        self.belay=np.zeros(len(v));self.gully=np.zeros(len(v))
        for a,b in self.pitches:
            self.belay[a:b+1]=1.
            self.gully=np.maximum(self.gully,np.clip(np.minimum(self.s-self.s[a]+5.,self.s[b]+5.-self.s)*.3,0.,1.))
    def near(self,xy):
        dist,idx=self.kd.query(xy)
        delta=xy-self.plan[idx];across=np.einsum('ij,ij->i',delta,self.right[idx]);up=np.einsum('ij,ij->i',delta,self.d[idx,:2]);up=np.clip(up,-.18,.18)
        d=np.copysign(np.maximum(abs(across),dist-.11),across)
        return idx,self.s[idx]+up,d,self.points[idx,2]+up*self.d[idx,2]
    def save(self,out):
        data=dict(line=self.points.round(5).tolist(),rest=self.rest.tolist(),scrambles=self.pitches.tolist(),junctions=self.nodes.tolist())
        (Path(out)/'trail.json').write_text(json.dumps(data,separators=(',',':')))

if __name__=='__main__':
    route=Thread();q=route.points;print(len(q), 'stations, length',route.s[-1],'Z',q[-1,-1]);print(route.pitches)
    print('Pitch grades and turns, all other grades')
    for i,j in route.pitches:
        print(q[i],q[j],route.d[i:j,2].max())
    i=np.flatnonzero((route.belay<1)&(abs(route.d[:,2])>.48));print(len(i),q[i[:6]])
    for i in route.rest:print(i,q[i],np.ptp(q[i-3:i+4,-1]).round(3))
