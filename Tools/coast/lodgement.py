"""Dry/swash aeolian ridges generated from actual rock contact. Sample the
map in metres. Only the sand outside the scanned rock footprint is shaded;
the hydraulic datum and all traversable geometry stay fixed. All directions
are world coordinates. R,G hold slopes, B shell/oxide deposits, A proximity.
"""
from pathlib import Path
import sys,json,numpy as np,cv2
from PIL import Image
from scipy.spatial.transform import Rotation
from scipy.ndimage import distance_transform_edt,gaussian_filter
from tideline import Ground
from terrain import coast
from wetrim import project


def drift_traps(p,plan,bed,rgba,res):
    """Settle a thin, uneven crescent of shell flour against the low points
    of the bigger pieces of wood and coral. Never sink the whole silhouette:
    the tips of a fork and the undersides of tall branches stay clear.
    Reuse the dry, vacant parts of the stone map, not another sampler.
    """
    h,w=bed.shape;seeds=np.zeros_like(bed);r=np.random.default_rng(95464)
    for stand in plan['stands']:
        name=stand['mesh']
        if not name.startswith(('SM_WrackWood','SM_WrackColony','SM_WrackFinger')):continue
        file=p/(name+'.bin');_,num,_,_=np.fromfile(file,'<u4',4)
        mesh=np.memmap(file,'<f4',mode='r',offset=16,shape=(num,18))[:,:3]
        for px,py,pz,yaw,pitch,roll,sx,sy,sz in stand['poses']:
            if abs(px)>1550. or py>965. or py<14.:continue
            v=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(mesh*[sx,sy,sz])
            v+=np.array([px,py,pz])*.01
            x,y=((v[:,:2]+[16.,6.])*res).astype(int).T
            if np.any((x<0)|(x>=w)|(y<0)|(y>=h)):continue
            gap=v[:,2]-bed[y,x]
            # The bed, not a random circle at the pivot, defines the imprint.
            q=np.clip((.012-gap)/.008,0.,1.)*(1. if 'Wood' in name else .73)
            np.maximum.at(seeds,(y,x),q)
    yy,xx=np.where(cv2.dilate(seeds,np.ones((19,19),'u1'))>.01)
    d=distance_transform_edt(seeds<.27).astype('f')
    d=cv2.GaussianBlur(d,(5,5),.67)
    def slope(a):
        dy,dx=np.gradient(a);return np.stack((dx[yy,xx],-dy[yy,xx]),axis=1)
    wind=slope(d)[:,1];noise=r.standard_normal(len(yy)).astype('f')
    coarse=cv2.resize(r.standard_normal((367,701),dtype='f'),(w,h),interpolation=cv2.INTER_CUBIC)[yy,xx]
    dist=d[yy,xx];offset=dist+.21*noise+.31*coarse
    toe=np.exp(-np.square((offset-.56)/1.44))
    shell=np.exp(-np.square((offset-2.95-.73*wind-.22*coarse)/1.46))
    weight=np.clip((6.3+.76*wind-offset)/3.7,0.,1.)
    strength=cv2.dilate(seeds,np.ones((17,17),'u1'))[yy,xx]
    # The smaller traps around shell fragments should not form a ring
    # visible from the next log. Keep a narrower rim than the wood.
    spread=np.clip((strength-.73)/.23,0.,1.)
    weight*=strength*np.clip(.83+.19*wind+.11*coarse,.36,1.)
    weight*=np.clip((2.32+3.18*spread-offset)/1.83,0,1)
    bedform=np.zeros_like(bed)
    bedform[yy,xx]=weight*(.00362*shell-.00194*toe+.00046*noise)
    grad=slope(cv2.GaussianBlur(bedform,(5,5),.73))*res
    pigment=np.clip(.28+.33*shell-.25*toe+.117*noise+.06*coarse,0.,1.)
    src=np.column_stack((grad*.5+.5,pigment,weight))
    ok=(yy>=768)&(rgba[yy,xx,3]<=34)&(weight>.03)
    rgba[yy[ok],xx[ok]]=np.uint8(255.*np.clip(src[ok],0.,1.)+.5)


def build(d):
    p=Path(d);ground=Ground(p);res=128.;H,W=2048,4096
    plan=json.loads((p/'placement.json').read_text());cap=np.full((H,W),-20.,'f');bed=np.empty_like(cap)
    cv2.setNumThreads(3)
    for stand in plan['stands']:
        name=stand['mesh']
        if not name.startswith(('SM_Basalt','SM_Reef','SM_Ledge')):continue
        file=p/(name+'.bin');_,num,nt,_=map(int,np.fromfile(file,'<u4',4))
        mesh=np.memmap(file,'<f4',mode='r',offset=16,shape=(num,18))[:,:3]
        faces=np.memmap(file,'<u4',mode='r',offset=16+72*num,shape=(nt,3))
        for px,py,pz,yaw,pitch,roll,sx,sy,sz in stand['poses']:
            if abs(px)>4000 or abs(py)>2800:continue
            v=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(mesh*[sx,sy,sz])
            v+=np.array([px,py,pz])*.01;v[:,:2]=(v[:,:2]+[16.,6.])*res-.5
            if np.any(v[:,:2].max(0)<0) or np.any(v[:,:2].min(0)>[W,H]):continue
            project(v,faces,cap)
    X=(np.arange(W,dtype='f')+.5)/res-16.;Y=(np.arange(H,dtype='f')+.5)/res-6.
    for a in range(0,H,32):
        x,y=np.meshgrid(X,Y[a:a+32]);bed[a:a+32]=ground.height(x,y)
    mask=cap>bed+.002
    dist=distance_transform_edt(~mask).astype('f')/res
    # Wet flanks erode, the return flow leaves a ringlet and pushes ground
    # shell onto the dry side. Irregular dry pressure around heavy stones.
    active=dist<.36;oi,oj=np.where(active);rng=np.random.default_rng(11639)
    def layer(k):return cv2.resize(rng.standard_normal((k,k*2),dtype='f'),(W,H),interpolation=cv2.INTER_CUBIC)[oi,oj]
    margin=gaussian_filter(dist,1.35);dy,dx=np.gradient(margin);dy=dy[oi,oj]*res;dx=dx[oi,oj]*res
    breeze=layer(73);bank=layer(28);grains=layer(341);silt=layer(118);local=Y[oi]-coast(X[oj]);err=margin[oi,oj]+.0036*grains
    # Keep the sand-binding pressure within a handspan of stone. The
    # lee-side berm is narrower where foreshore water repeatedly drains it.
    upper=np.clip((local+.35)/1.01,0,1)
    spread=np.clip(.129+.012*upper+.008*breeze+.009*dy,.098,.156)
    fade=np.clip((spread-err)/.078,0,1)
    outer=fade*fade*(3.-2.*fade)*np.clip((local+1.38)/1.20,0,1)
    guard=np.clip(np.minimum.reduce((oi,oj,H-1-oi,W-1-oj))/52.,0.,1.);outer*=guard
    screen=np.clip(.76+.33*upper+.22*dy+.21*dx+.235*bank,.22,1.)
    peak=np.clip(.056+.014*breeze+.012*dy+.009*silt,.028,.088)
    apron=np.exp(-np.square((err-peak)/(.032+.010*upper)))
    trough=np.exp(-np.square((err-.001)/.023))
    forms=outer*screen*(.0049*apron-.0061*trough+.00079*grains+.00064*silt)
    field=np.zeros((H,W),'f');field[oi,oj]=forms
    a,b=np.gradient(gaussian_filter(field,.94));slopes=np.stack((b,-a),axis=2)*res
    fragments=np.clip(.45+.15*breeze+.15*grains+.31*apron-.49*trough+.17*silt,0,1)
    rgba=np.empty((H,W,4),'u1');rgba[:]=[128,128,128,0]
    rgba[oi,oj,2]=np.uint8(fragments*255.+.5);rgba[oi,oj,3]=np.uint8(255*outer*screen+.5)
    rgba[:,:,:2]=np.uint8(np.clip(slopes*.5+.5,0,1)*255+.5)
    rgba[rgba[:,:,3]<=4]=[128,128,128,0]
    drift_traps(p,plan,bed,rgba,res)
    Image.fromarray(rgba).save(p/'T_StoneBed.png',compress_level=2)
    print('Contact areas at 128 px/m',len(oi),'active slope p50/95',np.percentile(np.linalg.norm(slopes,axis=2)[rgba[:,:,3]>76],[50,95]))


if __name__=='__main__':build(sys.argv[1])
