"""One colour negative for both sides of each length, and its relief in UV space."""
import numpy as np
from PIL import Image, ImageDraw
from linen_fold import CHARTS, INDIGO, ROSE, FLAX, SWATCH, darn, join, stitches


def bell(x):
    return np.exp(-x*x)


def tint(rgb, colour, weight):
    rgb += (colour-rgb)*np.clip(weight,0.,1.)[...,None]


def finish(rgb, height, index, rng):
    left,top,right,bottom = CHARTS[index]
    towel = index>=2
    pad = 19
    rows = slice(top-pad,bottom+pad)
    columns = slice(left-pad,right+pad)
    face = rgb[rows,columns]
    relief = height[rows,columns]
    y,x = np.indices(relief.shape,dtype=np.float32)-pad
    w,h = right-left,bottom-top
    u = x/w
    arc = 36 if towel else 39
    t = np.maximum(0,(y-arc)/(h-arc))
    if towel:
        tint(face,[161,169,159],.93+relief*.1)
        # A woven-in band only at the two ends of the shorter length.
        edge = h-y+.79*np.sin(23*u)+.31*np.cos(49*u)
        for at,width,colour in [(29,2.1,[71,96,98]),(37,1.3,[104,122,115]),
                                (54,6.1,[76,96,99]),(67,1.5,[119,105,78])]:
            stripe = np.clip(width+.6-abs(edge-at),0,1)
            tint(face,colour,stripe*.62)
            relief += .25*stripe
    else:
        # A narrow, slightly wandering lap seam; the other bolt aged yellower.
        delta = (u-join(t))*w
        face += np.clip(delta+.5,0,1)[...,None]*[1.4,-1.7,-5.7]
        ridge = bell(delta/5.6)
        track = bell((delta-5.8)/1.4)+bell((delta+5.)/1.1)
        bite = np.maximum(0.,np.cos(1.15*y+.45*delta+np.sin(.12*y)))**3
        relief += 1.6*ridge-.47*track+.31*bite*ridge
        face += (4.*ridge-29.*track+ridge*bite*19)[...,None]
        face -= (bell((delta+8.)/3.3)*8.)[...,None]
        # Shallow, unequal press lines from the cupboard stack. Not painted light.
        for crease in (.272,.708):
            r = (t-crease)*h+9*np.sin(5*u+crease*12)+2.5*np.cos(36*u)
            relief += .87*bell(r/4.)-.34*bell((r+5.)/2.)
            face -= (bell(r/3.)*5.)[...,None]
    # The edge taken up in the hem and each row of little running stitches.
    for distance,along,width in [(np.minimum(x,w-x),y,11.),(h-y,x,24. if not towel else 14.)]:
        d = distance-.8*np.sin(along*.026)-.4*np.sin(along*.117)
        pucker = bell((d-width)/1.76)
        stitch = np.maximum(0,np.cos(along*1.04+np.cos(.081*along)))
        band = np.clip((width-d)*.75+.5,0.,1.)
        relief += .51*band-.71*pucker+.57*stitch*pucker+.69*bell(d/3.)
        face -= (band*6.+pucker*(31.-stitch*36.)+bell(d/2.)*21.)[...,None]
    if index==0:
        # One repurposed fragment, slightly skewed, with the old fold showing.
        dist = darn(u,t)*1130
        inside = np.clip(.5-dist,0,1)
        tint(face,[169,155,130],inside*.68)
        tuck = bell((dist+7.)/2.)
        seam = bell((dist-1.)/1.9)
        relief += 1.46*inside-.49*seam-.25*tuck
        face -= (35.*seam+13.*tuck)[...,None]
        for i in range(7):
            d = t-.606+.07*(u-.29)-i*.0042
            tint(face,[145,132,105],.13*inside*bell(d/.0009))
        # Small pricks and slanting stitches over the turned edge.
        phase = np.where(abs(u-.288)>.075,y,x)*.13
        saw = np.abs(2*(phase%1.)-1.)
        zig = bell((dist+6.6-8.*saw)/1.33)*np.clip(1.-dist*.08,0.,1.)
        tint(face,[133,110,85],.86*zig)
        relief += .54*zig
        # Abrasion by the hand, with remnant indigo around empty needle holes.
        rub = bell((u-.118)/.059)*bell((t-.931)/.016)
        tint(face,[170,164,151],.36*rub)
        for ink,a,b in stitches():
            for i,j in (a,b):
                d2 = ((u-i)*w)**2+((t-j)*(h-arc))**2
                tint(face,[77,77,73],np.exp(-d2*.47))
                relief -= .46*np.exp(-d2*.25)
    # Water wicked into one selvedge; slight foxing at the fold, not all over.
    for _ in range(24):
        a,b = rng.uniform(.02,.98), rng.uniform(.958,1.02)
        stain = bell((u-a)/rng.uniform(.004,.033))*bell((t-b)/rng.uniform(.008,.04))
        tint(face,[144,104,64],rng.uniform(.016,.11)*stain)


def chart(lib):
    rng = np.random.default_rng(54081)
    size = 2048
    rgb = np.full((size,size,3),[222,214,192],dtype=np.float32)
    height = np.zeros((size,size),dtype=np.float32)
    for index in range(4):
        finish(rgb,height,index,rng)
    for (x,y),colour in zip(SWATCH,(INDIGO,ROSE,FLAX)):
        rgb[y-80:y+80,x-80:x+80] = colour
    rgb[1830:2020,1280:2040] = [190,174,144]

    def noise(w,h):
        coarse = rng.standard_normal((h,w),dtype=np.float32)
        return np.asarray(Image.fromarray(coarse).resize((size,size),Image.Resampling.BICUBIC))

    # Broken slubs at several scales. The fine tabby is baked, so it travels
    # through the texture's mip chain instead of beating against screen pixels.
    y,x = np.indices(height.shape,dtype=np.float32)
    warp = np.sin(x*2.67+.55*noise(63,11)+.16*noise(700,20))
    weft = np.sin(y*2.74+.59*noise(9,83)+.19*noise(17,650))
    crossed = .43*warp+.46*weft+.71*warp*weft
    slub = noise(1170,31)+noise(42,1230)
    fleck = rng.standard_normal(height.shape,dtype=np.float32)
    height += .23*crossed+.19*slub+.16*fleck+.33*noise(159,168)
    rgb += (2.1*noise(9,12)+1.62*noise(38,28)+1.4*slub+3.1*fleck+5.9*crossed)[...,None]
    image = Image.fromarray(np.uint8(np.clip(rgb,0,255)))
    # Undercolour at each actual thread, interrupted through the unpicked run.
    d = ImageDraw.Draw(image)
    for ink,a,b in stitches():
        if ink>=0:
            d.line([(32+i*1028,71+j*1309) for i,j in (a,b)],(INDIGO,ROSE)[ink],width=2)
    image.save(lib.d/'T_WardLinen.png',compress_level=4)
    lib.texture('T_WardLinen')
    relief = height.reshape(1024,2,1024,2).mean((1,3))
    v,u = np.gradient(relief)
    rough = .808-.042*relief+.028*noise(52,37)[::2,::2]
    data = np.stack((.5-.29*u,.5-.29*v,np.clip(rough,.63,.94)),axis=-1)
    Image.fromarray(np.uint8(np.clip(data*255.+.5,0,255))).save(lib.d/'T_WardWeft.png')
    lib.texture('T_WardWeft','data')
