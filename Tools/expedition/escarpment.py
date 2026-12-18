"""Continuous weathered ridge over the existing coast. All units in metres.
The authored path controls a narrow cut in the ground, not a road mesh.
Height and tangent charts for the approach and the steep pitches are shared.
"""
from pathlib import Path
import sys,json
import numpy as np
from scipy.spatial import Delaunay
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter,map_coordinates
from assets import Assets,block,mesh,load
from traverse import Thread
from tideline import Ground
from terrain import coast,sand,smooth

# Arc-length control points are independent of the irregular mesh density.
BROW=np.array([-154.54,796.41,246.31])
DEEP=np.array([-172.,-271.,0.])
BANDS=[15.,114.,228.,352.,477.,596.,698.,759.,842.,1130.]

class Ridge:
    def __init__(self,source):
        self.route=Thread();self.sand=Ground(source)
        self.rng=np.random.default_rng(7440)
        self.wave=self.rng.normal(size=(1024,1024)).astype('f')
        # Radiating buttresses around the original west face. Along the cut,
        # interpolate over a moving window to blend back into the hillside.
        pts=self.route.points;line=self.route.s
        axis=[16,70,130,195,247,310,367,421,488,550,616,674,700,745,800,860,920,1100]
        self.ribs=PchipInterpolator(axis,np.c_[
            [-3,-4,-27,-79,-124,-150,-155,-175,-186,-208,-211,-185,-173,-166,-137,-83,-50,0],
            [1.01,3.8,9.24,10.96,21,32.8,44.5,60,87,104,144,167,174,208,248,274,310,279],
            [45,68,99,122,142,148,174,181,198,181,198,177,177,156,132,97,96,55]],axis=0)
        self.fade=PchipInterpolator([15,40,142,250,367,560,720,815,1000,1130],[0,.0,.08,.36,.78,1.,.98,1.,.35,0.])
        self.plain=PchipInterpolator([15,30,83,140,196,271,350,465,580,680,790,900,1100],[.0,.07,1.3,1.19,2.1,2.86,3.47,6.,13,24,41,68,72])
        # A trace of the undisturbed slope, before eroding the footpath.
        # Interpolate residuals from a broad height trend on several scales.
        # Normalised convolution is continuous across the medial axis of a
        # bend, unlike nearest-segment grading, which makes vertical cracks.
        self.trend=PchipInterpolator([6,50,170,215,345,425,546,615,690,746,798,900],
                                     [.58,2.1,10.7,14.,39.,60.,102.,129.,164.,200.,232.,288.])
        ix=np.rint((pts[:,:2]+[345.,0.])*1.5).astype(int).T[::-1]
        fields=np.zeros((1350,660,2),dtype=float)
        np.add.at(fields,tuple(ix),np.c_[pts[:,2]-self.trend(pts[:,1]),np.ones(len(ix[0]))])
        self.bench=np.zeros(fields.shape[:2]);self.pitch=np.zeros(len(pts))
        for sigma in [28.,10.,4.7]:
            v,w=np.moveaxis(gaussian_filter(fields,(sigma,sigma,0.)),2,0)
            self.bench+=(v/np.maximum(w,1.e-9)-self.bench)*smooth(.0008,.036,w)
        for a,b in self.route.pitches:
            self.pitch=np.maximum(self.pitch,smooth(line[a]-4.,line[a]-.23,line)*smooth(line[b]+4.,line[b]+.23,line))
    def noise(self,x,y,size,phase=0):
        return map_coordinates(self.wave,[(.61*x+.7924*y)/size+phase*37.31,(.7924*x-.61*y)/size+phase*69.21],order=3,mode='grid-wrap',prefilter=False)
    def bed(self,xy):
        x,y=xy.T;off=y-coast(x)
        i,station,cross,on_path=self.route.near(xy);d=abs(cross)
        n=self.noise
        centre,crest,width=self.ribs(y).T
        rip=n(x,y,39,2)+.54*n(x,y,13,7)+.21*n(x,y,4.4,8)
        low=2.+self.plain(y)*(.94+.33*rip)
        broad=centre+np.minimum(22.,np.maximum(.05,(y-70.)*.063))*n(x,y,81,4)
        skew=(x-broad)/width
        folds=np.exp(-.45*abs(skew)**2.16)
        low+=folds*((crest-low)*(1.+rip*.052)+.62*rip)
        # Old lava baffles form spurs running down to the shore. Large faces
        # should read as connected geology from the water, not single rocks.
        toe=self.fade(y);grain=n(x,y,7.3,3);run=x-6.75*grain+.064*y
        scarp=.38*np.cos(.15*run)+.31*np.sin(.107*run+.011*y)+.45*n(x,y*.49,18,16)
        raw=low+folds*toe*(9.6*scarp+5.4*rip+3.3*np.tanh(2.4*grain))
        # Start underneath the original foreshore. Seat where the high-
        # resolution contact mesh and the new soil overlap at the gate.
        shore=self.sand.height(np.clip(x,-844,844),np.clip(y,-12,274))
        shelf=shore-.087+.047*n(x,y,2.8,3)
        start=np.maximum(15.8,16.+1.8*rip)
        join=smooth(start,np.maximum(start+5.,26.+3.1*grain),off)
        raw=shelf+(np.maximum(raw,shore+.2)-shelf)*join
        # Vary trail width by drainage and underlying substrate, not per mesh.
        apron=smooth(15.7,23.,y);mountain=smooth(320.,692.,station)
        arms=self.pitch[i];wind=n(x,y,.429,11);flow=n(x,y,1.95,6)
        cut=np.clip(1.02+.122*np.sin(station*.41)+.189*np.cos(.183*station)-.21*mountain+.16*flow+.068*wind,.595,1.45)
        rest=np.exp(-np.square(np.min(abs(station[:,None]-self.route.s[self.route.rest]),axis=1)/3.2))
        cut+=.628*rest
        cut*=1.-.25*arms
        # Crossfall edges, seedling pockets and broken seams. The traversable
        # bed is never flattened outside the tread or separated from its lip.
        rim=smooth(cut*.47,cut*1.52,d)
        shoulder=smooth(.41,2.3,d)
        bank=shoulder*(.22+.16*mountain)*np.tanh(.51*grain+.46*flow+np.sin(.32*station))
        stony=smooth(300.,890.,station)
        cutZ=on_path+bank+.048*rim+.021*wind*rim
        # The vertical run of the pitch continues into solid shoulder rock,
        # not a narrow freestanding wall. A dry, V-shaped runnel at its foot.
        rock_ditch=arms*(.04*wind+.11*flow+1.23)*smooth(.45,2.62,d)
        cutZ+=rock_ditch
        wing=np.clip(.26*toe+.18*scarp+.24*grain,-.26,.62)
        cutZ+=np.clip(cross,-1.7,1.7)*wing*shoulder*.4
        # Low-pass around adjacent levels of the folded track: the distance
        # bisector must not become a cliff. Blend out before the next turn.
        collar=1.-smooth(np.maximum(1.,cut)+.05,4.18+.56*rest,d)
        island=1.-smooth(5.,26.+22.*mountain,d)
        recess=map_coordinates(self.bench,[1.5*y,1.5*(x+345.)],order=1,mode='nearest',prefilter=False)
        ridge=self.trend(y)+recess+(.06+.16*toe)*flow+(.34+.91*toe)*grain
        # A low frequency shoulder, not amplified 43 cm ripples on 63 cm
        # triangles. Discrete splinters of rock are planted above this skin.
        ridge+=.22*toe*np.sin(.536*x-.231*y+1.37*flow)+toe*.097*wind
        raw=raw+island*(ridge-raw)*apron
        height=raw+(cutZ-raw)*collar*apron
        height+=apron*((.023+.031*rim)*n(x,y,.34,2)+(.009+.008*rim)*n(x,y,.158,4)+.0036*n(x,y,.092,1))
        # Flatten two square metres at the rig. The foreground falls away
        # towards the channel. The view and the ascent use the same surface.
        dx=x-BROW[0];dy=y-BROW[1];r=np.hypot(dx,dy)
        edge=dy+.074*dx+.64*n(x,y,4.5,4)
        ledge=BROW[2]+.025*wind+.062*flow+.018*dx+.011*dy
        height+=(ledge-height)*smooth(5.3,1.13,r)
        fan=smooth(29.+.29*np.maximum(-dy,0.),3.,abs(dx))
        relief=smooth(-1.48,-4.26,edge)*smooth(2.,6.,d)
        clear=BROW[2]+.292*dy-4.9*relief-.17*abs(dx)
        height+=np.minimum(0.,clear-height)*fan*relief*smooth(-270.,-183.,dy)
        # Collapse outer boundary beneath existing terrain, never towards
        # the walk. The upper face is buried inside the massif to the east.
        fringe=(1.-smooth(1010.,1129.,y))*(1.-smooth(812.,901.,abs(x)))
        height=-9.+fringe*(height+9.)
        # Sand keeps the measured colour and its contact layer at the gate.
        # A soft maximum buries the landward edge of the old skin further in;
        # otherwise a dune briefly punches a white hole through the new bed.
        inlet=smooth(17.,25.,y)*smooth(64.,48.,y)*smooth(46.,18.,abs(x))
        layer=shore+.087+.019*flow-height
        height+=.5*(layer+np.sqrt(.0169+layer*layer))*inlet
        height=np.where(off<13.,np.minimum(height,shore-.12),height)
        tread=(1.-smooth(cut*.56,cut*1.22,d))*apron
        rock=np.clip(.04+.2*grain+.25*flow+.1*wind+stony*.41+.77*self.route.gully[i]+.65*smooth(8.,3.,r),.0,1.)
        wash=np.exp(-((y-189.+(x+73.)*.38-2.3*flow)/3.81)**2)*smooth(45.,12.,abs(x+73.))
        rock=np.maximum(rock,.94*wash)
        return height,np.c_[tread,rock],np.c_[np.clip(.48+.19*rip+.14*grain+.12*flow,0.,1.),np.clip(.59+.22*n(x,y,2.34,4)+.122*wind,0,1),np.clip(.52+.3*n(x,y,6.32,9),0.,1.),np.clip(.5+.264*flow,0.,1.)]
    def measure(self,x,y):
        shape=np.broadcast(x,y).shape
        pts=np.stack(np.broadcast_arrays(x,y),axis=-1).reshape(-1,2)
        return self.bed(pts)[0].reshape(shape)
    def cloud(self,y0,y1):
        points=[];rng=self.rng
        # Equal samples on either side of every join. Delaunay on each piece
        # is free to follow the irregular tread away from the straight edges.
        def line(y):
            x=np.arange(-912.,912.01,.125);xy=np.c_[x,np.full(len(x),y)]
            d=self.route.kd.query(xy)[0];keep=np.arange(len(x))%64==0
            for dist,pitch in [(147,16),(50,8),(14,4),(4,1)]:keep|=(d<dist)&(np.arange(len(x))%pitch==0)
            if y<28:keep|=(abs(x)<64.)&(np.arange(len(x))%2==0)
            return xy[keep]
        points.extend((line(y0),line(y1)))
        # Refine only where a viewer can stand. Nested strips have no gap:
        # outside a switchback a sample belongs to the nearest piece of tread.
        for lo,hi,pitch in [(146,np.inf,9.),(53,146,3.36),(16,53,1.57),(5,16,.63),(1.6,5,.254),(-1,1.6,.135)]:
            xlo=-912.;xhi=912.
            if np.isfinite(hi):
                k=self.route.plan;local=k[(k[:,1]>y0-hi-.4)&(k[:,1]<y1+hi+.4)]
                if len(local)==0:continue
                xlo=np.min(local[:,0])-hi-.2;xhi=np.max(local[:,0])+hi+.2
            x=np.arange(xlo+.43*pitch,xhi,pitch)
            rows=np.arange(y0+.57*pitch,y1-.23*pitch,pitch)
            a,b=np.meshgrid(x,rows);xy=np.stack((a,b),-1).reshape(-1,2)
            xy+=rng.uniform(-.255,.255,size=xy.shape)*pitch
            d=self.route.kd.query(xy)[0];sel=(d>=lo)&(d<hi)&(xy[:,1]<y1-.004)&(xy[:,1]>y0+.004)&(abs(xy[:,0])<912.)
            if y0<50. and pitch>.7:sel&=~((xy[:,1]<40.)&(abs(xy[:,0])<65.))
            points.append(xy[sel]);del xy,a,b
        if y0<50.:
            a,b=np.mgrid[-66:66:.282,15.2:40.45:.245];xy=np.stack((a,b),-1).reshape(-1,2);xy+=rng.uniform(-.055,.055,size=xy.shape)
            points.append(xy[self.route.kd.query(xy)[0]>4.98])
        # At a hand transition resolve the cracking and lip at a finer scale.
        for a,b in self.route.pitches:
            X,Y=self.route.plan[a];x,y=self.route.plan[b]
            if min(Y,y)>y1 or max(Y,y)<y0:continue
            u,v=np.mgrid[min(X,x)-2:max(X,x)+2:.059,min(Y,y)-1.4:max(Y,y)+1.4:.059]
            xy=np.stack((u,v),-1).reshape(-1,2);xy+=rng.uniform(-.012,.012,size=xy.shape);points.append(xy)
        return np.vstack(points)
    def section(self,lib,j,y0,y1):
        p=self.cloud(y0,y1);tri=Delaunay(p).simplices
        z,uv1,c=self.bed(p);q=np.c_[p,z]
        # Remove no triangles except degenerates. The actual UE collision mesh
        # follows the visual terrain; not a tube that teleports between sites.
        lib.add('SM_SpurBed%02d'%j,'M_SpurBed',q,tri,uv=p/2.,uv1=uv1,c=c,nanite=True,collision=True)
    def compile(self,lib):
        self.route.save(lib.d)
        for j,(a,b) in enumerate(zip(BANDS,BANDS[1:])):self.section(lib,j,a,b)

if __name__=='__main__':
    lib=Assets(sys.argv[1]);ridge=Ridge(Path(sys.argv[2]));ridge.compile(lib);lib.commit()
