"""Dust planet. Run with numpy, scipy and Pillow. All coordinates are in plate pixels."""
from pathlib import Path
from math import pi, sin, cos, hypot, tau
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageColor
from scipy.ndimage import map_coordinates

OUT = Path(__file__).resolve().parent
W, H = 1440, 900
Y, X = np.mgrid[:H, :W].astype('f')
r = Random(3526)
U, pick, R = r.uniform, r.choice, r.random
rng = np.random.default_rng(1357)

# The cold inks are shared with the glacial print.
ink, navy, cobalt, sea = '#081e38', '#0a3259', '#055a8a', '#328fb0'
ice, paper, yellow, red = '#a1dbdc', '#fff1ce', '#ffae19', '#e6421c'
indigo, wine, plum, rust = '#212247', '#7b2334', '#49213b', '#b42e25'
terra, flame, melon, peach, biscuit = '#d94221', '#f35b24', '#ff8334', '#ffae55', '#ffd485'


def color(c):
    return np.array(ImageColor.getrgb(c), dtype='f')


def wash(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def noise(lx=1, ly=None, size=(W,H)):
    w,h = size
    src = rng.standard_normal((round(h/(ly or lx)),round(w/lx)), dtype='f')
    return np.asarray(Image.fromarray(src).resize(size, Image.Resampling.BICUBIC))


def print_block(im, scale=1):
    """A chipped key block, one misregistered ink and the rough tooth of the paper."""
    size = im.size
    def fibre(x=1,y=None):
        return noise(x, y, size)
    def cut():
        return scale*sum(fibre(2**i)*.88**(8-i) for i in range(9))
    y,x = np.mgrid[:size[1],:size[0]].astype('f')
    uv = [y+.43*cut(), x+.5*cut()]
    a = np.stack([map_coordinates(ch, uv, order=1, mode='reflect')
                  for ch in np.array(im, dtype='f').transpose(2,0,1)],axis=2)
    a[:,1:,0] = a[:,:-1,0].copy()
    tooth = fibre()*8.7 + fibre(3)*3.7 + fibre(51,2)*2.75 + fibre(38)*3.05
    a[:,:,:3] += tooth[:,:,None]
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)))


def poly(q, c):
    p.polygon([tuple(pt) for pt in q], fill=c)


def line(q, c, w=1):
    p.line([tuple(pt) for pt in q], fill=c, width=max(1,round(w)), joint='curve')


def dot(x, y, rad, c, ratio=1):
    p.ellipse((x-rad, y-rad*ratio, x+rad, y+rad*ratio), fill=c)


def fray(points, steps=3, amount=.12):
    q = list(points)
    for _ in range(steps):
        out = [q[0]]
        for (x,y),(u,v) in zip(q,q[1:]):
            t = U(.34,.66)
            size = hypot(u-x,v-y)*amount
            out.extend([(x+(u-x)*t+U(-size,size), y+(v-y)*t+U(-size,size)),(u,v)])
        q = out
    return q


def stroke(q, c, w):
    """Pointed at both ends like a knife cut."""
    if w < 1.7 or len(q) < 3:
        line(q, c, w)
        return
    a = np.asarray(q)
    dx,dy = np.gradient(a, axis=0).T
    t = np.linspace(0,pi,len(q))
    h = (.5*w*np.sin(t)**.73/np.maximum(.001,np.hypot(dx,dy)))[:,None]
    n = np.stack([-dy,dx], axis=1)*h
    poly(np.concatenate((a+n,(a-n)[::-1])),c)


def sand():
    global p
    # A diagonal field of wind-scoured dunes. Cut each crest four or five times
    # using finer tools, leaving the flats open for the scout.
    v = Y + X*.115 + noise(260,77)*8 + 14*np.sin(X/193 + Y/68)
    w = noise(337,83)*.12+noise(118,25)*.054+noise(71,5)*.025
    a = wash(color('#f45122'),color('#ffc061'),.33+w+np.cos(v/65)*.19+.1*np.cos(v/18))
    a = wash(a,color('#d42f1b'),.57-.58*np.sin(Y/900*pi)+noise(372,178)*.056)
    im = Image.fromarray(a.astype('uint8'))
    p = ImageDraw.Draw(im, 'RGBA')
    for _ in range(108):
        x,y = U(-90,1540),U(-80,960)
        width,h = U(70,630),U(-65,32)
        slope = U(-.22,.075)
        phase = U(0,pi*2)
        def arc(t):
            return x+width*t,y+slope*width*t+(1-t*t)*(h+6*np.cos(t*4+phase))
        t = np.linspace(-1,1,57)
        q = np.array(arc(t)).T
        stroke(q, pick([flame,melon,terra,peach,biscuit])+pick(['24','39','58']), U(5,45))
        for i in range(r.randint(5,18)):
            y += U(.4,4.2)
            t = np.linspace(U(-1,.2),U(.25,1),28)
            stroke(np.array(arc(t)).T, pick([red,peach,peach,rust,biscuit])+pick(['39','46','51']), U(.5,4.7))
    for _ in range(2200):
        x,y = U(-50,W+50),U(0,H+10)
        dx = U(5,99)*R()
        dy = dx*U(-.2,.01)
        line([(x,y),(x+dx,y+dy)],pick([paper,red,wine,peach,peach])+'54')
    p = ImageDraw.Draw(im)
    return im


# The two cliff lips share the same uppermost stone. Points follow the cuts from
# the head towards the bottom of the frame. The near bends hide the far faces.
west = [(713,291),(693,298),(699,317),(684,335),(640,350),(598,379),(591,400),
        (615,416),(668,426),(683,444),(658,461),(613,480),(600,498),(597,531),
        (572,552),(563,572),(525,587),(495,610),(445,629),(415,666),(432,687),
        (484,705),(503,728),(478,753),(449,758),(436,779),(369,804),(332,834),
        (275,851),(251,881),(167,910),(104,964)]
east = [(713,291),(749,303),(780,326),(786,352),(766,374),(737,390),(755,403),
        (824,414),(879,438),(911,449),(934,482),(932,515),(905,537),(897,555),
        (853,580),(837,606),(858,625),(922,637),(938,660),(981,678),(1024,714),
        (1065,726),(1087,755),(1071,809),(1023,828),(995,854),(1007,880),(1095,926)]


def prepare(bank):
    lip = []
    for a,b in zip(bank,bank[1:]):
        d = hypot(a[0]-b[0], a[1]-b[1])
        lip.extend(fray([a,b],round(np.log2(d/8)),.127)[:-1])
    return lip+[bank[-1]]


def shoulders(lip, side):
    # Thinning sandstone beds exposed in a few places on the high ground.
    x,y = np.asarray(lip).T
    n = len(x)
    t = np.arange(n)
    for i in range(109):
        d = (R()**2)*82
        start = r.randint(0,n-6)
        end = min(n,start+r.randint(4,29))
        xx = x-side*d*(1+.21*np.sin(t/7))
        yy = y-d*(.49+.25*np.sin(t/12))
        c = pick([peach,peach,melon,terra,biscuit,flame])
        stroke(np.stack([xx,yy],1)[start:end], c,U(1,9))
    for i in range(100):
        x0,y0 = pick(lip)
        w = U(7,39)*pick([.65,.6,1,1.3,1.7]); dx,dy = -side*w,U(-.61,.19)*w
        q = fray([(x0,y0),(x0+dx*.6,y0+dy),(x0+dx,y0+dy*.7)],2,.22)
        stroke(q,pick([wine,rust,terra,peach,biscuit]),U(.75,3))
        if i%3==0:
            x0,y0 = q[4]
            line(fray([(x0,y0),(x0+.35*dx,y0+dy-8)]),rust)


# Shaded sandstone by value, from the deepest cool blue to a sunlit cut.
pigment = ['#071d39','#10315a','#252547','#53213e','#902036','#bd2423','#e33a1d',
           '#fb531e','#ff822f','#ffab46','#ffcd79','#ffdc99',paper]


def gorge(lip, side):
    global p
    im = Image.new('RGB',(W,H),ink)
    p = ImageDraw.Draw(im)
    zbuf = Image.new('L',(W,H),255)
    z = ImageDraw.Draw(zbuf)
    n = len(lip)
    x,y = np.asarray(lip).T
    # Irregular strata. Keep neighbouring outcrops in register around bends.
    course = np.r_[0,6,11,14,25,29,41,47,52,54,64,86,90,99,104,124,129,140,151,
                   159,180,186,189,200,231,238,244,254,278,291,299,323,369,405,502,691]
    tint = [2,0,-1,0,1,-1,1,0,-2,1,0,-1,1,2,-1,0,1,-1,0,0,-1,1,1,0,1,0,2,0,-1,1,0,0,1,0,0]
    d,s = course[:,None], np.arange(n)[None,:]
    k = .5*np.sin(s/5.7)+.34*np.cos(s/11.3)+.2*np.sin(s/1.8)
    # Each lower bench projects a little way into the void.
    ledge = 4*(d>=52)+2*(d>=99)+7*(d>=140)+18*(d>=189)+10*(d>=244)
    a = .18*d + ledge
    xx = x + side*a*(1+.29*k) + d*.023*np.sin(d/23+s/3) + np.sin(d/19)*1.67
    yy = y + d*(.93+.15*k+.062*np.sin(d/35+s/7)) + 5*np.sin(d/14)*np.cos(s/5)
    q = np.stack([xx,yy],2)
    # Consecutive panels of exposed rock. The right bank faces away from the sun.
    for j in range(n-1):
        dx,dy = x[j+1]-x[j],y[j+1]-y[j]
        angle = side*(.76*dy-.58*dx)/max(.01,hypot(dx,dy))
        value = 3.95+3.75*angle + U(-1.25,1.55) + .85*cos(j*.68)
        if side<0:
            value += .16
        value = max(1.05,min(9,value))
        def paint(depth,delta):
            fade = max(.09,1-depth/420)**1.45
            return pigment[min(12,max(0,round((value+delta)*fade)))]
        for i,depth in enumerate(course[:-1]):
            quad = [tuple(pt) for pt in q[[i,i,i+1,i+1],[j,j+1,j+1,j]]]
            c = paint(depth,tint[i]*pick([1,1,1,.5,1.25]))
            p.polygon(quad,c)
            z.polygon(quad,min(254, int(depth*.57)))
            if depth < 208 and R()<.46:
                line(quad[0:2],paint(depth,U(-2,2)),pick([1,1,2]))
        # Split the cliff into narrow buttresses with long tapered incisions.
        for _ in range(5):
            i = r.randrange(18)
            b = r.randint(i+2,min(i+17,len(q)))
            f = pick([0,0,U(.13,.84)])
            path = q[i:b,j]*(1-f)+q[i:b,j+1]*f
            c = paint(course[(i+b)//2],pick([-3,-2,-2,-1,1,2]))
            stroke(fray(path,1,.046),c,U(.45,3.1))
        if R()<.47:
            line(fray(q[:r.randint(6,16),j],1,.08),paint(40,-3))
    return im, np.asarray(zbuf)


def cleft(im):
    global p
    l,h = prepare(west),prepare(east)
    shoulders(l,1); shoulders(h,-1)
    a,za = gorge(l,1)
    b,zb = gorge(h,-1)
    a.paste(b,mask=Image.fromarray((za>zb).astype('uint8')*255))
    cut = Image.new('L',(W,H))
    edge = l[::-1]+h[1:]
    ImageDraw.Draw(cut).polygon(edge,255)
    im.paste(a,mask=cut)
    p = ImageDraw.Draw(im)
    for j,(u,v) in enumerate(zip(edge,edge[1:])):
        stripe = pick([paper,paper,biscuit,peach,biscuit])
        line(fray([u,v],1,.09),stripe,U(.5,4.3))
        for _ in range(3):
            x,y = u
            h = U(3,19)
            line(fray([(x,y-1),(x+h*.07,y+h)],2,.13),pick([stripe,rust,terra,peach]),U(.8,2.2))


def stone(x, y, w, h):
    """A chip of basalt, with a little slice of sunlight."""
    t = U(-.28,.27)
    shadow = pick([ink,ink,indigo,plum]) if w>7 else pick([rust,wine,plum])
    a,b = x-.63*w,y-h*.25
    u,v = x+t*w,y-h
    poly([(a,b),(x+w*.54,y-.36*h),(x+w*.37,y),(x-w*.67,y+.13*h),
          (x-w*.55-1.6*h,y+.46*h),(x-.9*w-.83*h,y+.07*h)],shadow)
    poly([(a,b),(x-.41*w,y-.84*h),(u,v),(x+w*.33,y-.96*h),
          (x+w*.51,y-.48*h),(x+.16*w,y),(x-.34*w,y-.02*h)],pick([wine,plum,indigo,rust]))
    poly([(u,v),(x+w*.33,y-.96*h),(x+w*.51,y-.48*h),
          (x+.16*w,y),(x+(t-.12)*w,y-.43*h)],pick([red,flame,terra,melon]))
    line([(x-.35*w,y-h*.84),(u,v),(x+w*.33,y-.96*h)],pick([peach,biscuit,paper,melon]),max(1,w*.06))


def scree(x, y, w, h, count, size):
    group = []
    for _ in range(count):
        a = U(0,tau)
        d = R()**.87
        xx,yy = x+w*d*cos(a), y+h*d*sin(a)-w*.126*d*cos(a)
        width = size*(R()**4+.06)*(1-.66*d)
        group.append((yy,xx,width,width*U(.32,.93)))
    for yy,xx,chip,height in sorted(group):
        if chip<3.3:
            line([(xx-chip,yy+.27*chip),(xx+.14*chip,yy)],pick([paper,biscuit,plum,rust,wine]),chip*.62)
        else:
            stone(xx,yy,chip,height)


def mesa(x, y, w, h, profile=None):
    # The back of the cap is visible, unlike the rim of the gorge. Work from the
    # distal talus fans towards the capstone, as in a reduction print.
    if profile is None:
        profile = [(-.54,-.07),(-.43,.08),(-.15,.14),(-.09,.18),(.19,.09),(.32,.12),(.51,-.03)]
    elif profile == 'fin':
        profile = [(-.54,-.07),(-.45,.14),(-.25,.13),(-.06,.035),(.09,.04),(.41,-.04),(.51,-.11)]
    elif profile == 'spire':
        profile = [(-.54,.12),(-.39,.15),(-.21,.21),(.02,.035),(.11,.12),(.20,.05),(.51,-.26)]
    front = [(x+i*w,y+j*w*.67) for i,j in profile]
    back = [front[0],(x-.42*w,y-.132*w),(x-.18*w,y-.16*w),
            (x-.04*w,y-.14*w),(x+.26*w,y-.19*w),(x+.38*w,y-.13*w),front[-1]]
    top = fray(front,2,.065)
    # Large ink pool thrown towards the lower left. Let a little stroked ground
    # show through the shadow under the sandstone fans.
    reach = U(1.31,1.78)
    q = [(x-w*.46-h*.14,y+h*.87),(x-w*.51-h*reach,y+h*1.32),
         (x-w*.28-h*(reach+.13),y+h*1.41),(x+w*.17-h*(reach-.06),y+h*1.41),
         (x+w*.42-h*(reach-.17),y+h*1.35),(x+w*.5,y+h)]
    poly(fray(q,3,.087),indigo)
    poly(fray(q,2,.052),ink)
    for _ in range(24):
        t=R()
        xx=x-w*.47-reach*h*t
        yy=y+h*(.91+.43*t)+w*U(-.053,.103)
        line([(xx,yy),(xx+h*.38,yy-h*.11)],pick([plum,indigo,ink]),U(.6,2.8))
    # Broad foot with red and blue talus fans.
    for i in range(4):
        ext = h*(.66-i*.066)
        a = [(x-w*.47-ext, y+h*(1.09-i*.09)),(x-.25*w-ext*.7,y+h*(1.21-i*.04)),
             (x-.17*w-ext*.41,y+h*(1.21-i*.02)),(x+.14*w,y+h*(1.30-.05*i)),
             (x+.41*w+ext*.5,y+h*(1.13-.04*i)),(x+.56*w+ext,y+h*(1.01-.03*i))]
        base = fray(a,3,.12)
        poly(base+top[::-1],[rust,wine,plum,indigo][i])
        for _ in range(30):
            j = r.randint(1,len(base)-4)
            x0,y0 = base[j]
            x1,y1 = base[j+r.randint(1,3)]
            color0 = pick([ink,indigo,plum,wine] if x0<x else [flame,rust,red,melon,wine])
            poly([(x0,y0),(x1,y1),(x+(x0-x)*.65,y0-h*.44)],color0)
    # Each facet has its own lean, with a shared protruding cap and shelves.
    xx,yy = np.array(top).T
    z = np.array([0,.06,.095,.18,.235,.35,.44,.47,.58,.74,.77,.84,.93,1.10])
    d = z[:,None]
    flare = d**2*.155+(d>.85)*(d-.85)*1.29-.03*(d>.095)+.05*(d>.72)
    spread = (xx-x)/w
    offset = np.sin(np.arange(len(top))*.56)*.075
    Xs = xx + h*flare*spread*2 + h*d*offset + rng.normal(0,.008,(len(z),len(top)))*h
    Ys = yy + h*d*(1+np.sin(np.arange(len(top))*.38)*.065) + rng.normal(0,.019,Xs.shape)*h*(d>.1)
    Xs[0],Ys[0] = xx,yy
    grid = np.stack([Xs,Ys],2)
    for j in range(len(top)-1):
        a,b = top[j]; u,v = top[j+1]
        angle = (b-v)/max(1,hypot(a-u,b-v))
        v = 4.3 + spread[j]*4.7 + angle*5.6 + U(-1,1)
        if j in (5,9,13,19):
            v -= 2.2
        def tone(k):
            return pigment[max(0,min(11,round(v+k)))]
        for i,t in enumerate([1,-1,0,0,0,-.5,.9,0,0,-1,1,0,-1]):
            quad = grid[[i,i,i+1,i+1],[j,j+1,j+1,j]]
            poly(quad,tone(t))
            if R()<.6:
                line(quad[:2],tone(t+U(-1.6,2)),U(.7,2.6))
        for i in range(7):
            t = U(0,1)
            s = r.randint(0,8)
            path = grid[:,j]*(1-t)+grid[:,j+1]*t
            stroke(fray(path[s:s+r.randint(3,10)],1,.055),tone(pick([-3,-2,-1,1,2])),U(.7,max(1.9,.033*w)))
    # Sunlight on the broken surface of the cap.
    cap = fray(back,2,.12)
    poly(cap+top[::-1],pick([melon,flame,peach]))
    for j in range(len(cap)-2):
        a,b = cap[j]
        poly([cap[j],cap[j+1],(x+(a-x)*.7,y-.04*w)],pick([peach,biscuit,melon,melon,red,flame]))
    for _ in range(36):
        a,b = pick(top[3:-2]); t = U(.1,.77)
        x1,y1 = a+(x-a)*t,b+(y-w*.16-b)*t
        line([(x1-w*.035,y1+w*.01),(x1+w*.074,y1-w*.014)],pick([red,terra,biscuit,peach]),U(1,2.6))
    for a,b in zip(top,top[1:]):
        line([a,b],pick([paper,biscuit,peach,paper]),U(1,3.4))
    scree(x,y+h*1.2,w*.8+h*.55,h*.226,55,min(25,w*.17))


def rim():
    lip = prepare([(1485,196),(1433,226),(1415,267),(1385,308),(1379,379),(1357,412),
                   (1350,479),(1341,504),(1356,557),(1358,596),(1392,642),(1424,692),(1478,728)])
    shoulders(lip,1)
    for i in range(10):
        q = [(a+i*(13+2.1*cos(j*.23)),b+i*6) for j,(a,b) in enumerate(lip)]
        c = [terra,red,rust,wine,plum,indigo,plum,indigo,navy,ink][i]
        poly(q+[(1600,730),(1600,200)],c)
        line(q,[biscuit,peach,melon,red,terra,rust,wine,plum,indigo,navy][i],2)
        for x,y in q:
            line([(x,y),(x+U(1,7),y+U(8,26))],pick([indigo,plum,wine,rust,terra]),U(.8,4))
    line(lip,paper,2)


def drift(x,y,w,h):
    # A low crescent of dust in the lee of a rock. Fragments of parallel curves
    # sit inside the cutting line, like fine-grained rings in the pearwood block.
    for i in range(32):
        d = U(.55,1.17)
        t = np.linspace(U(-pi*.92,.27),U(.29,pi*.94),37)
        a = x + d*w*np.cos(t)
        b = y + d*h*np.sin(t) - .14*(a-x) + h*.18*np.cos(3*t) + 2*np.sin(t*8+x)
        stroke(np.stack([a,b],1),pick([melon,peach,terra,flame,peach,biscuit]),U(.65,2.2))


def gravel():
    # Sediment collected on the plain and in rockfall zones. The relatively
    # empty strip in the middle separates the dark wheels from the ground.
    for x,y,w,h,n,size in [
        (471,102,125,27,114,14),(592,77,115,22,49,12),(739,82,98,27,47,12),
        (840,89,97,24,66,17),(1028,168,144,31,62,15),(1251,272,144,36,128,14),
        (1228,310,98,37,66,9),(1332,390,62,44,67,10),(1320,549,32,32,30,9),
        (70,354,179,42,133,24),(225,290,108,51,56,8),(305,213,82,38,65,17),
        (55,403,108,38,75,15),(139,411,116,36,48,7),(281,362,94,36,43,6),
        (550,350,64,31,51,8),(568,423,68,27,24,6),(848,369,50,32,35,9),
        (883,401,52,27,38,8),(957,541,69,21,36,9),(1292,628,85,34,61,17),
        (1034,617,107,33,36,11),(1153,678,99,44,88,28),(1181,761,60,51,65,24),
        (27,608,109,35,44,15),(193,621,151,51,51,18),(329,589,116,29,50,10),
        (205,723,174,65,142,32),(329,696,100,56,62,15),(309,784,83,31,53,29),
        (371,675,61,23,51,13),(476,564,59,19,40,7),(680,280,39,17,27,8)]:
        scree(x,y,w,h,n,size)
    for x,y,w,h in [(108,362,36,15),(203,306,27,18),(227,298,9,6),(318,221,28,12),
                    (43,397,28,9),(49,611,38,13),(246,701,50,31),(313,729,42,14),
                    (337,722,17,14),(286,751,21,15),(157,643,23,13),(182,639,9,4),
                    (1098,649,32,18),(1183,714,46,28),(1156,717,19,12),(1371,626,46,19),
                    (1197,282,27,11),(1221,298,38,20),(1056,164,26,12),(752,77,16,9)]:
        stone(x,y,w,h)
    # Mineral flecks in the wind scour; very few dark marks in the driving area.
    for _ in range(1100):
        x,y = U(0,W),U(63,825)
        if y<270 or x<492 and y<585 or 967<x<1303 and y<585:
            d = U(.36,2.1)
            line([(x-d,y+.5*d),(x+d,y)],pick([terra,peach,biscuit,paper,red]),d*.81)


def beacon(x, y):
    """A steel lattice repeater with a porcelain dish and a red Fresnel lamp."""
    # Cast the antenna onto the ground before bolting down the feet.
    A = np.array([x,y])
    def mast_shadow(u, v):
        return x+u-v*1.31,y+v*.43+u*.072
    def leg(u,v):
        return (x+u,y-v)
    for f,d in [(-30,-4),(31,-6),(9,7)]:
        line([leg(f,d),mast_shadow(0,86)],indigo,6)
    line([mast_shadow(0,10),mast_shadow(0,157)],ink,6)
    poly([mast_shadow(u,v) for u,v in [(-37,83),(-57,107),(-35,109),(-12,100),(0,91),(0,80)]],ink)
    dot(*mast_shadow(0,158),11,ink,.57)
    dot(x-16,y+2,45,ink,.32)
    for f,d in [(0,14),(-34,-4),(36,-8)]:
        dot(*leg(f,d),13,ink,.42)
        dot(*leg(f,d+3),10,cobalt,.32)
        line([leg(f,d+3),leg(0,83)],ink,9)
        line([leg(f+2,d+4),leg(1,83)],ice if f==0 else paper,3)
    for z in (29,52):
        w = 34-z*.34
        line([leg(-w,z),leg(w,z),leg(-w+7,z+23),leg(w-7,z+23),leg(-w,z)],navy,3)
    # Radio body, battery, insulator and striped mast.
    poly(A+[(-24,-54),(-10,-72),(14,-72),(24,-57),(21,-32),(-20,-34)],ink)
    poly(A+[(-19,-54),(-9,-67),(11,-67),(19,-55),(17,-37),(-17,-39)],yellow)
    poly(A+[(3,-53),(18,-58),(17,-37),(4,-38)],red)
    line(A+[(-17,-52),(3,-51),(15,-56)],paper,4)
    for k in range(3):
        line(A+[(-14+5*k,-48),(-14+5*k,-42)],ink,2)
    line([leg(0,61),leg(0,145)],ink,15)
    for z,c in [(63,paper),(83,red),(103,paper),(123,red)]:
        line([leg(1,z),leg(1,z+20)],c,8)
    for z in (78,107,130):
        line([leg(-10,z),leg(11,z)],ink,4)
    # Parabola and its three fine stays, tilted into the incoming signal.
    u,v=x-25,y-96
    line([(x-2,y-71),(u+8,v+11)],ink,11)
    line([(x-2,y-71),(u+7,v+10)],ice,5)
    def dish(a,b):
        return u+a*.72-b*.694,v-a*.694-b*.72
    def rim(t,h):
        return [dish(t*cos(k),h*sin(k)) for k in np.linspace(0,tau,72)]
    for w,h,c in [(35,28,ink),(31,23,ice)]:
        poly([dish(w*cos(k),-h*sin(k)) for k in np.linspace(0,pi,44)],c)
    for a in (-25,-15,10,24):
        line([dish(a,0),dish(a*.54,-18),dish(0,-25)],navy,2)
    poly(rim(35,15),ink); poly(rim(31,11),paper)
    poly([dish(24*cos(k),9*sin(k)) for k in np.linspace(0,pi,36)],ice)
    for a in (-25,0,25):
        line([dish(a,0),dish(0,25)],navy,2 if a else 4)
    dot(*dish(0,25),5,ink); dot(*dish(0,25),3,yellow)
    # Glint in the ruby glass.
    line([leg(-15,141),leg(14,141)],ink,6)
    for z,radius,c in [(152,13,ink),(152,10,red),(154,7,yellow),(155,5,paper)]:
        dot(*leg(0,z),radius,c)
    stroke([leg(0,z) for z in np.linspace(140,174,14)],paper,3)
    stroke([leg(x0,155) for x0 in np.linspace(-23,23,17)],paper,3)


def landscape():
    im = sand()
    state = r.getstate()
    r.seed(3536)
    for x,y,w,h in [(198,305,123,34),(27,372,142,28),(551,98,96,17),(1236,285,96,25),
                    (265,676,128,39),(283,741,104,37),(1205,676,126,38),(1382,634,77,19)]:
        drift(x,y,w,h)
    chips = r.getstate()
    r.setstate(state)
    cleft(im)
    rim()
    state = r.getstate()
    r.setstate(chips)
    gravel()
    r.setstate(state)
    # Broken fins and pinnacles above the plain.
    mesa(152,-128,393,213)
    mesa(355,-27,103,95)
    mesa(450,22,40,77,'spire')
    mesa(257,59,113,113,'fin')
    mesa(188,121,46,86)
    mesa(-4,-5,163,241)
    mesa(70,157,31,137,'spire')
    mesa(19,258,131,73,'fin')
    mesa(621,-71,102,83)
    mesa(898,-78,203,97)
    mesa(1256,-81,313,172)
    mesa(1114,-74,73,139,'spire')
    mesa(1202,-26,85,112,'fin')
    mesa(1234,21,41,87)
    mesa(1418,3,224,177)
    mesa(1329,110,67,118,'spire')
    # Foreground shoulders.
    mesa(-8,610,137,129)
    mesa(43,673,148,147,'fin')
    mesa(172,750,50,81,'spire')
    mesa(38,796,210,161)
    mesa(1445,709,137,132)
    mesa(1232,723,59,100)
    mesa(1368,641,81,183,'spire')
    mesa(1339,781,239,135,'fin')
    # Fine cut marks where the foreground sandstone splits off in sheets.
    for x,y,w,h in [(50,28,59,216),(311,48,37,163),(192,116,30,80),
                    (91,163,41,122),(1371,125,46,93),(99,672,50,112),
                    (207,751,34,88),(107,802,46,126),(1408,640,34,98),
                    (1378,784,55,143)]:
        for _ in range(13):
            u = U(.1,.66)
            t = np.linspace(u,U(u+.02,1.01),9)
            a = x+U(-w*.36,w*.36)+w*t**2
            b = y+t*h
            stroke(fray(zip(a,b),1,.07),pick([rust,peach,terra,peach,red,biscuit]),U(.6,2.6))
        scree(x+w,y+h,w*.92,h*.074,19,7)
    beacon(1247,531)
    return print_block(im)


def wheel(x,y,far=False):
    # Dark hollow tyre with broad ribs. The outboard hub is a smaller axle cap.
    w = 39 if not far else 36
    h = w*.94
    for a in range(18,-1,-1):
        dot(x+a,y-a*.55,w,ink,1.06)
    if far:
        for t in np.linspace(-.75,1.55,10):
            a,b = x+(w-2)*cos(t),y+(h+2)*sin(t)
            line([(a-6,b+1),(a+16,b-10)],navy,5)
        return
    for t in np.linspace(-1.79,.99,12):
        a,b = x+(w-1)*cos(t), y+(h+4)*sin(t)
        line([(a,b),(a+16,b-9)],navy,6)
        line([(a+5,b-4),(a+16,b-10)],pick([cobalt,cobalt,sea,navy]),3)
    for radius,c in [(39,ink),(29,navy),(25,paper),(20,yellow),(15,red),(11,ink),(5,ice)]:
        dot(x,y,radius,c,1.066)
    for i in range(7):
        t = tau*i/7
        dot(x+16*cos(t),y+17*sin(t),1.63,ink)
    for t in np.linspace(-2.9,pi,19):
        a,b = cos(t),sin(t)
        line([(x+33*a,y+34*b),(x+37*a+3*b,y+39*b-3*a)],navy,3)


def rover():
    global p, rng
    r.seed(806)
    rng = np.random.default_rng(361)
    im = Image.new('RGBA',(385,283))
    p = ImageDraw.Draw(im)
    axles = [(54,213),(159,216),(270,219)]
    for x,y in axles:
        wheel(x+37,y-26,True)
    poly([(44,136),(99,103),(326,118),(292,184),(243,206),(63,200)],ink)
    # Rocker bogie.
    for u,v in axles:
        line([(u,v),(u+48,v-34)],ink,31)
        line([(u,v),(u+48,v-34)],navy,21)
    # Folded saffron shell. The right face looks forward.
    poly([(24,124),(74,89),(307,99),(340,117),(331,162),(280,188),(43,177)],ink)
    poly([(32,125),(76,96),(304,106),(330,118),(277,136)],paper)
    poly([(34,130),(264,140),(276,154),(271,180),(47,171)],yellow)
    poly([(48,161),(270,170),(271,180),(47,171)],red)
    poly([(271,141),(332,115),(325,155),(278,176)],yellow)
    line([(42,132),(267,143)],paper,4)
    line([(275,144),(325,121)],paper,4)
    poly([(45,144),(68,145),(72,160),(48,159)],ink)
    poly([(50,147),(64,148),(66,155),(52,155)],red)
    for i in range(6):
        line([(98+i*9,143),(102+i*9,161)],ink,5)
    for x,y in [(290,151),(316,140)]:
        dot(x,y,9,ink,1.15); dot(x,y-1,5,paper,1.12)
    poly([(296,165),(337,147),(341,157),(294,181)],ink)
    line([(300,169),(336,154)],sea,4)
    # Two hinged photovoltaic banks. Diagonal reflections in the blue glass.
    line([(65,107),(59,76)],ink,11)
    line([(174,121),(165,96)],ink,11)
    line([(85,102),(53,35)],ink,5)
    dot(53,35,11,ink);dot(53,35,8,red);dot(56,32,3,paper)
    def cell(u,v):
        return 11+164*u+30*v,68+4*u+58*v
    poly([cell(0,0),cell(1,0),cell(1,1),cell(0,1)],ink)
    for k in (0,1):
        left,right = .032+.489*k,.479+.489*k
        poly([cell(left,.088),cell(right,.088),cell(right,.89),cell(left,.89)],cobalt)
        poly([cell(left,.6),cell(left+.19,.088),cell(right,.088),cell(right-.19,.6)],sea)
        for v in (.28,.47,.66):
            line([cell(left,v),cell(right,v)],ice,2)
        for u in np.linspace(left,right,5):
            line([cell(u,.09),cell(u,.9)],paper,2)
        line([cell(left,.905),cell(right,.905)],yellow,3)
    line([cell(.5,.91),cell(.5,.08)],ink,6)
    # Split, sprung undercarriage and bolts.
    for u,v in [(54,213),(270,219)]:
        line([(u,v),(u*.67+53,182),(165,167),(159,216)],ink,17)
        line([(u,v),(u*.67+53,182),(165,167),(159,216)],ice,7)
    dot(165,167,14,ink); dot(165,167,8,paper);dot(165,167,4,navy)
    for u,v in axles:
        wheel(u,v)
    # Camera elevation drive, corrugated neck and twin optics.
    dot(248,115,29,ink,.39); dot(248,111,23,red,.39)
    line([(247,110),(255,39)],ink,22)
    line([(250,111),(257,43)],paper,9)
    for z in range(71,102,11):
        line([(238,z),(257,z+2)],navy,5)
    poly([(198,26),(228,9),(299,10),(328,19),(324,65),(291,80),(211,71),(198,60)],ink)
    poly([(204,30),(232,15),(298,16),(314,21),(274,34)],paper)
    poly([(204,34),(268,39),(277,73),(215,65),(204,57)],yellow)
    poly([(204,55),(264,59),(271,72),(215,65),(204,57)],red)
    for i in range(3):
        line([(216+i*9,39),(219+i*9,55)],ink,4)
    for x,y,w in [(319,39,20),(279,53,32)]:
        for k,c in [(1,ink),(.81,paper),(.65,navy),(.47,cobalt),(.33,ink)]:
            dot(x,y,w*k,c,1.09)
        dot(x+.2*w,y-.27*w,.18*w,paper)
    im = print_block(im,.62)
    return im.crop(im.getbbox())


if __name__ == '__main__':
    landscape().save(OUT/'bg.webp', quality=92, method=6)
    rover().save(OUT/'rover.webp', lossless=True, method=6)
