"""First light. Print the closing shot with librsvg, Pillow, numpy and scipy."""
from io import BytesIO
from math import cos, sin
from pathlib import Path
from random import Random
from subprocess import check_output

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter, zoom

out = Path(__file__).parent
rng = np.random.default_rng(769)
r = Random(144)
svg = []
ink, gold, milk = '100e22', 'ffab60', 'fff4c4'


def color(c):
    return '#' + c if len(c) == 6 and all(ch in "0123456789abcdef" for ch in c) else f'url(#{c})'


def grad(name, stops, x=0, y=1):
    colors = ''.join(f'<stop offset="{k}%" stop-color="#{v}"/>' for k, v in stops)
    svg.append(f'<linearGradient id="{name}" x2="{x}" y2="{y}">{colors}</linearGradient>')


def path(d, fill, a=1):
    svg.append(f'<path d="M{d}" fill="{color(fill)}" opacity="{a}"/>')


def line(d, c, w=1, a=1):
    svg.append(f'<path d="M{d}" fill="none" stroke="{color(c)}" stroke-width="{w}" opacity="{a}"/>')


def poly(pts, c, a=1):
    path(' '.join(f'{x:.2f},{y:.2f}' for x,y in pts), c, a)


def rect(x, y, w, h, c, a=1):
    path(f'{x} {y}h{w}v{h}h{-w}Z', c, a)


def oval(x, y, w, h, c, a=1, stroke=0):
    paint = f'fill="none" stroke="{color(c)}" stroke-width="{stroke}"' if stroke else f'fill="{color(c)}"'
    svg.append(f'<ellipse cx="{x}" cy="{y}" rx="{w}" ry="{h}" {paint} opacity="{a}"/>')


def group(transform):
    svg.append(f'<g transform="{transform}">')


def end():
    svg.append('</g>')


def raster(y, h, w=1920, x=0):
    src = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{2*w}" height="{2*h}" '
           f'viewBox="{x} {y} {w} {h}">' + ''.join(svg) + '</svg>')
    svg.clear()
    png = check_output(['rsvg-convert'], input=src.encode())
    return Image.open(BytesIO(png)).convert('RGBA').resize((w, h), Image.Resampling.LANCZOS)


def noise(shape, dy=1, dx=None):
    if dy == 1 and dx is None:
        return rng.standard_normal(shape, dtype='f')
    h, w = shape
    u = rng.standard_normal((int(h/dy)+1, int(w/(dx or dy))+1), dtype='f')
    return zoom(u, (h/u.shape[0], w/u.shape[1]), order=3)


def save(name, p, quality=92):
    im = Image.fromarray(p.clip(0, 255).astype('uint8'))
    im.save(out / f'dawn-{name}.webp', quality=quality, method=6)


def tooth(im, strength=1):
    p = np.array(im, dtype='f')
    shape = p.shape[:2]
    n = noise(shape)
    grain = n*4 + noise(shape, 2)*2.6 + noise(shape, 3, 16)*2 + noise(shape, 27, 64)*2
    grain += np.maximum(0, n-2.1)**2 * 38
    p[:,:,:3] += grain[:,:,None] * strength
    return p


def sky():
    grad('east', [(0,'080f30'), (19,'183670'), (38,'515ba2'), (49,'b381ad'),
                  (59,'f49988'), (68,'ffcb8e'), (100,'cc5960')])
    rect(0, 0, 1920, 520, 'east')
    for i in range(930):
        x, y = r.uniform(0,1920), r.uniform(0,285)
        rad = .3 + r.random()**5*1.65
        oval(x,y,rad,rad,r.choice([milk, 'd4e9ff', 'b7d5ff']),r.uniform(.25,.98)*(1-y/295))
    for i in range(360):
        x, y = r.uniform(0,1920), r.uniform(160,360)
        poly([(x,y),(x+r.uniform(30,390),y-2),(x+23,y+r.random()*4)],r.choice([milk,'df365f','745398']),r.uniform(.02,.12))
    p = tooth(raster(0,520).convert('RGB'), .8)
    y, x = np.ogrid[:520,:1920]
    for size, amount, hue in [(927,.33,[64,36,36]), (570,.62,[105,52,22]), (300,.8,[94,90,48])]:
        p += (np.exp(-((x-1200)/size)**2-((y-334)/(size*.53))**2)*amount)[:,:,None]*hue
    p += (noise((520,1920), 11,115)*4 + noise((520,1920), 38,90)*4)[:,:,None]
    save('sky', p, 89)


def peaks(profile, base, cold, deep, lit, edge):
    # Build up folded rock faces in broad triangular planes; cut the scarps into
    # small wedges that catch the light only on the side facing the pass.
    ridge = []
    for (x,y),(u,v) in zip(profile, profile[1:]):
        for i in range(7):
            f = i/7
            ridge.append((x+(u-x)*f, y+(v-y)*f + (r.uniform(-6,6) if i else 0)))
    ridge.append(profile[-1])
    poly([*ridge,(1920,550),(0,550)],base)
    for (x,y),(u,v) in zip(ridge,ridge[1:]):
        side = 1 if x<1200 else -1
        warm = (v-y)*side>0
        h = r.uniform(20,104)
        j = (x+u)*.5 + r.uniform(-.92,.92)*h
        k = max(y,v)+h
        shelf = (j+(u-x)*.44, k-h*.34)
        poly([(x,y),(u,v),shelf,(j,k),(j-(u-x)*.7,k-h*.34)], r.choice([lit,lit,cold,base] if warm else [deep,deep,cold]),r.uniform(.58,1))
        poly([(x,y),(j-(u-x)*.7,k-h*.34),(j,k)],r.choice([base,deep,cold]),.81)
        if r.random() > .31:
            poly([shelf,(j,k),(j+r.uniform(-64,64),k+34)],r.choice([base,cold,deep]),.77)
        cx, cy = (x+u)*.5, (y+v)*.5
        poly([(x,y),(cx,cy),(j+.1*(cx-j),k-7)],r.choice([lit,edge] if warm else [base,deep]),.65)
        if warm:
            line(f'{x} {y}L{u} {v}',edge,1.65)
        for _ in range(6):
            f = r.random()
            xx, yy = x+(u-x)*f,y+(v-y)*f
            l = r.uniform(.14,.84)
            line(f'{xx} {yy}l{(j-xx)*l} {(k-yy)*l}',r.choice([deep,edge if warm else cold]),r.uniform(.5,1.6),.46)


def dome(x, y, size, mirrored=False):
    group(f'translate({x} {y}) scale({-size if mirrored else size} {size})')
    grad('roof', [(0,'17142d'),(46,'32203c'),(82,'7c3e4b'),(100,'ff994e')],1,0)
    rect(-105,0,210,150,ink)
    rect(-96,6,191,144,'242038')
    path('-100 0A100 100 0 0 1 100 0Z','roof')
    for i in range(-4,5):
        d = f'0 -100Q{i*22} -89 {i*22} 0'
        line(d,ink,3)
        line(d,'f4a169',1,.6)
    line('-100 0 A100 100 0 0 1 100 0',gold,2)
    if not mirrored:
        path('-20 0 Q-20 -80 -6 -100 L14 -100 Q39 -70 38 0Z',ink)
        line('31 -54L31 -132L64 -132',ink,4)
        for i in range(6):
            line(f'31 {-72-i*10}L{68+i*5} {-109-i*5}',ink,1.8)
        group('translate(12 -62) rotate(-45)')
        rect(0,-25,160,50,ink)
        rect(0,-23,160,4,'553952')
        rect(24,-15,122,2,'ce7662')
        rect(40,17,119,6,'834151')
        for i in (46,128,147,158):
            rect(i,-29,6,58,ink)
            rect(i+4,-29,2,58,gold)
        rect(164,-23,3,50,milk)
        rect(27,24,108,3,gold)
        end()
    for yy in (0,34,74):
        rect(-106,yy,212,9,ink)
        rect(-106,yy,212,2.4,gold)
        for i in range(13):
            rect(i*14-88,yy+14,8,8,r.choice(['ea8651',milk,ink,ink]))
    rect(96,4,8,88,'af5140')
    rect(102,4,3,88,gold)
    end()


def town():
    peaks([(0,165),(186,249),(350,240),(525,316),(720,201),(862,284),(950,255),(1090,304),
           (1180,319),(1240,312),(1404,227),(1490,281),(1682,147),(1920,246)],
          '94537a','784975','72426f','ffac7b','ffe29d')
    peaks([(0,147),(147,192),(220,158),(326,248),(464,273),(533,245),(613,294),(709,269),
           (849,340),(931,311),(1030,364),(1150,335),(1235,366),(1346,293),(1380,307),
           (1502,244),(1561,291),(1715,194),(1796,220),(1920,155)],
          '493763','342b54','27244c','cb6664','ffae66')
    peaks([(0,289),(167,248),(278,353),(404,390),(564,318),(669,353),(717,330),
           (859,403),(968,373),(1110,425),(1337,372),(1387,339),(1443,380),(1582,302),
           (1636,314),(1840,246),(1920,260)],'252343','342647','171a34','864153','ff965a')
    for x,y,h in [(223,204,270),(625,256,215),(810,324,135),(1524,226,245),(1742,222,220)]:
        line(f'{x} {y}v{h}',ink,3)
        for dx in [-1,1]:
            line(f'{x} {y+22}l{dx*9} {h}',gold if dx==1 else ink,2)
            line(f'{x} {y+51}l{dx*88} {h-30}',ink,1.5)
        for i in range(18):
            v = y+25+i*h/18
            line(f'{x-i*.49} {v}l{i*.98} {h/18}m0 {-h/18}l{-i*.98} {h/18}',ink,2)
        oval(x,y,3.3,3.3,'ff452f')
    def module(x,y,w):
        rect(x,y,w,150,r.choice([ink,'252038','39233b','41263d']))
        rect(x-2,y,w+4,6,ink)
        rect(x,y,w,1.7,gold)
        rect(x+(w-6 if x<1200 else 0),y+6,6,140,'93434b')
        for j in range(3):
            rect(x,y+21+j*22,w,3,ink)
            for i in range(int(w/10)-1):
                rect(x+i*10+6,y+11+j*22,5,4,r.choice([ink,ink,'755365','ff9346','ffefac']))
    for i in range(30):
        module(r.randrange(40,1810),r.randrange(390,447),r.randrange(50,150))
    dome(1430,382,.46,True)
    dome(402,348,.91)
    dome(1648,368,.8,True)
    for x,y,w in [(120,351,172),(229,398,120),(469,375,160),(580,410,176),
                  (767,439,189),(1270,438,208),(1530,410,179),(1701,356,150)]:
        module(x,y,w)
    im = raster(0,520).convert('RGBa').filter(ImageFilter.GaussianBlur(1.1)).convert('RGBA')
    p = tooth(im,.65)
    yy, xx = np.ogrid[:520,:1920]
    for w,h,c in [(636,148,[54,24,15]),(303,97,[106,59,33]),(128,68,[136,107,61])]:
        p[:,:,:3] += np.exp(-((xx-1200)/w)**2 - ((yy-329)/h)**2)[:,:,None]*c
    save('town',p,91)


def window():
    # The curved pressure seal and double frame are in silhouette.
    for flip in [False,True]:
        group('translate(1920 0) scale(-1 1)' if flip else 'translate(-38 0)')
        path('0 0H131L132 299Q133 399 277 465L0 487Z',ink)
        path('54 0H92V326Q94 410 185 450L53 440Z','23223b')
        line('114 0V301Q112 420 260 465','6d3b49',9)
        line('131 0L132 299Q133 399 277 465',gold,4)
        line('124 0L126 299Q127 412 268 465','cf5541',2)
        line('60 0V299Q58 430 162 453','45324a',3)
        line('93 0V300Q92 394 181 446','653745',2)
        for v in range(45,450,125):
            oval(76,v,12,14,ink)
            oval(76,v,7,9,'453148')
            line(f'73 {v+4}l7 -8',ink,3)
        end()
    rect(0,440,1920,44,'24172d')
    for y,w,c in [(439,3,'ffb463'),(444,5,'883949'),(451,8,ink),(460,2,'f77241')]:
        rect(0,y,1920,w,c)
    for x in (100,765,1460):
        rect(x,435,118,22,ink)
        rect(x+1,435,116,2,gold)
        rect(x+4,440,110,13,'382039')
        for u in [x+14,x+104]:
            oval(u,446,5,5,ink)
    grad('table',[(0,'f48342'),(9,'733044'),(28,'31203a'),(79,'190f23'),(100,ink)])
    rect(0,465,1920,615,'table')
    for i in range(930):
        x,y = r.uniform(-420,1920),r.uniform(466,810)
        line(f'{x} {y}l{r.uniform(9,460)} {r.uniform(-3,3)}',r.choice([gold,ink,ink]),r.uniform(.45,2.7),r.uniform(.04,.32))


def strokes(pts, w=2, a=.75, count=2, c='33152c'):
    # Graphite marks with slightly offset retracing.
    for _ in range(count):
        line(' '.join(f'{x+r.gauss(0,1.8):.1f},{y+r.gauss(0,1.4):.1f}' for x,y in pts),
             c,r.uniform(.52,1.23)*w,r.uniform(.4,1)*a)


def sketch():
    # Transit study on the verso. A planet traced in loose loops and hatching.
    group('matrix(1 -.045 -.55 .48 300 637)')
    for i in range(5):
        oval(r.gauss(0,3),r.gauss(0,3),r.uniform(144,151),r.uniform(144,151),'422337',.56,3)
    for i in range(138):
        a = r.uniform(-1.22,1.22)
        x = -142*cos(a)
        y = 142*sin(a)
        l = r.random()*min(48,144*cos(a))
        strokes([(x,y),(x+l,y+r.uniform(-16,1))],3,.55,1)
    for y in [-74,-64,-55,14,19,29,36,89,102]:
        line(f'-102 {y}q82 {r.uniform(36,54)} 207 -4','402331',r.uniform(1,6),.57)
    for i in range(2):
        line(f'-218 {78+i*4}Q-55 115 227 -118','432436',3,.61)
    for x,y,s in [(-184,84,8),(-108,67,9),(-23,39,10),(56,-3,12),(133,-51,14),(206,-101,14)]:
        oval(x,y,s,s,'3a253b',.87)
        oval(x+1,y,s+3,s+2,'3a253b',.79,2)
    for x,y,s in [(197,48,17),(152,122,10),(-153,-97,17),(-219,-12,11),(82,-150,11)]:
        strokes([(x-s,y),(x+s,y)],3)
        strokes([(x,y-s*1.3),(x,y+s*1.3)],3)
    end()
    # A little drawing of the lake at the edge of the page.
    group('matrix(.94 -.061 .28 .52 1433 615)')
    strokes([(-146,-77),(-72,-131),(-23,-92),(34,-152),(59,-126),(71,-129),(124,-74),(142,-80),(192,-53)],3)
    strokes([(-110,-77),(-51,-113),(-14,-79),(93,-45)],2)
    strokes([(-155,-53),(-36,-55),(22,-50),(139,-54),(205,-51)],2,.59)
    for i in range(54):
        x = r.uniform(-120,140)
        y = r.uniform(-50,70)
        strokes([(x,y),(x+r.uniform(5,69),y+r.uniform(-3,3))],2,.58,1)
    for i in range(26):
        x = r.uniform(-4,78)
        y = -151 + 1.1*abs(x-36)
        strokes([(x,y),(x-r.uniform(13,32),min(-60,y+58))],2.7,.64,1)
    for x,y,s in [(-14,-9,.38),(69,28,.61),(180,101,1)]:
        for k in range(4):
            oval(x,y, s*(24+k*24),s*(6+k*7),'482537',.66,2.8)
        strokes([(x-9*s,y-29*s),(x-2*s,y-7*s),(x+14*s,y-34*s)],3)
    line('-14 -12Q36 -110 69 22Q115 -91 178 95','4c2637',3,.74)
    end()


def notebook():
    # A cloth binding with a little red marker, and two blocks of fanned pages.
    path('0 573L607 478L1505 438L1863 769L1770 854L0 948Z',ink)
    path('0 538L616 484L1519 441L1831 765Q1850 785 1812 790L497 905L0 903Z','692033',1)
    line('1519 441L1831 765Q1850 785 1812 790L497 905','fb6934',5)
    grad('leaves',[(0,'723844'),(27,'bc6445'),(63,'5e2c39'),(100,'321c32')],1,0)
    for i in range(22,0,-1):
        j = i*1.66
        path(f'0 {849+j}Q334 {793+j} 458 {852+j} Q503 {830+j} 540 {829+j}L{1796+i} {734+j} '
             f'L1500 {446+i}L615 503L0 532Z','leaves')
        line(f'458 {853+j}Q508 {834+j} 540 {830+j}L{1796+i} {733+j}',r.choice([gold,ink,ink]),r.uniform(.8,2.2),.65)
    grad('page',[(0,'ffc979'), (19,'ffe4a4'), (43,'efad6c'), (75,'ba6a55'), (100,'764155')])
    path('0 536Q479 460 630 491 Q671 471 762 470L1461 433 Q1494 430 1517 451L1799 733 '
         'L552 830Q476 839 458 852Q334 793 0 849Z','page')
    # Page ruling converges towards the window.
    for i in range(18):
        y = 498+i*13.8+i*i*.22
        x = 630-(y-491)*.48
        line(f'{x+15} {y}q30 -13 127 -16L{1514+(y-498)*.95} {y-59-.023*(y-498)}','924e48',1,.42)
        line(f'0 {y+41}Q{x-104} {y-34} {x-7} {y}','8d4950',1,.38)
    for x in range(754,1462,44):
        line(f'{x} {469-(x-762)*.052}l{(x-948)*.56} {353-(x-754)*.025}','7d3e41',1,.33)
    for x in range(52,581,44):
        line(f'{x} {529-(x-52)*.084}l{(x-948)*.56} 330','813746',1,.3)
    path('630 491Q609 478 536 480L324 816Q397 819 458 852Z','703343',.25)
    path('630 491Q660 470 721 472L556 829Q489 837 458 852Z','673348',.3)
    for i in range(70):
        dx = r.gauss(0,18)
        y = r.uniform(495,765)
        line(f'{630-(y-491)*.48+dx} {y}l-45 94',r.choice([ink,'7c3943',milk]),r.uniform(.5,3),.24)
    line('630 491Q524 703 458 852','642c39',4)
    line('0 536Q479 460 630 491Q671 471 762 470L1461 433Q1494 430 1517 451L1799 733',milk,4)
    line('1512 451L1790 733L552 830',gold,2)
    path('564 843Q474 881 378 871L390 884 354 898Q501 912 615 839Z','c93229')
    sketch()


def pencil():
    group('translate(1238 698) rotate(-7)')
    path('0 0L72 -28H812V26H72Z','351526')
    path('0 0L72 -27H812V23H72Z','d68642')
    path('0 0L89 -27H812V-17L70 -13Z','ffe29c')
    path('0 0L84 6H812V23H72Z','72333a')
    for i in range(48):
        x = r.uniform(17,58)
        v = r.uniform(-.29,.24)
        line(f'{x} {x*v}L78 {78*v}',r.choice([milk,ink]),r.uniform(.6,2),.39)
    path('-4 0L23 -8L20 -4L28 -1L22 7Z','1b1529')
    line('0 0L23 -8','8e6981',2)
    for y,h,c in [(-27,10,'ff8630'),(-17,23,'ae3023'),(6,17,'561c30')]:
        path(f'83 {y}H813v{h}H83Q{56 if y==-17 else 67} {y+h*.5} 83 {y}',c)
    line('82 -26H810',milk,3)
    line('82 -17H810','ffcc65',2)
    line('82 6H810','e04224',1.7)
    for i in range(90):
        x,y = r.uniform(84,747),r.uniform(-25,18)
        line(f'{x} {y}h{r.uniform(1,43)}',r.choice([ink,gold,milk]),r.uniform(.5,1.6),.35)
    end()


def desk():
    window()
    notebook()
    path('1230 700L1718 607L1768 689L1321 731Z','3e1a30',.54)
    pencil()
    p = tooth(raster(0,1080),1.2)
    y,x = np.ogrid[:1080,:1920]
    rgb = p[:,:,:3]
    rgb += (noise((1080,1920),2,5)*2.5 + noise((1080,1920),9,14)*3)[:,:,None]
    # Light from the reveal falls diagonally across the paper.
    q = x+(y-500)*1.33
    shade = np.clip((q-220)/295,0,1)*np.clip((1975-q)/288,0,1)
    rgb *= (.46+.54*shade)[:,:,None]
    rgb += (1-shade)[:,:,None]*[10,10,25]
    rgb += np.exp(-((x-1170)/375)**2-((y-491)/94)**2)[:,:,None]*[41,24,15]
    save('desk',p,92)


def stone():
    # Freeform, water-polished basalt. Shape the crown and bevel independently
    # so the quartz strata follow the roll over the leading edge.
    global rng
    rng = np.random.default_rng(491)
    y,x = np.mgrid[390:750,600:1320].astype('f')
    def n(scale=1, stretch=None):
        return noise(x.shape,scale,stretch)
    u = (x-975)/276
    v = (y-570+u*26)/97
    u += .012*np.sin(v*3+1.8) + .021*v
    v += .038*np.sin(3*u-.3) + .055*u*v + .022*np.sin(6*u+.2)
    d = (abs(u)**2.28 + abs(v)**2.23)**.444
    d += n(44)*.012 + n(14)*.003 + n(4)*.0018 + n()*.0011
    clip = lambda a: np.clip(a,0,1)
    z = np.sqrt(clip(1-clip(d)**4.3))
    crown = v + .5*(1-z) - u*.16
    chisel = n(13,26)*.02 + n(3,10)*.014 + n()*.013
    light = clip(.87-crown*.32 + chisel) * (1-.55*clip((crown-.56+chisel)*3.3))
    light *= clip(z*1.46+.42-crown*.6)
    p = [26,22,38] + light[:,:,None]*[117,122,127]
    p += clip(.39-u-.5*v)[:,:,None]*[0,4,10]
    # Two quartz seams, including the hairline which splits from the first.
    strata = x + 89*v - 34*z + n(12)*1.6 + n(3)*.68 + n(46)*6 + n()*.5
    width = 5 + n(32)*2 + n(12)*.87
    vein = clip(width-abs(strata-808))*.89 + clip(2-abs(strata-824))*.54
    vein += clip(2-abs(strata-808-71*clip(v+.03)))*.38
    vein += clip(2.3-abs(strata-1082+.44*(y-560)))*.22
    p += (vein*(light+.13))[:,:,None]*[91,77,64]
    m = n(22,49)*6 + n(7,11)*6 + n(2.8,5)*5 + n(1.6,2.1)*7 + n()*8
    m += (np.maximum(0,n(2,3)-1.7)**1.5)*82 - clip(n(1.6,2.7)-1.54)*72
    m += np.maximum(0,n()-1.71)**2*44
    p += (m*(.38+light*.8))[:,:,None]
    p += (n(21,36)*4)[:,:,None]*[1,.28,-1]
    # Reflect the paper on the underside. A thin blade of incandescent light
    # runs around the far shoulder, broken up by grains and pits in the stone.
    bounce = clip((d-.86)*8)*clip((v+.1)*3)
    p += bounce[:,:,None]*[69,27,14]
    raking = clip((u*.53-v-.09)*1.8)
    p += (raking*np.exp((d-1)*6.1)*(.85+n(5)*.09))[:,:,None]*[201,100,24]
    p += (raking*np.exp((clip(d)-1)*33))[:,:,None]*[222,161,94]
    alpha = clip((1-d)*152+.45)
    # Soft occlusion where the lower edge touches the page.
    foot = gaussian_filter(np.roll(alpha,(14,-9),axis=(0,1)),9)
    opacity = alpha + (1-alpha)*foot*.91
    p *= alpha[:,:,None]
    p += ((1-alpha)*foot*.91)[:,:,None] * [21,10,30]
    p /= np.maximum(.001,opacity)[:,:,None]
    save('stone',np.dstack([p,opacity*255]),97)
    # Sweep the silhouette into the penumbra. The shadow is anchored on
    # the lit end, so the rising sun shortens it without breaking contact.
    cast = np.zeros((450,940),dtype='f')
    for i in range(39):
        f = i/38
        dx,dy = round(212 - 163*f),round(14 + 68*f)
        region = cast[dy:dy+360,dx:dx+720]
        np.maximum(region,alpha,out=region)
    shade = gaussian_filter(cast,4)
    shade = shade*.72 + gaussian_filter(cast,13)*.28
    shadow = np.empty((450,940,4),dtype='f')
    shadow[:,:,:3] = [32,16,41]
    shadow[:,:,3] = shade*184
    save('shadow', shadow, 88)


if __name__ == '__main__':
    sky()
    town()
    desk()
    stone()
