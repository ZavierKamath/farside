exec(open('print.py').read())
from math import *
navy='#072445';deep='#0b3964';cobalt='#055a8a';foam='#d4e6d8';cream='#fff1ce';saff='#ffae19';red='#e6421c';sky='#2987b4';ice='#80c5ce';dark='#081f3d'
a=mix(rgb('052957'),rgb('38a1bb'),np.clip((Y/750)**1.26+norm(120,11)*.013,0,1))
a=mix(a,rgb('b7d9ce'),np.exp(-(Y-588)**2/21370)*.61)
I=Image.fromarray(a.astype('uint8'));p=ImageDraw.Draw(I)
def dot(x,y,r,c):p.ellipse((x-r,y-r,x+r,y+r),fill=c)
def poly(pts,c):p.polygon([tuple(q) for q in pts],fill=c)
def line(pts,c,w=1):p.line([tuple(q) for q in pts],fill=c,width=w,joint='curve')
def taper(pts,c,w=2):
 a=spline(pts,47);t=np.linspace(0,pi,len(a));d=np.gradient(a,axis=0);n=(np.array([-d[:,1],d[:,0]])/np.linalg.norm(d,axis=1)).T*np.sin(t[:,None])**.63*w/2;poly(np.concatenate((a+n,(a-n)[::-1])),c)
for _ in range(213):
 x,y=U(0,W),U(0,470);r=U(.3,1.69);dot(x,y,r,choice([foam,ice,cream]))
 if random.random()<.048:
  taper([(x,y-10),(x,y+10)],cream,3);taper([(x-7,y),(x+7,y)],cream,3)
# ringed primary, woodgrain bands
cx,cy,R=206,126,231
for j in range(51):
 t=np.linspace(-pi,pi,210);r=U(294,462);q=choices=[ice,sky,sky,foam];line(np.stack([cx+r*np.cos(t),cy+r*.103*np.sin(t)-.345*r*np.cos(t)],1),choice(q),choice([1,1,2]))
dot(cx,cy,R,foam)
for j in range(300):
 h=U(-.96,.96);r=sqrt(1-h*h)*R;x=np.linspace(-r,r,49);y=cy+h*R+.049*x+.037*r*np.cos(pi*x/r);line(zip(cx+x,y),choice(['#c6ded2','#d8e5cf','#e5ebd1','#d4e5cd']),randint(1,6))
for j in range(65):
 t=np.linspace(0,pi,210);r=U(294,462);line(np.stack([cx+r*np.cos(t),cy+r*.103*np.sin(t)-.345*r*np.cos(t)],1),choice([ice,sky,sky,foam,sky]),choice([1,2,2]))
# split faces of glacial cliffs
def jitter(pts,k,amp):
 ret=[pts[0]]
 def split(x,y,X,Y,n):
  if n==0:ret.append((X,Y));return
  s=hypot(x-X,y-Y)*amp;u=(X+x)/2+U(-s,s);v=(Y+y)/2+U(-s,s);split(x,y,u,v,n-1);split(u,v,X,Y,n-1)
 for a,b in zip(pts,pts[1:]):split(*a,*b,k)
 return ret
def crag(x,y,w,drop,lean,cs,detail):
 a,b,c,d,e=cs;top=jitter([(x-w*.53,y+w*.39),(x-w*.27,y+w*.14),(x-w*.07,y),(x+w*.07,y+w*.035),(x+w*.265,y+w*.21),(x+w*.51,y+w*.38)],4,.16);poly(top+[(x+w*.6+lean,y+drop),(x-w*.5+lean,y+drop)],b)
 for i in range(40):
  l=randint(0,len(top)-9);u=randint(l+1,min(l+18,len(top)-1));x0,y0=top[l];x1,y1=top[u];z=U(.18,.99);k=lean*z+w*U(-.11,.062);col=choice([b,c,a] if l>36 else [c,d,e,d]);pts=top[l:u]+jitter([(x1,y1),(x1+k,y0+z*drop),(x0+k*.74,y0+z*drop*.734),(x0,y0)],3,.103);poly(pts,col)
  if detail:
   for j in range(3):
    xx=U(x0,x1);line(jitter([(xx,y0),(xx+k*.63,y0+z*drop*U(.45,.83))],4,.076),choice([b,c,a,d]),randint(1,2))
 for i,j in zip(top[:-1],top[1:]):line([i,j],e,randint(1,4))
for i in range(14):crag(118*i,490+U(-79,91),U(115,290),461,-118,[cobalt,sky,'#5cabbc',ice,foam],False)
for x,y,w in [(0,322,421),(330,534,311),(538,531,273),(710,519,318),(1120,513,263),(1380,213,427),(1244,383,317)]:crag(x,y,w,631,-115,[deep,cobalt,sky,ice,foam],True)
# clouds of powder at vent
for i in range(1340):
 x,y=U(140,1374),U(582,831);r=U(3,60);y+=abs(x-798)*.21;dot(x,y,r,choice([ice,foam,ice,ice,foam]))
for _ in range(3330):
 x=U(151,1360);y=U(584,828)+abs(x-805)*.235;r=U(.45,4.2);dot(x,y,r,choice([ice,foam,foam,foam]))
# many parabolic cuts rising into a wide fan
for i in range(690):
 z=random.random()**1.27;dx=U(-1,1)*(.25+z*.79);y0=U(79,429)+z*115;x0=782+U(-51,51);y=741+U(-32,56);x1=x0+dx*U(221,631)+97
 t=np.linspace(0,U(.38,1.05),37);xs=x0+(x1-x0)*t+73*t*t;ys=y-(y-y0)*(2*t-t*t);co=choice([ice,foam,cream,foam,foam,foam] if i>220 else [ice,ice,sky,ice,foam]);w=U(.3,6)*(1-z)
 for j in range(35):
  if random.random()<.88-.37*t[j]:line([(xs[j],ys[j]),(xs[j+1],ys[j+1])],co,max(1,round(w*(1-t[j]))))
 for j in range(6):
  t0=U(t[-1]-.12,t[-1]+.235);x=x0+(x1-x0)*t0+73*t0*t0+U(-22,22);y2=y-(y-y0)*(2*t0-t0*t0)+U(-32,32);dot(x,y2,U(.4,3.6)*(1-z*.67),co)
for _ in range(47):
 x,y=U(595,1191),U(83,485);w=U(3,13);poly([(x-w,y),(x-.3*w,y-w*.54),(x+w*.5,y-w*.31),(x+w*.31,y+w*.64)],foam);line([(x-w,y),(x+w*.31,y+w*.64)],sky,2)
# inked, swept, folded survey craft entering from the left
for i in range(10):
 y=347+U(-14,21);taper([(-21,y+85),(154,y+38),(311,y),(491,y-34)],choice([ice,foam,ice,ice]),U(.7,3.9))
ox,oy=547,320
def pos(x,y):return (ox+.977*x+.21*y,oy-.21*x+.977*y)
def P(pts,c):poly([pos(x,y) for x,y in pts],c)
def L(pts,c,w=1):line([pos(x,y) for x,y in pts],c,w)
def D(x,y,r,c):dot(*pos(x,y),r,c)
# rear foil
P([(-57,0),(-131,-135),(-29,-112),(39,-11)],dark);P([(-49,-10),(-122,-127),(-37,-106),(26,-16)],cobalt)
for j in range(6):L([(-118+j*11,-119+j*20),(-32+j*11,-101+j*17)],ice,2)
for i in range(3):L([(-108+i*29,-123+i*6),(-40+i*28,-11)],foam,2)
# engine assembly
for yy in [-12,11]:
 P([(-80,yy-11),(-123,yy-17),(-123,yy+16),(-80,yy+9)],navy);P([(-112,yy-13),(-118,yy-14),(-118,yy+11),(-111,yy+10)],saff)
P([(-97,-31),(23,-39),(78,-20),(105,12),(45,42),(-82,33)],dark)
P([(-93,-26),(24,-34),(78,-14),(97,10),(44,36),(-79,28)],saff)
P([(-85,4),(89,-2),(96,11),(49,32),(-75,24)],red);P([(-91,-25),(25,-33),(70,-13),(-88,-13)],cream)
for i in range(5):L([(-75+i*8,-5),(-71+i*8,18)],dark,4)
# twin cameras and lens
D(44,18,33,dark);D(44,18,28,cream);D(44,18,20,deep);D(46,18,14,navy);D(50,11,5,foam)
L([(1,-28),(8,-92)],dark,5);D(8,-92,7,red);L([(41,-27),(116,-65)],navy,4);D(116,-65,5,saff)
P([(-18,7),(-69,134),(52,116),(36,11)],dark);P([(-13,14),(-61,127),(46,110),(31,13)],cobalt)
for j in range(5):L([(-19-j*9,30+j*22),(32+j*3,28+j*20)],sky,3)
for i in range(5):L([(-12+i*11,14),(-60+i*26,126-i*4)],foam,2)
L([(-14,14),(-61,127),(45,111)],saff,5)
D(50,18,30,dark);D(50,18,25,cream);D(50,18,19,deep);D(50,18,13,navy);D(57,13,5,foam)
# dark foreground with white fissures
for x,y,w in [(69,571,534),(373,669,477),(664,786,309),(994,752,312),(1315,575,512),(1522,429,471)]:crag(x,y,w,451,-98,[dark,navy,deep,cobalt,ice],True)
for i in range(1600):
 x,y=U(198,1283),U(427,913);dot(x,y,U(.1,1.91),choice([foam,ice,foam]))
a=np.array(I,dtype='f');a=warp(a,fbm(.88)*.51,fbm(.88)*.43);a[:,:,0]=np.roll(a[:,:,0],1,axis=1)
a+=col(norm(1)*8+norm(3)*3.4+norm(51,2)*2.7+norm(39)*3.26);save(a,'3')
