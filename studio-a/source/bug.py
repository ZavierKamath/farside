exec(open('bench.py').read())
cream=mat('fff5d6',.24,.26);red=mat('e32e14',.32,.24,.06);burn=mat('991709',.2);silver=mat('ded7cb',.84,.22);gold=mat('ffb844',.68,.24);rubber=mat('242534',.08,.53,.2);rib=mat('393842');lens=mat('101426',.5,.12);black=mat('14232b',.35,.3);aqua=mat('3ec6b3',.3);yellow=mat('ffbd03',.2);white=mat('fffdf3');flag=mat('ff3917',0,.52,.16);ink=mat('105668',0,.45)
# stamped steel chassis
cube((0,0,.44),(1.63,.95,.36),burn,.14)
for side in [-1,1]:
 for x in [-.64,0,.64]:
  def hub(y):return (x,y*side,.32)
  rod(hub(.395),hub(.695),.302,rubber,.04,64)
  for i in range(22):
   t=tau*i/22;cube((x+.3*cos(t),.546*side,.32+.3*sin(t)),(.068,.276,.043),rib,.012,(0,pi/2-t,.17))
  rod(hub(.69),hub(.71),.22,silver);rod(hub(.705),hub(.742),.179,red,.02);rod(hub(.74),hub(.76),.078,cream);rod(hub(.76),hub(.78),.044,silver,.003,6)
  for i in range(6):
   t=i*tau/6;sphere((x+.128*cos(t),.742*side,.32+.128*sin(t)),(.022,.008,.022),burn)
cube((-.025,0,.73),(2.03,1.396,.18),cream,.075)
cube((-.025,0,.811),(2,1.35,.081),silver,.038)
cube((-.04,0,.97),(1.92,1.302,.453),red,.196)
for i in range(6):cube((-.72+.075*i,-.65,.965),(.035,.018,.119),burn,.007,(0,-.25,0))
for x in [-.876,.8]:
 for y in [-.53,.53]:sphere((x,y,1.086),.033,gold)
for y in [-.41,.41]:
 rod((.9,y,.947),(.96,y,.947),.108,silver);sphere((.96,y,.947),(.046,.092,.092),yellow)
rod((-.02,0,1.143),(-.02,0,1.245),.413,black);rod((-.02,0,1.187),(-.02,0,1.262),.362,gold)
# binocular housing and one giant fisheye
parts=set(D.objects)
cube((0,0,1.55),(.87,1.1,.65),cream,.226)
cube((-.095,0,1.55),(.76,1.14,.694),red,.222)
cube((.086,0,1.55),(.08,1.151,.7),cream,.038)
for y in [-1,1]:
 def p(y1):return (-.163,y*y1,1.54)
 rod(p(.563),p(.602),.195,cream);rod(p(.601),p(.62),.135,red);rod(p(.62),p(.631),.075,gold);cube(p(.633),(.08,.006,.012),burn,.001,(0,.54,0))
for (y,z,r) in [(-.137,1.561,.32),(.324,1.55,.119)]:
 def h(x):return(x,y,z)
 rod(h(.31),h(.47),r,black);rod(h(.46),h(.523),r*.88,silver);rod(h(.515),h(.59),r*.796,black)
 ring(h(.59),r*.74,r*.067,gold,(1,0,0));sphere(h(.58),(r*.34,r*.708,r*.708),lens);ring(h(.66),r*.42,r*.022,aqua,(1,0,0));sphere((.688,y-.046,z+.084),.026 if r>.2 else .001,white)
rod((-.19,.277,1.86),(-.19,.277,1.971),.08,silver);rod((-.19,.277,1.941),(-.32,.308,2.44),.022,silver);sphere((-.32,.308,2.44),.101,red)
for o in set(D.objects)-parts:o.location.rotate(__import__('mathutils').Euler((0,0,-.4)));o.rotation_euler.rotate_axis('Z',-.4)
# brass clockwork key
rod((-.74,0,1.15),(-.82,0,1.758),.047,gold);rod((-.74,0,1.15),(-.764,0,1.301),.094,silver)
for side in [-1,1]:ring((-.84+side*.132,side*.077,1.778),.144,.043,gold,(-.5,.86,.0))
for o in D.objects:o.location+=V((-2.49,.29,0))
# banded paper ravine
paper=[mat(h,0,.68,.42,70) for h in ['a8e3cd','78d4bc','50b9aa','209992','14848a','007085','005970','00435c','053145']]
def edge(y,d,i):return .21*sin(1.8*y)+.07*cos(y*3.4)+i*(1.22-d+.126*sin(y*2.6+2*i)+.055*cos(y*5.4))
for k,m in enumerate(paper):
 d=k*.117;lo=edge(.8,d,-1);hi=edge(.8,d,1)
 xy=[(edge(y,d,-1),y) for y in [-10+j*.06 for j in range(181)]]+[((lo+hi)/2+(hi-lo)/2*cos(t)+.083*sin(5*t),.8+(1.26-d)*sin(t)+.059*sin(4*t)) for t in [pi-pi*j/84 for j in range(1,84)]]+[(edge(y,d,1),y) for y in [.8-j*.06 for j in range(181)]]+[(11,-10),(11,11),(-11,11),(-11,-10)]
 solid(xy,-k*.216,.217,m,.015)
cube((0,0,-2.04),(20,20,.25),paper[-1]);pearl=mat('d8efd2',0,.76,.22);chalk=mat('fff0c9',0,.67,.35);stone=mat('7ec4aa',0,.7,.3)
for x,y,R in [(-4.1,2.55,1.49),(-5.56,-3.5,1.88),(4.58,-2.7,1.95),(3.42,3.99,2.05),(-.7,5.44,1.45)]:
 for j in range(5):
  r=R*(1-j*.17);solid([(x+r*(1+.066*sin(t*3))*cos(t),y+r*.8*(1+.127*sin(t*3))*sin(t)) for t in [tau*i/128 for i in range(128)]],.19*(j+1),.193,[pearl,chalk,chalk,pearl,stone][j],.016)
for i in range(48):
 x=rnd(-6,6);y=rnd(-5,4);k=rnd(.04,.26)
 if abs(x)<1.65 or x<0 and (-2.6<y<1.38 or abs(y+.65*x+2.45)<1.25) or x>0 and abs(y-1.3)<1.6 and x<3.1:continue
 for j in range(4):
  R=k*rnd(.2,1.1);O.mesh.primitive_ico_sphere_add(subdivisions=1,radius=R,location=(x+rnd(-.42,.42),y+rnd(-.28,.28),R*.34));o=C.object;o.rotation_euler=(rnd(0,2),rnd(0,4),rnd(0,5));assign(o,choice([stone,pearl,chalk]),R*.094)
# bent tread prints
for j in range(32):
 t=j*.145+.88;x=-2.49-2.15*sin(min(pi*.5,t/2.15));y=.29-2.15*(1-cos(min(pi*.5,t/2.15)))-max(0,t-2.15*pi*.5)
 for a in [-.54,.54]:
  if j%2==0 or a>0:cube((x-a*sin(min(pi*.5,t/2.15)),y+a*cos(min(pi*.5,t/2.15)),.003),(.067,.253,.008),paper[2],.002,(0,0,min(pi*.5,t/2.15)))
# destination pennant
x,y=2.385,.88
for r,z,m in [(.43,.08,cream),(.297,.114,red),(.13,.18,silver)]:rod((x,y,0),(x,y,z),r,m,.021)
for j in range(9):rod((x,y,j*.172+.179),(x,y,j*.172+.351),.034,cream if j%2 else red)
sphere((x,y,1.781),.076,gold)
for j in range(3):
 vs=[]
 for i in range(33):
  a=i/32;u=(j+a)/3
  for side in [-1,1]:vs.append((x+.93*u,y+.12*sin(6*u),1.426+.062*sin(6*u)+side*.28*(1-u*.992)))
 o=mesh(vs,[(i,i+1,i+3,i+2) for i in range(0,64,2)],cream if j==1 else flag);o.modifiers.new('thick','SOLIDIFY').thickness=.021
# route pegs
for u in range(10):
 t=pi-.26*(u+1);p=(2.07*cos(t)+.02,.89+1.85*sin(t));rod((*p,.001),(*p,.047),.092,cream,.01);rod((*p,.046),(*p,.056),.068,flag,.004)
light((-4,-3,8),1240,3.2,(1,.861,.666));light((3,4,5),528,3.6,(1,.972,.865));light((3,-5,3),155,3,(.77,.9,1));camera((6.7,-14,11.7),(-.52,.63,.773),9.55,2.2)
render('1')
