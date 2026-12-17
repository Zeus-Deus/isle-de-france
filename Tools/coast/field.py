"""Scatter in shoreline-relative bands, maintaining a walkable passage on the berm."""
from pathlib import Path
import numpy as np
import json,math
from terrain import coast,sand

class Field:
    def __init__(self):self.stands={};self.singles=[]
    def add(self,name,x,y,z,yaw=0,scale=1,pitch=0,roll=0,*,folder='Plants',shadow=True,trace=True,collision=False,cull=0,partition=None):
        s=[scale]*3 if np.isscalar(scale) else list(scale)
        pose=[round(float(t),5) for t in (100*x,100*y,100*z,yaw,pitch,roll,*s)]
        key=(name,folder,cull,shadow,trace,collision,partition)
        if key not in self.stands:self.stands[key]=dict(mesh=name,folder=folder,cull=int(cull*100),shadow=bool(shadow),trace=bool(trace),collision=bool(collision),poses=[])
        self.stands[key]['poses'].append(pose)
    def write(self,d):
        stands=list(self.stands.values())
        (Path(d)/'placement.json').write_text(json.dumps(dict(stands=stands,solids=self.singles),separators=(',',':')))
        print(sum(len(s['poses']) for s in stands),'instances in',len(stands),'groups,',len(self.singles),'single actors')


def geology(f):
    r=np.random.default_rng(1284)
    def rock(name,x,bar,scale,depth,angle,solid=False,bank=0):
        y=bar+coast(x);z=float(sand(x,y))+depth*scale
        f.add('SM_'+name+'0',x,y,z,angle,scale,bank,folder='Coast',shadow=True,trace=True,collision=solid)
    # The dark ledges on either side give the swash its own small sandy pocket.
    rock('Basalt',-8.3,1.22,.41,-.26,103,True)
    rock('Basalt',-10.85,.04,.5,-.4,64,True)
    rock('Basalt',8.55,.59,.22,-.38,57,True)
    rock('Basalt',11.8,.14,.51,-.26,94,True)
    rock('Basalt',17.2,-.55,.59,-.34,108,True)
    rock('Basalt',-21,6.8,1.04,-.32,-38,True)
    rock('Reef',23.8,-1.16,.52,-.96,-24,True)
    rock('Reef',-20.4,-2.8,.63,-.69,-65,True)
    rock('Ledge',35.4,-3.84,.298,-.39,17,True,2)
    rock('Ledge',-41,-1.6,.286,-.56,155,True)
    for i in range(24):
        x=r.choice([-1,1])*r.uniform(30,144);b=r.uniform(-4,7)
        # The reef scan covers a whole terrace. At full scale, several
        # instances intersected into a forty-metre wall along the beach.
        # Leave water and sand passages between promontories.
        k=r.choice(['Reef','Basalt']);s=r.uniform(.22,1.9);burial=r.uniform(-.86,-.52);a=r.uniform(-180,180)
        if k=='Reef':
            s=.115+.21*s;burial-=.135
        else:
            s*=.73
        if b>.8 and abs(x)<75:b=.64*b
        rock(k,x,b,s,burial,a,abs(x)<65)
    for i in range(42):
        x=r.uniform(-190,190); b=r.uniform(-100,-12)
        rock(r.choice(['Ledge','Reef']),x,b,r.uniform(.38,.94),-.64,r.uniform(-180,180))
    for i in range(20):
        x=r.choice([-1,1])*r.uniform(10,180);b=r.uniform(9,24)
        rock('Basalt',x,b,r.uniform(.6,1.94),-.36,r.uniform(-180,180),abs(x)<60)


def brush(f):
    rng=np.random.default_rng(552)
    # Low, open scrub before the dense lee of the grove. Keep a window to the cliff.
    for i in range(560):
        x=rng.uniform(-84,84); b=rng.uniform(14,32); y=coast(x)+b
        if -4<x<7 and b<24:continue
        q=rng.random();big=b>21 or abs(x)>63
        scale=rng.uniform(4.5,10) if not big else rng.uniform(10,19)
        n='Bush'+str(rng.integers(3)) if q<.55 else 'Scrub'+str(rng.integers(3,9))
        # The source scans are small, herbaceous ground plants. Separate
        # old woody growth at the rear from short shrubs on the loose edge.
        # The same wind drives each elongated sand tongue. Coast-parallel
        # shelter varies much more slowly than the gaps between shoots.
        lee=np.sin(.406*x-.123*b)+.57*np.sin(.813*x+.47*b)+.39*np.cos(.284*x-.327*b)
        shore=np.tanh(lee)
        if abs(x)<63:
            if big:
                b+=1.55+.92*shore-.45*np.sin(x*.76)
                scale*=.66+.178*shore
                if abs(x)<7.3:scale*=.81
            else:
                b+=2.38*shore+1.86*np.sin(.53*x+.12*b)-.64
                scale*=.501+.143*shore+.091*np.cos(.69*b+x*.47)
            y=coast(x)+b
        widths=[scale*(1.15+.155*np.cos(.97*x)),scale*(1.32+.22*np.sin(b*.69)),scale]
        if big and abs(x)<56.:
            # Crowns in the lee spread sideways into adjoining light gaps.
            # Keep the low runners and the sunlit sand between trunks open.
            crown=.5+.5*np.tanh(1.48*np.cos(.491*x+.161*b)+.68*np.sin(.27*b-x*.353))
            widths=np.array(widths)*[1.23+.40*crown,1.15+.27*crown,1.025+.21*crown]
        f.add('SM_'+n,x,y,sand(x,y)-min(.091,.0091*scale),rng.uniform(0,360),widths,rng.normal(0,7),rng.normal(0,6),cull=155,trace=not big)
    # Sheltered, multi-aged pockets, not a row of taller full-scale leaves.
    # Their own stream leaves the original understory and litter in place.
    woody=np.random.default_rng(945377)
    for x0,b0 in [(-36.4,25.),(-24.6,26.8),(-15.9,24.7),(-8.1,26.3),(-3.3,25.9),
                  (2.1,26.4),(6.1,24.9),(14.3,25.8),(21.2,24.5),(35.2,25.8)]:
        phi=woody.uniform(-.72,.72)
        for j in range(woody.integers(4,8)):
            t=woody.uniform(-1.85,1.85);x=x0+t*np.cos(phi)+woody.normal(0.,.39)
            b=b0+t*np.sin(phi)+woody.normal(0.,.82);y=coast(x)+b
            if y<22.1:continue
            tag=woody.choice(['Bush0','Scrub3','Bush1','Scrub7','Bush2','Scrub5'])
            scale=woody.uniform(5.9,10.8)*(1.23-.213*abs(t))
            shape=scale*woody.uniform([1.13,1.08,.88],[1.68,1.6,1.15])
            f.add('SM_'+tag,x,y,sand(x,y)-.061,woody.uniform(0.,360.),shape,woody.normal(0,7),woody.normal(0,5),cull=155,trace=False)
    for i in range(75):
        x=rng.uniform(-60,60); b=rng.uniform(8.5,16); y=coast(x)+b
        if -4<x<7 and b<13:continue
        for j in range(rng.integers(3,13)):
            xx=x+rng.normal(0,.68); yy=y+rng.normal(0,.52);s=rng.uniform(.65,1.86)
            n='Fern'+str(rng.integers(4)) if j%3==0 else 'Pervenche'+str(rng.integers(6))
            if j%5==1:n='Bush'+str(rng.integers(3));s*=1.83
            f.add('SM_'+n,xx,yy,sand(xx,yy)-.019,rng.uniform(0,360),s,rng.normal(0,6),rng.normal(0,5),cull=45,trace=j%2==0)


def settle(f,d):
    """The scan pivot is not necessarily at the root crown. Project the
    underside onto the exported beach before positioning the root bundle."""
    from tideline import Ground
    from scipy.spatial.transform import Rotation
    g=Ground(d);sinks=[]
    for stand in f.stands.values():
        name=stand['mesh']
        if not name.startswith(('SM_Pervenche','SM_Fern','SM_Scrub','SM_Bush')):continue
        file=d/(name+'.bin');_,count,_,_=np.fromfile(file,'<u4',4)
        verts=np.memmap(file,'<f4',mode='r',offset=16,shape=(count,18))[:,:3]
        base=verts[verts[:,2]<verts[:,2].min()+.023]
        for pose in stand['poses']:
            x,y,z,yaw,pitch,roll,sx,sy,sz=pose
            xyz=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(base*[sx,sy,sz])
            xyz+=np.array([x,y,z])*.01
            offset=xyz[:,2]-g.height(xyz[:,0],xyz[:,1])
            # Sink just the lower bundle. Avoid burying a whole spray on
            # the uphill side or moving an established planting upwards.
            sink=max(0.,np.percentile(offset,42)+.009,offset.min()+.015)
            pose[2]=round(z-100*sink,5);sinks.append(sink)
    print('Settled',np.count_nonzero(sinks),'root bundles; largest sink (cm)',round(max(sinks)*100,2))

if __name__=='__main__':
    import sys
    d=Path(sys.argv[1]); f=Field();geology(f);brush(f)
    if (d/'SM_FilaoABark.bin').is_file():
        from tideline import grove,jetsam
        woods=grove(f);jetsam(f,woods,d);settle(f,d)
        import litter
        litter.settle(f,d)
        import liane
        liane.spread(f,d)
        litter.lee(f,d)
    f.write(d)
