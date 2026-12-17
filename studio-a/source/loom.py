exec(open('print.py').read())
from math import *
# embroidered surface indexed by thread and stitch direction
I=Image.new('I',(W,H));p=ImageDraw.Draw(I)
colors=['211629','ffe5ad','f7ab19','c94527','fd6846','cf2e4a','83263c','653145','27b5aa','85d5b5','255c77','4179af','df97a3','452640','592135','b78d55']
def v(c,angle):return c+16*(round((angle%pi)*28/pi)+1)
def poly(pts,c,angle=0):p.polygon(list(map(tuple,pts)),fill=v(c,angle))
def dot(x,y,r,c,angle=.59):p.ellipse((x-r,y-r,x+r,y+r),fill=v(c,angle))
def stitch(pts,c,w=3,skip=False):
 for i,(A,B) in enumerate(zip(pts,pts[1:])):
  x,y=A;dx,dy=B[0]-x,B[1]-y
  if skip and i%4==0:continue
  p.line([tuple(A),tuple(B)],fill=v(c,atan2(dy,dx)+pi/2),width=w)
  if w>=5:dot(*A,w*.45,c,atan2(dy,dx)+pi/2)
def star(x,y,r,c=1):
 for i in range(8):
  a=pi*i*.25;b=a+pi/4;l=r*(.55 if i%2 else 1);poly([(x,y),(x+r*.19*cos(a-.39),y+r*.19*sin(a-.39)),(x+l*cos(a),y+l*sin(a)),(x+r*.19*cos(a+.39),y+r*.19*sin(a+.39))],c,a+1.57)
 dot(x,y,r*.15,2)
for i in range(208):
 x=randint(1,W);y=randint(1,H);r=U(1.6,4.6);dot(x,y,r,choice([15,1,2,4,11,7,10,7,13]))
for x,y,r in [(108,92,38),(357,205,18),(655,65,19),(622,525,28),(1030,795,36),(330,823,29),(1260,709,16),(733,831,24),(495,405,14),(939,48,29),(218,285,12),(1299,836,37),(849,619,20),(82,793,11)]:star(x,y,r,choice([2,1,4]))
# star emitting long braided flares
cx,cy=1502,288
def sun(a,r):return (cx+r*cos(a),cy+r*sin(a))
for j in range(35):
 a=j*tau/35;L=U(353,421);s=U(.014,.067);T=np.linspace(0,1,32)
 def A(t):return a+sin(t*6.28)*s+t*.069
 pts=[sun(A(t)-.088*(1-t)**1.6,239+(L-239)*t) for t in T]+[sun(A(t)+.082*(1-t)**1.2,239+(L-239)*t) for t in T[::-1]]
 poly(pts,choice([3,4,5,3,2]),a+.6);stitch([sun(A(t),246+(L-241)*t) for t in T],choice([4,2,2,5]),6)
 dot(*sun(A(1),L+13),4,2)
for r,c in [(279,5),(269,2),(257,3),(249,4),(199,2),(192,3),(149,2),(115,4),(101,1)]:dot(cx,cy,r,c,r*.11)
for a in np.arange(0,tau,.11):
 poly([sun(a-.05,248),sun(a,213),sun(a+.05,248)],2,a);dot(*sun(a,232),4,4);stitch([sun(a,188),sun(a+.12,154)],4,5)
for i in range(7):stitch([sun(t,.2+17*t) for t in np.arange(.1+i*7,7+i*7,.09) if t<6],2,6)
# globe and a metallic ground station
cx,cy=-76,637
def E(a,r):return (cx+r*cos(a),cy+r*sin(a))
for r,c in [(298,10),(289,8),(279,1),(272,10),(255,11)]:dot(cx,cy,r,c,r*.13)
for t in np.arange(-pi*.6,pi*.6,.057):stitch([E(t,254),E(t+.012,266)],9,4)
for j in range(10):
 z=243-23*j;stitch([E(t,z+6*cos(t*17-j*.31)) for t in np.arange(-1.6,1.6,.03)],choice([10,10,8]),6)
for pts in [[(-20,385),(37,418),(71,464),(63,505),(94,541),(50,584),(54,600),(13,596),(-22,530)],[(104,672),(171,660),(139,708),(162,738),(95,812),(66,773),(20,787),(37,715)],[(115,491),(147,536),(161,575),(137,586),(129,536),(97,538)]]:
 poly(pts,8,2);stitch(pts+[pts[0]],9,7)
for i in range(5):
 x,y,z=[(8,499,39),(115,725,31),(36,684,28),(100,638,14),(92,468,10)][i];stitch([(x+.81*t*cos(t),y+.62*t*sin(t)) for t in np.arange(.5,z,.23)],1,5)
# seven working sails, three severed threads
units=[(294,119,.66,-.45,1),(498,117,.65,-.26,0),(774,129,.81,-.27,1),(985,324,.5,-.19,0),(697,361,1.13,-.084,1),(482,446,.53,.031,1),(1000,547,.73,.19,1),(721,674,.89,.24,1),(572,761,.46,.14,0),(425,762,.65,.42,1)]
feed=(302,515)
for j,(x,y,z,angle,alive) in enumerate(units):
 x1=x-104*z*cos(angle);y1=y-104*z*sin(angle);sink=(feed[0]-14,feed[1]+U(-12,12));dx=x1-sink[0];dy=y1-sink[1];K=[-71,-28,-36,38,-29,17,7,27,19,61][j];m=(sink[0]+dx*.45+K*.03,sink[1]+dy*.58+K);path=spline([sink,m,(x1,y1)],65)
 if alive:
  stitch(path,2 if j%2 else 1,4);stitch(path+np.array([.2,5.8]),15,2)
  for t in [int(U(14,31)),int(U(37,56))]:dot(*path[t],8,3);dot(*path[t],5,1)
 else:
  stitch(path[45:],7,4,True)
  for i in range(6):
   a=tau*i/6;stitch([path[45],path[45]+np.array([cos(a),sin(a)])*U(11,25)],choice([5,7]),3)
# tilted receiver on limb
poly([(177,516),(229,489),(221,580),(187,610)],1,.47);poly([(184,563),(219,509),(203,567)],7,1)
t=np.linspace(-1,1,71);dish=[(205+63*q*q+26*q,527+75*q-21*q*q) for q in t];poly(dish,2,1.5);stitch(dish,1,9);stitch([dish[0],feed,dish[-1]],1,5);stitch([(213,525),feed],3,7);dot(*feed,13,4);dot(*feed,8,1)
# split sail needles, one repeated motif with a different message in each keel
for j,(x,y,z,angle,alive) in enumerate(units):
 def P(u,v=0):return (x+z*(u*cos(angle)-v*sin(angle)),y+z*(u*sin(angle)+v*cos(angle)))
 def sail(pts,c,a):poly([P(*pt) for pt in pts],c,angle+a)
 def thread(pts,c,w=4):stitch([P(*pt) for pt in pts],c,max(2,round(w*z)))
 def knot(u,v,r,c):dot(*P(u,v),r*z,c,angle+.8)
 if not alive:
  for s in [-1,1]:
   thread([(-96,0),(-36,s*22),(-17,s*14)],7,6);thread([(-8,s*16),(11,s*14),(6,s*73),(25,s*87)],7,6)
   for k in range(5):thread([(8,s*73),(U(-23,42),s*U(78,107))],choice([6,7,13]),4)
   for k in range(6):knot(U(19,69),U(-61,68),U(2,6),choice([14,5,6]))
  continue
 a,b,c,d=[(1,8,10,2),(1,2,3,4),(2,4,5,1),(1,8,10,2),(1,4,5,2),(1,2,3,4),(9,8,10,1),(4,5,6,1),(2,4,5,1),(1,8,10,2)][j]
 thread([(-117,0),(94,0)],d,6);knot(-100,0,8,2)
 for s in [-1,1]:
  pts=[(-29,s*9),(-8,s*56),(27,s*124),(87,s*18),(64,0)]
  sail(pts,b,s*.61);thread(pts+[pts[0]],a,6)
  sail([(-15,s*16),(24,s*108),(34,s*63),(24,s*28)],a,s*1.9)
  sail([(37,s*91),(76,s*18),(46,s*21)],c,s*2.1)
  for n in range(5):
   Y=22+n*12;thread([(37,Y*s),(68-n*5,(Y-7)*s)],d,4)
  knot(14,s*41,11,c);knot(14,s*41,6,d);thread([(-19,s*19),(-67,s*10),(-107,0)],a,3)
  thread([(39,s*4),(95,s*25),(104,s*39)],a,4);knot(104,s*39,7,d)
  knot(27,s*125,5,2)
 sail([(-60,0),(-9,-18),(61,0),(-9,18)],2,1.7);thread([(-63,0),(66,0)],a,4);knot(-10,0,18,c);knot(-10,0,12,a);knot(-10,0,6,10)
 for n in range(3):knot(24+n*12,0,4,1 if (j+1) & (1<<n) else 5)
idx=np.array(I);dir=(idx//16-1)*pi/28
Y,X=np.mgrid[:H,:W].astype('f');xx=X+norm(8)*.7+norm(1)*.29;yy=Y+norm(7)*.78+norm(1)*.27
pal=np.stack(list(map(rgb,colors)));a=pal[idx%16];u=xx*np.cos(dir)+yy*np.sin(dir);w=yy*np.cos(dir)-xx*np.sin(dir)
# ridged wool yarn with twisted highlights and stitch ends
thread=1+.19*np.sin(w*1.95)+.09*np.cos(w*3.93)+.083*np.sin(3.27*w+.91*u)+.07*norm(2)
sh=1-.29*np.maximum(np.cos(.28*u+2*np.sin(np.floor(w/3.19)*16)),0)**9
weave=.81+.24*np.sin(xx*1.71)+.17*np.cos(yy*1.72)+.13*np.cos(.86*xx+.86*yy)
a*=col(np.where(idx>0,thread*sh,weave));a+=col(norm(1)*5.1+norm(4)*2.67)
a=warp(a,.39*norm(2),.42*norm(2));save(a,'5')
