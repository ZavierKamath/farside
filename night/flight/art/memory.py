"""Repaint the flight recorder at two screen pixels per mark (Pillow, NumPy, SciPy)."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates

OUT = Path(__file__).parent
H, W = 540, 960
rng = np.random.default_rng(1017)
Y, X = np.mgrid[:H, :W].astype(float)
# The tilted plane of the lid and its engraved border.
V = (Y - 214 + .185 * (X - 507)) / .9292
U = X - 507 - .32 * V
grain = rng.normal(size=X.shape)
ink = grain * .25 + ((X + Y) % 2 - .5) * .75 + ((X//2 + Y//2) % 2 - .5) * .25


def noise(w, h, x=X, y=Y):
    a = rng.normal(size=(int(np.ptp(y)/h)+8, int(np.ptp(x)/w)+8))
    return map_coordinates(a, (y/h, x/w), order=3, mode='grid-wrap')


def clip(f):
    return np.clip(f, 0, 1)


def bloom(x, y, w, h):
    return np.exp(-((x/w)**2 + (y/h)**2))


def color(s):
    return np.array(list(bytes.fromhex(s)), float)


def palette(f, stops):
    swatch = np.array([color(c) for c in stops.split()])
    return np.stack([np.interp(f, np.linspace(0, 1, len(c)), c) for c in swatch.T], -1)


def glaze(image, mask, pigment):
    image += (pigment - image) * clip(mask)[..., None]


def print_ridges():
    # Families of ink lines meet at a delta below the left shoulder of the loop.
    # Draw the hairpin, opening fan and lower arch in the same coordinate system.
    pad = Image.new('L', (1200, 1200))
    pen = ImageDraw.Draw(pad)

    def family(n, start, end):
        for k in range(n+1):
            f = k/n
            p = np.array(start)*(1-f) + np.array(end)*f
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            # A ridge can fork and terminate between two neighbours.
            t = np.arange(0, s[-1], .4)
            curve = CubicSpline(s, p)(t)
            segments = [curve]
            forks = {12:{3:4.9,6:8.4,9:3.3,11:6.6}, 16:{1:5.2,3:7.2,6:6.4,9:4.8}}
            turn = forks.get(n,{}).get(k)
            if turn:
                at = np.interp(turn,np.arange(len(s)),s)
                across = CubicSpline(s,(np.array(end)-np.array(start))/n)(t)
                curve -= across * np.exp(-((t-at)/14)**2)[:,None]
                segments = [curve[t<at+2],curve[t>at+19]]
            for segment in segments:
                pts = (segment*3+600).round().astype(int)
                pen.line(list(map(tuple, pts)), 255, width=7)

    family(12,
           [(76,190),(65,117),(28,52),(3,16),(-9,-7),(-13,-22),(-9,-31),
            (-4,-27),(-3,-14),(6,8),(34,47),(72,115),(83,190)],
           [(-4,190),(-12,133),(-39,101),(-67,66),(-77,22),(-68,-48),(-17,-104),
            (34,-91),(65,-36),(83,10),(124,52),(163,110),(190,190)])
    family(16,
           [(-155,128),(-119,97),(-94,74),(-85,52),(-84,20),(-73,-52),(-18,-110),
            (38,-96),(70,-38),(89,9),(131,50),(170,107),(197,190)],
           [(-251,93),(-224,38),(-193,-7),(-178,-43),(-168,-84),(-136,-160),(-40,-210),
            (56,-196),(133,-131),(171,-37),(210,6),(273,46),(301,190)])
    family(21,
           [(-169,148),(-117,104),(-92,83),(-77,66),(-62,83),(-40,109),(-20,135),(-11,190)],
           [(-211,277),(-163,228),(-129,203),(-101,191),(-84,193),(-63,215),(-38,246),(-27,316)])
    # Map the heel, twist and pressure of the thumb onto the metal.
    x = .961*(X-525) + .279*(Y-208)
    y = -.279*(X-525) + .961*(Y-208)
    x += 8*np.tanh(y/48) + 2.6*noise(44, 65) + .64*noise(11, 15)
    y += 3.6*noise(45, 43) + .45*noise(13, 10)
    rel = np.hypot(x/125, (y+3)/163)
    edge = rel + .054*noise(26, 29) + .025*noise(7, 9)
    ridge = map_coordinates(gaussian_filter(np.asarray(pad, float)/255, 1.24),
                            (600+y*3,600+x*3), order=1)
    pressure = clip((1.05-edge)*3.9) * clip(.86 + .19*noise(14,18) + .15*noise(4,4))
    cracks = np.ones_like(x)
    for a,b,s,l in [(-52,25,-.28,56), (13,102,.12,130), (93,3,-.6,40), (-67,-100,.6,34)]:
        cracks -= bloom(x-a, y-b-s*(x-a)-.002*(x-a)**2, l, 1.6)
    pores = clip(1.57+.48*noise(1.2,1.1))
    oil = clip(pressure*cracks*pores*(ridge*1.33-.11 + .16*grain))
    return x, y, oil, pressure


def mark(shade, sun):
    x,y,oil,pressure = print_ridges()
    gleam = bloom(x+9,y+.21*x+19,118,85)
    f = .38 + .44*gleam - .19*noise(36,30) + .06*grain + .12*ink
    hue = palette(f, '782e42 d7513a ff9248 ffd464 fff597 ffffe0')
    glaze(sun, pressure*.13, color('ef7635'))
    # Drag at the heel, a warm haze over the close-packed ridges, and the
    # much narrower mirror highlight where the skin left most of its oil.
    sun[:] += gaussian_filter(oil, 6)[...,None]*color('512216')
    glaze(sun, np.roll(oil,2,axis=0)*.44, color('260e27'))
    glaze(sun, oil*.91, hue)
    specular = bloom(x+21, y+.42*x+32, 57, 17)
    sun[:] += (oil*specular)[...,None]*color('5396a1')
    glaze(shade, oil*.052, color('7891b2'))


# The two exposures share the same tooling marks and etched details.
BLUED = ('060719 101127 161933 252d59 467e9e 86d4eb dafffa',
         '140f23 25142b 422039 763442 bd5437 ffa03c fff5a0')
BRASS = ('070717 21132a 4b2438 86423c b96542 f5a355 ffe798',
         '190c24 4e1628 9d3322 d15b24 f89021 ffcc55 fffecf')
COPPER = ('070a1a 24132a 521c33 a03932 eb5938 ffa85e fff4b1',
          '1d101c 7b1627 b32e23 ec4f18 ff8221 ffd659 fff3bf')
BOARD = ('070817 11122a 12233e 124267 246c83 53c8be 92ffe5',
         '0a0b23 2c152c 592433 8b3833 c4642c ff9439 fff8ab')
BLACK = ('050615 0e0c21 161329 211d3c 383058 65527f b48483',
         '09071b 120b1f 271024 46162b 7c2530 d65839 ff9c58')
TIN = ('0b091e 141129 34355c 4d6e98 86b3c8 a6efec ecfffc',
       '241030 4c1a34 894c53 cc7953 ffac54 ffec94 fffff0')
shade = np.zeros((H,W,3))
sun = np.zeros_like(shade)


def paint(mask, value, material=BLUED):
    v = (value[mask] if np.ndim(value) else value)
    v = np.round(34*v + .78*ink[mask])/34
    for img, stops in zip((shade, sun), material):
        img[mask] = palette(v, stops)


def box(x,y,w,h,r):
    dx,dy = abs(x)-w+r, abs(y)-h+r
    return r - np.hypot(np.maximum(dx,0),np.maximum(dy,0)) - np.minimum(0,np.maximum(dx,dy))


def scratches():
    canvas = Image.new('L', (W,H))
    draw = ImageDraw.Draw(canvas)
    for i in range(1660):
        x,y = rng.uniform([60,0],[898,443])
        length = rng.exponential(6) + 1
        angle = rng.normal(-.18,.09) if i<1100 else rng.random()*3
        dx, dy = np.cos(angle)*length, np.sin(angle)*length
        strength = int(rng.uniform(15,145))
        draw.line((x,y,x+dx,y+dy),strength)
        if i%11 == 0:
            draw.line((x+2,y+3,x+2+.66*dx,y+3+.59*dy),strength//2)
    for i in range(22):
        x,y = rng.uniform([110,-40],[800,420])
        a = rng.integers(360)
        r = rng.uniform(39,145)
        draw.arc((x-r,y-r,x+r,y+r),a,a+rng.uniform(11,50),fill=int(rng.uniform(25,90)))
    light = np.asarray(canvas)/255
    return light - .46*np.roll(light,1,axis=0)


patina = .034*noise(17,17) + .019*noise(5,4) + .012*grain
brush = .025*noise(26,.77,U,V) + .018*noise(95,1.7,U,V)
wear = scratches()


def board():
    # A strip of exposed board alongside the sealed case. The lines come
    # round the bend in families and run out to individual solder pads.
    paint(X>=0, .285 + patina - .15*clip((V-140)/210), BOARD)
    lines = Image.new('L', (W,H))
    pen = ImageDraw.Draw(lines)

    def route(points, width=2):
        pen.line([(507+x+.32*y,214+.87*y-.185*x) for x,y in points],255,width)

    pads = []
    for side in [-1,1]:
        for j in range(3):
            for i in range(6):
                a,b = side*(343+i*1.2), -148 + j*146+i*17
                d = side*(392-i*6)
                route([(side*300,b),(d,b),(d+side*62,b-62),(d+side*142,b-62),
                       (d+side*176,b-96),(d+side*288,b-96)])
                pads.append((a,b))
                pads.append((d+side*112,b-62))
    for j in range(4):
        for i in range(5):
            a,b = j*164-245+i*19,-246
            route([(a,-217),(a,b-23+i*3),(a-66,b-89+i*3),(a-66,-420)])
            pads.append((a,b))
    line = np.asarray(lines)>0
    paint(np.roll(line,1,axis=0),.15,BLACK)
    paint(line,.39+patina+brush,BRASS)
    for a,b in pads:
        x,y = 507+a+.32*b,214+.87*b-.185*a
        s = np.s_[max(0,int(y)-10):max(0,int(y)+10),max(0,int(x)-10):max(0,int(x)+10)]
        if not X[s].size:
            continue
        u,v = U[s]-a,V[s]-b
        r = np.hypot(u,v)
        for img,stops in zip((shade,sun), BRASS):
            img[s][r<7] = color('140d21')
            img[s][r<6] = palette(.44-.035*v[r<6],stops)
        for img,stops in zip((shade,sun), TIN):
            brightness = .38-.04*v+.56*bloom(u+1,v+2,2,1.3)-.24*bloom(u-1,v,1,2)
            img[s][r<4.6] = palette(brightness[r<4.6],stops)
    for a,b in [(-444,-29), (449,109), (440,-107), (-116,-305)]:
        u,v=U-a,V-b
        paint((abs(u)<44)&(abs(v)<62)&((v+61)%14<7), .4+.2*np.sin(u*1.2), TIN)
        d=box(u,v,33,72,6)
        paint(d>0,.28+patina,BLACK)
        paint((d>0)&(d<2)&((v<0)|(u<-30)),.47,BLUED)
        paint(np.hypot(u+22,v+60)<4,.08,BLACK)
    for img in (shade,sun):
        img[:] = gaussian_filter(img, (.66,.66,0))*.73


def screw(cx,cy,angle,r=16):
    x,y = U-cx,V-cy
    d = np.hypot(x,y)/r
    a = np.arctan2(y,x)
    sheen = np.cos(a+.81)
    polish = .15*np.cos(a*4+.43) + .05*np.cos(a*13) + patina + .3*wear
    paint(d<1.55,.2+.15*sheen+polish*.3,BLUED)
    paint(d<1.41,.03,BLACK)
    paint(d<1.31,.45+.22*sheen+polish,BRASS)
    paint((d<1.24)&(d>1.19),.21,BRASS)
    paint(d<1.095,.05,BLACK)
    paint(d<1,.47-.21*sheen+polish+.15*np.cos(a*2),TIN)
    paint(d<.84,.51-.14*sheen+.09*np.sin(x*.38+y*.22)+.04*np.cos(37*d)+.34*wear,TIN)
    p = x*np.cos(angle)+y*np.sin(angle)
    q = y*np.cos(angle)-x*np.sin(angle)
    paint((abs(q)<3.7)&(abs(p)<r-1),.78+.24*wear,TIN)
    paint((abs(q+.8)<2.8)&(abs(p)<r-1),.05,BLACK)
    paint((q<-.9)&(q>-3.5)&(abs(p)<r-2),.32+.28*wear,BLUED)


def loom(path, radius, material):
    # Wrap opposed threads around the hose in distance along the centreline.
    # The plait foreshortens rapidly toward the silhouette.
    a=np.array(path)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
    curve=CubicSpline(arc,a)
    samples=np.arange(0,arc[-1],.32)
    spine=curve(samples)
    tangent=curve(samples,1)
    bounds=np.floor(spine.min(0)-radius-24),np.ceil(spine.max(0)+radius+24)
    l,t=np.maximum(0,bounds[0]).astype(int)
    r,b=np.minimum([W,H],bounds[1]).astype(int)
    patch=np.s_[t:b,l:r]
    x,y=X[patch],Y[patch]
    distance,i=cKDTree(spine).query(np.stack((x,y),axis=-1))
    tx,ty=tangent[i].transpose(2,0,1)
    cross=(x-spine[i,0])*ty - (y-spine[i,1])*tx
    d=np.sign(cross)*distance/radius
    arc=np.arcsin(np.clip(d,-1,1))*radius
    u=(samples[i]+arc)/6.6
    v=(samples[i]-arc)/6.6
    turn=(np.floor(u)+np.floor(v))%2
    thread=np.where(turn,u,v)
    selvedge=.085*np.cos(6.28*thread)+.045*np.sin(18.85*thread)
    twist=.05*np.cos(6.28*np.where(turn,v,u))
    band=((np.floor(u)+2)%12<2)
    height=np.sqrt(clip(1-d*d))
    light=height*.27 - .25*d*(tx-.49*ty)
    sheen=.16*np.exp(-((d+.49*tx-.27*ty)/.3)**2)
    f=.16+light+sheen+selvedge+twist+.052*grain[patch]-.19*clip(abs(d)*12-11)
    f+=.13*band
    inside=abs(d)<1+grain[patch]*.017
    for j,img in enumerate((shade,sun)):
        view=img[patch]
        shadow=np.zeros_like(d)
        shadow[11:,4:]=clip((1.9-abs(d[:-11,:-4]))*1.5)
        view *= (1-.76*shadow[...,None])
        view[abs(d)<1.09]=color('100b20')
        view[inside]=palette(f[inside],material[j])
        stripe=inside&band
        view[stripe]=palette(f[stripe]-.07,BRASS[j])


def coupling():
    # Knurled brass shell, vulcanised strain relief and locknut.
    x,y=U+333,V-38
    z=y+1.3*np.sin(x/9)
    for start,end,h,m,bright in [
        (-69,20,24,BLACK,.10),(-64,-33,21,BLACK,.31),
        (-42,-9,24,BRASS,.4),(-40,-33,27,BRASS,.54),(-31,-16,25,BRASS,.46),
        (-12,10,29,BLACK,.12),(-11,-4,28,BRASS,.47),(-1,21,34,BRASS,.36)]:
        u=x+.12*y
        hit=(abs(z)<h)&(u>=start)&(u<=end)
        f=bright-.18*z/h+.3*np.exp(-((z+h*.52)/4)**2)+patina
        if start in (-64,-31):
            f+=.12*np.cos(u*1.7)
        f+=.19*((u-start)<1.5)-.25*((end-u)<1.8)
        paint(hit,f,m)


def housing():
    # Extrusion behind the lid. Split brass gasket and an indigo enamel wall.
    d=box(U,V,313,221,35)
    side=box(U+32,V-87,313,221,35)
    wall=np.maximum.reduce([box(U+32*i,V-87*i,313,221,35) for i in (0,.25,.5,.75,1)])
    occ = clip((wall+22)/25)
    for img in (shade,sun):
        img *= 1-.71*occ[...,None]
    fleck = patina+.35*wear
    value = .23+.22*bloom(U+284,V-216,17,209)+.08*np.cos(U/38)+fleck
    paint(wall>0,value,BLUED)
    paint((wall>0)&(side<4),.19+fleck,BLACK)
    paint((wall>0)&(side>4)&(side<9),value+.07,BRASS)
    for k in [28,37,46,55]:
        b=box(U+65,V-208-k,90,2.8,2)
        paint((b>-1.5)&(V>208+k),.43+patina,BLUED)
        paint(b>0,.08,BLACK)
    for h,w,val,m in [(21,314,.08,BLACK),(17,314,.39,BRASS),(13,314,.57,BRASS),
                      (10,313,.16,BLACK),(7,311,.33,BLACK),(3,309,.08,BLACK)]:
        edge=box(U+.38*h,V-h,w,221,35)
        paint(edge>0,val+fleck+.11*np.cos((U+.38*h)/32),m)
    bevel = .55 - .14*np.tanh(V/65) - .14*np.tanh(U/195) + .12*np.cos(U/16)
    paint(d>0,.11+fleck,BLACK)
    paint(d>2,bevel+.3*wear+.07*grain,BRASS)
    paint(d>5,bevel-.14+brush+fleck,BRASS)
    paint(d>10,bevel-.41+fleck,BRASS)
    paint(d>13,.08,BLACK)
    paint(d>16,.72-.21*np.tanh(V/110)+fleck,BLUED)
    paint(d>18,.36+fleck,BLUED)

    # Brushed metal, a faint reflection of the sky and polished edge wear.
    field = (.29 + .28*bloom(U+146,V+165,267,157) + .17*bloom(U-205,V+57,121,282)
             + .15*bloom(U+54,V-88,400,110) - .055*clip(V/120)
             + brush + .54*patina + .31*wear + .07*noise(67,18,U,V)*np.exp(-abs(d-21)/24))
    field += (.29*bloom(U+151,V+202,174,70) - .12*bloom(U-145,V-121,136,106)
              + .10*bloom(U+175,V+192,530,9) - .04*clip((V+40)/110))
    paint(d>21,field,BLUED)
    paint((d>25)&(d<26),field+.16,BLUED)
    paint((d>26)&(d<28),field-.19,BLUED)
    for a,b,angle in [(-258,-166,-.67),(258,-166,.55),(-258,166,.79),(258,166,-.12)]:
        screw(a,b,angle)
    for i in range(5):
        u,v=U-242,V-23*i+55
        slot=box(u,v,28,5.2,5)
        paint((slot>-2.6)&(v>0),.52+fleck,TIN)
        paint(slot>0,.06,BLACK)
        paint((slot>1)&(v>2),.33+patina,BRASS)


def lamp():
    x,y=U+218,V-82
    r=np.hypot(x,y)
    angle=np.arctan2(y,x)
    g=.18*np.cos(angle+.4)-.12*np.sin(3*angle)+.06*np.sin(9*angle)+patina
    paint(abs(x)+abs(y)<59,.42+g,BRASS)
    paint(abs(x)+abs(y)<55,.12+patina,BLACK)
    paint(abs(x)+abs(y)<50,.41+g,BRASS)
    paint(abs(x)+abs(y)<47,.29+patina,BLUED)
    paint(r<31,.06,BLACK)
    paint(r<28,.45+g,BRASS)
    paint(r<26,.31-g,BRASS)
    paint(r<23,.55-g,BRASS)
    paint(r<20,.08,BLACK)
    paint(r<16,.43+g,TIN)
    paint(r<14,.06,BLACK)
    lens=palette(.16+.3*bloom(x-4,y-8,7,4)+.55*bloom(x+5,y+6,4,2),
                 '040d1f 134355 147884 9de1df')
    for img in (shade,sun):
        img[r<12]=lens[r<12]


def save(name,image):
    im=Image.fromarray(np.clip(image,0,255).astype('uint8'))
    im.save(OUT/f'memory-{name}.webp',lossless=True,method=4)


def recording():
    x,y=U+218,V-82
    r=np.hypot(x,y)
    delta=abs(x)+abs(y)
    def tint(value, c):
        return value[...,None]*color(c)
    out = tint((r<12)*1. + bloom(x,y,16,16)*.56, '06dbc1')
    out += tint(bloom(x+1,y+2,7,7)*1.6 + (r<5)*1., 'd5fffd')
    out += tint(bloom(x,y,35,36)*.47 + bloom(x,y,81,61)*.27, '07cfec')
    out += tint(((r>18)&(r<24))*.37 + ((abs(delta-50)<1.5)&(r>35))*.25, '4cf7f0')
    out += tint(bloom(X-315,Y-326,69,1.27)*.47 + bloom(X-315,Y-326,2,23)*.48, '81fdff')
    out += tint(clip(.21+brush*2+wear)*bloom(x,y,118,46), '158bda')
    out *= (1-.45*bloom(x,y,32,31)*(r>14))[...,None]
    fade=clip((159-abs(X-316))/42)*clip((104-abs(Y-325))/32)
    save('lamp',(out*fade[...,None])[220:430,156:476])


def main():
    board()
    loom([(-75,106),(22,141),(87,213),(134,246),(221,231)],12,COPPER)
    loom([(216,297),(123,314),(58,281),(40,189),(91,81),(125,8),(121,-56)],20,BOARD)
    coupling()
    housing()
    loom([(1044,159),(978,212),(936,309),(912,396),(807,463),(607,526)],23,BLACK)
    lamp()
    # Glancing light along the lip of the lid and the screws.
    lid=box(U,V,313,221,35)
    glaze(shade,clip(lid/10)*.37*bloom(U+125,V+184,327,130),color('140f31'))
    shade[:] += bloom(U+76,V+200,276,13)[...,None]*color('062638')
    sun[:] += (bloom(U+75,V+201,226,62)[...,None]*color('4b2509')
               + bloom(U+110,V+215,177,7)[...,None]*color('98552e'))
    mark(shade,sun)
    recording()
    for img,name in [(shade,'shade'),(sun,'sun')]:
        falloff=clip((Y-343)/164)
        vignette=clip(.15+1.12*bloom(X-478,Y-192,471,296))
        glaze(img,1-vignette*(1-falloff*falloff*(3-2*falloff)),color('090819'))
        save(name,img)


if __name__ == '__main__':
    main()
