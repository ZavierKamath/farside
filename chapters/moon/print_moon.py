"""Near moon. Run with Python, Pillow, numpy and scipy. Pass a plate name to reprint just one."""
from pathlib import Path
import random
from random import choice, randint, uniform as u
import sys
from math import sin, cos, pi, ceil

import numpy as np
from PIL import Image, ImageDraw, ImageColor
from scipy.interpolate import CubicSpline
from scipy.ndimage import map_coordinates

OUT = Path(__file__).resolve().parent
W, H = 1440, 900
TAU = pi * 2
ink, navy, indigo, lapis = '#071b39', '#09284d', '#0c3c67', '#105880'
blue, lake, mist, frost = '#307a96', '#599cac', '#97c3c5', '#c8dcd0'
white, rice = '#e7ead4', '#fff1cf'


def paper(w, h, seed):
    global X, Y, rng, im, pen
    random.seed(seed)
    rng = np.random.default_rng(seed)
    Y, X = np.mgrid[:h, :w].astype('f')
    im = Image.new('RGB', (w, h), navy)
    pen = ImageDraw.Draw(im)


def rgb(s):
    return np.array(ImageColor.getrgb(s), dtype='f')


def mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def noise(dx, dy=None):
    dy = dy or dx
    h, w = X.shape
    if dx == dy == 1:
        return rng.standard_normal((h, w), dtype='f')
    field = rng.standard_normal((round(h/dy)+1, round(w/dx)+1), dtype='f')
    return np.asarray(Image.fromarray(field).resize((w, h), Image.Resampling.BICUBIC))


def plate(name, alpha=None, registration=1, shake=.46):
    def drag():
        return shake * sum(noise(2**k) * .88**(8-k) for k in range(9))

    sample = [Y+drag(), X+drag()]
    a = np.array(im, dtype='f')
    if alpha is not None:
        a = np.dstack([a, alpha])
    a = np.stack([map_coordinates(c, sample, order=1, mode='reflect')
                  for c in a.transpose(2, 0, 1)], axis=-1)
    a[..., 0] = np.roll(a[..., 0], registration, axis=1)
    grain = noise(1)*9 + noise(3)*3.6 + noise(51, 2)*3.1 + noise(39)*3.35
    grain += noise(2, 1)*2.9 + np.maximum(0, noise(1)-2.2)*14
    a[..., :3] += grain[..., None]
    image = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
    image.save(OUT / (name+'.webp'), quality=95, method=6)


def wash(field):
    im.paste(Image.fromarray(np.clip(field, 0, 255).astype('uint8')))


def poly(p, c):
    pen.polygon([tuple(v) for v in p], fill=c)


def line(p, c, w=1):
    pen.line([tuple(v) for v in p], fill=c, width=max(1, round(w)), joint='curve')


def dot(x, y, r, c):
    pen.ellipse((x-r, y-r, x+r, y+r), fill=c)


def curve(points, n):
    return CubicSpline(np.arange(len(points)), points)(np.linspace(0, len(points)-1, n))


def normal(p):
    x, y = np.gradient(p, axis=0).T
    return np.column_stack([-y, x])/np.maximum(.001, np.hypot(x, y))[:, None]


def brush(p, w, c, grain=0):
    width = np.sin(np.linspace(0, pi, len(p)))**.67 * w/2
    d = normal(p)*width[:, None]
    b = np.concatenate([p+d, (p-d)[::-1]])
    if grain:
        b += rng.normal(0, grain, b.shape)
    poly(b, c)


def split(p, s=.12, n=3):
    p = np.asarray(p, dtype=float)
    for i in range(n):
        a = np.empty((len(p)*2-1, 2))
        a[::2] = p
        a[1::2] = ((p[1:]+p[:-1])*.5 + rng.normal(0, s, (len(p)-1, 2))
                     * np.linalg.norm(np.diff(p, axis=0), axis=1)[:, None])
        p = a
    return p


def sky():
    paper(W, H, 1729)
    d = Y - .000126*(X-805)**2
    sky = mix(rgb('#051837'), rgb('#0d5080'), (d+58)/495 + .018*noise(115, 13))
    sky = mix(sky, rgb('#70b6c3'), np.exp(-((d-517)/135)**2)*.89)
    sky = mix(sky, rgb('#a5ced0'), np.exp(-((X-1040)/475)**2-((Y-468)/210)**2)*.29)
    wash(sky)
    for i in range(365):
        x, y = u(0, W), u(0, 504)
        if (x-450)**2 + (y-300)**2 < 138**2 and i%2:
            continue
        dot(x, y, .28 + u(0, 1)**2*1.88, choice([white, rice, frost, '#78bfd4', mist]))
    for x, y, r in [(91, 211, 7), (340, 84, 5), (603, 169, 11), (753, 369, 6),
                    (1309, 115, 7), (1375, 284, 5), (771, 72, 4), (278, 369, 5)]:
        for a, b in [(0, r), (.68*r, 0)]:
            brush(curve([(x-a, y-b), (x+a, y+b)], 11), max(1.5, r*.29), rice)
        dot(x, y, r*.22, rice)
    plate('sky')


def earth():
    paper(390, 390, 80)
    x, y = (X-194.5)/190, (Y-194.5)/190
    radius = np.hypot(x, y)
    z = np.sqrt(np.clip(1-radius**2, 0, 1))
    temp = .62 + .45*x - .24*y + noise(60, 20)*.12 + noise(28)*.06
    ocean = mix(rgb('#03346f'), rgb('#0092c8'), temp)
    ocean = mix(ocean, rgb('#42d8cd'), (temp-.79)*1.4)
    wash(ocean)
    for i in range(230):
        a, b, w = u(0, 380), u(0, 370), u(7, 81)
        c = choice(['#065aa2', '#169dc4', '#0985bb', '#0683af'])
        brush(curve([(a, b), (a+w*.47, b-w*.04), (a+w, b+w*.05)], 22), u(.5, 4), c)

    # The Americas, viewed from above the Panama isthmus, tipped 8 degrees.
    north = [(96,17),(142,19),(163,20),(183,24),(199,30),(197,41),(182,51),
             (196,64),(206,71),(205,59),(220,52),(219,43),(235,52),(249,59),
             (243,73),(253,78),(237,78),(227,88),(245,84),(236,93),(222,93),
             (213,99),(219,110),(209,118),(201,121),(201,135),(195,136),
             (190,121),(176,121),(171,126),(162,124),(152,130),(152,140),
             (149,149),(162,157),(169,146),(182,147),(175,159),(185,161),
             (182,172),(188,183),(198,183),(204,191),(191,192),(183,189),
             (172,175),(161,170),(151,165),(141,162),(121,145),(122,132),
             (114,125),(107,108),(102,107),(109,125),(102,122),(99,109),
             (91,97),(100,86),(98,72),(108,68),(105,54),(116,47),(111,40),
             (96,38),(79,47),(87,27)]
    south = [(197,193),(207,183),(224,179),(225,187),(241,190),(247,198),
             (268,203),(273,217),(279,218),(277,224),(292,228),(310,239),
             (318,248),(306,269),(298,272),(289,294),(268,303),(251,318),
             (232,326),(227,335),(215,338),(203,352),(209,358),(198,363),
             (186,352),(187,336),(197,307),(199,291),(203,268),(193,259),
             (183,235),(179,227),(190,217),(194,204)]
    islands = [[(209,29),(222,34),(218,45),(204,43),(198,37)],
               [(246,10),(294,10),(303,30),(280,35),(270,55),(254,42)],
               [(263,81),(264,93),(248,91),(253,86)],
               [(186,143),(200,144),(215,155),(204,155)],
               [(219,155),(229,156),(232,162),(216,161)],
               [(371,126),(391,128),(397,229),(362,206),(366,184),(357,168)],
               [(96,363),(161,367),(195,374),(286,370),(284,395),(91,395)]]
    shore = [split(p + [p[0]], .10, 4) for p in [north, south] + islands]
    for p in shore:
        line(p, '#0dadc1', 14)
        line(p, '#5ad8c2', 7)
        line(p, '#d1dd93', 3)
        poly(p, '#76b569')
    mask = Image.new('L', im.size)
    cutter = ImageDraw.Draw(mask)
    for p in shore:
        cutter.polygon([tuple(a) for a in p], 255)
    sea = im.copy()
    moss, leaf, jade, gold, sand = '#338965', '#6db564', '#256e60', '#d6be63', '#ebdb86'
    for p, c in [([(68,59),(121,18),(252,17),(276,48),(211,78),(114,65)], moss),
                 ([(84,78),(123,48),(155,92),(179,99),(162,130),(145,135),
                   (148,162),(117,141),(98,109)], gold),
                 ([(110,45),(132,58),(129,74),(153,112),(117,95)], jade),
                 ([(103,54),(119,51),(124,75),(146,107),(119,92)], sand),
                 ([(102,85),(129,115),(126,124),(155,153),(139,158)], moss),
                 ([(198,183),(224,194),(253,198),(275,233),(299,238),
                   (279,251),(251,253),(240,269),(209,252),(176,228)], moss),
                 ([(202,189),(231,210),(259,229),(236,238),(193,231)], jade),
                 ([(156,218),(197,191),(192,221),(216,257),(243,267),(219,286),
                   (215,318),(194,345),(233,352),(201,372),(150,355)], gold),
                 ([(238,320),(256,300),(230,294),(257,276),(285,284),(312,248),
                   (324,231),(326,343)], '#b8c45c'),
                 ([(186,215),(200,195),(194,229),(217,257),(205,286),(201,323),
                   (184,349),(196,286),(198,265),(186,234)], sand),
                 ([(240,4),(317,10),(281,54),(221,27),(179,37),(131,12)], frost)]:
        poly(split(p+[p[0]], .10), c)
    for i in range(520):
        a, b = u(89, 319), u(35, 348)
        w, h = u(-8, 11), u(-13, 14)
        brush(curve([(a, b), (a+w*.67, b+h*.53), (a+w, b+h)], 11), u(.5, 4),
              choice([moss, leaf, jade, gold, sand]), .7)
    im.paste(sea, (0, 0), Image.eval(mask, lambda i: 255-i))
    for i in range(15):
        dot(249+8*sin(i/4)+u(-3, 3), 161+2.1*i, u(.5, 1.8), choice([leaf, sand, moss]))
    for i in range(14):
        dot(96+6*i, 14+u(-9, 9), u(2, 6), choice([leaf, frost, moss]))
    for p in [[(161,72),(177,70),(182,75),(165,76)], [(174,77),(177,88),(172,91)],
              [(183,78),(189,81),(186,87)], [(193,87),(204,82),(199,87)]]:
        poly(split(p), '#166292')

    # Each white comes from a different block. Carve broken edges along the wind.
    cold, pearl, cloud = '#a3dcd7', '#deefde', '#fff5da'
    def wind(anchors, width, strong=True):
        pts = curve(anchors, max(35, len(anchors)*11))
        n = normal(pts)
        profile = np.sin(np.linspace(0, pi, len(pts)))[:, None]**.59
        if strong:
            brush(pts+[0, 3], width*.87, '#3a96ab', .7)
            brush(pts, width, cold, 1.1)
            brush(pts-n*width*.095*profile, width*.75, pearl, 1.1)
        for i in range(int(width*1.2)+2):
            l = randint(0, len(pts)-15)
            b = randint(l+10, len(pts))
            s = u(-.89, .87)
            strand = pts + n*(profile*s*width+u(-2, 2))
            c = choice([cloud, pearl, pearl, cloud] if abs(s)<.5 else [pearl, cold, pearl])
            brush(strand[l:b], u(.6, 1+width*.29), c, .45)
            for j in range(randint(0, 6)):
                a, d = strand[randint(l, b-1)]
                dot(a+u(-3, 3), d+u(-4, 4), u(.12, 1.9), c)

    wind([(45,92),(93,57),(143,50),(181,35),(223,30),(294,57)], 13)
    wind([(74,68),(141,31),(214,17),(270,34),(331,82)], 11)
    wind([(152,35),(198,52),(236,60),(278,57),(337,90)], 8, False)
    wind([(395,168),(365,124),(326,94),(286,86),(264,100),(266,116),
          (288,121),(301,111),(292,103),(284,107)], 10)
    wind([(297,106),(289,96),(270,95),(250,106),(235,129),(227,140),
          (195,143),(158,120)], 10)
    wind([(206,159),(249,148),(292,138),(322,112),(317,92),(302,80)], 6, False)
    wind([(79,36),(84,66),(128,97),(180,105),(215,121)], 6, False)
    wind([(-8,222),(18,183),(42,158),(75,146),(110,148),(129,163),
          (124,182),(106,185),(100,175),(107,168),(116,172)], 12)
    wind([(112,178),(120,169),(109,158),(91,161),(81,181),(100,207),
          (135,220),(176,213),(225,218)], 14)
    wind([(93,182),(116,196),(145,172),(146,144),(124,123),(65,107),(27,116)], 6)
    wind([(23,234),(44,192),(62,181),(68,200),(86,223),(135,231)], 7, False)
    wind([(55,255),(110,239),(168,247),(207,243),(252,226),(347,198),(392,151)], 8, False)
    wind([(224,263),(271,265),(296,249),(356,242),(398,201)], 7, False)
    wind([(3,278),(59,260),(117,276),(150,312),(193,324),(251,324),(300,300)], 14)
    wind([(41,315),(76,307),(122,314),(165,338),(198,343),(245,351)], 8)
    wind([(115,353),(156,357),(187,359),(236,371),(313,346)], 8)
    wind([(253,323),(312,311),(344,280),(356,248)], 8)
    wind([(10,146),(36,133),(52,112),(55,94)], 5, False)
    # Low left limb in shade, right limb in the sun.
    light = .74*z + .49*x - .47*y
    a = np.asarray(im, dtype='f')
    a = mix(a, rgb('#082c62'), (.36-light)*1.56)
    a = mix(a, rgb('#0474af'), (radius-.940)*5.8)
    a = mix(a, rgb('#72d9e5'), (radius-.963)*27)
    a = mix(a, rgb('#fff5d3'), (radius-.985)*120 + .67*light)
    wash(a)
    plate('earth', np.clip((1-radius)*190+.5, 0, 1)*255, shake=.33)


# Short, nearly horizontal cuts recede between the ranges.
def scuff(box, n, length, colours, slope=-.04, size=1):
    x1, y1, x2, y2 = box
    for i in range(n):
        x, y = u(x1, x2), u(y1, y2)
        w = length*u(.09, 1)**2
        h = w*(slope + u(-.036, .036))
        a = size*u(.2, 1.2)
        poly([(x, y), (x+.46*w, y+.48*h-a), (x+w, y+h),
              (x+.32*w, y+.29*h+a*.53)], choice(colours))


def peak(x, y, w, h, colours, tip=.45):
    """Cut fans of rock from the ridgeline down to the talus."""
    dk, lo, mid, hi, top = colours
    outline = [(-.58, 1), (-.40, .84), (-.36, .76), (-.24, .58),
               (-.17, .44), (-.072, .19), (-.037, .14), (0, 0),
               (.048, .039), (.082, .13), (.132, .156), (.213, .44),
               (.244, .47), (.292, .64), (.395, .78), (.52, 1)]
    shoulder = w*(.5-tip)
    outline = [(x+w*a+shoulder*b, y+b*h+u(-.035,.035)*h) for a,b in outline]
    p = split(outline, .077, 3)
    poly(p, lo)
    poly([*p[56:], (x+.21*w+shoulder,y+h), (x-.044*w+shoulder,y+h),
           (x+.043*w, y+h*.33)], hi)
    toe = x+shoulder
    for i in range(61):
        j = randint(0, len(p)-7)
        k = min(len(p)-1, j+randint(2, 17))
        a, b = p[j]
        c, d = p[k]
        down = max(1, y+h-(b+d)*.5)
        dx = (a-x) / w
        right = (j+k)*.5 >= 55
        lean = down*(dx*2.67+u(-.16,.19) + shoulder/h)
        amount = u(.38,1.05)
        foot = ((a+c)*.5+lean*amount, (b+d)*.5+down*amount)
        f = (a+.21*(c-a)+lean*amount*.6, b+down*amount*.64)
        g = (c+lean*amount*.43, d+down*amount*.46)
        colour = choice([hi, top, hi, mid, top] if right else [dk, lo, dk, mid, lo])
        poly([*p[j:k+1], *split([(c,d),g,foot,f,(a,b)],.062,2)], colour)
        if i > 44 or u(0,1)<.18:
            line(split([(a,b), f, foot], .047, 3), choice([dk, mid, lo, hi]), u(.7, w/290))
    for i in range(39):
        j = randint(5, len(p)-4)
        a,b = p[j]
        d = max(0,y+h-b)*u(.29,1.1)
        l = ((a-x)*2.9/w+u(-.18,.18)+shoulder/h)*d
        col = choice([dk, lo, mid, lo, hi] if j<56 else [hi, mid, lo, top, top])
        brush(split([(a,b),(a+l*.36,b+d*.46),(a+l,b+d)],.044,3),u(.35,w*.012),col)
    line(p, top, max(1, h*.018))
    scuff((toe-.53*w, y+.93*h, toe+.44*w, y+1.035*h), int(w*.16), w*.29,
          [lo, mid, hi, hi, top], size=h*.014)


def mountain_ranges():
    far = [blue, lake, mist, frost, white]
    middle = [indigo, lapis, blue, frost, rice]
    near = [ink, navy, indigo, mist, white]
    for i in range(35):
        x = i*44
        y = 470+((x-790)/120)**2 + 13*sin(x*.029) + u(-7,6)
        peak(x, y, u(101,238), 521-y, far)
    for x,y,w,tip in [(197,477,222,.42),(321,487,242,.51),(618,458,185,.44),
                      (672,438,237,.52),(827,455,221,.47),(880,465,151,.55),
                      (1169,443,199,.56),(1239,411,320,.62),(1456,381,302,.56)]:
        peak(x,y,w,529-y, middle, tip)
    for x,y,w,tip in [(-22,361,440,.4),(19,388,371,.36),(76,429,310,.38),
                      (30,448,351,.39),(1353,339,386,.58),(1410,363,312,.6),
                      (1279,393,292,.54)]:
        peak(x,y,w,545-y,near,tip)
    ridge = split([(-55,530),(120,526),(385,500),(540,491),(738,479),
                   (989,475),(1183,482),(1470,516)],.023,6)
    poly([*ridge, (W,H), (0,H)], frost)
    for x,y,w,h in [(-70,424,515,128),(1431,396,455,130),(766,460,247,39),
                    (294,480,211,34),(1193,455,221,41)]:
        peak(x,y,w,h,near)


def rim_noise(t, scale):
    wave = np.zeros(len(t))
    for k in range(6):
        for j in range(3):
            freq = randint(3, 8)*2**k
            wave += np.cos(t*freq+u(0,TAU))*scale*.69**k*.51
    return wave + rng.normal(0,scale*.09,len(t))


def crater(cx, cy, r, h, tilt=-.05, great=False):
    """Raised rim, outer ejecta, shadowed floor, then the far wall and its scree."""
    n = min(1600, max(64, int(r*4)))
    t = np.linspace(0,TAU,n,endpoint=False)
    sn, cs = np.sin(t), np.cos(t)
    def ring(rad, offset, scale):
        rough = rim_noise(t,scale)
        x = (rad+rough*.83)*cs*r
        y = -h*(sn*(rad+rough)-offset) + tilt*x + rough*h*1.09
        return np.column_stack([x+cx,y+cy])

    lip = ring(1, 0, .037)
    foot = ring(.68, .42, .029)
    base = ring(1.37, .315, .071)
    def span(a, i, j):
        return a[np.arange(i,j+1) % n]

    # Ridge facets at different angles catch different blocks of colour.
    def face(p,q,start,end,inside):
        def colour(phi, b=0):
            light = (cos(phi)+.43*sin(phi))*(-1 if inside else 1)+b
            if light>.64:
                return choice([white, rice, white, frost, rice])
            if light>.27:
                return choice([mist, white, mist, frost, frost])
            if light>-.09:
                return choice([blue, lake, mist, lake, frost])
            if light>-.59:
                return choice([lapis, indigo, lapis, blue])
            return choice([navy, ink, indigo, navy, ink])
        step = max(2,ceil(n/104))
        for i in range(start,end,step):
            j = min(i+step,end)
            poly([*span(p,i,j), *span(q,i,j)[::-1]], colour(TAU*i/n))
        for i in range(int((end-start)*.38)):
            a = randint(start, end-step)
            b = min(end,a+randint(1,step*2))
            e = (a+b)//2 + randint(-step,step)
            centre = .5*(p[a%n]+p[b%n])
            slope = q[e%n]-centre
            L = u(.27,1.13)
            lean = np.array([r*u(-.037,.037),h*u(-.036,.036)])
            f = centre + L*slope
            m = p[a%n] + .58*L*slope + lean
            k = p[b%n] + .39*L*slope + lean
            c = colour(TAU*a/n, u(-.40,.49))
            poly([*span(p,a,b), *split([p[b%n], k, f, m, p[a%n]],.035,2)], c)
        if r<30:
            return
        for i in range(int((end-start)*.32)):
            a = randint(start,end-1)
            d = q[(a+randint(-step,step))%n]-p[a%n]
            s = p[a%n]+d*u(.01,.7)
            e = s+d*u(.12,.68)
            m = .46*e + .54*s + np.array([r*u(-.025,.025),h*u(-.024,.024)])
            c = colour(TAU*a/n,u(-.64,.67))
            brush(split([s,m,e],.035,3),u(.6,r*.014),c)

    # A fan of material thrown outward. The long shadow points away from the sun.
    if great:
        for i in range(360):
            j = randint(n//4, n-1)
            x,y = lip[j]
            d = base[j]-lip[j]
            L = u(.8,2.15)
            f = lip[j]+L*d
            brush(split([(x,y),lip[j]+d*.66,f], .025, 3), u(1,8),
                  choice([mist, frost, lake, white, blue]))
    line(base, mist)
    face(lip, base, 0, n, False)
    poly(lip, ink)
    # Mask the floor and the inner cliff against the crown, including its near edge.
    old = im.copy()
    aperture = Image.new('L', im.size)
    ImageDraw.Draw(aperture).polygon([tuple(p) for p in lip], 255)
    poly(foot, blue)
    if r>60:
        scuff((cx-r*.59,cy-h*.13,cx+r*.49,cy+h*.94), int(r*.54), r*.32,
              [lake, lapis, lake, blue, mist], tilt, h*.013)
    # The lip at right casts a curved shadow onto the crater floor.
    shade = 0 if great else .12+.24*cos(cx*.138+cy*.11)
    shadow = [(.52,-.61),(.075+shade,-.31),(-.21+shade,-.07),(-.28+shade,.26),
              (-.22+shade,.53),(.06+shade,.88),(.35,1.12),(1.12,1.21),(1.1,-.65)]
    path = split([(cx+a*r,cy+b*h+tilt*r*a) for a,b in shadow], .042, 4)
    poly(path, ink)
    if great:
        scuff((cx+.03*r,cy+h*.22,cx+.43*r,cy+h*.83),65,r*.21,[navy, navy, indigo],tilt)
    # Inner scarps slope the other way. The lowermost terraces are in blue shade.
    start, end = round(-n*.129),round(n*.629)
    face(lip, foot, start, end, True)
    if r>50:
        for i in range(int(r*.28)):
            j = randint(start+2, end-20)
            k = j+randint(6, min(95,n//8))
            a, b = span(lip,j,k), span(foot,j,k)
            f = u(.14,1.06)
            p = a + (b-a)*f
            c = choice([blue, mist, frost, white, blue]) if j>n*.28 else choice([navy,ink, indigo])
            brush(p, u(1,r*.012), c)
    if great:
        poly(split([(cx-r*.56,cy+h*.6),(cx-r*.06,cy+h*.14),(cx+r*.2,cy+h*.45),
                    (cx-r*.18,cy+h*.73)], .038, 3), ink)
        peak(cx+r*.074, cy-h*.13, r*.34, h*.58, [ink, navy, indigo, mist, white])
        peak(cx-r*.04, cy-h*.016, r*.41, h*.51, [ink, navy, indigo, frost, rice])
        peak(cx+r*.18, cy+h*.135, r*.28, h*.26, [ink, navy, lapis, mist, frost])
    im.paste(old, (0,0), Image.eval(aperture,lambda x:255-x))
    line(lip, white, max(1,r*.011))
    if r>40:
        for i in range(int(r*.41)):
            j = randint(0,n)
            k = j+randint(3, min(113,n//6))
            offset = u(-.06,.05)
            a = span(lip,j,k)
            a += (a-np.array([cx,cy]))*offset
            brush(a, u(1, r*.017), choice([frost,rice,white,white,mist]))


def rubble(x,y,w,h, on_edge=False):
    base = [(x-w*.58,y), (x-w*.49,y-.53*h), (x-w*.28,y-h*.79),
            (x+w*.13,y-h), (x+w*.34,y-h*.84), (x+w*.49,y-h*.21),
            (x+.31*w,y-.02*h), (x-.08*w,y+.08*h)]
    shade = choice([navy, ink, ink])
    if not on_edge:
        poly([(x-w*u(1.3,3.8),y+.21*h),(x,y-.28*h), (x+.36*w, y), (x-.38*w,y+.2*h)],shade)
    p = split(base,.066,2)
    poly(p,shade)
    poly([*p[6:18], (x-w*.2, y-.46*h)],choice([indigo,lapis,blue]))
    poly([*p[12:22], (x+w*.15, y-.26*h)], choice([blue, lake, mist]))
    poly([*p[5:20], (x+w*.26,y-.75*h)], choice([white,rice,frost]))


def foreground():
    # A broken escarpment just under the viewer.
    crest = split([(1001,921),(1106,875),(1152,837),(1184,831),(1265,779),
                   (1317,754),(1365,715),(1403,719),(1462,678)], .092, 4)
    poly([*crest, (W,H+60)], navy)
    for i in range(94):
        j = randint(0,len(crest)-13)
        a,b = crest[j]
        k = j+randint(2,12)
        dx,dy = u(-69,83),u(75,285)
        p = split([crest[k], (a+dx*.39+u(-16,17),b+.34*dy), (a+dx,b+dy),
                   (a+dx*.29,b+dy*.52),crest[j]], .055,3)
        col = choice([navy,ink,indigo,lapis,ink,ink,navy])
        poly([*crest[j:k+1], *p],col)
        if i>53:
            line(p[:18], choice([navy, indigo, lapis]),1)
    for i in range(52):
        j = randint(0,len(crest)-8)
        a,b = crest[j]
        k = j+randint(1,7)
        dx,dy = u(-16,32), u(4,42)
        q = split([crest[k], (a+dx,b+dy), (a+dx*.13,b+.42*dy),crest[j]],.07,2)
        poly([*crest[j:k+1],*q],choice([blue, mist, lake, lapis, indigo, frost]))
    line(crest,white,3)
    for i in range(55):
        x,y = choice(crest)
        w = u(2,13)
        rubble(x,y+2,w,w*u(.32,.86), on_edge=True)
    for x,y,w,h in [(1374,729,37,26),(1198,834,29,17),(1405,721,52,37)]:
        rubble(x,y,w,h, on_edge=True)
    for i in range(47):
        x,y = choice(crest)
        color = choice([ink,indigo,blue,lapis,navy])
        d = u(21,119)
        brush(split([(x,y+3),(x+u(-6,11),y+.4*d),(x+u(-9,17),y+d)],.054,4),u(.8,3.5),color)


def terrain():
    paper(W,H,1959)
    empty = '#020207'
    pen.rectangle((0,0,W,H),fill=empty)
    mountain_ranges()
    # Wide, sloping plain, cut by low rays of sunlight.
    coast = split([(-30,529),(147,531),(306,508),(533,491),(743,492),(850,485),
                   (1084,477),(1254,488),(1390,510),(1460,506)],.022,5)
    poly([*coast,(W,H),(0,H)], frost)
    plain = np.array(im,dtype='f')
    t = (Y-520)/331 + noise(174,22)*.064
    wash(mix(plain,rgb(blue),t))
    scuff((200,496,1280,550),890,123,[mist, lake, white, white, frost],-.033,.92)
    scuff((0,551,W,H),1850,149,[mist, lake, white, frost, blue],-.052,1.48)
    for j in range(153):
        x,y = u(0,W),u(499,900)
        r = u(2,6+(.09*(y-495)))
        h = r*(.094+.00041*(y-495))
        pen.ellipse([x-r,y-h,x+r,y+h],choice([navy, lapis, indigo]))
        pen.arc([x-r,y-h,x+r,y+h], 30,276,white, max(1,int(r*.11)))
    for x,y,w,h in [(430,516,52,5),(612,529,77,9),(806,499,33,4),
                    (1158,504,88,12),(166,559,134,23),(63,585,43,10),
                    (1188,564,153,28),(1116,611,44,10),(1360,638,65,16),
                    (1260,625,26,5),(25,725,118,30),(1063,753,73,20),
                    (1386,845,245,64)]:
        crater(x,y,w,h)
    crater(591,701,419,121,-.066,True)
    for i in range(178):
        x,y = choice([(u(1032,1437),u(626,800)),(u(0,241),u(593,664)),
                      (u(106,1214),u(500,539)),(u(105,458),u(824,910))])
        w = (y-420)*u(.005,.044)*u(.36,1)
        rubble(x,y,w,w*u(.22,.65))
    foreground()
    alpha = np.any(np.asarray(im)!=rgb(empty),axis=2)*255.
    plate('terrain', alpha)


def selected(name):
    return len(sys.argv)==1 or name in sys.argv[1:]


if __name__ == '__main__':
    if selected('sky'):
        sky()
    if selected('earth'):
        earth()
    if selected('terrain'):
        terrain()
