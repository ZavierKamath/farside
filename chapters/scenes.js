// All tracks are functions of mission time, so either code revision can be scrubbed in either direction.
const W=1440,H=900, tau=Math.PI*2;
const clamp=x=>Math.max(0,Math.min(1,x));
const span=(x,a,b)=>clamp((x-a)/(b-a));
function ease(x,a,b){const s=span(x,a,b);return s*s*(3-2*s)}
function hash(i){const n=Math.sin(i*73.152+56)*9277;return n-Math.floor(n)}
function dot(c,x,y,r,color){c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,tau);c.fill()}
function line(c,x,y,u,v,w,color){c.lineWidth=w;c.strokeStyle=color;c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.stroke()}
function flash(c,t,moments){for(const m of moments){const a=span(t,m+.025,m);if(a&&t>=m){c.fillStyle=`rgba(255,250,219,${a*.46})`;c.fillRect(0,0,W,H)}}}
function paint(c,name,x=0,y=0,w=W,h=H){c.drawImage(images[name],x,y,w,h)}
function flight(c,x,y,scale=1,angle=0){
  c.save();c.translate(x,y);c.rotate(angle);c.scale(scale,scale);
  for(let i=0;i<9;i++){
    const tail=180+hash(i)*600,dy=hash(i+33)*39-20;
    c.beginPath();c.moveTo(-85,18+dy); c.quadraticCurveTo(-tail*.5,tail*.073+dy,-tail,tail*.22+dy*1.4);
    c.lineWidth=hash(40+i)*3+1;c.strokeStyle=`rgba(203,240,234,${.22+hash(i+24)*.5})`;c.stroke();
  }
  paint(c,'craft',-166,-135,310,305);c.restore();
}
function contactSheet(c,pictures,slots,lit){
  c.save();c.translate(slots===3?42:1398-slots*92,44);c.rotate(-.017);
  for(let i=0;i<slots;i++){
    const x=92*i, img=pictures[i];
    c.fillStyle='rgba(9,16,29,.74)';c.fillRect(x+2,4,83,67);
    c.fillStyle=img?'#fff0c7':'#101d30';c.fillRect(x,0,83,67);
    if(img){
      if(img[0]==='spray')c.drawImage(images.ground,...img.slice(1),x+5,5,73,56);
      c.drawImage(images[img[0]],...img.slice(1),x+5,5,73,56);
    }
    else {c.strokeStyle='#ffedcc80';c.lineWidth=2;c.strokeRect(x+5,5,73,56)}
    if(i===lit){line(c,x,75,x+83,75,5,'#ffbd4b')}
  }c.restore();
}
function near(c,t,ok){
  const up=ease(t,.51,.91),exposures=[.21,.32,.43];
  paint(c,'sky');paint(c,'earth',845,630-up*589,390,390);paint(c,'terrain');
  const x=182+365*t,y=330+32*Math.cos(t*3.3);
  flight(c,x,y,1.04,.08);
  if(t>.76 && ok){
    for(let i=0;i<3;i++){
      const k=span(t,.76+.043*i,.91+.043*i);
      for(let j=0;j<12;j++){
        const f=k-.006*j;if(f<=0||k>=1)continue;
        dot(c,x+112+(925-x-112)*f,y-90+(255-y+90)*f,6-j*.42,'#ffda84');
      }
    }
  }
  const photos=exposures.map((s,i)=> t>s&&(ok||t-s<.057)?['terrain',115+i*365,550,320,246]:null);
  contactSheet(c,photos,3,ok&&up>.7?Math.min(2,Math.floor(span(t,.76,.94)*3)):-1);
  flash(c,t,exposures);
}
function touch(c,t,ok){
  const fall=ease(t,0,.28), sink=42*span(t,.28,.54)+(ok?0:68*span(t,.54,.79));
  const lift=ok?ease(t,.54,.94):ease(t,.79,1);
  const dy=-160*(1-fall)+sink-lift*(ok?202:117);
  paint(c,'rocks');c.save();c.translate(0,dy);
  // Split at the elbow so only the piston below it buckles.
  c.beginPath();c.rect(0,0,W,H);c.rect(745,535,201,213);c.clip('evenodd');
  paint(c,'probe');c.restore();
  c.save();c.translate(843,509+dy);if(!ok)c.rotate(-.67*ease(t,.61,.86));
  c.drawImage(images.probe,745,516,201,222,-98,7,201,222);c.restore();
  for(let i=0;i<230;i++){
    const a=hash(i+4);const age=span(t,.28+a*.36,.6+a*.4);if(!age||age===1)continue;
    const x=843+(hash(i+2)-.5)*1040*age,y=724+33*age-Math.sin(age*Math.PI)*hash(i+7)*165;
    dot(c,x,y,1+hash(i+300)*6,['#f4bf6c','#ed9650','#42213d','#efdbad'][i%4]);
  }
  paint(c,'lip');
  c.save();c.translate(843,509+dy);
  c.font='bold 34px monospace';c.fillStyle='#fff1ca';c.lineWidth=5;c.strokeStyle='#251729';
  const grams=`${Math.round(60*span(t,.28,.54))} g`;
  c.strokeText(grams,74,10);c.fillText(grams,74,10);
  c.restore();
}
const road=[[142,494],[334,492],[392,438],[442,339],[505,251],[575,196],[686,175],[748,178],[835,204],[904,244],[1018,364],[1073,449],[1114,488]];
function drive(c,t,ok){
  paint(c,'dust');
  const route=ok?road:[...road.slice(0,2),[509,490]];
  const path=route.slice(1).map(([x,y],i)=>[x,y,Math.hypot(x-route[i][0],y-route[i][1])]);
  let d=path[0][2]*span(t,0,.37)+path.slice(1).reduce((s,p)=>s+p[2],0)*span(t,.37,ok?.94:.64);
  let [rx,ry]=route[0],angle=0;
  for(const [x,y,len] of path){
    angle=Math.atan2(y-ry,x-rx);const dx=Math.cos(angle),dy=Math.sin(angle);
    for(let j=0;j<Math.min(d,len);j+=9)for(let k of [-13,13]){
      const a=rx+j*dx-k*dy,b=ry+j*dy+k*dx;line(c,a,b+29,a+5*dx,b+29+5*dy,5,'#452239cc');
    }
    rx+=dx*Math.min(len,d);ry+=dy*Math.min(len,d);d-=len;if(d<=0)break;
  }
  c.save();c.translate(rx,ry);
  c.beginPath();c.moveTo(-52,21);c.lineTo(-125,53);c.lineTo(47,46);c.lineTo(70,25);c.fillStyle='#2b193acc';c.fill();
  c.rotate(Math.sin(angle)*.18);
  const h=146*images.rover.height/images.rover.width;
  paint(c,'rover',-73,-h/2,146,h);c.restore();
}
function ice(c,t,ok){
  paint(c,'ground');
  const power=ease(t,.47,.78)*(1-ease(t,.86,1)*.94);
  paint(c,'spray',0,780*(1-power),W,H*power);
  for(let i=0;i<420;i++){
    const s=(hash(i)+t*1.2)%1;
    const x=790+(hash(i+600)-.425)*s*945,y=760-760*Math.sin(Math.PI*s)*hash(i+1200)*power;
    dot(c,x,y,hash(i+88)*3.2+.4,i%2?'#fff4d3':'#b2dee0');
  }
  const x=190+t*450,y=417-124*t;
  flight(c,x,y,1.02,-.03);
  paint(c,'front');
  const shots=[.135,.253,.391,.728];
  const photos=shots.map((s,i)=>t<s?null:i===3?(ok?['spray',540,105,625,545]:null):['ground',i*354,315,416,320]);
  if(t>=.728&&!ok)photos[0]=['ground',905,305,402,310];
  contactSheet(c,photos,4,t>.71?(ok?3:0):t>.455? -1:shots.filter(s=>t>s).length-1);
  flash(c,t,shots);
  if(t>.441&&t<.487){
    c.fillStyle='rgba(9,19,34,.86)';c.fillRect(0,0,W,H);
    for(let i=0;i<80;i++){const y=hash(i+Math.floor(t*400))*H;line(c,0,y,W,y,1+hash(i)*4,'#96bfc92b')}
  }
}
function wind(c,t,ok){
  c.save();c.imageSmoothingEnabled=false;paint(c,'haze');
  for(let y=544;y<831;y+=8){
    const x=16+Math.floor(hash(y)*1280),w=124,dx=Math.round(4*Math.sin(y+t*34));
    c.drawImage(images.haze,Math.floor(x/4),y/4,w/4,1,x+4*dx,y,w,4);
  }
  function track(u){
    const x=ok?76+405*span(u,0,1/3)+377*span(u,1/3,2/3)+218*span(u,2/3,1):76+1272*u;
    const y=165-28*Math.sin(u*4.5)+(ok?138*ease(u,.333,.383)+116*ease(u,.667,.717):0);
    return [Math.round(x/4)*4,Math.round(y/4)*4];
  }
  for(let u=0;u<t-.018;u+=.011){const [x,y]=track(u);c.fillStyle='#d1f2e5';c.fillRect(x,y+16,5,5)}
  for(let k of [0,1/3,2/3])if(t>k+.048){const [x,y]=track(k);c.globalAlpha=.54;paint(c,'balloon',x-16,y-24,32,52)}
  c.globalAlpha=1;
  const [x,y]=track(t);paint(c,'balloon',x-36,y-60,72,120);
  if(ok&&t>.75)for(let i=0;i<90;i++){
    const dx=860+hash(i)*403,dy=286+((hash(i*3+9)+t*5)%1)*335;
    line(c,dx,dy,dx-3,dy+12,2,'#faecdb77');
  }
  c.restore();
}
function glass(c,t,ok){
  paint(c,'eclipse');const n=1+Math.floor(span(t,.09,.803)*11);
  c.save();c.globalCompositeOperation='lighter';
  for(let i=0;i<410;i++){
    const x=hash(i)*1590,y=hash(i+42)*1040-60,b=hash(i+4)**3;
    if(Math.abs(y-417)<55&&Math.abs(x-1060)<150)continue;
    for(let j=0;j<(ok?n:1);j++){
      const xx=x-(ok?j*10:0),yy=y;const r=Math.hypot(xx+164,yy-690);
      if(r<908)continue;
      c.globalAlpha=clamp((r-908)/332)*b*(ok?.87:1);
      dot(c,xx,yy,5,'#562d22');dot(c,xx,yy,2.15,'#ffebd3');
    }
  }
  for(let j=0;j<n;j++){
    const x=1060+(ok?0:10*j);
    const g=c.createRadialGradient(x,411,0,x,411,80);
    g.addColorStop(0,'rgba(255,238,228,.24)');g.addColorStop(.22,'rgba(254,202,170,.04)');g.addColorStop(1,'rgba(154,108,90,0)');
    c.globalAlpha=ok?1:.47;c.fillStyle=g;c.fillRect(x-80,331,160,160);
    dot(c,x,411,12,'rgba(255,249,217,.13)');
  }c.restore();
  if(ok&&n===12){c.save();c.globalAlpha=ease(t,.8,.85);paint(c,'note',960,200,440,300);c.restore()}
}
function sails(c,t,ok){
  paint(c,'sails');
  // Signal beads follow the seven surviving stitched threads back to the receiver.
  for(const [i,[x,y,bend]] of [[232,149,-71],[693,151,-36],[580,370,-29],[427,444,17],[925,533,7],[632,653,27],[364,735,61]].entries()){
    const u=1-((t*2.5+hash(i))%1);
    const dx=290+(x-290)*u,dy=514+(y-514)*u+Math.sin(u*Math.PI)*(bend+(y-514)*.1);
    dot(c,dx,dy,9,'#cf5134');dot(c,dx,dy,6,'#ffedb3');
  }
  if(t<.71)return;
  const reveal=ease(t,.71,.9);
  c.save();c.globalAlpha=reveal;
  paint(c,'ocean');
  for(let i=0;i<10;i++){
    if(!ok&&[1,3,8].includes(i)){c.fillStyle='#160f1d';c.fillRect(344+i*75,0,75,H)}
    else if(reveal<1){c.fillStyle=`rgba(24,14,29,${clamp(1-reveal*2+hash(i))})`;c.fillRect(344+i*75,0,75,H)}
  }c.restore();
}
const scenes=[near,touch,drive,ice,wind,glass,sails];
