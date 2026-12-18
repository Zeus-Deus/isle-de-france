"""Four broken height strata between the sand and the shoulder.
Actual leaf skeletons and rolled litter at a boot's length, merged crowns
only on the far side of the ravine, where a petiole is subpixel.
"""
import sys
import numpy as np
from assets import Assets,mesh,block
from hardware import Kit,srgb
from lithic import shell
from library import shader
from wood import materials as copse_surfaces


def surfaces(lib):
    lib.material('M_Islet',block('Sunburn / crown envelope','''
float3 p=P*.01;
float2 plane=float2(.68*p.x+.72*p.y,.72*p.x-.68*p.y-.97*p.z);
float4 buds=Texture2DSample(Field,FieldSampler,plane*.249);
float4 fold=Texture2DSample(Field,FieldSampler,plane*.056);
// Neighbouring crowns age in patches, but individual shoots differ. Do
// not retile a single island of highlights at each new instance origin.
float4 grove=Texture2DSample(Field,FieldSampler,plane*.0041+.072*fold.gb);
float flush=saturate(.28+1.26*(grove.g-.45)+.71*(fold.b-.5)+.37*(buds.r-.5));
float3 leaf=Tone*lerp(float3(.56,.81,.94),float3(1.39,1.08,.56),flush);
Nrm=normalize(float3((buds.rg-.5)*1.27+(fold.gb-.5)*.47,1.));
Cavity=.24+.62*Light+.12*buds.g;
Rough=.75;Spec=.163;
return leaf*(.67+.73*buds.a)*(.48+.65*Light);''','Albedo Nrm Rough Spec Cavity',P='World',Field='T_Patch',Tone='Vertex',Light='Alpha'),nanite=True,instance=True)
    lib.material('M_Rindfall',block('Grazed duff / twigs','''
float4 stipple=Texture2DSample(Pores,PoresSampler,UVa*.52);
float vein=exp(-abs(UVa.y)*42.);
float worm=sin((UVa.x-.319*abs(UVa.y))*72.+.54*stipple.b);
Nrm=normalize(float3(.27*(stipple.rg-.5)+float2(.051*worm,sign(UVa.y)*vein*.22),1.));
Rough=.676+.13*stipple.g;Spec=.25;
Cavity=.53+.42*Sun;
LightThrough=.141*Pigment;
return Pigment*(.68+.46*stipple.g+.22*vein+.061*worm);''','Albedo Nrm Rough Spec Cavity LightThrough',Pores='T_Patch',UVa='UV',Pigment='Vertex',Sun='Alpha'),kind='leaves',double=True,instance=True)
    lib.material('M_Skirt',block('Spray of young shoots','''
float4 buds=Texture2DSample(Petal,PetalSampler,TUV);
float3 tint=lerp(float3(.789,1.06,.87),float3(1.64,.833,.537),Stain.b);
float3 blade=Texture2DSample(Folds,FoldsSampler,TUV).rgb;
float3 leaf=buds.rgb*tint*(.16+.86*Stain.g)*(.56+.68*Stain.r);
float bark=step(.51,Tag.y);
Cover=lerp(buds.a,1.,bark);
Nrm=normalize(float3((blade.rg-.5)*(1.56-.7*bark),1.));
LightThrough=leaf*(.31+.46*blade.b)*(1.-bark);
Rough=.733-.185*blade.b+.13*bark;
Spec=.261-.08*bark;
Cavity=.41+.55*Stain.g;
return lerp(leaf,Stain,bark);''','Albedo Nrm LightThrough Cavity Rough Spec Cover',TUV='UV',Tag='UV1',Petal='T_CopseSpray',Folds='T_CopseFold',Stain='Vertex'),block('Light breeze',shader('gust'),'Bend',P='Original',TimeSec='Time',Windage='Alpha',Flex='S:1.55'),kind='leaves',mask=True,double=True,instance=True)


def carpet(lib,r):
    u=r.uniform
    for i in range(3):
        patch=Kit()
        for _ in range([18,30,11][i]):
            a=u(-2.78,2.4);d=np.array([np.cos(a),np.sin(a),0]);v=np.array([-d[1],d[0],0]);centre=np.r_[r.normal(0.,[.108,.074]),u(-.006,.002)]
            length=u(.062,.161);width=length*u(.115,.268)
            s,l=np.meshgrid(np.linspace(0,1,7),[-1.,-.12,.13,1.],indexing='ij')
            y=l*(.044+.956*np.sin(np.pi*s)**.674)*width*r.normal(1.,.084,s.shape)+.14*width*np.sin(2*np.pi*s)
            z=.008*abs(l)*np.sin(s*np.pi)+u(.001,.014)*np.sin(2*np.pi*s+.52*i)+u(-.019,.025)*s*s+u(-.009,.008)*s*l
            p=centre+length*(s[...,None]-.41)*d+y[...,None]*v+z[...,None]*[0,0,1]
            tone=srgb(str(r.choice(['967044','774428','b6934e','754830','ae884b','73412b','513b23','957339','666330'])))
            occlusion=np.clip((.71+z*13.-.16*l)*r.uniform(.85,1.24,s.shape),.14,1.)
            c=np.c_[occlusion.ravel()[:,None]*tone,occlusion.ravel()]
            patch.add(p,mesh.grid(*s.shape),(c,np.zeros((s.size,2))),np.stack((s,l),-1))
        patch.write(lib,'SM_CurlDuff%d'%i,'M_Rindfall')


def scrub(lib,r):
    z=np.array([0.,0.,1.]);u=r.uniform
    for i in range(4):
        k=Kit();age=u(.06,.68);radius=[.54,.63,.88,.71][i];height=[.73,.91,1.21,.69][i]
        for j in range([9,11,14,9][i]):
            a=2.4*j+u(-.51,.45);d=np.array([np.cos(a),np.sin(a),0]);v=np.cross(z,d)
            begin=r.normal(0,.044,3);begin[2]=-.122;tip=d*u(.39,1.)*radius+height*u(.58,1.)*z+[.18,0,0]
            mid=.52*tip+d*u(-.142,.133)+v*u(-.13,.13)
            k.cord([begin,mid,tip],np.linspace(.019,.0035,9),('533926',.0,.0,1.),n=5,s=4)
            for b in range(7):
                f=u(.04,1.);root=mid+f*(tip-mid);toward=d*u(-.61,1.1)+v*(1 if b%2 else -1)*u(.35,1.1)+z*u(-.14,.86)
                node=root+.226*toward
                # Both ends are buried in the cane or in the spray base.
                k.cord([root,node],np.array([.0058,.002]),('624526',0.,0.,1.),n=4,s=1)
                for j0 in range(4):
                    nd=toward+d*u(-.89,.79)+v*u(-1.06,1.22)+z*u(-.84,.93)
                    nd/=np.linalg.norm(nd);lateral=np.cross(z,nd);lateral/=np.linalg.norm(lateral)
                    l=u(.266,.462);fold=np.cross(nd,lateral);lateral+=u(-.69,.67)*fold
                    s,w=np.meshgrid([0.,.49,1.],[-1.,1.],indexing='ij');a0=node if j0 else root
                    p=a0+l*(s[...,None]*nd+w[...,None]*lateral*.404+(.12*np.sin(np.pi*s)-.12*s**2+.23*w*s)[...,None]*fold)
                    chart=int(r.integers(16));uv=np.stack(((.5+.49*w+chart%4)*.25,(.989-.979*s+chart//4)*.25),axis=2)
                    tone=np.stack((u(.52,.96)*(.7+.24*s),np.clip(.46+.41*p[...,2],.22,1.),np.clip(r.normal(age,.143)+s*.06,.041,.93),s**1.5),-1)
                    k.add(p,mesh.grid(*s.shape),(tone.reshape(-1,4),np.zeros((s.size,2))),uv)
        k.write(lib,f'SM_Skirt{i}','M_Skirt')


def crowns(lib,r):
    # A fork bears several pads, then sprays out at the rim. Use the same
    # triangle budget as the old rounded clumps but spend it on silhouette.
    broad,fine=shell(1),shell(0);u=r.uniform
    # Number of stems, mature height, spread, vertical aspect and shelter.
    habits=[(9,4.7,2.03,.44,.61),(7,8.42,1.85,.88,.18),(11,4.12,1.73,.54,.67),
            (8,6.31,2.15,.62,.31),(6,10.5,1.78,1.18,.13),(10,3.8,1.83,.43,.75)]
    for j,(count,zmax,radius,aspect,wind) in enumerate(habits):
        k=Kit();up=np.array([0.,0.,1.])
        def spray(shell,at,size,axis,base,shade):
            v,t=shell
            xyz=v*size*u(.72,1.23,(len(v),1));xyz[:,0]+=.29*xyz[:,2]
            p=at+xyz@np.array([axis,np.cross(up,axis),up]);z=v[:,2]
            light=np.clip(shade+.21*z+r.normal(0,.071,len(z)),.05,.99)
            c=np.c_[base*(.54+.62*light[:,None])*u(.74,1.21),light]
            k.add(p,t,(c,np.zeros((len(v),2))),uv=p[:,:2])
        for i in range(count):
            angle=i*2.4+u(-.31,.31);d=np.r_[np.cos(angle),np.sin(angle),0.];w=np.cross(up,d)
            foot=d*(4.9*np.sqrt(i/count)*u(.75,1.12));height=zmax*(1. if i==0 else u(.58,1.04))
            tint=srgb(str(r.choice(['405031','586436','38492d','4c5626','5e6a32','506033','50531f','6a6b30'])))
            width=radius*u(.68,1.14);crown=foot+[wind,-.37*wind,height]
            spray(broad,foot+up*height*.265,[.45*width,.54*width,.75*height],d,tint*.65,.22)
            spray(broad,crown-up*.29*height,[width,width*.82,.41*height],d,tint,.37)
            for a in range(6):
                phi=a*2.4+angle;arm=np.cos(phi)*d+np.sin(phi)*w
                tip=crown+arm*width*u(.45,1.13)-up*(a*.054*height+u(-.23,.42))
                size=width*u(.54,.91)*np.r_[1.,u(.53,.86),aspect*u(.79,1.1)]
                spray(broad,tip,size,arm,tint,.64-.031*a)
                for b in range(4):
                    az=phi+u(-1.72,1.72);edge=np.cos(az)*d+np.sin(az)*w
                    tuft=tip+edge*size[0]*u(.32,.98)+up*size[2]*u(.15,.83)
                    spray(fine,tuft,u(.26,.65)*np.r_[1.,u(.38,.84),u(.37,1.05)],edge,tint,.84-.029*a)
        k.write(lib,f'SM_Islet{j}','M_Islet',nanite=True)


def build(lib):
    r=np.random.default_rng(513411);surfaces(lib);carpet(lib,r);scrub(lib,r);crowns(lib,r)

if __name__=='__main__':
    lib=Assets(sys.argv[1]);build(lib)
    if '--cortex'in sys.argv:copse_surfaces(lib);lib.materials.pop('M_CopseLeaf')
    lib.commit()
