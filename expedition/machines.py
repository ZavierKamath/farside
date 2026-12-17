"""The hardware, printed separately so it can move against either plate."""
from pathlib import Path
from random import seed, uniform as u, choice
from math import pi, sin, cos
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates

root=Path(__file__).resolve().parent
seed(537)
rng=np.random.default_rng(161)
black,ink,blue,slate,sky,sea='#051128','#071c37','#143659','#286280','#66a0af','#9ec9c5'
ivory,white,ochre,gold,red,rust='#ffe4aa','#fff8d9','#ee841f','#ffbf29','#f4441b','#942322'


def begin(w,h):
    global image,d
    image=Image.new('RGBA',(w,h));d=ImageDraw.Draw(image)


def cut(name):
    w,h=image.size
    def noise(x,y):
        a=rng.standard_normal((int(h/y)+1,int(w/x)+1), dtype='f')
        return np.asarray(Image.fromarray(a).resize(image.size,Image.Resampling.BICUBIC))
    a=np.asarray(image,dtype='f').copy()
    y,x=np.mgrid[:h,:w].astype('f')
    xy=(y+.3*noise(1,1)+.41*noise(6,6), x+.31*noise(2,2)+.29*noise(7,8))
    for i in range(4): a[...,i]=map_coordinates(a[...,i],xy,order=1,mode='nearest')
    a[...,:3]+=(noise(1,1)*11+noise(3,3)*4+noise(12,2)*3.8)[...,None]
    Image.fromarray(a.clip(0,255).astype('uint8')).save(root/(name+'.webp'),quality=95,method=6)


def line(p,c,w=2):d.line(p,fill=c,width=w,joint='curve')
def poly(p,c,b=None,w=3):d.polygon(p,fill=c,outline=b,width=w)
def box(l,t,r,b,c,o=None,w=3):d.rectangle((l,t,r,b),fill=c,outline=o,width=w)
def disc(x,y,w,h,c,o=None,s=3):d.ellipse((x-w,y-h,x+w,y+h),fill=c,outline=o,width=s)


def lamp(x,y):
    for s,c in [(8,ink),(6,red),(3,white)]: disc(x,y,s,s,c)


def dish(x,y,r):
    for w,c in [(16,ink),(8,sea)]:line([(x-30,y+65),(x,y),(x+48,y-63)],c,w)
    for dx in [-48,48]:line([(x+dx,y+dx*.82),(x+44,y-54)],ink,3)
    p=[(x+r*cos(t)*.78-r*sin(t)*.4,y+r*cos(t)*.63+r*sin(t)*.6) for t in np.linspace(0,pi,65)]
    poly(p,ivory,ink,5)
    for t in [5,15,26,40,52]:line([p[t],(x+9,y-3)],slate,3)
    line([p[0],p[-1]],ink,7);line([(a,b-3) for a,b in [p[0],p[-1]]],white,4)
    lamp(x+45,y-59)


def base():
    begin(550,512)
    for y,r,c in [(394,214,black),(377,208,blue),(360,208,sky),(354,206,ink),(354,187,slate),(354,145,ink),(350,125,black)]:
        disc(267,y,r,r*.219,c)
    for t in np.linspace(0,pi,29):
        x,y=267+205*cos(t),363+46*sin(t)
        line([(x,y),(x,y+17)],gold if round(t*9)%3==0 else black,6)
    # Truss, cage, transfer arm, and the fine aerials above them.
    for x,y in [(155,17),(130,69)]:
        line([(x,y),(x,224)],ink,6);line([(x+2,y),(x+2,152)],sky,2)
        lamp(x,y)
    for x in [130,154,184]:
        box(x-7,98,x+6,341,blue,ink);line([(x+5,100),(x+5,340)],ivory,3)
    for y in range(105,300,41):
        line([(130,y),(184,y+41),(130,y+41),(184,y)],ink,8)
        line([(130,y+2),(184,y+43),(130,y+43)],sky,2)
    for y,x in [(97,219),(201,213),(282,231)]:
        box(112,y-6,x,y+11,slate,black);box(112,y-7,x,y-2,ivory)
        for i in range(118,int(x)-6,14):line([(i,y+2),(i+6,y+8)],ink,4)
        for i in range(113,int(x)-1,22):line([(i,y-26),(i,y-7)],ink,3)
        line([(112,y-23),(x-3,y-23)],gold,3)
    # Habitat, observation windows, fuel pipes, return ramp.
    for p in [[(147,411),(165,455),(248,467),(298,420),(378,402)],[(20,425),(90,456),(206,460)]]:
        for w,c in [(21,black),(12,slate),(4,sea)]:line(p,c,w)
    for a in (0,28,58):
        disc(67+a,373,64,66,blue,black,5)
        disc(67+a,370,59,61,ivory)
        disc(67+a-6,375,54,57,slate)
        box(9+a,377,120+a,414,blue,ink)
    disc(128,380,65,65,sea,black,6);disc(128,380,54,56,white,ink,3)
    box(66,371,189,410,red,ink);box(100,361,159,430,slate,black,4);box(107,366,152,427,ink)
    box(114,373,145,391,gold,black);line([(116,375),(142,375)],white,4)
    for x in [27,48,74,168]:box(x,382,x+13,393,gold,ink,2)
    dish(80,288,66)
    for j in range(2):
        x=302+86*j; y=412-19*j
        disc(x,y+13,52,20,black);box(x-47,y-39,x+46,y+11,blue,ink)
        disc(x,y-37,48,16,sea,ink);disc(x,y-37,37,11,ink)
        for a in [-24,-12,0]:line([(x+a,y-15),(x+a,y+3)],gold,5)
    poly([(362,420),(426,407),(540,455),(439,473)],slate,ink,5)
    for i in range(6):line([(374+i*13,421+i*8),(426+i*19,411+i*8)],ink,4)
    line([(363,416),(432,466)],gold,5);line([(429,406),(537,452)],ivory,6)
    cut('station')


def rocket():
    begin(252,464)
    for x in [99,153]:
        poly([(x-14,367),(x+14,367),(x+29,430),(x-29,430)],slate,black,6)
        box(x-28,410,x+28,423,red,ink,3)
    for sign in [-1,1]:
        def fin(p,c,b=None):poly([(126+x*sign,y) for x,y in p],c,b,6)
        fin([(49,231),(106,323),(117,434),(46,375)],red,black)
        fin([(58,252),(99,324),(109,411),(87,372)],rust)
        fin([(69,285),(101,329),(105,377),(99,345)],gold)
        x=126+sign*107
        box(x-6,413,x+6,444,ink);box(x-15,439,x+15,447,black)
    p=[(126,7),(146,31),(169,74),(183,121),(189,190),(188,298),(170,390),(82,390),(64,298),(63,190),(69,121),(83,74),(105,31)]
    poly(p,ivory,black,7)
    poly([(92,99),(80,210),(85,317),(97,382),(164,382),(180,295),(182,200),(167,92)],white)
    poly([(126,26),(161,102),(165,221),(160,317),(148,382),(167,382),(183,297),(182,143),(167,85)],sky)
    for y in [127,220,307]:line([(68,y),(119,y+4),(184,y)],slate,2)
    poly(p[:4]+[(143,119),(92,119)]+p[-3:],red,black,6)
    poly([(127,19),(148,67),(158,116),(178,116),(163,71)],rust)
    line([(84,103),(98,64),(119,30)],gold,8)
    for y,col,w in [(127,gold,9),(313,ink,8),(334,red,31),(365,ink,8)]:
        k=max(0,(y-291)*.18);line([(70+k,y),(132,y+4),(182-k,y)],col,w)
    for r,c in [(43,ink),(37,gold),(31,black),(24,blue),(17,ink)]:disc(124,180,r,r,c)
    disc(116,170,7,7,white);disc(131,172,3,3,white)
    for y in (242,266,290):
        box(100,y-9,147,y+9,ink);box(104,y-5,143,y+4,blue)
        for x in [82,164]:disc(x,y,2,2,slate)
    cut('ship')


def lander():
    begin(480,440)
    for s in [-1,1]:
        x=240+s*92;foot=240+s*177
        for w,c in [(21,black),(10,ivory)]:line([(x,213),(foot,380),(x,297)],c,w)
        line([(x,225),(foot,349)],gold,8)
        box(foot-34,375,foot+32,390,ink,black);box(foot-32,375,foot+27,378,red)
        line([(x,240),(x+s*95,180)],black,12)
        for a in range(2):
            xx=240+s*(93+70*a)
            def panel(p,c,b=None):poly([(xx+s*t,y-t*.13-a*9) for t,y in p],c,b,4)
            panel([(0,175),(68,175),(68,207),(0,207)],blue,black)
            for i in range(5):panel([(3+13*i,177),(13+13*i,177),(13+13*i,202),(3+13*i,202)],slate)
            line([(xx,170-9*a),(xx+68*s,161-9*a)],white,4)
    for x in (190,275):poly([(x-14,310),(x+14,310),(x+30,363),(x-30,363)],slate,ink,6)
    line([(196,117),(196,35)],black,5);lamp(196,35);dish(264,91,90)
    poly([(110,227),(170,123),(290,123),(365,226),(343,318),(136,318)],gold,black,7)
    poly([(119,222),(174,131),(285,131),(332,223)],white)
    poly([(274,130),(302,220),(354,220),(286,130)],sky)
    box(114,221,354,249,red,black,4)
    for x in [182,235,288]:
        for r,c in [(23,black),(18,slate),(13,ink)]:disc(x,182,r,r,c)
        disc(x-4,176,4,4,white)
    box(181,251,295,328,slate,ink,6);box(190,257,286,319,ink)
    for i in range(9):box(201+9*i,270,205+9*i,291,sea)
    cut('lander')


def deposits():
    begin(204,131)
    for x,y,r in [(62,108,54),(119,100,68),(83,114,37),(162,118,29),(31,122,23)]:
        def rock(p,c,b=None):poly([(x+r*t,y+r*z) for t,z in p],c,b,5)
        rock([(-1,0),(-.77,-.69),(-.28,-1.2),(.45,-1.28),(.96,-.46),(.89,.16),(-.16,.22)],'#9b9394',ink)
        rock([(-.87,-.05),(-.66,-.67),(-.09,-.58),(.23,-.22),(.8,.08),(-.09,.13)],'#43445d')
        rock([(-.63,-.7),(-.2,-1.13),(.39,-1.18),(.08,-.86)],'#dad1bb')
        rock([(.38,-1.19),(.82,-.42),(.82,-.13),(.59,-.33)],ivory)
        for i in range(16):
            xx=x+u(-.53,.51)*r;yy=y-u(.15,.77)*r
            line([(xx,yy),(xx+u(1,4),yy-2)],choice([slate,'#6d6271',ivory]),1)
    cut('rock')
    begin(215,178)
    for x,y,w,h,tilt in [(75,148,28,104,-57),(134,154,31,122,44),(105,154,33,148,-21),(114,161,23,108,18),(78,160,19,87,-31),(136,163,14,61,39),(57,164,14,58,-35)]:
        def crystal(p,c,b=None,s=4):poly([(x+t*w+z*tilt,y-z*h) for t,z in p],c,b,s)
        crystal([(-1,0),(-1,.76),(0,1),(1,.82),(1,0)],'#12cede',ink)
        crystal([(-.86,.03),(-.88,.76),(.23,.65),(.11,.02)],'#1275ad')
        crystal([(-.8,.76),(0,.95),(.83,.81),(.19,.66)],'#bafff5')
        crystal([(.21,.66),(.87,.81),(.38,.14)],white)
        crystal([(-.69,.76),(.0,.96),(.82,.81),(.12,.81)],white)
        crystal([(.04,.46),(-.4,.11),(.12,.18)],'#0de2ec')
    cut('ice')


if __name__=='__main__':
    base();rocket();lander();deposits()
