exec(open('print.py').read())
a=np.asarray(Image.open('raw.png').convert('L')).astype('f')/255
a=blur(a,.68);a=a+.16*(a-blur(a,3))+.095*blur(np.maximum(0,a-.2),9)
for y in range(130,900,319):
 for x in range(90,1440,315):
  dx=abs(X-x);dy=abs(Y-y);k=((dx<1.21)&(dy<16))|((dy<1.21)&(dx<16));a[k]=.032
  a+=blur(k.astype('f'),1.5)*.13
a=warp(a,norm(220,1)*.41+norm(1)*.21,norm(2)*.13)
v=((X-711)/950)**2+((Y-424)/670)**2
a=a*(1-.5*v*v);a=.043+a*.99+.013*norm(1)+.013*norm(1,2)+.019*norm(2)+.007*norm(800,1)+.009*norm(60)+.007*np.cos(Y*3.14)
a+=np.maximum(0,norm(1)-3.0)*.91
save(mix(rgb('060808'),rgb('fffcf0'),a),'4')
