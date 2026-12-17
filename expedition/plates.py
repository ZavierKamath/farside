"""Print the two expedition landscapes. Python + pillow, numpy, scipy.
Coordinates are in scene units, including 180 units of bleed above the sky.
"""
from pathlib import Path
from math import sin, cos, pi, hypot, sqrt, tau
from random import uniform as u, choice, randint, seed
import numpy as np
from PIL import Image, ImageDraw, ImageColor
from scipy.ndimage import map_coordinates

here = Path(__file__).resolve().parent
W, H, bleed = 1800, 1760, 180
Y, X = np.mgrid[-bleed:H-bleed, :W].astype('f')
ink, deep, marine, sea, mint = '#071831', '#0b2a50', '#155173', '#4c97a8', '#acd6ce'
rice, gold, ember = '#fff3d4', '#ffc262', '#fa6033'


def noise(dx, dy=None):
    a = rng.standard_normal((int(H/(dy or dx))+1, int(W/dx)+1), dtype='f')
    return np.array(Image.fromarray(a).resize((W,H), Image.Resampling.BICUBIC))


def mix(a, b, t):
    if isinstance(a, str): a = np.array(ImageColor.getrgb(a), dtype='f')
    if isinstance(b, str): b = np.array(ImageColor.getrgb(b), dtype='f')
    return a + (b-a)*np.clip(t, 0, 1)[...,None]


def wash(a):
    canvas.paste(Image.fromarray(a.clip(0,255).astype('uint8')))


def poly(pts, col):
    d.polygon([(x,y+bleed) for x,y in pts], col)


def line(pts, col, width=1):
    d.line([(x,y+bleed) for x,y in pts], fill=col, width=max(1,round(width)), joint='curve')


def dot(x,y,w,h,col):
    d.ellipse((x-w,y+bleed-h,x+w,y+bleed+h), fill=col)


def rough(a,b,amp=.09,n=4):
    if n<1: return [a,b]
    (x,y),(xx,yy)=a,b
    s=hypot(xx-x,yy-y)*amp
    c=((x+xx)/2+u(-s,s),(y+yy)/2+u(-s,s))
    return rough(a,c,amp,n-1)[:-1]+rough(c,b,amp,n-1)


def star(x,y,r,c):
    for k in [0,pi/4]:
        poly([(x+cos(t*pi/4+k)*r*(.12 if t%2 else .53 if k else .72 if t%4==0 else 1),
               y+sin(t*pi/4+k)*r*(.12 if t%2 else .53 if k else 1)) for t in range(8)],c)
    dot(x,y,r*.14,r*.14,rice)


def heavens():
    # Graded pigment with a narrow, warm overprint along the horizon.
    h=Y+.000102*(900-X)**2+noise(183,22)*4
    a=mix('#060f24','#114970' if outer else '#154468',np.maximum(h,0)**1.7/470**1.7)
    a=mix(a,'#75c9cb' if outer else '#b15253',np.exp(-((h-607)/169)**2))
    dist=np.hypot((X-1020)*.39, Y-631)
    if not outer:
        a=mix(a,'#ff9151', np.exp(-(dist/221)**2))
        a=mix(a,'#ffdc86', np.exp(-(dist/128)**2))
    else: a=mix(a,'#fde5a4',np.exp(-(dist/166)**2))
    wash(a)
    for j in range(1080):
        x,y=u(-20,W+20),u(-180,545)
        r=.3+u(0,1)**4*2.35
        c=choice(['#6695ad',mint,rice,'#6296af',gold,'#97c8d1'])
        if x<565 and y<300 and j%3: continue
        if j%26==1:
            for i in range(randint(4,18)):
                dot(x-i*5,y+i*1.3,.6,.7,'#6c899d')
        dot(x,y,r,r,c)
    for x,y,r in [(88,360,11),(378,290,8),(662,122,15),(721,417,10),(960,234,8),
                  (1644,179,18),(1706,367,9),(1068,25,12),(481,-63,16),(1560,311,7)]:
        star(x,y,r,choice([rice,gold]))
    # Flecks of orange over the dark sky, broken into fine horizontal bands.
    for _ in range(470):
        x,y=u(-30,W),u(425,648)
        if y<512 and u(0,1)<.89: continue
        w=u(3,146); b=u(1,3.6)
        col=choice([mint,sea,'#8ecec8',rice] if outer else ['#ef825a','#f38a62','#f6a867','#cf6253'])
        poly([(x,y),(x+.38*w,y-b*.6),(x+w,y+.5),(x+.25*w,y+b*.4)],col)
    if not outer:
        for r,c in [(89,'#ffbf69'),(84,'#ffefa5'),(77,'#fffbd0')]:dot(976,598,r,r,c)
        for y in range(550,619,8):line([(872,y),(1090,y)],'#ffce74',u(1,3))
    global clear_sky
    clear_sky=canvas.copy()
    if outer: saturn()
    else: earth()


def earth():
    # Light the existing painted globe from the lower left; scatter a fine
    # ring of light outside its limb rather than placing a flat disc in space.
    cx,cy,r=1260,300,233
    x,y=(X-cx)/r,(Y-cy)/r
    rho=np.hypot(x,y)
    z=np.sqrt(np.maximum(0,1-rho**2))
    light=-.74*x+.71*y
    terrain=Image.new('RGB',canvas.size)
    tile=Image.open(here.parent/'chapters/moon/earth.webp').convert('RGB').resize((478,478))
    terrain.paste(tile,(cx-239,cy+bleed-239))
    a=np.array(terrain,dtype='f')
    a=mix(a,'#0386ac',.21+noise(44,7)*.052)
    a=mix(a,'#082043',.91-.83*np.clip(light*1.21-z*.32+.16,0,1))
    a=mix(a,'#081834',np.clip(-light*.58,0,.56))
    a=mix(a,'#a2e3d5',np.exp(-((rho-.972)/.022)**2)*(.3+light*.53))
    a=mix(a,rice,np.exp(-((rho-.99)/.012)**2)*(.44+light*.82))
    rim=np.exp(-abs(rho-1)*13)*np.clip(light+.15,0,1)
    bg=mix(np.array(canvas,dtype='f'),'#fda76d',rim*.72)
    wash(mix(bg,a,(1-rho)*500))
    for i in range(112):
        t=u(.87,3.69);s=u(.016,.67);rad=u(228,243)
        line([(cx+rad*cos(t+s*k/26),cy+rad*sin(t+s*k/26)) for k in range(27)],
             choice([rice,gold,'#ff8842',mint]) if 1.6<t<3.2 else sea,u(.6,2))


def saturn():
    cx,cy,r=1215,283,260
    def rings(front):
        for _ in range(150):
            rad=choice([u(336,379),u(393,497),u(511,537)])
            pts=[]
            for i in range(161):
                t=pi*i/160+(0 if front else pi)
                x=rad*cos(t); y=.18*rad*sin(t)
                pts.append((cx+x*.956+y*.294,cy-x*.294+y*.956))
            line(pts,choice([rice,'#eba45a',mint,'#9db9b1','#ffcb81','#d97c48'] if front else [sea,mint,'#497d9b']),u(.7,3))
    rings(False)
    x=((X-cx)*.956-(Y-cy)*.294)/r
    y=((X-cx)*.294+(Y-cy)*.956)/r
    rho=np.hypot(x,y); z=np.sqrt(np.maximum(0,1-rho*rho))
    h=y-z*.18+noise(47,10)*.004
    a=mix('#fa984b','#ffe7a6',np.sin(h*19)*.38+.56+np.sin(h*31)*.19+np.cos(h*119)*.07+np.cos(h*301)*.045)
    a=mix(a,'#bf5860',np.exp(-((h-.43)/.2)**2))
    a=mix(a,'#212d53',np.clip(.51+x*.91-y*.68-z*.21,0,.91))
    a=mix(a,rice,np.exp(-((rho-.993)/.009)**2)*.78)
    wash(mix(np.array(canvas,dtype='f'),a,(1-rho)*450))
    rings(True)


def ridge(points, cols, depth, cut, strength):
    # A broken ridge line with long planes of shadow running off it, then
    # a few hairline cuts made with the point of the same knife.
    top=[]
    for a,b in zip(points,points[1:]): top+=rough(a,b,.104,5)[:-1]
    top.append(points[-1]);base=max(y for x,y in points)+depth
    poly(top+[(points[-1][0],base),(points[0][0],base)],cols[0])
    for i in range(len(top)*strength):
        l=randint(0,len(top)-6);j=min(len(top)-1,l+randint(2,24))
        a,b=top[l],top[j];x,y=a;xx,yy=b
        bright=yy<y
        q=u(.12,1.19)*depth; dx=(cut+u(-.47,.38))*q
        end=(x+dx,y+q)
        c=choice(cols[2:] if bright else cols[:3])
        poly(top[l:j]+rough(b,end,.064,3)+rough(end,a,.068,3),c)
        if i%2==0:
            end=(x+dx*u(.71,1.15),y+q*u(.94,1.2))
            line(rough(a,end,.046,4),choice(cols[:4] if not bright else cols[1:]),u(.6,2.1))
    for i in range(len(top)-2):
        line(top[i:i+3], choice(cols[-2:]),u(.5,2.8))


def crater(x,y,r):
    for k,dx,dy,c in [(1,0,0,'#638f9f'),(.95,0,-.02,'#39617a'),(.93,0,-.033,deep),(.81,.06,-.015,ink),(.62,-.12,.039,'#295071')]:
        dot(x+r*dx,y+r*dy,k*r,k*r*.234,c)
    for _ in range(160):
        t=u(0,tau);k=u(.81,1);f=u(1.03,1.37)
        a,b=r*cos(t),r*.24*sin(t)
        stroke=choice([ink,deep,marine] if cos(t)<0 else ['#658ea1','#99b3b0',sea])
        poly([(x+k*a,y+k*b),(x+a*f,y+b*f),(x+k*a+6,y+k*b+1)],stroke)


def pebble(x,y,s):
    poly([(x-s,y),(x-3.9*s,y+.52*s),(x+.8*s,y+.3*s),(x+.6*s,y-.8*s),(x-.34*s,y-s)],ink)
    poly([(x-1.2*s,y),(x-.34*s,y-s),(x+.6*s,y-.8*s),(x+.9*s,y-.3*s),(x-.6*s,y+.12*s)],marine)
    poly([(x+.9*s,y-.3*s),(x+.25*s,y-.72*s),(x-.34*s,y-s),(x+.62*s,y-.83*s)],mint)


def ground():
    a=np.array(canvas,dtype='f');b=Y-702
    # Long, interrupted horizontal strokes on the floor of the crater.
    h=np.maximum(0,b/705)
    t=noise(184,14)*.036+noise(53,4)*.042
    floor=mix('#46839d' if outer else '#526885','#0c284b',h**.74+t)
    floor=mix(floor,'#98d8dc' if outer else '#f09461',np.exp(-b.clip(0)/57)*.96)
    streak=np.exp(-((X-955+noise(55,4)*87)/(340+h*388))**2)
    floor=mix(floor,'#bbf8eb' if outer else '#ffc872',streak*np.exp(-np.abs(b)/108)*np.clip(.45+noise(71,2)*.4,0,1))
    wash(mix(a,floor,b*.1+noise(129,9)*.17))
    for _ in range(4200):
        x,y=u(-80,W+120),u(707,H-bleed); k=(y-702)/808
        w=u(4,99)*(1.3-k*.56); v=u(.3,1.9+k*3); slope=u(-2,1)
        c=choice(['#8bc5cb',mint,sea,'#5d99ae'] if outer else ['#ffbf77','#ee9466','#6d7c8b','#e2936b']) if y<779 else choice(['#386080','#346589','#577590','#314d69','#224566',deep])
        poly([(x-w,y+slope),(x-.68*w,y-v*.47),(x,y),(x-.59*w,y+v*.38)],c)
    for x,y,r in [(1520,754,114),(607,750,74),(1742,1024,135),(62,1137,214),(847,1353,183),(1303,1268,62),(612,936,70)]:
        if not outer: crater(x,y,r)
        else:
            for j in range(27):
                pts=rough((x+u(-110,0),y+u(-9,8)), (x+u(94,339),y+u(-63,0)),.07,4)
                line(pts,choice([deep,sea,marine,ink]),u(1,3))
    for _ in range(3050):
        x,y=u(0,W),u(733,1550); k=(y-650)/779
        s=u(1,7)*k+.9
        poly([(x,y),(x-2*s,y+.42*s),(x-.6*s,y-.38*s)], choice([ink,deep,sea,'#839aaa',marine]))
    for _ in range(370):
        x,y=u(0,W),u(730,1530)
        s=u(2,12)*(.1+(y-640)/710)
        if y>1300 or x<166 or x>1690:s*=2
        pebble(x,y,s)
    for pts in [[(-80,1060),(8,1101),(72,1203),(264,1306),(422,1370),(698,1430),(940,1670)],
                [(830,1610),(1041,1453),(1448,1359),(1567,1303),(1681,1292),(1820,1103)]]:
        ridge(pts,[ink,'#0a203e',deep,'#133a5c',marine,'#859eab'],406,-.62,2)


def landscape(second):
    global outer,canvas,d,rng
    outer=second; n=813+outer
    rng=np.random.default_rng(n);seed(n)
    canvas=Image.new('RGB',(W,H));d=ImageDraw.Draw(canvas)
    heavens()
    for j in range(2):
        pts=[(i*96, u(571,650)+48*j-abs(i-10)*u(5,19)) for i in range(-1,22)]
        colors=([marine,'#246493',sea,'#74c0c1',mint,rice] if outer else ['#523855','#a64d4b','#cd644e','#ed8053','#ffbb6d','#ffdf90'])
        if j: colors=([deep,'#14537e','#327b9c',sea,mint,rice] if outer else ['#293253','#55334a','#9f4d50','#d77256','#ffa85c','#ffd581'])
        ridge(pts,colors,225,-.61,1)
    pts=[(-40,331),(68,397),(150,521),(221,546),(274,511),(430,636),(521,588),(656,656),(894,691),(1007,680),(1158,651),(1230,579),(1310,633),(1430,591),(1490,502),(1611,486),(1712,313),(1854,211)]
    if outer: pts=[(x,max(340,y-u(43,109)) if x<580 else y-u(58,138) if x>1460 else y) for x,y in pts]
    ridge(pts,[ink,deep,marine,sea,mint,rice] if outer else [ink,'#122745','#313958','#9d5051','#dd7754','#ffbd6e'],243,-.41,2)
    ground()
    # One pass of broken ink and one of paper. A tiny register slip gives
    # cut edges a warm side even at floating-window size.
    a=np.array(canvas,dtype='f'); xx=X+noise(2)*.35+noise(21,7)*.71
    yy=Y+bleed+noise(1)*.28+noise(18,6)*.58
    for i in range(3): a[...,i]=map_coordinates(a[...,i],[yy,xx+(i-1)*.48],order=1,mode='reflect')
    a+=(noise(1)*9+noise(3)*3.9+noise(37,2)*3.3+noise(41)*2.35+np.maximum(0,noise(1)-2.14)*21)[...,None]
    wash(a)
    extend().save(here/('saturn.webp' if outer else 'moon.webp'),quality=88,method=6)


def extend():
    # Reprint the edges of the crater on overscan stock for wide and tall
    # windows. This lets us crop the view without ever stretching the globe.
    global d,bleed
    side,extra=540,210
    a=np.pad(np.asarray(canvas),((extra,extra),(side,side),(0,0)),mode='reflect')
    border=Image.fromarray(a)
    # Continue the sky without repeating the planets or the peaks.
    border.paste(clear_sky.crop((1260,0,1800,880)),(0,extra))
    border.paste(clear_sky.crop((0,0,540,880)),(2340,extra))
    d=ImageDraw.Draw(border);bleed+=extra
    low=[ink,'#0a203e',deep,'#133a5c',marine,'#859eab']
    peaks=[ink,deep,marine,sea,mint,rice] if outer else [ink,'#122745','#313958','#9d5051','#dd7754','#ffbd6e']
    for k in (1,-1):
        def edge(points,cols,depth):
            pts=[(1440+k*(x-1440),y) for x,y in points]
            ridge(pts[::k],cols,depth,-k*.4,2)
        if k==1:
            edge([(-15,222),(104,344),(189,319),(309,426),(451,338),(504,297),(625,431),(711,594)],peaks,395)
        else:
            edge([(-15,127),(173,285),(307,144),(414,195),(503,58),(538,84),(622,307),(696,484)],peaks,482)
        # Cut a sloping foot where the side wall meets the plain.
        cut=Image.new('L',border.size)
        edge_line=[(1440+k*(x-1440),y+bleed) for x,y in rough((485,898),(742,557),.036)]
        ImageDraw.Draw(cut).polygon(edge_line+[(1440+k*(919-1440),bleed+550),(1440+k*(919-1440),bleed+1200),(1440+k*(455-1440),bleed+1200)],255)
        border.paste(Image.fromarray(a),mask=cut)
        edge([(-12,475),(98,547),(265,694),(376,741),(461,841),(529,964),(580,1152),(693,1301)],low,592)
        edge([(-18,551),(123,743),(326,922),(451,1183),(767,1355),(1004,1442),(1457,1508)],low,614)
    bleed-=extra
    # Keep the original pigments and grain right up to the new, darker lip.
    pix=np.asarray(border).astype('f');mask=np.any(a!=pix,axis=-1)
    pix[mask]+=rng.normal(0,8,(mask.sum(),1))
    return Image.fromarray(pix.clip(0,255).astype('uint8'))


if __name__=='__main__':
    landscape(False)
    landscape(True)
