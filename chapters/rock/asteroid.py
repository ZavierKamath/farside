"""Touch and go. Run with Python, Pillow, NumPy and SciPy to print all three blocks."""
from math import cos, sin, radians, tau, hypot, pi
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates

OUT = Path(__file__).resolve().parent
W, H = 1440, 900
Y, X = np.mgrid[:H, :W].astype('f')
r = Random()
u, pick, ri = r.uniform, r.choice, r.randint

# Key block and overprints
INK, INDIGO, PLUM = '#13142e', '#182646', '#332047'
PAPER, HONEY, GOLD, SAFFRON = '#fff1c7', '#ffd467', '#ffb115', '#ff8d15'
FLAME, RED, OXIDE = '#f44819', '#cc291e', '#912138'
PALE, SKY, BLUE, SEA, DEEP = '#b4e1dd', '#59b8cf', '#0b88b6', '#075988', '#08375d'


def noise(x, y=None):
    if y is None:
        y = x
    a = rng.standard_normal((round(H / y), round(W / x)), dtype='f')
    return np.asarray(Image.fromarray(a).resize((W, H), Image.Resampling.BICUBIC))


def colour(c):
    return np.array(list(bytes.fromhex(c[1:])), dtype='f')


def tint(a, ink, t):
    return a + (colour(ink) - a) * np.clip(t, 0, 1)[..., None]


def block(name):
    global img, pen, rng
    seed = {'probe': 221, 'bg': 7482, 'fg': 282}[name]
    r.seed(seed)
    rng = np.random.default_rng(seed)
    img = Image.new('RGBA', (W, H))
    pen = ImageDraw.Draw(img)


def print_block(name):
    # The same small irregularities follow the knife through all colours. The warm
    # block then slips a hair to the right, leaving cyan edges on the paper.
    def grain():
        return sum(noise(2**k) * .87**(8-k) for k in range(9))
    coords = [Y + .43 * grain(), X + .52 * grain()]
    a = np.asarray(img, dtype='f')
    if name == 'bg':
        a = a[:, :, :3]
    else:
        a[:, :, :3] *= a[:, :, 3:] / 255
    b = np.stack([map_coordinates(channel, coords, order=1, mode='nearest')
                  for channel in a.transpose(2, 0, 1)], axis=2)
    if name != 'bg':
        b[:, :, :3] *= 255 / np.maximum(1, b[:, :, 3:])
        inside = np.minimum(b[:, :, 3], np.roll(b[:, :, 3], 1, axis=1)) / 255
    else:
        inside = 1
    red = b[:, :, 0]
    shift = inside * (np.roll(red, 1, axis=1) - red)
    red[:, 1:] += shift[:, 1:]
    if name == 'fg':
        b[:, :, :3] = tint(b[:, :, :3], '#0a1131', ((Y-743)/157)*.27)
    # Short sumi flecks, uninked tooth, long mulberry strands, and uneven pressure
    fibre = noise(1)
    tooth = (fibre * 8.2 + noise(2.5) * 3.4 + noise(55, 1.8) * 2.6 + noise(39) * 3.2
             + noise(5, 1) * 2.4 + np.maximum(0, fibre - 2.05) * 37)
    b[:, :, :3] += tooth[:, :, None]
    page = Image.fromarray(np.clip(b, 0, 255).astype('uint8'))
    page.save(OUT / (name + '.webp'), 'WEBP', quality=95, method=5)


def poly(points, c):
    pen.polygon(points, fill=c)


def line(points, c, w=1):
    pen.line(points, fill=c, width=round(w), joint='curve')


def oval(x, y, rx, ry, c):
    pen.ellipse((x-rx, y-ry, x+rx, y+ry), fill=c)


def dot(x, y, radius, c):
    oval(x, y, radius, radius, c)


def arc(x, y, rx, ry, a, b, c, w):
    pen.arc((x-rx, y-ry, x+rx, y+ry), a, b, c, w)


def at(p, q, t):
    return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t


def chipped(points, scale=.11, steps=3):
    # Split a contour along natural faults without smoothing the corners away.
    for _ in range(steps):
        res = [points[0]]
        for p, q in zip(points, points[1:]):
            x, y = at(p, q, u(.35, .65))
            e = hypot(p[0]-q[0], p[1]-q[1]) * scale
            res.extend(((x+u(-e, e), y+u(-e, e)), q))
        points = res
    return points


def cut(p, q, c, w=2, bend=0):
    dx, dy = q[0]-p[0], q[1]-p[1]
    f = w / (2 * max(.001, hypot(dx, dy)))
    x, y = at(p, q, u(.21, .72))
    poly([p, (x-dy*f*(1+bend), y+dx*f*(1+bend)), q,
          (x+dy*f*(1-bend), y-dx*f*(1-bend))], c)


def foil(corners, near):
    # The near wing foreshortens sharply towards its hinge. Each cell has its
    # own small overprint, with a common reflection slanting across all of them.
    a, b, c, d = corners
    def f(x, y):
        return at(at(a, d, y), at(b, c, y), x)
    def slab(x, y, x1, y1, ink):
        poly([f(x, y), f(x1, y), f(x1, y1), f(x, y1)], ink)
    poly(corners, INK)
    slab(.025, .043, .971, .957, GOLD if near else SKY)
    slab(.050, .058, .958, .936, DEEP)
    for i in range(4):
        x = .054 + i * .225
        for j in range(5):
            y = .064 + .173 * j
            base = pick([SEA, SEA, '#086392', '#076798'] if near else [SEA, SEA, DEEP, '#07456f'])
            slab(x, y, x+.219, y+.166, base)
            for h in (.026, .055, .083, .111, .14):
                if r.random() < .72:
                    cut(f(x, y+h), f(x+.216, y+h), pick([BLUE, DEEP, SEA]), u(.6, 1.4))
    poly([f(.54, .06), f(.74, .06), f(.28, .93), f(.109, .93)], BLUE)
    poly([f(.825, .06), f(.861, .06), f(.42, .93), f(.378, .93)], BLUE)
    for i in range(5):
        x = .05 + .226*i
        line([f(x, .057), f(x, .934)], PALE if near else SKY, 4 if near else 3)
        if near:
            cut(f(x-.005, .39), f(x-.001, .929), PAPER, 2.6)
    for j in range(6):
        y = .06 + .174*j
        line([f(.05, y), f(.956, y)], SKY, 3 if near else 2)
        if near:
            for i in range(5):
                dot(*f(.05+i*.226, y), 3, PALE)
    line([f(.033, .05), f(.033, .947), f(.55, .947)], PAPER if near else PALE, 3)
    if near:
        line([f(0, 1), f(1, 1), f(1, 0)], INDIGO, 5)
        for i in [.14, .45, .76]:
            slab(i, .93, i+.026, .982, INK)
        line([f(.046, .075), f(.956, .075), f(.956, .67)], INK, 5)


def engine(origin, offset):
    x, y = origin
    def p(a, b):
        return x+a-.197*b, y+b+.197*a
    def shape(points, ink):
        poly([p(a,b) for a,b in points], ink)
    shape([(-3,-56), (116,-36), (149,0), (120,27), (-3,55)], INK)
    shape([(4,-46), (108,-31), (111,-11), (8,-15)], DEEP)
    shape([(14,-47), (33,-43), (32,40), (12,44)], SAFFRON)
    shape([(13,-48), (33,-45), (33,4), (15,10)], GOLD)
    shape([(11,-50), (34,-46), (34,-33), (12,-36)], PAPER)
    for i in [42, 50, 59]:
        line([p(i,-39),p(i-2,34)], SEA if offset else INDIGO, 3)
    for i in [-28, -23, -19]:
        cut(p(39,i), p(96,i+9), SKY, 1.6)
    line([p(9,-52),p(78,-39)], PALE, 3)


def arm():
    # Double shoulder link, straight telescopic piston and round gravel cup.
    poly([(640, 354), (744, 338), (803, 404), (788, 457), (711, 450)], INK)
    poly([(683, 375), (747, 382), (788, 417), (775, 444), (699, 419)], OXIDE)
    line([(749,410), (854,492)], INK, 67)
    line([(765,412), (866,500)], OXIDE, 29)
    line([(778,423), (865,496)], SAFFRON, 9)
    line([(714,412), (841,518)], INK, 73)
    line([(713,412), (841,518)], GOLD, 52)
    line([(716,426), (829,521)], FLAME, 21)
    line([(729,405), (842,499)], PAPER, 12)
    line([(746,434), (815,492)], INK, 9)
    # Hydraulic hose under the elbow
    for ink, w in [(INK, 11), (RED, 4)]:
        t = np.linspace(0, 1, 42)
        line(list(zip(688+136*t, 399+119*t+34*np.sin(t*pi))), ink, w)
        line(list(zip(814-24*np.sin(t*pi), 529+120*t)), ink, w)
    for x in [810, 872]:
        line([(x,513),(x,647)], INK, 22)
        line([(x,521),(x,647)], GOLD, 8)
    line([(843,509),(843,651)], INK, 57)
    line([(843,517),(843,651)], PALE, 40)
    line([(832,517),(832,654)], PAPER, 16)
    line([(857,521),(857,654)], SEA, 10)
    for j in range(5):
        y = 561+j*13
        line([(843 if j % 2 else 834,y), (862,y)], INK, 4)
    for y in (551, 618):
        poly([(795,y-10), (889,y-10), (889,y+10), (795,y+10)], INK)
        line([(803,y-1), (879,y-1)], SAFFRON, 8)
        line([(810,y-1), (850,y-1)], PAPER, 7)
    for x,y,s in [(716,405,46), (843,509,47)]:
        for rad, co in [(s,INK), (s-10,GOLD), (s-19,RED), (s-23,INK), (s-35,PALE)]:
            dot(x, y, rad, co)
        arc(x,y,s-9,s-9,155,303,PAPER,6)
        line([(x-6,y+6), (x+6,y-6)], INDIGO, 5)
    poly([(796,624), (890,624), (923,664), (916,718), (904,725), (780,725), (767,717), (763,664)], INK)
    poly([(804,631), (883,631), (901,656), (780,656)], GOLD)
    poly([(804,631), (826,631), (810,655), (781,655)], PAPER)
    poly([(853,631), (884,631), (903,656), (866,656)], FLAME)
    poly([(773,663),(912,663),(907,704),(777,704)], RED)
    poly([(774,663),(877,663),(879,702),(778,702)], FLAME)
    line([(774,666),(912,666)], GOLD, 8)
    line([(782,667),(786,700)], SAFFRON, 14)
    for x in range(785, 909, 24):
        dot(x, 684, 4, INK)
    line([(768,701),(915,701)], INK, 10)
    line([(776,708),(907,708)], GOLD, 6)
    for x in range(785,907,15):
        line([(x,708), (x-4,721)], INK, 6)


def camera():
    # Stepped enamel ring and the reflected horizon on convex blue glass.
    x, y = 888, 354
    for ox, oy, radius, ink in [(-20,-9,105,INK),(-21,-10,96,FLAME),(-19,-8,87,GOLD),
                                (0,0,102,INK),(0,0,85,HONEY),(0,0,77,PAPER),(0,0,63,INK),
                                (3,1,56,DEEP),(4,4,48,'#071a38')]:
        dot(x+ox, y+oy, radius, ink)
    arc(x,y,88,88,174,329,PAPER,11)
    arc(x,y,70,70,26,121,SAFFRON,5)
    arc(x+2,y+3,56,56,37,163,BLUE,8)
    arc(x+2,y+3,53,53,66,141,SKY,3)
    arc(x-2,y-1,51,51,203,277,SEA,5)
    arc(x-1,y-1,94,94,200,243,BLUE,3)
    for a in range(15,359,45):
        dot(x+76*cos(radians(a)), y+76*sin(radians(a)), 3.2, OXIDE)
    oval(x+21,y-22,18,19,PALE)
    dot(x+26,y-27,11,PAPER)
    dot(x+37,y+3,5.5,PAPER)
    cut((x-25,y+34), (x-12,y+40), SKY, 2.8)


def probe():
    block('probe')
    foil([(225,33), (554,58), (781,249), (579,226)], False)
    # Far aerial
    line([(871,250), (1186,131)], INK, 14)
    line([(872,245), (1184,127)], SAFFRON, 4)
    line([(919,234), (988,207)], INK, 25)
    line([(920,231), (991,204)], FLAME, 9)
    for j in range(3):
        line([(1141+9*j,141-3*j), (1148+9*j,157-3*j)], INK, 4)
    dot(1187,130,22,INK)
    dot(1187,130,17,GOLD)
    dot(1182,124,7,PAPER)
    arm()
    engine((328,173), True)
    engine((314,239), False)
    # Underbelly, shadow block, brushed vermilion, heavy cream reflection.
    poly([(413, 109), (803, 176), (986, 269), (1076, 389), (882, 457), (435, 317)], INK)
    poly([(448,271), (788,354), (993,402), (888,446), (446,308)], OXIDE)
    poly([(425,122), (797,186), (976,277), (1055,382), (874,427), (450,303)], GOLD)
    poly([(435,137), (808,201), (879,250), (437,202)], HONEY)
    poly([(425,122), (797,186), (921,251), (433,175)], PAPER)
    poly([(433,211), (853,306), (998,307), (1055,382), (874,428), (450,303)], SAFFRON)
    poly([(442,238), (788,303), (1002,313), (1054,381), (863,429), (454,296)], FLAME)
    poly([(449,278), (771,361), (1007,345), (1054,381), (871,429), (454,296)], RED)
    poly([(987,302), (1005,312), (1055,382), (1026,366)], SAFFRON)
    line([(446,302), (614,351)], GOLD, 5)
    line([(464,130), (474,205), (493,302)], RED, 3)
    line([(468,131), (478,204)], GOLD, 3)
    # Five slotted vents and small rivets, as in the distant view.
    for i in range(5):
        x, y = 492+25*i, 210+5*i
        poly([(x,y+4), (x+16,y+6), (x+25,y+79), (x+9,y+75)], OXIDE)
        line([(x+5,y+1), (x+14,y+67)], INK, 13)
        line([(x+12,y+1),(x+21,y+65)], SAFFRON, 3)
    for i in range(7):
        dot(478+27*i,158+i*4.5,2.6,RED)
    for j in range(24):
        x = u(454,787)
        y = 176 + (x-433)*.16 + u(-5,8)
        length = u(6,72)
        cut((x,y), (x+length, y+.16*length), pick([PAPER, GOLD, HONEY]), u(.7, 2.4))
    line([(959,276), (976,283), (998,310)], HONEY, 5)
    line([(1017,363), (1042,365)], INK, 5)
    for x, y in [(457,273),(476,281),(1008,347),(819,219),(847,234)]:
        dot(x,y,4,INK)
    # Whip and red tip
    line([(700,185), (740,62)], INK, 16)
    line([(699,179), (737,65)], FLAME, 6)
    cut((704,151), (733,69), HONEY, 3)
    line([(695,187), (704,149)], INK, 26)
    line([(690,184), (698,151)], RED, 7)
    dot(740,62,27,INK)
    dot(740,62,22,RED)
    dot(737,59,18,FLAME)
    dot(731,52,6,HONEY)
    # Wing trunnion and solar array
    line([(649,297), (764,325)], INK, 56)
    line([(652,294), (764,320)], OXIDE, 27)
    for i in range(5):
        x, y = 655+i*24, 280+i*6
        line([(x,y), (x-6,y+25)], INK, 8)
    foil([(608,275), (795,321), (518,564), (75,456)], True)
    camera()
    print_block('probe')


# Stone palettes run from the lit edge into the fissures. The shadow side picks
# up violet light, the top gets a hard yellow grazing light.
FAR = ('#ffd980', '#efa061', '#c37157', '#93556a', '#704369', '#593961', '#442d53')
SUN = ('#ffe297', '#ffbb53', '#df7738', '#a5443e', '#683259', '#402952', '#221930')
ORE = ('#ffd080', '#eb9146', '#b75437', '#7f354b', '#503063', '#39264f', '#201934')
SHADE = ('#ffbe6a', '#d77849', '#8b5263', '#644776', '#462d5d', '#2c2147', '#14152e')
COLD = ('#ee9750', '#9b6672', '#775581', '#554470', '#382d5c', '#282043', '#12132b')
DARK = ('#ffb555', '#ad5f4a', '#6d415a', '#44315b', '#31254e', '#201b3b', '#101429')


def plate(points, shades, which, angle, density=1):
    # Print a split face in its own mask, so the chisel flutes stop precisely
    # against the next plane and can change direction there.
    x0 = int(min(x for x, y in points)) - 2
    y0 = int(min(y for x, y in points)) - 2
    w = int(max(x for x, y in points)) - x0 + 4
    h = int(max(y for x, y in points)) - y0 + 4
    if w * h < 700 or not density:
        poly(points, shades[which])
        return
    mask = Image.new('1', (w,h))
    path = [(x-x0, y-y0) for x,y in points]
    ImageDraw.Draw(mask).polygon(path, 1)
    paper = Image.new('RGB', (w,h), shades[which])
    blade = ImageDraw.Draw(paper)
    a = radians(angle)
    vx, vy = cos(a), sin(a)
    light, dark = shades[max(0, which-1)], shades[min(6, which+1)]
    mid = shades[which]
    length = max(w,h)
    for k in range(int((w+h)*density*.035)+2):
        x, y = u(0,w), u(0,h)
        g = u(-.26,.26)
        dx, dy = vx-vy*g, vy+vx*g
        def local(s,t):
            return (x+dx*s-dy*t, y+dy*s+dx*t)
        distance = u(.08,.74) * length
        c = pick([light,dark,dark,mid])
        if k % 3 == 0:
            # Long facets splitting into finer, parallel splinters.
            thick = u(.014,.096)*length
            blade.polygon(chipped([local(-distance*.5,0), local(-distance*.36,thick),
                          local(distance*.24,thick*.8), local(distance*.5,0)], .08, 2), c)
        for j in range(ri(4,10)):
            t = u(-.068,.068)*length
            s = u(-.76,.35)*distance
            d = u(.08,.91)*distance
            b = u(.6, 3.6)
            small = pick([c,light,dark,mid])
            blade.polygon([local(s,t),local(s+d*.33,t+b),local(s+d,t+u(-4,4))],small)
        if w+h > 150 and k % 4 == 0:
            # An open fracture, one wall catching light and one in shadow.
            crack = chipped([local(-distance*.9,0), local(0,-1), local(distance*.45,4)], .105, 3)
            blade.line([(x+2,y) for x,y in crack], light, 3)
            blade.line(crack, shades[min(6,which+2)], ri(1,3))
            for j in range(2,14,4):
                xx, yy = crack[j]
                blade.polygon([(xx, yy), (xx+u(-6,6), yy+3), crack[j+2]], shades[6])
    for k in range(int(density*w*h*.0016)):
        x,y = u(0,w),u(0,h)
        b = u(.3,3)
        blade.polygon([(x-b,y+b*.5), (x+b*1.3,y-b), (x+b,y+b)], pick([light,dark,mid]))
    img.paste(paper, (x0,y0), mask)


def ridge(points, ink, width=3, amt=1):
    line(points, ink, width)
    for a, b in zip(points, points[1:]):
        if r.random() < .85 * amt:
            cut(a,b,ink,width*u(.5,3.1),u(-1.3,1.3))


def stone(x, y, w, h, tilt, pal, detail=1):
    a = radians(tilt)
    def p(dx,dy):
        return (x+dx*w*cos(a)-dy*h*sin(a), y+dx*w*sin(a)+dy*h*cos(a))
    # Flat broken slab, rather than a round stone. Only the crest catches sun.
    A = p(-.51, u(-.24,.08))
    B = p(u(-.43,-.17), u(-.51,-.34))
    C = p(u(-.10,.24), -.5)
    D = p(u(.32,.49), u(-.42,-.11))
    E = p(.51, u(.08,.33))
    F = p(u(.11,.42), u(.36,.51))
    G = p(u(-.39,-.13), .45)
    I = p(-.47, u(.11,.39))
    J = p(u(-.28,.12), u(-.26,-.08))
    K = p(u(-.29,.04), u(.08,.31))
    M = p(u(.09,.22), u(-.21,.13))
    big = w+h > 180 and detail
    steps = 3 if big else 1
    def edge(a,b):
        return chipped([a,b],.12,steps)
    lt, rt = edge(A,B) + edge(B,C)[1:], edge(C,D)
    rest = edge(D,E) + edge(E,F)[1:] + edge(F,G)[1:] + edge(G,I)[1:] + edge(I,A)[1:]
    poly(lt + rt + rest, pal[6])
    if big:
        # Shared edges keep the split in register under both blocks.
        AJ, JC, JK, JM = edge(A,J), edge(J,C), edge(J,K), edge(J,M)
        MD, MF, KG = edge(M,D), edge(M,F), edge(K,G)
        plate(lt + JC[::-1] + AJ[::-1], pal, pick([1,1,2]), tilt+151, detail)
        plate(rt + MD[::-1] + JM[::-1] + JC, pal, pick([2,3,3]), tilt+39, detail)
        plate(AJ + JK + KG + rest[3*2**steps:], pal, pick([3,4,4]), tilt+u(103,124), detail)
        plate(JM + MF + rest[2*2**steps:3*2**steps+1] + KG[::-1] + JK[::-1], pal,
              pick([4,5,5,6]), tilt+u(98,124), detail)
        plate(MD + rest[:2*2**steps+1] + MF[::-1], pal, pick([5,5,6]), tilt+u(45,70), detail)
        ridge(JK+KG, pal[6], max(1,round(w/156)), .6)
        ridge(AJ, pal[pick([0,1,2])], 2, .6)
        ridge(MD, pal[3], 1, .56)
        ridge(lt, pal[0], max(2,round(w/129)))
        ridge(rt, pal[1], 2, .55)
    else:
        poly(lt+[J], pal[pick([1,1,2])])
        poly(rt+[M,J], pal[pick([2,3])])
        poly([A,J,K,G,I], pal[pick([3,4,4,5])])
        poly([J,M,F,G,K], pal[pick([4,5,6])])
        if w > 9:
            line(lt, pal[0], max(1, round(w/45)))
            cut(J,G,pal[6],2)


def pebble(x,y,size,inks,angle=None):
    if angle is None:
        angle = u(-36,36)
    stone(x,y,size,u(.36,.98)*size,angle,pick(inks),0)


def sky():
    # Bokashi brushed up from the asteroid's sunlit edge.
    global img, pen
    v = Y + X*.047 + noise(152,29)*4 + noise(317,7)*2
    base = tint(colour('#151330'), '#492356', (v/578)**2)
    base = tint(base, '#874268', np.exp(-((v-592)/208)**2) * .77)
    base = tint(base, '#e77b55', np.exp(-((v-694)/127)**2) * .85)
    img = Image.fromarray(np.clip(base,0,255).astype('uint8')).convert('RGBA')
    pen = ImageDraw.Draw(img)
    for k in range(520):
        x, y = u(-10,W+10), u(0,610)
        s = .2 + r.random()**2 * 1.77
        dot(x,y,s,pick([PAPER, PALE, '#bc929e', '#c87b78', '#ac9cc5']))
    for x,y,z in [(121,223,12), (186,99,6), (1089,290,5), (881,118,6),
                  (1299,201,13), (1136,341,5), (627,552,6), (1394,62,5), (61,331,4)]:
        cut((x,y-z),(x,y+z),PAPER,z*.3)
        cut((x-z*.8,y),(x+z*.8,y),PAPER,z*.3)
        dot(x,y,1.85,PAPER)


def horizon():
    crest = [(-20,417), (72,559), (230,588), (373,596), (526,628), (575,617), (671,573),
             (806,623), (974,549), (1044,565), (1145,479), (1213,446), (1427,332), (1462,313)]
    path = chipped(crest,.145,4)
    poly(path + [(1470,950), (-30,950)], FAR[3])
    for k in range(140):
        i = ri(0,len(path)-2)
        x,y = path[i]
        pebble(x,y,u(9,51),[FAR])
    for x,y,w,h,a in [(177,663,236,221,21),(394,681,225,141,15),(621,681,185,119,23),
                      (1007,615,177,154,-23), (1091,592,167,192,-4), (1182,525,190,223,20)]:
        stone(x,y,w,h,a,FAR,.45)
    # The field of chips and loose talus behind the sample cup.
    poly([(-10,607), (1480,597), (1470,930), (-20,920)], ORE[2])
    for k in range(500):
        x, y = u(0,W), u(586,788)
        cut((x,y), (x+u(4,110),y+u(-21,13)),pick([SUN[1],ORE[3],ORE[4],SUN[2]]),u(2,17))
    for k in range(825):
        x, y = u(-40,W+15), u(596,766)
        s = 3 + r.random()**4*62
        pebble(x, y, s, [FAR,SUN,ORE,SHADE])
    for x,y,w,h,a,pal in [(-41,601,261,362,-28,ORE),(162,698,301,235,23,ORE),
                            (380,690,247,175,-17,SHADE),(594,678,168,115,21,SUN),
                            (1131,638,168,176,27,SUN),(1284,524,288,400,24,ORE),
                            (1441,454,342,401,13,SUN),(1361,625,451,253,-21,SHADE)]:
        stone(x,y,w,h,a,pal)
    for k in range(170):
        x,y = u(50,1390),u(645,745)
        pebble(x,y,u(12,67),[ORE,SHADE,SUN])


def dust():
    # Dust billows and ballistic chips are left in place at contact level. Keep
    # a clean gap in the middle for the moving piston and collection chamber.
    for k in range(460):
        x = u(403,1234)
        z = abs(x-843)/440
        y = u(626,745) + z*z*58
        s = u(6,38)*(1-z*.42)
        dot(x,y,s,pick(['#d76e3a','#ea893e','#dc7640', '#f59442']))
    for k in range(470):
        x = u(401,1215)
        z = abs(x-843)/440
        y = u(668,758)+z*28
        s = u(5,39)
        dot(x,y,s,pick(['#ffb442','#ffc350','#e8893f','#e8893f','#ffae49']))
    for sign in (-1,1):
        for k in range(135):
            x = 843 + sign*u(22,65)
            y = u(709,751)
            length = u(71,375)
            h = u(.45,1.08)*(276-length*.34) * (1.07 if sign > 0 else .91)
            if k<38:
                h *= u(.46,.72)
            col = pick([SUN[1],HONEY, SUN[2], GOLD, PAPER, SUN[0], PAPER])
            t = np.linspace(0,u(.45,1.04),28)
            xx, yy = x+sign*length*t, y-h*(2*t-t*t)
            w = u(.43,4.3)
            for j in range(26):
                if r.random() < .91-t[j]*.55:
                    line([(xx[j],yy[j]),(xx[j+1],yy[j+1])],col,max(1,w*(1-t[j])))
            for j in range(5):
                b = u(t[-1]-.22,t[-1]+.16)
                dx = x+sign*length*b+u(-11,11)
                dy = y-h*(2*b-b*b)+u(-16,16)
                dot(dx,dy,u(.3,2.3),col)
        for j in range(138):
            x = u(71,389)
            y = u(450,693)+x*.18
            s = 2 + r.random()**4*20
            if y < 564:
                s *= .72
            if j % 3:
                pebble(843+x*sign,y,s,[ORE,SUN,SHADE],u(-80,80))
            else:
                cut((843+x*sign,y),(843+(x+s*.8)*sign,y-s),pick([PAPER,HONEY,GOLD]),s)
    # A few pebbles in the denser centre only visible as the arm lifts away.
    for _ in range(540):
        x, y = u(604,1076),u(640,731)
        y += abs(x-843)*.13
        dot(x,y,u(.4,2.6),pick([PAPER, SUN[0], SUN[2], SUN[1], SUN[1]]))
    for _ in range(43):
        x, y = u(780,901),u(666,734)
        pebble(x,y,u(3,13),[ORE, SUN, SUN])


def background():
    block('bg')
    sky()
    horizon()
    dust()
    print_block('bg')


def foreground():
    block('fg')
    # The level portion runs across the complete width of the cup, y = 724.
    lip = chipped([(-8,548),(236,668),(396,640),(537,703),(676,702),(749,725)],.115,4)
    lip += [(760,724), (810,726), (843,724), (883,725), (921,724)]
    lip += chipped([(933,723),(1065,683),(1186,666),(1403,557),(1450,569)],.135,4)
    poly(lip + [(1450,928),(-10,928)], ORE[4])
    ridge(lip, PAPER, 3)
    for k in range(1350):
        x, y = u(-30,1470), u(730,924)
        s = 4 + 64*r.random()**4
        if abs(x-843)<112 and y<764:
            s = min(s, 3+1.12*(y-724))
        pebble(x,y,s,[SUN, ORE, ORE, SHADE, SHADE])
    for k in range(120):
        x = u(662,1005)
        y = 734 + u(0,30)
        s = u(2,18)
        pebble(x,y,s,[SUN,SUN,ORE])
    for x,y,w,h,a,pal in [(19,698,366,405,-12,SHADE),(181,766,352,254,26,ORE),
                           (390,759,271,215,-15,SUN),(581,817,202,196,32,ORE),
                           (1091,781,245,182,9,SUN),(1355,708,399,324,17,ORE),
                           (1323,894,548,272,-9,DARK),(152,882,464,303,-15,DARK),
                           (381,954,328,242,29,SHADE),(620,981,297,275,25,DARK),
                           (989,925,288,227,-13,SHADE),(790,895,178,157,27,ORE)]:
        stone(x,y,w,h,a,pal,1.32)
    for j in range(200):
        x,y = u(100,1372),u(736,916)
        if abs(x-843) < 284 or j%6 == 0:
            pebble(x,y,u(5,41),[ORE,SHADE,DARK])
    for k in range(740):
        x = u(438,1217)
        y = u(713,845) + .12*abs(x-843)
        if abs(x-843) < 89 and y < 725:
            continue
        dot(x,y,u(.3,1.95),pick([PAPER,SUN[0],SUN[1],SUN[2],SHADE[5]]))
    print_block('fg')


if __name__ == '__main__':
    background()
    probe()
    foreground()
