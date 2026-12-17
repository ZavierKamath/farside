exec(open('bench.py').read())
bg.inputs['Strength'].default_value=.0
silver=mat('d0ccbd',.75,.27,.22);white=mat('dedacd',.23,.45,.26);black=mat('232222',.41,.38,.34);copper=mat('a29b83',.78,.26,.18);rock=mat('898980',0,.93,.7,43);stone=mat('bdbcb2',.22,.72,.85,53);dust=mat('7b7a78',0,.87,1,101)
for m in [rock,dust,stone]:
 t=m.node_tree;b=t.nodes['Principled BSDF'];a=t.nodes['Texture Coordinate'];n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=12 if m==stone else 37;n.inputs['Detail'].default_value=8;n.inputs['Roughness'].default_value=.699;t.links.new(a.outputs['Object'],n.inputs['Vector']);r=t.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.357;r.color_ramp.elements[1].position=.643;r.color_ramp.elements[0].color=(.035,.034,.032,1);r.color_ramp.elements[1].color=(.62,.61,.6,1) if m==stone else (.32,.31,.3,1);t.links.new(n.outputs['Fac'],r.inputs[0]);t.links.new(r.outputs[0],b.inputs['Base Color'])
def rocks(n,sample=False):
 vs=[];fs=[]
 for i in range(n):
  size=5 if sample else 2 if i%5==0 else 1
  O.mesh.primitive_ico_sphere_add(subdivisions=size,radius=1);o=C.object
  v=[]
  for vert in o.data.vertices:
   q=vert.co.copy();p=q+V((83*sin(i),32*cos(i),328));u=noise.fractal(p*1.62,.74,2,6);q*=1+u*.24
   if sample:
    q.x=max(-.97,min(.96,q.x));q.y=min(q.y,.69+.44*q.x-.23*q.z);q.z=min(.882+.21*q.x,.77-.21*q.x,q.z);q.z=max(-.93+.34*q.y,q.z);q*=1+.043*noise.fractal(p*11,.7,2,4)
   v.append(q)
  fs.append([tuple(f.vertices) for f in o.data.polygons]);vs.append(v);O.object.delete()
 return vs,fs
def height(x,y):
 d=max(0,y-2);return noise.fractal((x*.33,y*.33,352),.82,2,7)*(.14+.026*d)+.043*noise.fractal((x*3,y*3,32),.71,2,4)+.032*d-.078*max(0,d-8)**1.5
v=[];f=[];N=321
for j in range(N):
 y=-3+5*j/N+14*(j/N)**3
 for i in range(N):
  x=(i/N-.5)*(7+1.7*(y+3));k=len(v);v.append((x,y,height(x,y)))
  if i*j:f.append((k-N-1,k-N,k,k-1))
mesh(v,f,dust)
vs,fs=rocks(17);v=[];f=[]
for j in range(2500):
 y=rnd(-2.5,12);x=rnd(-.6,.6)*(y+4);R=(.008+.14*random.random()**6)*(1+max(0,y-2)*.1);i=random.randrange(len(fs));z=height(x,y)
 if j<220:
  x=rnd(-.73,.67);y=rnd(-.29,.37);z=rnd(.04,.67);R=rnd(.004,.031)
 if abs(x)<.87 and y<.6:R*=.5
 if j==1:x,y,R=-1.66,1, .39;z=height(x,y)
 if j==2:x,y,R=1.85,1.4,.32;z=height(x,y)
 k=len(v);f.extend([tuple(k+a for a in face) for face in fs[i]]);v.extend([(x+p.x*R,y+p.y*R,z+p.z*R*.806) for p in vs[i]])
mesh(v,f,rock)
v,f=rocks(1,True);mesh([(x*.548,y*.41,z*.423+.888) for x,y,z in v[0]],f[0],stone)
# hinged sample arm
for sign in [-1,1]:
 def P(x,z,y=0):return (sign*x,y,z)
 def plate(pts,y,thick,m):
  n=len(pts);o=mesh([P(x,z,y+d) for d in [-thick/2,thick/2] for x,z in pts],[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)],m,.009)
  if sign==-1:
   for g in o.data.polygons:g.flip()
 def joint(x,z,r):
  rod(P(x,z,-.231),P(x,z,.231),r,black);rod(P(x,z,-.263),P(x,z,-.23),r*.84,silver);rod(P(x,z,-.272),P(x,z,-.262),r*.615,copper);rod(P(x,z,-.295),P(x,z,-.272),r*.365,white,.002,6)
  for i in range(6):
   t=i*tau/6;u=x+r*.715*cos(t);w=z+r*.715*sin(t);rod(P(u,w,-.273),P(u,w,-.263),.01,black,.001,6)
 for y in [-.136,.135]:
  plate([(.25,1.536),(.311,1.652),(.713,1.37),(.643,1.249)],y,.067,silver)
  plate([(.68,1.45),(.785,1.382),(.629,.82),(.36,.638),(.325,.645),(.523,.899),(.568,1.38)],y,.093,white)
  plate([(.664,1.259),(.698,1.237),(.602,.936),(.571,.902)],y-.048,.005,black)
  rod(P(.24,1.788,y),P(.773,1.468,y),.036,silver);rod(P(.24,1.788,y),P(.492,1.637,y),.057,copper)
 plate([(.627,.86),(.626,.805),(.314,.585),(.298,.618),(.552,.875)],0,.469,silver)
 for i in range(9):
  y=-.22+i*.055;plate([(.438,.76),(.316,.62),(.259,.619),(.336,.701)],y,.033,black)
 for x,z,r in [(.255,1.583,.116),(.673,1.356,.132),(.571,.869,.055)]:joint(x,z,r)
 for i in range(5):wire([P(.23+.569*t,.13*sin(t*pi)+1.765-.38*t,.02*i) for t in [j/40 for j in range(41)]],.014,black)
cube((0,0,1.65),(.56,.56,.285),white,.047)
for j in range(7):cube((0,-.285,1.565+.028*j),(.22,.02,.011),black,.002)
for j in range(5):rod((0,0,1.78+.062*j),(0,0,1.84+.062*j),[.327,.284,.269,.294,.386][j],[silver,black,copper,black,white][j])
for j in range(9):ring((0,0,2.11+.042*j),.262,.032,black)
# second arm feeding head diagonally from top right
rod((0,0,2.16),(2.89,-1.04,2.95),.232,white)
for j in range(10):rod((.213*j,-.075*j,2.16+.058*j),(.213*j+.06,-.075*j-.021,2.176+.058*j),.255,black)
for i in range(5):wire([(2.68*t,-.32-t+.038*i,2.047+.72*t-.204*sin(t*pi)+i*.031) for t in [j/65 for j in range(66)]],.017,copper if i==2 else black)
light((-6,-2.22,3.4),7,.057,(1,1,1),'SUN');light((.45,-3,3.44),68,3,(1,1,1));camera((1.39,-3.57,.344),(0,0,1.036),0,.43,32);s.camera.rotation_euler.rotate_axis('Z',-.13);s.cycles.samples=16
render('raw')
