"""World-space sediment and coastal ecology, 32 texels per metre.

This is material data, not a lightmap. Evaluate at the beach, water and plant
positions before mip generation. Drifts follow the actual branches; wet films
and foam use this as a boundary, and are evaluated on each frame in Unreal.
"""
from pathlib import Path
import sys,json
import numpy as np
import cv2
from scipy.spatial.transform import Rotation
from terrain import coast,sand,smooth
from PIL import Image

W,H,RES=4096,2048,32

def build(d):
    p=Path(d);plan=json.loads((p/'placement.json').read_text());r=np.random.default_rng(5912)
    cv2.setNumThreads(3)
    x=((np.arange(W,dtype='f')+.5)/RES-64)[None,:];y=((np.arange(H,dtype='f')+.5)/RES-36)[:,None]
    edge=y-coast(x)
    def band(sx,sy):
        u=r.standard_normal((max(2,round(64/sy)),max(2,round(128/sx))),dtype='f')
        f=cv2.resize(u,(W,H),interpolation=cv2.INTER_CUBIC)
        return (f-f.mean())/f.std()
    def empty():return np.zeros((H,W),np.float32)
    def splat(a,xx,yy,value):
        i=((xx+64)*RES).astype(int);j=((yy+36)*RES).astype(int)
        live=(i>=0)&(i<W)&(j>=0)&(j<H)
        np.maximum.at(a,(j[live],i[live]),value[live])
    def smooth2(src,sx,sy):return cv2.GaussianBlur(src,(0,0),sigmaX=sx,sigmaY=sy)
    rock=empty();wood=empty();litter=empty();roots=empty();nearby=empty();bush=empty();fall=empty()
    for s in plan['stands']:
        name=s['mesh'];poses=np.asarray(s['poses']);xx,yy,zz=poses[:,:3].T*.01
        if name.startswith(('SM_WrackSargassum','SM_WrackGrass','SM_WrackFinger','SM_WrackColony','SM_WrackShell','SM_WrackWood')):
            splat(wood,xx,yy,poses[:,6]);continue
        if name.startswith(('SM_WrackCone','SM_WrackTwig','SM_WrackNeedles')):
            splat(litter,xx,yy,poses[:,6]);continue
        if name.startswith('SM_Curl'):
            splat(fall,xx,yy,poses[:,6]);continue
        if name.startswith(('SM_Fern','SM_Pervenche','SM_Bush','SM_Scrub')):
            splat(bush,xx,yy,np.clip(poses[:,6]*.42,.25,1.));continue
        if name.endswith('Bark') or name.startswith('SM_Palmwood'):
            splat(roots,xx,yy,poses[:,6]);continue
        if not name.startswith(('SM_Basalt','SM_Reef','SM_Ledge')):continue
        file=p/(name+'.bin');_,n,_,_=np.fromfile(file,'<u4',4)
        verts=np.memmap(file,'<f4',mode='r',offset=16,shape=(n,18))[:,:3]
        # Sample the actual (yawed, scaled, sometimes tilted) upper envelope, not
        # a circle around the scan's pivot. The crest faces, not a bounding box,
        # must modulate the local lee, capillary stains and future foam.
        for pose in poses:
            cx,cy,z,a,b,c,sx,sy,sz=pose
            if abs(cx)>7920 or cy>3800 or cy< -5100:continue
            v=Rotation.from_euler('ZYX',[a,-b,-c],degrees=True).apply(verts[::6]*np.array([sx,sy,sz]))
            v+=np.array([cx,cy,z])*.01;u,w,t=v.T
            land=sand(u,w);weight=smooth(-.11,.029,t-land)
            splat(rock,u,w,weight);splat(nearby,u,w,weight*smooth(-.44,-.06,t))
    swell=band(2.1,1.3);toss=band(.43,.16);fan=band(.097,.05)
    # Salt-tossed, tilted clusters with secondary veins left where a swash stalled.
    ridges=2.1+.205*np.sin(x*.45)+.23*np.sin(x*.62+.61)+.126*swell+.056*toss
    last=np.exp(-((edge-ridges)/(.06+.13*smooth(-1.,1.,toss)))**2)
    banding=last*smooth(-1.3,1.25,band(1.3,.46)+.56*toss+.22*fan)
    wrack=cv2.dilate(wood,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(6,3)))
    stains=smooth2(wrack,5.4,2.4)*1.12+smooth2(wrack,12.,5.2)*.74
    grit=np.clip(.197+.071*swell+.097*toss+.08*fan+.4*banding+.74*stains,0,1)
    reef=cv2.morphologyEx(rock,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13)))
    wash=cv2.morphologyEx(nearby,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    broad=smooth2(reef,12.,10.);soft=smooth2(wash,3.8,4.2)
    ledges=np.clip((.83*soft+.42*broad)*(.93+.08*toss+.045*fan),0.,1.)
    # Darker lagoon-floor seams alternate with pale runs of mobile calcite.
    # The outer beds give way to isolated pieces of rock and algae. Inshore,
    # old oblique swales and the lee of exposed sills trap the darker material.
    currents=band(5.1,3.4)*.79+band(1.1,.94)*.39+band(.29,.31)*.17+.13*swell+.11*fan
    meadow=smooth(-.11,1.26,currents)*smooth(4.,15.,-edge+.31*swell)
    meadow=np.clip(meadow+.54*reef*smooth(.67,2.,-edge),0.,1.)
    lane=.63*np.cos(1.837*x-.956*y+.44*swell)+.32*np.sin(3.49*y+1.79*x+.46*toss)
    old=.56*toss+.31*fan+.37*swell+.34*currents+lane
    pockets=smooth(.52,1.54,old)*(.29+.29*smooth(-.81,.94,toss+.27*fan))
    # Mineral specks and strands remain sparse at the active run-up. Keep
    # both the sand and SLW inputs registered with the actual tide survey.
    pocketZone=smooth(1.89,3.54,-edge+.35*toss)*(1.-smooth(6.7,12.,-edge))
    meadow=np.maximum(meadow,pockets*pocketZone)
    half=cv2.resize(litter,(W//4,H//4),interpolation=cv2.INTER_AREA)
    decay=cv2.resize(smooth2(half,3.1,2.8),(W,H),interpolation=cv2.INTER_CUBIC)
    root=cv2.dilate(roots,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(67,63)))
    shade=np.clip(.93*smooth2(root,14.,15.)+smooth(.002,.026,decay)*(.71+.125*toss+.09*fan),0,1)
    # Store upper-beach detritus in the unused dry portion of the seabed
    # channel. Vegetation sets broad zones; branchlets lodge against root
    # curves and fall in sheltered pockets. Avoid circles around the trunks.
    import collars
    fanbed=empty()
    for _,v in collars.anchors(d):splat(fanbed,v[:,0],v[:,1],np.ones(len(v),'f'))
    brush=cv2.dilate(bush,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(30,22)))
    snag=smooth2(cv2.dilate(fanbed,np.ones((4,5),'u1')),4.,4.)
    needles=smooth2(cv2.dilate(litter,np.ones((7,13),'u1')),4.,3.)
    mulched=smooth2(cv2.dilate(fall,np.ones((7,8),'u1')),5.,4.)
    ground=smooth(5.0,7.39,edge)
    bowl=ground*(.057+.48*smooth2(brush,12.,11.)+.53*mulched+.57*snag+.43*needles)
    local=smooth(-1.35,1.67,.76*toss+.35*fan+.59*swell+.57*band(.24,.34))
    mass=np.clip((.3+.89*local)*(.83*shade*ground+bowl),0.,1.)
    meadow=np.maximum(meadow,mass)
    shade=np.clip(.92*shade+(.66*mulched+.49*snag+.39*smooth2(brush,24.,16.))*ground,0.,1.)
    rgba=np.stack((grit,ledges,meadow,shade),axis=2)
    print('Drift: projected sediment coverage (>0.5) by channel',np.mean(rgba>.5,axis=(0,1)).round(4))
    Image.fromarray(np.uint8(rgba*255+.5)).save(p/'T_Drift.png',compress_level=2)

if __name__=='__main__':build(sys.argv[1])
