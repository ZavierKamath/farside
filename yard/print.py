"""Launch plain, hand-cut sprites and terrain. Run from this directory with Pillow, numpy and scipy."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy.ndimage import map_coordinates
import random, math
random.seed(88)
rng=np.random.default_rng(256)
U=random.uniform; pick=random.choice
art=Path('../chapters')
ink='#071f3d'; blue='#155078'; sky='#408ca4'; mint='#95c8cb'; paper='#fff0ce'; gold='#ffba30'; vermilion='#eb4826'; rust='#af2923'
def block(im):
    global d
    d=ImageDraw.Draw(im)
def poly(pts,c,b=None,w=3):d.polygon(pts,fill=c,outline=b,width=w)
def dot(x,y,w,h,c,b=None,s=3):d.ellipse((x-w,y-h,x+w,y+h),fill=c,outline=b,width=s)
def stroke(pts,c,w=3):d.line(pts,fill=c,width=w,joint='curve')
def noise(w,h,sx,sy):
    return np.array(Image.fromarray(rng.standard_normal((int(h/sy)+1,int(w/sx)+1),dtype='f')).resize((w,h),Image.Resampling.BICUBIC))
def cut(im,name,power=1):
    a=np.array(im,dtype='f');w,h=im.size; yy,xx=np.mgrid[0:h,0:w].astype('f')
    x=xx+power*(.35*noise(w,h,2,2)+.49*noise(w,h,8,9));y=yy+power*(.34*noise(w,h,1,1)+.41*noise(w,h,10,5))
    for i in range(a.shape[2]): a[:,:,i]=map_coordinates(a[:,:,i],[y,x],order=1,mode='nearest')
    a[:,:,:3]+=(noise(w,h,1,1)*7+noise(w,h,3,3)*3+noise(w,h,15,1)*3+noise(w,h,34,30)*2)[:,:,None]
    Image.fromarray(a.clip(0,255).astype('uint8')).save(name+'.webp',quality=88,method=6)
# The mare. Low horizontal ink cuts keep the driving surface legible at panel size.
w,h=1440,820
im=Image.open(art/'moon/sky.webp').convert('RGB').crop((0,0,w,h));im.paste(Image.open(art/'moon/sky.webp').resize((w,540)),(0,0))
earth=Image.open(art/'moon/earth.webp').resize((214,214));im.paste(earth,(989,16),earth)
terrain=Image.open(art/'moon/terrain.webp');im.paste(terrain,(0,-203),terrain)
block(im)
for y in range(305,h):
    t=(y-305)/515
    c=tuple(int((1-t)*p+t*q) for p,q in zip((219,227,206),(94,151,166)))
    stroke([(0,y),(w,y)],c,1)
for i in range(4900):
    x=U(-35,w+80); y=U(277,h+20); s=(y-230)/600; a=U(8,140);k=U(-2,3);j=U(.6,1.6+s*4)
    c=pick(['#a5c9c6','#b9d6cd','#d5e4d3','#b6d6ce','#c5dcd2','#edf0d6','#dde9d4','#f3eed4'] if y<459 else ['#98bfbe','#a6cbc4','#90baba','#91babb','#b6cfc4','#6fa3b3','#d0e0d1','#c0d9c9'])
    poly([(x,y),(x-a*.61,y+k-j*.6),(x-a,y+k),(x-a*.43,y+j)],c)
for i in range(1850):
    x,y=U(0,w),U(282,820);s=(y/820)**2;v=U(1,7)*s
    poly([(x,y),(x-v*2,y+v*.27),(x-v*.6,y-v*.49)],pick([blue,sky,sky,mint,paper]))
for x,y,r in [(44,321,155),(496,293,74),(847,306,117),(1420,327,117),(-3,754,126),(1360,824,212),(735,844,173)]:
    for a,b,c in [(1,.24,paper),(.98,.19,sky),(.93,.172,blue),(.89,.157,ink),(.66,.111,sky)]:dot(x,y,r*a,b*r,c)
    for j in range(153):
        f=U(0,math.tau);z=math.sin(f);q=math.cos(f);k=U(.72,.99)
        stroke([(x+r*q*k,y+r*z*k*.22),(x+r*q*1.08,y+r*z*.26)],pick([mint,paper,sky,blue] if q<0 else [sky,blue,ink]),int(U(1,4)))
for i in range(120):
    x=U(0,w);y=pick([U(274,321),U(772,820)]);r=U(2,17)*(y/820)**.62
    poly([(x-r*3,y+1),(x+r,y),(x+.3*r,y-r*.76),(x-r*.8,y-r*.5)],ink)
    poly([(x+r,y),(x+r*.28,y-r*.84),(x-r*.48,y-r*.65),(x,y-r*.22)],paper)
cut(im,'plain')
# Landing stage and service gantry. World origin is (0, 178).
im=Image.new('RGBA',(447,526));block(im)
poly([(0,408),(199,345),(350,386),(72,466),(0,460)],blue)
for y,c,r in [(390,ink,165),(377,blue,165),(369,mint,162),(366,ink,153),(364,sky,146),(365,blue,123),(364,ink,107)]:dot(207,y,r,r*.21,c)
for i in range(17):
    a=math.pi*(i/16);x=207+159*math.cos(a);y=373+34*math.sin(a)
    stroke([(x,y),(x,y+17)],gold if i%3==0 else ink,5)
for x in [86,131]:stroke([(x,82),(x,357)],ink,13);stroke([(x+2,81),(x+2,357)],sky,5)
for y in range(89,335,36):
    stroke([(86,y),(131,y+36),(86,y+36),(131,y)],ink,6)
    stroke([(82,y),(135,y)],mint,3)
for y in [101,244,319]:
    poly([(71,y-8),(178,y-8),(178,y+4),(76,y+4)],ink);stroke([(71,y-6),(178,y-6)],gold,5)
stroke([(100,85),(100,39)],ink,5);dot(100,37,7,7,vermilion,ink,2)
for y,x in [(382,334),(430,258),(459,148)]:
    dot(x,y,42,13,ink);dot(x,y-14,39,13,sky);poly([(x-39,y-15),(x+39,y-15),(x+39,y),(x-39,y)],blue)
    dot(x,y-20,39,12,paper,ink);dot(x,y-20,30,8,ink);stroke([(x+10,y-6),(x+10,y+6)],gold,6)
cut(im,'pad',.76)
# One reusable cargo ferry. Six portholes are filled by the simulation.
im=Image.new('RGBA',(194,356));block(im)
for x in [72,122]:
    poly([(x-15,295),(x+15,295),(x+25,342),(x-25,342)],ink)
    stroke([(x-19,330),(x+19,330)],vermilion,6)
for s in [-1,1]:
    def wing(pts,c,b=None):poly([(97+s*x,y) for x,y in pts],c,b,5)
    wing([(30,189),(83,256),(91,334),(39,299)],vermilion,ink)
    wing([(40,228),(74,266),(80,310),(68,289)],gold)
poly([(96,6),(128,48),(142,94),(146,248),(132,312),(60,312),(47,248),(50,94),(66,48)],paper,ink,6)
poly([(127,56),(137,97),(141,247),(128,306),(111,306),(119,96)],mint)
poly([(96,6),(128,48),(141,94),(53,94),(66,48)],vermilion,ink,5)
poly([(97,16),(111,48),(121,88),(138,88),(125,47)],rust)
stroke([(68,77),(78,48),(94,21)],gold,6)
for y,c,b in [(102,gold,10),(245,ink,7),(259,vermilion,18),(286,blue,7)]:stroke([(52,y),(140,y)],c,b)
for s,c in [(26,ink),(20,gold),(16,blue),(12,ink)]:dot(96,142,s,s,c)
dot(100,137,5,5,paper)
for x in [76,116]:
    for y in [184,205,226]:dot(x,y,13,8,ink)
for x in [45,146]:stroke([(x,265),(x,336)],ink,6);stroke([(x-11,336),(x+11,336)],ink,7)
cut(im,'rocket',.65)
# Blue ice grows in small fans at the mouths of the vents.
im=Image.new('RGBA',(122,103));block(im)
for x,y,r,z in [(30,90,13,-22),(84,89,16,24),(50,90,22,-8),(76,91,15,3),(42,96,11,-29),(60,96,14,16)]:
    h=r*3.7
    poly([(x-r,y),(x+z-r,y-h*.72),(x+z,y-h),(x+z+r,y-h*.77),(x+r,y)],'#05cedb',ink,4)
    poly([(x-r*.76,y),(x+z-r*.79,y-h*.7),(x+z+2,y-h*.9),(x-3,y)],'#1175ac')
    poly([(x+z+1,y-h*.93),(x+z+r*.8,y-h*.76),(x+4,y-8)],'#d1fff5')
    stroke([(x+z-r*.69,y-h*.69),(x+z,y-h*.87)],paper,3)
cut(im,'ice',.49)
rover=Image.open(art/'dust/rover.webp');rover.thumbnail((222,161));rover.save('rover.webp',quality=94)
