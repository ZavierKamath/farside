import numpy as np, random,math
from scipy.ndimage import gaussian_filter as blur,map_coordinates
from PIL import Image,ImageDraw, ImageFont
from random import uniform as U,choice,randint
random.seed(345);rng=np.random.default_rng(126)
W,H=1440,900
Y,X=np.mgrid[:H,:W].astype('f')
def norm(lx,ly=None):
 ly=ly or lx
 if lx==1 and ly==1:return rng.standard_normal((H,W),dtype='f')
 return np.array(Image.fromarray(rng.standard_normal((round(H/ly)+1,round(W/lx)+1),dtype='f')).resize((W,H),Image.Resampling.BICUBIC))
def fbm(p=.58,f=1):return sum(norm(f*2**k)*p**(8-k) for k in range(9))
def rgb(v):return np.array([int(v[k:k+2],16) for k in (0,2,4)],dtype='f')
def col(a):return a[:,:,None]
def mix(a,b,t):return a+(b-a)*col(np.clip(t,0,1))
def save(a,n):
 I=Image.fromarray(np.clip(a,0,255).astype('uint8'));I.save(n+'.png');I.resize((720,450),Image.Resampling.LANCZOS).save(n+'s.png')
def warp(a,dx,dy):
 if a.ndim==3:return np.stack([warp(x,dx,dy) for x in a.transpose(2,0,1)],axis=2)
 return map_coordinates(a,[Y+dy,X+dx],order=1,mode='reflect')
def spline(pts,n=40):
 from scipy.interpolate import CubicSpline
 return CubicSpline(np.arange(len(pts)),pts)(np.linspace(0,len(pts)-1,n))
