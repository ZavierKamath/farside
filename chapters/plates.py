"""Separate the original studio prints into the moving plates used by the replay."""
from pathlib import Path
import os, sys
root = Path(__file__).resolve().parent
os.chdir(root.parent / 'studio-a/source')
out = root/'art'
out.mkdir(exist_ok=True)
def load(name): return Path(name+'.py').read_text()
def write(im, name, q=89):
    im.save(out/(name+'.webp'), quality=q, method=6, lossless=(q==100))

def ice():
    # Keep the brushwork from the full plate, even the random seed of the cliffs.
    script = load('ice').split('# inked, swept')[0]
    script = script.replace('# clouds of powder',"ground=I.copy(); I=Image.new('RGBA',I.size); p=ImageDraw.Draw(I)\n# clouds of powder")
    scope = {}
    exec(script,scope)
    craft = load('ice').split('ox,oy=')[1].split('# dark foreground')[0]
    exec("spray=I; I=Image.new('RGBA',I.size);p=ImageDraw.Draw(I)\nox,oy="+craft,scope)
    exec("craft=I; I=Image.new('RGBA',I.size);p=ImageDraw.Draw(I)\n"+load('ice').split('# dark foreground with white fissures\n')[1].split('a=np.array(I')[0],scope)
    exec('''
def plate(im):
 a=np.array(im,dtype='f');a=warp(a,fbm(.88)*.51,fbm(.88)*.43);a[:,:,0]=np.roll(a[:,:,0],1,axis=1)
 a[:,:,:3]+=col(norm(1)*8+norm(3)*3.4+norm(51,2)*2.7+norm(39)*3.26)
 return Image.fromarray(np.clip(a,0,255).astype('uint8'))
''',scope)
    for key in ['craft','ground','spray','I']:
        img=scope['plate'](scope[key])
        if key=='craft': img=img.crop((380,185,690,490))
        write(img,'front' if key=='I' else key)

def glass():
    scope={}
    exec(load('contact').split('# twelve time')[0]+"\na+=col(norm(1)*7.5+norm(2)*3+norm(26)*1.7+np.maximum(norm(1)-3.05,0)*125)",scope)
    write(scope['Image'].fromarray(scope['np'].clip(scope['a'],0,255).astype('uint8')),'eclipse',90)
    # Preserve the double-stroke pencil annotation on its own layer.
    exec('x0,y0=1060,411\n'+load('contact').split('# marker on emulsion, traced numerals\n')[1].split('a=mix(a,rgb(\'ffda78\'')[0],scope)
    note=scope['Image'].new('RGBA',(1440,900),'#ffda78'); note.putalpha(scope['Image'].fromarray(scope['np'].clip(scope['ma']*255,0,255).astype('uint8')))
    write(note.crop((960,200,1400,500)),'note')

def wind():
    # Reconstruct pixels hidden behind the old route, matching the dither phase.
    from PIL import Image
    import numpy as np
    a=np.array(Image.open('../../studio-o/3.png').convert('RGB'))[::4,::4,:].copy()
    balloon=Image.fromarray(a[98:123,261:276]).convert('RGBA')
    m=np.array(balloon);m[:,:,3]=np.where(m[:,:,2].astype(int)>m[:,:,1].astype(int)-1,255,0)
    # Restore the tiny red burner on the gondola.
    m[23,7,3]=255
    write(Image.fromarray(m),'balloon',100)
    y,x=np.mgrid[:225,:360];flag=(a[:,:,2]>195)&(y<125)
    for i,j in [(18,42),(120,33),(214,74),(268,110)]:
        flag|=(abs(x-i)<(7 if i==268 else 4))&(abs(y-j)<(13 if i==268 else 4))
    for j,i in zip(*np.where(flag)):
        for dx,dy in [(4,0),(-4,0),(0,4),(0,-4),(8,0),(-8,0),(12,0),(-12,0),(16,0)]:
            if 0<=i+dx<360 and 0<=j+dy<225 and not flag[j+dy,i+dx]:
                a[j,i]=a[j+dy,i+dx];break
    write(Image.fromarray(a),'haze',100)

def tapestry():
    from PIL import Image
    import numpy as np
    code=load('loom'); scope={}
    finish=code[code.index('idx=np.array(I)'):].split(';save(')[0]
    exec(code.split('# seven working')[0],scope)
    exec('back=I.copy()\n'+code[code.index('units='):code.index('idx=np.array(I)')],scope)
    exec(finish,scope)
    write(Image.fromarray(np.clip(scope['a'],0,255).astype('uint8')),'sails',91)
    # Cloth emblem for the returned image: dense rows of ocean and ice in curving backstitch.
    exec('''
I=Image.new('I',(W,H));p=ImageDraw.Draw(I)
colors=['211629','fff0c0','ffae31','cf5426','fe7952','b5dbef','263769','282743','1482ae','69e8d6','135790','2561cf','d7f8ee','122c56','433051','b78d55']
cx,cy=720,450
for i in range(174):
 x,y=randint(0,W),randint(0,H);dot(x,y,U(1,4),choice([15,11,8,7,7,1]))
for x,y,r in [(143,148,23),(277,445,36),(1191,286,36),(1245,720,25),(241,760,19),(988,77,18),(111,513,12),(1317,349,14),(430,92,19)]:star(x,y,r,choice([1,2,4]))
def edge(t,r):return (cx+cos(t)*r,cy+sin(t)*r)
for r,c in [(356,7),(344,10),(337,9),(330,1),(325,8),(317,10)]:dot(cx,cy,r,c,.88)
for t in np.arange(0,tau,.055):stitch([edge(t,353),edge(t+.019,369)],choice([8,10,9,10]),5)
for j in range(55):
 y=-311+j*11.5; span=sqrt(max(0,315**2-y**2));xs=np.linspace(-span,span,97)
 ys=y+(1-(xs/span)**2)*(18*sin(j/6)-31+13*np.sin(xs/57+j/9))
 cloud=1.7*np.sin(xs/55-j*.33)+1.22*np.cos(xs/31+j*.44)+np.sin(xs/76+j*.924)+.42*np.sin(xs*.29+j*.78)
 for n in range(0,96,2):
  z=cloud[n]+max(0,(abs(y)-237)/20);sun=(xs[n]*.88+y*.46)/315
  c=1 if z>4 else 12 if z>3 else 9 if z>2.27 else 8 if z>1.32 else 11 if z>-.72 else 10
  if sun>.38:c={1:5,12:8,9:10,8:10,11:6,10:13}[c]
  stitch(list(zip(cx+xs[n:n+3],cy+ys[n:n+3])),c,13)
for x,y,z in [(619,318,65),(797,550,39),(877,248,51),(533,537,44)]:
 for k,c in [(0,9),(8,12)]:
  stitch([(x+t*z*.047*cos(t)+k,y+.56*t*z*.047*sin(t)) for t in np.arange(.2,22,.19)],c,6)
for t in np.arange(0,tau,.043):stitch([edge(t,325),edge(t+.027,338)],1,4)
'''+finish,scope)
    write(Image.fromarray(np.clip(scope['a'],0,255).astype('uint8')),'ocean',91)

for fn in [ice,glass,wind,tapestry]:
    if len(sys.argv)==1 or fn.__name__ in sys.argv: fn()
