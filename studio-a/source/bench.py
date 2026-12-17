import bpy, random, os, math, sys
from bpy import context as C, data as D, ops as O
from mathutils import Vector as V,noise
from math import *
from random import uniform as rnd,choice
random.seed(3)
O.wm.read_factory_settings(use_empty=True)
s=C.scene
s.render.engine='CYCLES'
s.cycles.samples=18
s.cycles.use_denoising=True
s.cycles.max_bounces=5
s.render.resolution_x=1440;s.render.resolution_y=900
s.world=D.worlds.new('sky');s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.52,.69,.85,1)
bg.inputs['Strength'].default_value=.62
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
try:
 pref=C.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.get_devices()
 for dev in pref.devices:dev.use=dev.type=='OPTIX'
 if any(d.use for d in pref.devices):s.cycles.device='GPU'
except:pass
Z=(0,0,0)
def mat(h,metal=0,rough=.39,bump=0,scale=85):
 m=D.materials.new(h);m.use_nodes=True;t=m.node_tree;b=t.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
 if bump:
  n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=4
  a=t.nodes.new('ShaderNodeTexCoord');t.links.new(a.outputs['Object'],n.inputs['Vector']);f=t.nodes.new('ShaderNodeBump');f.inputs['Strength'].default_value=bump;f.inputs['Distance'].default_value=.013;t.links.new(n.outputs['Fac'],f.inputs['Height']);t.links.new(f.outputs['Normal'],b.inputs['Normal'])
 return m
def assign(o,m,b=0,smooth=False):
 if m:o.data.materials.append(m)
 if smooth:
  for f in o.data.polygons:f.use_smooth=True
 if b:
  a=o.modifiers.new('edge','BEVEL');a.width=b;a.segments=5;a.harden_normals=True
  a=o.modifiers.new('norm','WEIGHTED_NORMAL')
 return o
def cube(p,dim,m,b=.018,r=Z):
 O.mesh.primitive_cube_add(location=p,size=1);o=C.object
 for v in o.data.vertices:v.co=tuple(x*y for x,y in zip(v.co,dim))
 o.rotation_euler=r;return assign(o,m,b)
def sphere(p,dim,m,r=Z):
 O.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,location=p,radius=1);o=C.object;o.rotation_euler=r;o.scale=(dim,)*3 if type(dim)!=tuple else dim;return assign(o,m,0,True)
def rod(a,b,R,m,bv=.005,n=40,r2=None):
 v=V(b)-V(a);O.mesh.primitive_cone_add(vertices=n,radius1=R,radius2=r2 if r2 is not None else R,depth=v.length,location=V(a)+v*.5);o=C.object;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return assign(o,m,bv)
def ring(p,R,t,m,n=(0,0,1)):
 O.mesh.primitive_torus_add(major_radius=R,minor_radius=t,major_segments=64,minor_segments=12,location=p);o=C.object;o.rotation_euler=V(n).to_track_quat('Z','Y').to_euler();return assign(o,m,0,True)
def wire(pts,R,m,cyc=False):
 a=D.curves.new('wire','CURVE');a.dimensions='3D';a.bevel_depth=R;a.bevel_resolution=3;sp=a.splines.new('POLY');sp.points.add(len(pts)-1);sp.use_cyclic_u=cyc
 for v,p in zip(sp.points,pts):v.co=(*p,1)
 o=D.objects.new('wire',a);C.collection.objects.link(o);return assign(o,m)
def mesh(v,f,m,b=0):
 a=D.meshes.new('cut');a.from_pydata(v,[],f);a.update();o=D.objects.new('cut',a);C.collection.objects.link(o);return assign(o,m,b)
def solid(xy,z,h,m,b=.012):
 n=len(xy);return mesh([(x,y,z+q) for q in (-h,0) for x,y in xy],[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m,b)
def light(p,energy,size,color=(1,.82,.62),kind='AREA',aim=Z):
 O.object.light_add(type=kind,location=p);o=C.object;o.data.energy=energy;o.data.color=color;o.rotation_euler=(V(aim)-V(p)).to_track_quat('-Z','Y').to_euler()
 if kind=='AREA':o.data.shape='DISK';o.data.size=size
 else:o.data.angle=size
 return o
def camera(p,look,scale=0,f=0,lens=38):
 O.object.camera_add(location=p);cam=C.object;s.camera=cam;cam.rotation_euler=(V(look)-V(p)).to_track_quat('-Z','Y').to_euler();c=cam.data
 if scale:c.type='ORTHO';c.ortho_scale=scale
 c.lens=lens
 if f:c.dof.use_dof=True;c.dof.focus_distance=(V(look)-V(p)).length;c.dof.aperture_fstop=f
 return cam
def render(name):
 if 'quick' in sys.argv:s.render.resolution_percentage=48;s.cycles.samples=4;name+='q'
 s.render.filepath=os.path.abspath(name+'.png');O.render.render(write_still=True)
