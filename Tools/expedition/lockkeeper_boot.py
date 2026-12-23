"""High drain boots with laid rope heels and tucked, joined breeches."""
import numpy as np
from numpy import pi, sin, cos
from scipy.interpolate import PchipInterpolator
from tailor_mesh import loop, grid, thread, sphere
from tailor_work import xyz, mix, fade, g, hem


SIDES = [('l',-1),('r',1)]


def boots(a):
    # z, mean x, sagittal and lateral half-widths in mm. Each row runs
    # around the last, from under the heel to the inturned knee lining.
    sections = np.array([
        [0,11,0,0],[0,11,137,55],[3,11,144,59],[9,11,145,60],
        [19,11,145,60],[24,11,143,60],[26,11,147,62],[30,11,141,58],
        [39,11,138,57],[49,8,131,55],[61,3,118,53],[76,-8,104,52],
        [91,-21,87,49],[112,-40,70,47],[134,-51,59,46],[147,-53,57,47],
        [156,-54,61,51],[166,-54,58,50],[178,-54,61,51],[204,-54,62,54],
        [228,-53,65,57],[265,-50,71,62],[302,-47,78,67],[345,-43,80,70],
        [380,-39,78,70],[401,-36,77,69],[409,-34,81,73],[415,-33,82,74],
        [443,-31,82,76],[448,-31,83,77],[452,-30,80,74],[451,-30,71,66],
        [433,-30,46,43]
    ])*.001
    z,cx,rx,ry = sections.T[:,:,None]
    t = loop(40)[None,:]
    for side,sign in SIDES:
        C,S = cos(t),sin(t)
        crease = g(z,.175,.064)*(.0041*sin(4*t+89*z)+.0032*sin(135*z+sin(2*t)))
        shaft = fade(z,.113,.208)
        crush = .0032*g(z,.236,.092)*sin(90*z+sin(4*t)+.64*sign)
        dr = (crease+crush+.0022*sin(6*t+z*11)*shaft)*fade(z,.07,.155)
        x = cx+(rx+dr)*np.sign(C)*abs(C)**(.88+.12*shaft)
        y = .119*sign+.004*sign*fade(x,.018,.12)-.006*sign*fade(x,.076,.157)
        dy = (ry+dr)*np.sign(S)*abs(S)**(.88+.12*shaft)
        dy *= 1-.081*fade(x,.074,.148)+(.074*C-.104*g(C,-.32,.36)-.055*sign*S*g(C,-.28,.34))*(1-shaft)
        # Lift the toe and arch off the plane but leave two real contact pads.
        arch = .007*fade(x,-.067,-.022)*fade(x,.049,-.003)
        h = z+fade(z,.052,.009)*(arch+.011*fade(x,.097,.155))
        h += .012*C*fade(z,.062,.105)*fade(z,.197,.132)
        h += (.005*C+.002*sin(t*2+.6*sign))*fade(z,.313,.425)
        p = xyz(x,y+dy,h)
        foot = a.one('foot_'+side)
        w = mix(foot,a.one('ball_'+side),fade(x,.04,.109)*fade(z,.125,.061))
        w = mix(w,a.one('calf_'+side),fade(z,.097,.211))
        salt = g(z,.11,.08)*(.7+.24*sin(t+11*z))
        rub = g(x,.131,.034)*g(h,.053,.024)+g(z,.307,.083)*g(t,1.3*sign,.56)
        rub += .52*g(z,.206,.063)*g(t,-.6*sign,.61)+.45*g(t,2.4,.51)*g(z,.123,.114)
        col = [94,60,44]+salt[...,None]*[13,14,12]+rub[...,None]*[38,34,27]+dr[...,None]*2300
        grid(a,p[:4],w[:4],[46,37,32],3,.67,'hide')
        grid(a,p[3:7],w[3:7],[125,92,58],7,.69,'thread')
        grid(a,p[6:27],w[6:27],col[6:27],3,.47-.12*salt[6:27],'hide')
        grid(a,p[26:],w[26:],[73,45,34] if sign>0 else [85,53,36],3,.52,'hide')
        for k,r in [(6,.0023),(14,.0019),(26,.0026),(29,.0017)]:
            hem(a,p[k],w[k],[150,102,64] if k in (6,29) else [58,42,30],r,n=4,surface=3)
        # Two-ply twist rises at the back where the heel takes the load.
        u = loop(136)
        for phase in (0,pi):
            f = 31*u+phase
            line = np.stack([np.interp(u,t[0],v) for v in p[3].T],1)
            line += xyz(.0016*cos(u)*cos(f),.0016*sin(u)*cos(f),.0068+.00265*sin(f))
            binding = mix(foot,a.one('ball_'+side),fade(line[:,0],.04,.109))
            thread(a,line,.00345,binding,[181,144,96] if phase else [143,109,70],7,.71,4,True)
        # Reinforcement runs up the outer seam and under a copper keeper.
        j = 20+sign*11
        tab = p[16:29,j-1:j+2].copy()
        tab[...,1] += .0013*sign
        grid(a,tab,w[16:29,j-1:j+2],[124,78,49],3,.56,'hide')
        for k in (0,2):
            hem(a,tab[:,k],w[16:29,j+k-1],[155,109,70],.00148,False,4,3)
            base = p[16:29,j+k-1]-[0,sign*.0005,0]
            grid(a,np.stack([base,tab[:,k]],axis=1),w[16:29,j+k-1,None],
                 [78,54,39],3,.57,'hide',flip=(k==2))
        sphere(a,tab[-1,1],[.006,.004,.006],'calf_'+side,[180,119,70],4,.32,10,6)


def breeches(a):
    # Blend each tubular leg into a half-seat. The last quarter of each
    # ring closes the common gusset; only the outer arcs continue upward.
    fork = .851
    z = np.r_[.403,.428,.440,.449,.466,.479,np.linspace(.494,fork,25)][:,None]
    f = np.linspace(0,1,33)[None,:]
    t = 2*pi*f-.54
    half = np.minimum(f*4/3,1)*pi
    join = fade(z,.722,fork)
    width = PchipInterpolator([.403,.428,.449,.466,.479,.525,.59,.65,.76,fork],
                              [.041,.048,.057,.072,.077,.071,.074,.081,.090,.096])(z)
    for side,sign in SIDES:
        b = a.one('thigh_'+side)
        w = mix(a.one('calf_'+side),b,fade(z,.458,.606))
        pull = .26+g(z,.496,.062)*(.91-.38*cos(t))+.37*g(z,.752,.071)
        ripple = (.0053*sin(105*z+2.3*sin(2*t+11*z)+sign)+.0029*cos(154*z-3*t))*pull
        r = width+fade(z,.451,.481)*(ripple+.0031*cos(7*t+6*z)+.0023*cos(12*t-8*z))
        x = -.028+.014*g(z,.506,.06)+1.08*r*cos(t)
        y = sign*(.116+r*sin(t))
        h = z+.008*sin(3*t+24*z)*fade(z,.445,.48)*(1-join)
        X = -.035+.141*np.where(f<.75,cos(half),8*(f-.75)-1)
        Y = sign*.189*sin(half)
        Y[:,24:] = 0
        p = xyz(x+(X-x)*join,y+(Y-y)*join,h)
        p[:,-1] = p[:,0]
        w = mix(w,a.one('pelvis'),join*fade(abs(p[...,1]),.127,.016)*.78)
        ink = [77,78,85]+ripple[...,None]*1560+g(z,.529,.047)[...,None]*g(t,0,.73)[...,None]*[15,13,9]
        grid(a,p,w,ink,2,.75,'cloth',flip=sign<0)
        hem(a,p[:,11],w[:,11],[113,101,90],.00138,False,4)
        k = np.linspace(0,1,13)[:,None]
        top = xyz(-.035+(X[:,:25]+.035)*(1-.14*k**2),Y[:,:25]*(1-.13*k**2),fork+.213*k)
        seat = mix(w[-1,:25],a.one('pelvis'),fade(k,0,.59))
        grid(a,top,seat,[70,71,78],2,.77,'cloth',flip=sign<0)
        hem(a,top[:,11],seat[:,11],[113,101,90],.00138,False,4)
