exec(open('print.py').read())
# prominence filaments on the sun seen behind an occulting limb
cx,cy=-164,690;R=825
x=X-cx;y=Y-cy;angle=np.arctan2(y,x);r=np.hypot(x,y)-R
d=fbm(.69);k=fbm(.78);v=fbm(.6)
a=rgb('11101d')+col((fbm(.76)+1)*3.5)+rgb('110e18')*col(.4+.38*v)
# curved magnetic loops, compressed against the limb
im=Image.new('F',(W,H));p=ImageDraw.Draw(im);T=np.linspace(0,1,153)
for theta,h,w,lean in [(-1.017,105,.23,.14),(-.633,72,.2,.13),(-.38,245,.186,-.065),(-.38,165,.115,-.06),(-.204,53,.12,.05),(.067,113,.226,.11),(.108,107,.115,-.08),(.192,71,.095,.02)]:
 for i in range(300):
  i0=U(.2,1.17);z=h*i0*(np.sin(T*math.pi)**U(.56,1.24));ang=theta+w*np.cos(T*math.pi)*(.29+i0*.7)+lean*z/h+U(-.014,.014)+.013*np.sin(T*11+i0*8)
  xx=cx+(R+z)*np.cos(ang);yy=cy+(R+z)*np.sin(ang);j=randint(0,68);l=j+randint(17,95);p.line(list(zip(xx[j:l],yy[j:l])),fill=U(.13,.86),width=choice([1,1,1,2]))
loops=warp(np.asarray(im),5*d+2*k,6*v+1*k)
# rays
rays=0
for n in [600,80,2170,3750,87,599]:
 rays+=np.interp(angle+.031*np.sin(3*angle)*r/250+.00071*d,np.linspace(-1.43,1.43,n),rng.standard_normal(n))*.125
mag=np.clip(1+.15*d+.078*k+rays,.15,2.4)
limb=r-2.3*d-1.32*k
bright=(.1+1.47*np.exp(-np.maximum(limb,0)/14))*(mag+.18*k)+.94*loops+.95*blur(loops,6)+.5*blur(loops,19)
bright+=np.exp(-np.maximum(limb,0)/142)*mag*.633
bright*=np.clip(r/1.47,0,1)
glow=blur(bright,12)+blur(bright,44)*.37
a+=col(np.minimum(1,bright*.963))*rgb('e02d09')+col(bright**2*np.clip(bright,0,1)) *rgb('241a08') + col(glow)*rgb('471504')+col(np.clip(bright-1.63,0,1))*rgb('0b0d66')
a=mix(a,rgb('100d15')+col(1.42*v),np.clip(1-r,0,1));a+=col(np.exp(-np.abs(r)/9)*mag)*rgb('5f2310');a+=col(blur(np.exp(-np.abs(r)/1.92)*mag,9))*rgb('ff9d61')
# twelve time slices registered on the moving satellite
stars=np.zeros((H,W),dtype='f')
for i in range(369):
 x0,y0=U(0,1570),U(-120,975);f=U(.09,.91)**3;b=U(.89,1.06)
 if abs(y0+.31*(x0-1060)-411)<45 or abs(y0+.31*(x0-1250)-284)<38:continue
 for j in range(12):
  xi,yi=int(x0-10.5*j+U(-.41,.41)),int(y0+3.27*j+U(-.48,.48))
  if 0<=xi<W and 0<=yi<H and r[yi,xi]>100:stars[yi,xi]=f*U(.7,1.3)
stars*=.81*np.clip((r-100)/352,0,1)
stars=blur(stars,1.04)*8+blur(stars,2)*15+blur(stars,4)*21
a+=col(stars)*rgb('f9e4d9');x0=1060;y0=411;rr=np.hypot(X-x0,Y-y0);a+=col(2.1*np.exp(-rr**2/119)+.65*np.exp(-rr/22))*rgb('fffad3')
# marker on emulsion, traced numerals
m=Image.new('L',(W,H));p=ImageDraw.Draw(m)
def pen(pts,w=4,z=230):
 P=spline(pts,130)
 for i in range(len(P)-1):p.line([tuple(P[i]),tuple(P[i+1])],fill=randint(z-46,z),width=round(w*(.78+.19*math.sin(i/20)+U(-.13,.13))))
for i in range(2):
 t=np.linspace(-.94+i*3.1,4.43+i*1.85,17);pen(list(zip(x0+66*np.cos(t)+np.sin(4*t)*2+i*5,y0+56*np.sin(t)+np.cos(3*t)*4-i*3)),6-i*3)
pen([(1111,367),(1152,338),(1179,318),(1201,308)],4)
for dx,dy in [(0,0),(77,-11)]:
 pen([(1205+dx,274+dy),(1221+dx,261+dy),(1219+dx,288+dy),(1216+dx,307+dy)],5)
 pen([(1232+dx,273+dy),(1239+dx,260+dy),(1252+dx,258+dy),(1252+dx,274+dy),(1230+dx,304+dy),(1244+dx,301+dy),(1263+dx,298+dy)],5)
pen([(1289,242),(1274,279),(1264,318)],4)
ma=warp(np.asarray(m).astype('f'),norm(2)*.6,norm(2)*.7)/245;ma*=np.clip(.93+norm(1)*.24,0,1)
a=mix(a,rgb('ffda78'),ma);a+=col(norm(1)*7.5+norm(2)*3+norm(26)*1.7+np.maximum(norm(1)-3.05,0)*125)
save(a,'2')
