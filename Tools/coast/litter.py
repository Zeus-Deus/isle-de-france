"""Sub-millimetre broken filao branchlets plus raised, curled windfall.

The fine, compacted mass uses wrapping microgeometry in a height-graded
normal/coverage tile. Its deposition is NOT tiled: the drift survey follows
actual near trunks, exposed roots and shrubs. Loose debris is real geometry.
"""
from pathlib import Path
import sys
import numpy as np
import cv2
from PIL import Image
import mesh
from terrain import coast


def downfall(p):
    rng=np.random.default_rng(72653);u=rng.uniform
    cv2.setNumThreads(3)
    width=2048; side=width*2
    canvas=np.zeros((side,side,3),'u1')
    # 1.22 m across. Short tangles fill the lower storey, long recently
    # shed branchlets rest on top; occasional nodes alternate light and dark.
    def poly(pts,tone,radius):
        pts=np.round(pts).astype('i4')
        first=np.floor_divide(pts.min(0)-7,side);last=np.floor_divide(pts.max(0)+7,side)
        for i in range(first[0],last[0]+1):
            for j in range(first[1],last[1]+1):
                t=pts-np.int32([i,j])*side
                cv2.polylines(canvas,[t],False,tone,radius,lineType=cv2.LINE_AA)
    for layer,count in enumerate((3050,2160,1190,615)):
        for i in range(count):
            x,y=u(0,side,2);length=u(24,118) if layer<2 else u(65,186)
            if i%7==0:length*=.33
            length*=side/1220.
            az=u(0,2*np.pi) if i%4==0 else rng.normal(.16+.51*np.sin(9*y/side+4*x/side),.65)
            along=np.array([np.cos(az),np.sin(az)]);across=along[::-1]*[-1,1]
            s=np.linspace(0,1,int(5+length/31.))[:,None]
            hook=np.sin(s*np.pi)*u(-.083,.076)+np.sin(s*np.pi*2)*u(-.022,.025)+rng.normal(0,.0016,s.shape)
            v=[x,y]+(along*s+across*hook)*length
            radius=int(rng.choice([1,2,2,2,3]))
            brightness=int(np.clip(56+31*layer+32*rng.normal()+u(0,30),43,251));height=62+layer*42
            poly(v,(height,brightness,244),radius)
            if layer>=2 and i%3==0:
                for j in range(2,len(v)-1,2):
                    poly(v[j:j+1]+along*np.array([[-1.3],[1.3]]),(height+23,int(brightness*.72),255),radius+1)
    low=cv2.resize(canvas,(width,width),interpolation=cv2.INTER_AREA).astype('f')/255.
    top,colour,alpha=low.transpose(2,0,1)
    height=top*1.78+.28*alpha
    dx,dy=[.5*(np.roll(height,1,k)-np.roll(height,-1,k))for k in (1,0)]
    inv=1/np.sqrt(1+dx*dx+dy*dy)
    rgba=np.stack((.5+.5*dx*inv,.5+.5*dy*inv,colour,alpha),axis=2)
    Image.fromarray(np.uint8(255*rgba+.5)).save(p/'T_Thatch.png',compress_level=2)
    print('Pressed branchlets, coverage, sigma:',np.mean(alpha).round(3),np.std(alpha).round(3))


def windfall(p):
    # Curled deciduous beach leaves, peeled bark and wind-split palm tips.
    # Explicit undersides retain a dry ochre cut edge when seen obliquely.
    rng=np.random.default_rng(3102);u=rng.uniform
    for k,(length,width,colour) in enumerate([
        (.136,.073,'a47539'),(.179,.082,'714122'),(.085,.044,'755729'),(.111,.062,'b58b51'),
        (.154,.041,'87653f'),(.193,.028,'886539'),(.381,.033,'b28d50'),(.298,.042,'7a592d'),(.264,.037,'ac7939')]):
        palm=k>=6;strip=k>=4
        base=np.array([int(colour[i:i+2],16)/255 for i in (0,2,4)])**2.2
        rows=37 if palm else 27
        s=np.linspace(0,1,rows)[:,None];q=np.array([[-1.,-.91,-.77,-.44,-.16,-.043,0,.043,.16,.44,.77,.91,1.]])
        size=np.maximum(.019,np.sin(np.pi*s**(1.11 if not strip else .84))**(.55 if not strip else .187))
        if strip:size=np.clip(size,.31,1.)
        # Torn asymmetrical margins, but preserve all shared inner vertices.
        nib=np.ones((rows,2));nib[rng.integers(2,rows-1,4),rng.integers(0,2,4)]=u(.47,.86,4)
        rib=np.exp(-np.abs(q)*24.);size=size*(1.-np.where(q<0,1.-nib[:,0:1],1.-nib[:,1:2])*np.abs(q)**2.4)
        px=(s-.5)*length+q*length*.009*np.sin(s*np.pi)
        center=np.sin(s*np.pi)*width*u(-.21,.23)+.0023*np.sin(s*9.41)
        angle=u(-.42,.51)*np.sin(4*s+u(.2,3.8))+u(-.217,.173)
        dx=q*width*.5*size
        py=center+dx*np.cos(angle)
        pz=.0014*rib+.0043*q*q*size+dx*np.sin(angle)+.0013*np.sin((s-.115*np.abs(q))*np.pi*14.)*np.abs(q)
        pz+=.0031*np.sin(np.pi*2.7*s+u(-2,3))*q*q
        pz+=s**4*u(.004,.019)+(1.-s)**4*u(.003,.012)
        pos=np.stack([px,py,pz],axis=-1).reshape(-1,3)
        pos[:,2]-=pos[:,2].min()
        chart=np.stack((q+np.zeros_like(s),s+np.zeros_like(q)),axis=-1).reshape(-1,2)*[.43,2.1]
        pigment=(.61+.28*np.sin(s*np.pi)+rng.uniform(-.13,.14,(rows,q.size))+.32*rib+.18*np.abs(q)**4)
        pigment*=1.+.12*np.cos(41*s-6.12*np.abs(q))
        color=pigment.reshape(-1,1)*base
        tri=mesh.grid(rows,q.size);ids=np.arange(rows*q.size).reshape(rows,-1);total=len(pos)
        loop=np.r_[ids[0,:-1],ids[:-1,-1],ids[-1,::-1][:-1],ids[::-1,0][:-1]]
        # Top and bottom faces have separate edges for their normals.
        bottom=pos-[0,0,.00046];bottom[:,2]=np.maximum(bottom[:,2],-.00046)
        normals=mesh.unit(mesh.accum(total,tri,np.cross(pos[tri[:,1]]-pos[tri[:,0]],pos[tri[:,2]]-pos[tri[:,0]])))
        rim=np.stack((pos[loop],bottom[loop]),axis=1).reshape(-1,3)
        edge=mesh.grid(len(loop)+1,2)[:,[0,2,1]]%len(rim)
        nn=mesh.unit(mesh.accum(len(rim),edge,np.cross(rim[edge[:,1]]-rim[edge[:,0]],rim[edge[:,2]]-rim[edge[:,0]])))
        verts=np.vstack([pos,bottom,rim]);faces=np.vstack([tri,total+tri[:,::-1],2*total+edge])
        col=np.vstack([color,color*.75,1.3*np.repeat(color[loop],2,0)]);rgba=np.column_stack((col,np.full(len(col),.83)))
        uv=np.vstack([chart,chart,np.repeat(chart[loop],2,0)+np.tile([[0,0],[.005,.002]],(len(loop),1))])
        print('Curl',k,mesh.encode(p/f'SM_Curl{k}.bin',verts,faces,np.vstack([normals,-normals,nn]),uv,c=rgba))


def settle(f,d):
    from tideline import Ground
    rng=np.random.default_rng(934072);height=Ground(d).height
    near=[];pool=[]
    for st in f.stands.values():
        name=st['mesh']
        if name.endswith('Bark') and st['collision']: kind='filao'
        elif name.startswith('SM_Palmwood') and st['collision']:kind='palm'
        elif name.startswith(('SM_Bush','SM_Fern','SM_Scrub')):kind='low'
        else:continue
        for row in st['poses']:
            x,y=np.array(row[:2])*.01
            if abs(x)>42 or y>22:continue
            if kind=='low' and rng.random()>.52:continue
            near.append((x,y,kind))
    # Clustered deposition in lee pockets; scattered strays farthest downwind.
    for x,y,kind in near:
        n={'filao':7,'palm':6,'low':1}[kind]
        for j in range(n):
            angle=rng.uniform(-np.pi,np.pi)
            distance=rng.uniform(.39,2.73) if n>1 else rng.uniform(.14,.68)
            gust=rng.normal(-11,44)
            X=x+distance*np.cos(angle);Y=y+distance*np.sin(angle)
            for i in range(rng.integers(3,10) if n>1 else rng.integers(2,6)):
                xx=X+rng.normal(0,.297);yy=Y+rng.normal(0,.148)
                if yy-coast(xx)<5.35:continue
                if kind=='palm' and rng.random()<.54:k=rng.integers(6,9)
                elif kind=='filao' and rng.random()<.63:k=rng.integers(4,6)
                else:k=rng.integers(4)
                pool.append([k,xx,yy,rng.uniform(.57,1.21),gust+rng.normal(0,41)])
    k,x,y,sz,yaw=np.asarray(pool).T;z=height(x,y);w=np.where(k>5,.12,.046)*sz
    dx=(height(x+w,y)-height(x-w,y))/(2*w);dy=(height(x,y+w)-height(x,y-w))/(2*w)
    c=np.cos(np.radians(yaw));s=np.sin(np.radians(yaw))
    pitch=np.arctan(dx*c+dy*s);roll=np.arctan((dx*s-dy*c)*np.cos(pitch))
    for i,tag in enumerate(k):
        sink=rng.uniform(.0015,.0042);scale=sz[i]*rng.uniform([.8,.66,.54],[1.07,1.14,1.18])
        f.add('SM_Curl'+str(int(tag)),x[i],y[i],z[i]-sink,yaw[i],scale,np.degrees(pitch[i]),np.degrees(roll[i]),folder='Wrack',trace=False,cull=24)
    print('Windfall',len(k),'pieces around',len(near),'anchors')


if __name__=='__main__':
    path=Path(sys.argv[1]);downfall(path);windfall(path)


def lee(f,d):
    """The opening has no trunks. Dry blades collect on the inland sides
    of creeping stems, then gusts blow a minority back out across the sand.
    Sample actual foliage in metres and seat each curl on the sand as cast.
    """
    from tideline import Ground
    from scipy.spatial import cKDTree
    rng=np.random.default_rng(57604)
    h=Ground(d).height
    traps=[]
    for st in f.stands.values():
        if not st['mesh'].startswith('SM_Batatran'):continue
        file=d/(st['mesh']+'.bin');_,n,_,_=np.fromfile(file,'<u4',4)
        v=np.memmap(file,'<f4',mode='r',offset=16,shape=(n,18))
        for pose in st['poses']:
            assert pose[3:]==[0,0,0,1,1,1]
            traps.append(v[v[:,12]>.9,:2][::17]+np.array(pose[:2])*.01)
    # Many vertices can belong to a single leaf. Thin before sampling.
    cells=np.unique(np.round(np.vstack(traps)*5).astype(int),axis=0)*.20
    rng.shuffle(cells)
    known=cKDTree(np.asarray([p[:2]for st in f.stands.values()if st['mesh'].startswith('SM_Curl')for p in st['poses']])*.01)
    pockets=[];scattered=[]
    for x,y in cells:
        if known.query([x,y])[0]<.34 or any((x-i)**2+(y-j)**2<.56 for i,j in pockets):continue
        if rng.random()<.30:continue
        pockets.append((x,y))
        theta=rng.normal(-11,37);dr=np.deg2rad(theta)
        for _ in range(rng.integers(5,14)):
            dx,dy=rng.normal([0,.086],[.34,.138]);k=int(rng.choice([0,1,2,2,3,4,4,5,6,7,8]))
            if rng.random()<.21:dy-=rng.uniform(.43,2.38);dx+=rng.normal(0,.67)
            a=x+dx*np.cos(dr)-dy*np.sin(dr);b=y+dx*np.sin(dr)+dy*np.cos(dr)
            if b-coast(a)<5.52:continue
            scattered.append([k,a,b,theta+rng.normal(0,39),rng.uniform(.53,1.22)])
    tag,x,y,yaw,scale=np.array(scattered).T;z=h(x,y);w=np.where(tag>5,.128,.045)*scale
    dx=(h(x+w,y)-h(x-w,y))/(2*w);dy=(h(x,y+w)-h(x,y-w))/(2*w)
    c=np.cos(np.radians(yaw));s=np.sin(np.radians(yaw))
    pitch=np.arctan(dx*c+dy*s);roll=np.arctan((dx*s-dy*c)*np.cos(pitch))
    for i,k in enumerate(tag):
        size=scale[i]*rng.uniform([.82,.77,.71],[1.05,1.18,1.14])
        f.add('SM_Curl'+str(int(k)),x[i],y[i],z[i]-rng.uniform(.0018,.0038),yaw[i],size,
              np.degrees(pitch[i]),np.degrees(roll[i]),folder='Wrack',trace=False,cull=24)
    print('Windfall caught in runners:',len(pockets),'pockets,',len(scattered),'pieces')
