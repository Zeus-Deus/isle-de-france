"""An original, fictional outer pass, inspired by Le Morne reef planforms.
One chart, in metres, drives the bottom relief, reef breaking and sediment.
It is not a map, a navigation aid or a claim about actual depths.
"""
from pathlib import Path
import sys
import numpy as np
import cv2
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates
from assets import Assets,mesh,block
from terrain import coast,smooth
from library import coast as original,Library

HERE=Path(__file__).parent
U,V=4096,2048
WEST,SOUTH=-2048.,-1792.
# Open channel between the two fan-shaped banks, in the same frame as the
# land survey. Do not anchor the scar in UV space or in the player's view.
CUT=(-445.,-761.)

sweep=PchipInterpolator([-2100,-1560,-1330,-1160,-905,-810,-633,-576,-511,-456,-363,-305,-159,15,236,422,583,702,914,1016,1220,1471,1820,2100],
                        [-165,-191,-321,-466,-636,-683,-740,-720,-671,-600,-682,-772,-940,-988,-1042,-1140,-1178,-1157,-902,-869,-925,-714,-275,-105])
tongue=PchipInterpolator([101,142,201,260,307,374,430,490,517,573,636,712,820,934,1017,1089,1194,1266,1370,1520],
                         [5,2,-12,-11,-56,-81,-107,-218,-236,-219,-279,-363,-382,-344,-328,-285,-136,-44,25,97])


def west(x):
    p=tongue(np.clip(x,101.,1520.))+.97*np.sin(.146*x)+4.8*np.sin(x*.059)+2.5*np.cos(x*.033)
    return p.astype('f')


def ridge(x):
    return (sweep(x)+12.*np.sin(x*.026)+4.9*np.sin(x*.067+.17)+2.37*np.sin(x*.243)).astype('f')


def bank(d):
    # The upper bed is a few metres below the flat. Preserve the shoal
    # gradients by encoding sqrt depth. Deep surge is not an opaque stain.
    return np.sqrt(np.clip(d/29.,0.,1.))


def sound():
    rng=np.random.default_rng(763916);cv2.setNumThreads(2)
    def field(scale,aspect=1.):
        rows=max(3,round(V/scale));cols=max(3,round(U/(scale*aspect)))
        return cv2.resize(rng.standard_normal((rows,cols),dtype='f'),(U,V),interpolation=cv2.INTER_CUBIC)
    x=np.arange(U,dtype='f')[None,:]+WEST+.5;y=np.arange(V,dtype='f')[:,None]+SOUTH+.5
    current=field(94,1.53);ramp=field(58,.7);plate=field(21.,1.34);grit=field(7.5);pins=field(2.4,.74)
    delta=18.*ramp+7.*plate+3.45*grit+.78*pins
    # Wrapped arms of live and dead coral are interrupted by dark navigable
    # water. A loose patch should not resemble a noise threshold at altitude.
    crest=ridge(x);setback=y-crest+3.23*grit+4.77*plate
    bowl=(x+440.+.29*(y+761.)-30.*np.sin(.014*y+.7)+9.*ramp+3.*plate)
    slot=np.abs(bowl)-(58.+.117*np.clip(-615.-y,0.,300.)+11.*current)
    neck=1.-smooth(-28.,67.,slot)
    second=1.-smooth(27.,81.,abs(x-816.+.22*(y+829.)+23*ramp))
    open_sea=np.maximum(neck,second)
    line=np.exp(-(setback/(9.2+np.clip(2.4*ramp,-3.,6.)))**2)
    twin=np.exp(-((setback-19.-7.*ramp-4.*plate)/8.36)**2)
    ledge=np.clip(line+.39*twin,0.,1.)*(1.-open_sea)
    pools=field(176,1.42)+.53*current
    limbs=1.-smooth(.09,.55,np.abs(np.sin(.017*x+.009*y+.58*current+.31*plate+.156*grit)))
    patch=.36*pools+.21*ramp+.29*plate+.16*grit+.074*pins+.47*limbs
    field_reef=smooth(-.21,.78,patch)*smooth(-47.,64.,setback)
    kelp=np.clip(field_reef+.41*smooth(-.87,.46,plate+.21*grit)*np.exp(-((setback-89.)/84.)**2),0.,1.)
    # The broad heads lie along broken terrace edges. A few dark interior
    # pools and discontinuous rubble fans give the boat a readable bearing.
    basin=np.exp(-((y+.14*x+265.+delta+38.*np.sin(.018*x))/86.)**2)
    inner=np.exp(-((setback-206.+28.*np.sin(.013*x)+delta)/52.)**2)
    chemical=np.clip(.15+.65*kelp+.14*grit+.083*pins-.081*current+.19*basin-.178*neck,.025,.995)
    shore=np.where(x>110.,west(x),coast(np.clip(x,-850,850)))
    offshore=shore-y
    fade=smooth(53.,196.,offshore)
    channel=neck*smooth(-315.,-596.,y)+second*smooth(-478.,-859.,y)
    hollow=np.maximum(0.,2.26+1.23*current+.57*ramp+.12*pins)
    depth=.88+.0127*np.clip(offshore,0.,142.)+fade*(.51+1.21*plate+.19*grit+.07*pins-1.11*kelp+hollow*.78+7.61*basin+2.*inner)
    depth=np.maximum(.68+.14*plate+.113*grit,depth)
    reef=np.exp(-((setback-22.)/49.)**2)*(1.-open_sea)
    depth=depth*(1.-.86*reef)+.19*reef+15.2*channel
    drop=smooth(2.,-219.,setback+12.*ramp-51.*neck)
    depth+=drop*(117.+9.*ramp+2.*grit+31.*channel)
    depth=np.maximum(depth,.44)
    # A finite apron of pale suspended grains diverges at the lip, then
    # tapers down the canyon. Warped strand fields, not a row of parallel dashes.
    along=-(y-CUT[1]);cross=x-CUT[0]-.21*along+.00029*along**2+3.6*ramp+.67*grit
    width=np.clip(111.-.25*along+7.*ramp,22.,128.)
    charge=np.exp(-((abs(cross)-.38*width+10.2*np.sin(.017*y)+4.61*plate)/(.55*width))**2)
    charge+=.53*np.exp(-(cross/(.54*width))**2)
    plume=np.clip(charge*smooth(-274.,-107.,along)*(1.-smooth(141.,306.,along))*(.87+.09*grit+.093*plate),0.,1.)
    # Clamp the outside of the chart to ocean after allowing space for the
    # landward continuation. Addressing is explicit in the water shader too.
    # Let the outer terrace narrow and dive below the waves once more,
    # instead of exposing the two square corners of the measured field.
    turn=1515.-245.*np.tanh((y+85.)*.0062)+38.*np.sin(.0121*y+.43)
    turn+=17.*np.sin(.034*y)+8.7*np.sin(.087*y+.255)
    cape=turn+21.*current+11.*ramp+3.*plate
    corner=smooth(23.,165.,y+17.*current+7.*grit+19.*np.sin(x*.014))
    deep=np.maximum(smooth(-65.,152.,abs(x)-cape),corner)
    depth=depth*(1.-deep)+143.*deep
    ledge*=1.-deep
    img=np.stack([bank(depth),ledge,chemical,plume],axis=-1)
    return np.uint8(np.clip(img*255+.5,0,255)),depth


def shelf(lib,h,pack):
    # Do not lay a high strip under the original contact beach. The bank
    # emerges below water just beyond the wading and real-time ripple domain.
    nx,ny=905,374;x,y=np.meshgrid(np.linspace(-1890.,1890.,nx),np.linspace(-1664.,-39.,ny),indexing='ij')
    row=[y-SOUTH-.5,x-WEST-.5];z=-map_coordinates(h,row,order=1)
    z-=7.*smooth(-109.,-39.,y)
    c=map_coordinates(pack[:,:,2],row,order=1)/255.
    b=map_coordinates(pack[:,:,1],row,order=1)/255.
    a=map_coordinates(pack[:,:,3],row,order=1)/255.
    p=np.stack([x,y,z],axis=-1).reshape(-1,3)
    lib.add('SM_OuterBank','M_OuterBank',p,mesh.grid(nx,ny),uv=p[:,:2]*.64,uv1=np.c_[a.ravel(),b.ravel()],c=np.c_[c.ravel(),b.ravel(),a.ravel(),np.ones(p.shape[0])],nanite=True)


def point_z(x,d):
    base=d*.116-.045*np.maximum(0.,d-5.3)
    base=np.minimum(2.71,base)+smooth(6.,29.,d)*(.36+.51*np.sin(.024*x-.033*d)+.171*np.sin(.18*x+.059*d))
    base+=.32*np.sin(.11*x+.01*d)*smooth(4.,12.,d)+.056*np.sin(.91*x-.30*d)+.053*np.cos(.18*x+.47*d)
    base-=smooth(2.,0.,(x-108.)*.024)*6.+smooth(1266.,1380.,x)*10.
    return base


def spit(lib):
    nx=877;x0=np.linspace(108.,1390.,nx)
    d0=np.r_[np.linspace(-51.,-4.,12,endpoint=False),np.linspace(-4.,11.,42,endpoint=False),np.linspace(11.,112.,36,endpoint=False),np.linspace(112.,619.,40)]
    x,d=np.meshgrid(x0,d0,indexing='ij');y=west(x)+d
    z=point_z(x,d)-8.*smooth(58.,155.,y)
    p=np.stack([x,y,z],-1).reshape(-1,3)
    lib.add('SM_Spit','M_Spit',p,mesh.grid(nx,len(d0)),uv=p[:,:2]*.61,uv1=np.stack([d,z],axis=-1).reshape(-1,2),nanite=True)


def fitted(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def sea(lib):
    # Compose with the original physical water graph. Same WPO for the eye,
    # finder, steps and seaward view. Keep the inner bay branch unchanged.
    base=Library(lib.d);original(base);ocean=base.materials['M_IndianOcean'];ocean['name']='M_WestPass'
    read=lambda name:(HERE/'shaders'/(name+'.hlsl')).read_text()
    for node in ocean['blocks']:
        node['inputs']['Sounding']='T_Sounding'
        node['inputs'].update(VesselSea='Dynamic:T_Patch',VesselOrigin='V:0,0,0',
                              HullPlace='V:0,0,0',HullAxis='V:1,0,0',HullTrim='V:0,0,0')
        code=fitted(node['code'],'float front = Shore.y+edge;',read('depth'))
        code=fitted(code,'float breaker = exp(-.0068*front*front);','float breaker = lerp(exp(-.0068*front*front),surveyCrest,atSea);')
        code=fitted(code,'float farSea = 1.-smoothstep(-28.,-3.,front);','float farSea = lerp(1.-smoothstep(-28.,-3.,front),deepOcean,atSea);')
        code=fitted(code,'// Foam follows the displaced interface.',read('transom'))
        if node['outputs'][0]=='Bend':
            node['code']=code;continue
        node['inputs']['Flush']='S:0'
        node['inputs']['Analyser']='S:0'
        node['inputs']['FaceLight']='S:0.5'
        code=fitted(code,'+stepSlope;','+stepSlope+wakeSlope;')
        code=fitted(code,'float foam=saturate(',read('crests')+'\nfloat foam=saturate(wakeSkin+')
        # Only a rock near the surface churns it white. The heads out here lie
        # a metre down, and froth over them hid the swimmer's own hands.
        code=fitted(code,'float edgeFoam=saturate(rim*lace','eddy*=1.-smoothstep(.32,.74,depth);\nfloat edgeFoam=saturate(rim*lace')
        node['inputs']['Reach']='S:1'
        node['inputs']['Straight']='S:.62'
        node['inputs']['TurnBack']='S:1'
        node['inputs']['SoftNear']='S:.52'
        node['inputs']['FaintNear']='S:.45'
        node['inputs']['ShadeFill']='S:1.5'
        code=fitted(code,'float2 projected=bedV.xy/max(.06,bedV.z)-surfV.xy/max(.06,surfV.z);',read('reach'))
        # The bending fades out offshore, where only a far view needs it to.
        # Beside a swimmer a half-carried shift lands beside what was searched
        # for, and draws the hands again as loose scraps.
        code=fitted(code,'*(1.-smoothstep(8.,21.,-edge));','*max(1.-smoothstep(8.,21.,-edge),1.-smoothstep(1.8,3.6,length(surfaceHit)));')
        # A shift carried out in part lands beside what the search found. Near a
        # swimmer go the whole way. That needs the strip drawn below the picture,
        # which sets the view off centre. Without it the edge would smear.
        code=fitted(code,'float permit=smoothstep(.22,2.16,min(slack.x,slack.y));',
            'float roomLeft=min(slack.x,slack.y);\n'
            'float permit=lerp(smoothstep(.22,2.16,roomLeft),saturate(roomLeft),(1.-smoothstep(1.8,3.6,length(surfaceHit)))*smoothstep(.04,.18,abs(ResolvedView.ViewToClipNoAA[2][1])));')
        # The engine takes the picture's shape for the lens's. The two differ
        # while more is drawn below the picture than is shown.
        code=fitted(code,'float2 rays=.5*projected/(.00023*4.*unscaled);','float2 rays=.5*projected/(.00023*4.*unscaled);\n'
            'rays.y*=ResolvedView.ViewToClip[1][1]*unscaled.y/max(.01,ResolvedView.ViewToClip[0][0]*unscaled.x);')
        code=fitted(code,'(1.-liftFilm)*BendRay*permit;','(1.-liftFilm)*BendRay*permit*ownThick;')
        code=fitted(code,'return lerp(column,float3(.87,.916,.928),sqrt(foam));',read('sound'))
        node['code']=code
    lib.materials['M_WestPass']=ocean
    lib.material('M_OuterBank',block('Coral knolls / dark sand',read('bottom'),'Albedo Nrm Rough Spec Cavity',P='Original',Tint='Vertex',Field='T_Patch',Grain='T_Sand',Coral='T_Coral',CoralN='T_CoralN',GrainN='T_SandN'),nanite=True)
    lib.material('M_Spit',block('Weathered reach',read('spit'),'Albedo Nrm Rough Spec Cavity',P='Original',Relation='UV1',Loam='T_Humus',Grain='T_Sand',GrainN='T_SandN',Field='T_Patch'),nanite=True)


def build(lib):
    chart,h=sound();Image.fromarray(chart).save(lib.d/'T_Sounding.png',compress_level=2);lib.texture('T_Sounding','cascade')
    shelf(lib,h,chart);spit(lib);sea(lib)

if __name__=='__main__':
    out=Assets(sys.argv[1]);build(out);out.commit()
