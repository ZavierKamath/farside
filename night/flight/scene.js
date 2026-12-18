// The flight recorder. Positions are measured in lanes at the end of each
// column. Draw the silk and the telemetry at different resolutions.
const drawFlight=(()=>{
  const {abs,min,max,round,floor,sin,cos,exp,PI}=Math;
  const ink='#181127',paper='#fff3cd',aqua='#74ffeb',hot='#ff8c6c',amber='#ffcb60';
  const clamp=(v,a=0,b=1)=>min(b,max(a,v)), fract=x=>x-floor(x), seed=n=>fract(sin(n*239.47+2)*9943.5);
  const frame=document.createElement('canvas');frame.width=600;frame.height=480;
  const p=frame.getContext('2d');p.imageSmoothingEnabled=false;
  function rect(x,y,w,h,color){p.fillStyle=color;p.fillRect(round(x),round(y),round(w),round(h))}
  function stitch(x,y,a,b,color,w=1){const d=max(abs(x-a),abs(y-b),1);for(let i=0;i<=d;i++)rect(x+(a-x)*i/d,y+(b-y)*i/d,w,w,color)}
  function light(x,y,r,col,strength){if(strength<=0)return;const g=p.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,col);g.addColorStop(1,col+'00');p.save();p.globalAlpha*=clamp(strength);rect(x-r,y-r,2*r,2*r,g);p.restore()}
  function glint(x,y,r,col){rect(x-r,y,2*r+1,1,col);rect(x,y-r,r>4?2:1,2*r+1,col)}
  // A few unevenly spaced drawings rather than one ease on each axis.
  // Holds at the ends of each take allow a movement to finish unobtrusively.
  function key(t,poses){for(let i=1;i<poses.length;i++){
    const [at,value]=poses[i], [before,prior]=poses[i-1];
    if(t<=at)return prior+(value-prior)*clamp((t-before)/(at-before));
  }return poses.at(-1)[1]}
  const lift=[[0,0],[.08,0],[.18,.053],[.36,.4],[.51,.77],[.63,.94],[.78,.998],[.91,1.01],[1,1]];
  const push=[[0,0],[.35,0],[.42,.018],[.58,.25],[.72,.63],[.86,.91],[.96,.995],[1,1]];
  const idle=[[0,0],[1.6,0],[2.4,1],[4.45,6],[5.1,6.6],[5.34,6.4],[6.5,3],[8.4,-5],[9.2,-6],[11.1,-6],[11.65,-5.7],[13.6,-1],[14.6,0],[17,0]];
  const burn=[[0,0],[.035,.85],[.09,1],[.19,.87],[.205,.42],[.24,.1],[.32,0]];
  // Rigging follows the mass overhead. A short gust first displaces the
  // envelope, then catches the gondola. A flexible pennant transmits the tug.
  function balloon(t,x,y,scale,fire,lean,swing,art,flash){
    p.save();p.translate(round(x),round(y));p.scale(scale,scale);p.rotate(lean);
    for(const sign of [-1,1])for(const [a,b,h] of [[80,26,28],[47,62,22],[16,100,10]]){
      stitch(sign*a,b,sign*h+swing,152,ink,3);stitch(sign*a+1,b,sign*h+swing+1,152,'#ffd273');
    }
    const flutter=t*15;
    for(let i=156;i>=0;i--){
      const k=i/156,s=flutter-i*.23,j=floor(s),r=seed(j)+(seed(j+1)-seed(j))*fract(s);
      const f=(r-.5)*6+8*sin(i*.098-t*6.1)+4*cos(i*.057-t*4.6);
      const h=(1-k)*swing;
      rect(-i+h,133-(8+f)*k,2,9,ink);rect(-i+h,134-(8+f)*k,2,6,i%28<4?paper:'#f14528');
      if(i<117)rect(-i+h,139+(6-f*.78)*k,2,3,'#ffb923');
    }
    p.drawImage(art['cinema-envelope'],-104,-117);
    stitch(0,-114,0,-130,ink,4);rect(-4,-133,11,7,ink);rect(-2,-132,7,4,'#fc5531');
    const beacon=t%3.76;if(beacon<.12||(beacon>.23&&beacon<.3))glint(0,-130,7,paper);
    const flame=.09+fire*.91;
    p.save();p.globalCompositeOperation='lighter';light(0,106,68,'#ff5619',flame);light(0,126,29,'#ffee92',flame);p.restore();
    for(let i=-9;i<=9;i++){
      const h=(30-abs(i)*2.2)*flame*(.68+.45*seed(floor(t*19)+i));rect(i,132-h,2,h+3,'#ff721a');if(abs(i)<6)rect(i,135-h*.8,2,h*.8+2,paper)
    }
    rect(-17,135,36,5,ink);rect(-15,135,31,2,'#ffb132');
    p.translate(swing,169);p.rotate(-lean-swing*.005);p.drawImage(art['cinema-camera'],-50,-30);
    light(18,0,105,'#efffff',flash);if(flash>.1)glint(18,0,42*flash,'#ffffff');p.restore();
  }
  // Drift in a single direction. Mirror the cloud bank at its selvage so
  // that a travelling camera never has to reverse or jump to its first frame.
  function bank(asset,travel,y,w,h){
    const offset=round(fract(travel/(2*w))*2*w);
    for(let j=0;j<3;j++){const x=j*w-offset;if(x+w<0||x>600)continue;p.save();p.translate(j%2?x+w:x,y);if(j%2)p.scale(-1,1);p.drawImage(asset,0,0,w,h);p.restore()}
  }
  function world(i,t,travel,art){
    p.save();const scud=i===2||i===6;
    const sky=art['winds-saturn'];
    const horizon=[307,297,320,347,266,313,270][i];
    rect(0,0,600,480,'#1b1434');
    if(i===0||i===4||i===6)p.drawImage(art['cinema-orbit'],-68-travel*.014,-53+i*2,810,530);
    else p.drawImage(sky,[-65,-224,-110,-23,-60,-175,-85][i]-round(travel*.017),horizon-360);
    bank(art['winds-silk'],104+travel*.15+t*3.7,horizon-361,840,360);
    bank(art['cinema-anvils'],[390,153,45,638,244,440,58][i]+t*2.8+travel*.22,horizon-(scud?270:206),850,315);
    p.drawImage(art['cinema-valleys'],-128-travel*.055,horizon-43,858,246);
    bank(art['cinema-buttes'],[100,389,24,90,415,227,403][i]+travel*.35,horizon-45,903,266);
    bank(art['cinema-trade'],245+travel*.6+t*5,scud?191:263,960,312);
    p.fillStyle=['#f6ae5138','#ff594221','#32193c8a','#d032241c','#643d8553','#e1553f38','#171443a1'][i];p.fillRect(0,0,600,480);
    if(i>=4){for(let j=0;j<100;j++){const x=seed(j+36)*599,y=seed(j+473)*144;const a=fract(t/(8+seed(j)*22)+seed(j+65));rect(x,y,1,1,'#fff8c8ad');if(a<.037)glint(x,y,1+sin(a*85)*2,paper)}}
    if(scud){const s=(t+2.3)%14.7;const strength=key(s,[[0,0],[.08,1],[.16,0],[.34,0],[.36,.48],[.66,0],[8.1,0],[8.16,.6],[8.32,0],[14.7,0]]);light(s<4?533:122,157,224,'#dfb5ff',strength*.77)}
    for(let j=0;j<85;j++){
      const r=seed(j+982),v=fract(seed(j+45)+t*(.07+r*.16)+travel/740),x=663-v*750,y=8+seed(j+285)*340;
      p.globalAlpha=(.24+.35*r)*clamp(v*9)*clamp((1-v)*9);
      if(i===2)stitch(x,y,x-4,y+9,'#bab0e1');else rect(x,y,1+14*r**4,1,j%3?paper:'#ffa844');
    }
    p.globalAlpha=1;
    const shade=p.createLinearGradient(0,300,0,471);shade.addColorStop(0,'#170c2400');shade.addColorStop(.5,'#100d27cb');shade.addColorStop(1,'#0b0919fc');rect(0,300,600,180,shade);p.restore();
  }
  function text(c,x,y,msg,col=paper,size=23,align='center'){
    c.font=`${size}px Code`;c.textAlign=align;c.lineWidth=6;c.lineJoin='round';c.strokeStyle='#150c20c4';c.strokeText(msg,x,y);c.fillStyle=col;c.fillText(msg,x,y);
  }
  function line(c,points,color,width=2){c.strokeStyle=color;c.lineWidth=width;c.beginPath();for(const [x,y] of points)c.lineTo(x,y);c.stroke()}
  function draw(c,t,age,i,test,result,diversion,art){
    const args=test.args, answer=result?.answer,seq=Array.isArray(answer)?answer:[], has=answer!=null,grade=result?.pass?aqua:hot;
    const playback=result?.flight,nav=i===2||i>=5, branch=diversion&&playback?.recovery?.length>0;
    const path=branch?playback.recovery:playback?.path||[],commands=branch?playback.commands:seq;
    const lanes=nav?args[1][0].length:i===0?args[2].length:3;
    const start=nav||i===0?args[0]:1, n=nav?args[1].length:1;
    const Y=lane=>110+clamp(lane,0,lanes-1)*175/max(1,lanes-1);
    const step=clamp(8/n,.23,1.6), now=has?max(0,age-.38):0, u=nav?min(path.length,now/step):0;
    const travel=nav?u*58:has?clamp(now/4)*112:0;
    world(i,t,travel,art);
    let x=nav?120+min(152,15*u):[212,236,0,234,144,0,0][i], y=Y(start),scale=nav?.415:i===4?.61:i===3?.93:.69;
    let fire=0,swing=0,lean=0,flash=0;
    let event='',readout='',col=paper;
    // A burn leads the actual rise. The bag coasts after shutoff; the
    // suspension responds to the acceleration, not to a global phase.
    function beat(a,b,cmd,z,seconds,drift=0){
      if(z<0)return;
      const moved=clamp(a+cmd,0,lanes-1);
      y+=(Y(moved)-Y(a))*key(z,lift)+(Y(b-drift)-Y(moved))*key(z,push)+(Y(b)-Y(b-drift))*key(z,[[0,0],[.68,0],[.77,.25],[.92,.93],[1,1]]);
      if(cmd<0)fire+=key(z,burn);
      const tail=seconds*(z-.43);
      if(tail>0&&tail<4){const kick=(b-a)*6+drift*9-cmd*4;const residual=kick*exp(-tail*1.67)*sin(tail*6.8);swing+=residual;lean+=residual*.005}
    }
    if(nav){
      const jolt=branch?playback.worst:-1;
      for(let j=0;j<path.length;j++)beat(j?path[j-1]:start,path[j],commands[j],now/step-j,step,j===jolt?args[4][j]:0);
      const mapX=j=>x+(j+1-u)*93;
      for(let j=0;j<n;j++){
        const a=mapX(j);if(a< -40||a>650)continue;
        for(let k=0;k<lanes;k++){
          if(args[1][j][k]===9){const b=Y(k);p.drawImage(art['winds-squall'],round(a)-36,round(b)-22);stitch(a+4,b-9,a-4,b+2,amber,3);stitch(a-4,b+2,a+3,b+2,amber,3);stitch(a+3,b+2,a-4,b+12,amber,3)}
          if(i===2&&args[2][j]===k){const b=Y(k);for(const s of [-1,1]){stitch(a-8,b+s*20,a,b+s*13,aqua,3);stitch(a,b+s*13,a+8,b+s*20,aqua,3)}light(a,b,31,'#45ffe6',.52)}
        }
        if(j===jolt){const f=clamp(1-abs(j+.85-now/step)*2);light(a,Y(path[j]),103,'#fff8cb',f);for(let r=0;r<8;r++)stitch(a-34+r*7,Y(path[j])-args[4][j]*46,a-47+r*7,Y(path[j])-args[4][j]*18,'#ffe49f95')}
      }
      if(i>=5&&path.length)flash=.71*key(fract(now/step),[[0,0],[.79,0],[.94,1],[1,0]])*clamp(path.length+.06-now/step);
      const at=clamp(floor(u),0,n-1),fail=playback?.crash;
      event=fail!=null&&u>=fail?`Stopped at ${fail}`:branch&&u>=jolt+.7?`Gust at ${jolt}  ·  recovery`:i===2?'Pass the gates':branch?'Gust ahead':i===6?'No gust':'Survey pass';
      if(!has)event=i===2?'Pass the gates':'Waiting for commands';
      if(i===2)readout=has?`${playback?.score??'–'} pulses   ·   best ${test.score}`:`${n} columns`;
      else {
        const points=path.reduce((s,v,j)=>s+args[2][j][v],0);
        readout=`${has?points+' light   ·   ':''}${args[3]-commands.slice(0,Math.ceil(u)).reduce((s,v)=>s+abs(v),0)} fuel`;
      }
      if(fail!=null)col=hot;
    }else if(i===0){
      const [lane,cmd,wind]=args, landing=Number.isInteger(answer)?answer:lane;
      if(has&&landing>=0)beat(lane,landing,cmd,now/2.65,2.65);
      const entry=lane+cmd;
      event=(cmd===-1?'Burn':cmd===1?'Vent':'Coast')+` from ${lane}`;
      readout=has?`Returned ${answer}   ·   expected ${test.expected}`:`${lanes} lanes`;
      if(has)col=grade;
      for(let j=0;j<lanes;j++){
        const a=449,b=Y(j);if(j===entry)light(a,b,50,'#ffcb64',.36);
        if(wind[j]===9){p.drawImage(art['winds-squall'],a-36,b-22);continue}
        const d=Math.sign(wind[j]),end=b+17*d;
        if(d){stitch(a,b-d*15,a,end,paper,2);for(const s of [-1,1])stitch(a,end,a+7*s,end-9*d,paper,2)}else stitch(a-12,b,a+12,b,paper,2);
      }
    }else if(i===1){
      const j=clamp(floor(now*1.5),0,args[0]-1);event='Wind along one lane';readout=`${args[1].length} fronts`;
      if(has){for(let k=0;k<min(seq.length,24);k++)y+=clamp(seq[k],-2,2)*13*key(now*1.5-k,push);y=clamp(y,103,291);readout=`Column ${j}   ·   ${seq[j]??'–'}`}
    }else if(i===3){
      event='Camera tilt';readout=`Spread limit  ${args[1]}`;
      const a=args[0],index=clamp(now*1.75,0,a.length-1),j=floor(index),v=a[j]+(a[min(j+1,a.length-1)]-a[j])*fract(index);
      swing+=clamp(v-a[0],-10,10)*2;
      if(seq.length===2){event=`Shutter  ${seq[0]} to ${seq[1]}`;flash=key(now-seq[1]/1.75,[[0,0],[.04,1],[.3,0]])}
    }else {event='Ground scan';readout=has?`${seq.length} pixels`:'Dark returns';y=168}
    const flightTime=t%17, thermal=key(flightTime,idle);
    const impulse=key((t+.16)%17,burn)+.48*key((t+12.3)%17,burn);
    if(!has||now>step*path.length+3.6)fire+=impulse*.6;
    const delayed=key((flightTime+16.63)%17,idle);
    balloon(t,x,y+thermal,scale,fire,lean+(thermal-delayed)*.006,swing+2*(delayed-thermal),art,flash);
    c.save();c.imageSmoothingEnabled=false;c.drawImage(frame,0,0,1200,960);
    text(c,42,55,event,col,26,'left');text(c,1156,55,readout,paper,24,'right');
    if(i===0){
      for(let j=0;j<lanes;j++){
        const b=2*Y(j),a=args[2][j];text(c,782,b+8,`Lane ${j}`,j===start+args[1]?amber:paper,24,'right');text(c,990,b+8,a===9?'Storm':a>0?'+'+a:a,paper,26);
      }
      const e=start+args[1],wind=args[2][e];
      const signed=n=>n<0?'− '+abs(n):'+ '+n;
      text(c,64,830,`Start ${start}   ${signed(args[1])}   →   ${e}`,paper,31,'left');
      text(c,64,896,wind==null?'Outside the sky':wind===9?'Storm in this lane':`Wind at ${e}   ${signed(wind)}`,amber,29,'left');
      if(has)text(c,1118,873,answer===-1?'Lost':`Lane ${answer}`,grade,38,'right');
    }
    if(i===1||i===3){
      const values=i===1?test.expected:args[0],m=values.length;
      const count=min(m,28),X=j=>72+1050*(j+.5)/count;
      const delta=i===1?2:max(1,max(...values)-min(...values)),mid=i===1?0:(min(...values)+max(...values))/2;
      const Y=v=>838-clamp((v-mid)/delta,-1,1)*(i===1?58:133);
      if(i===1){line(c,[[68,838],[1130,838]],'#fff4ce88');for(let j=0;j<count;j++){
        const v=seq[j],yy=Y(v??0);if(v!=null)line(c,[[X(j),838],[X(j),yy]],v===values[j]?aqua:hot,min(14,630/count));
        if(has&&v!==values[j])line(c,[[X(j)-10,Y(values[j])],[X(j)+10,Y(values[j])]],paper,3);
        text(c,X(j),yy+(v<0?26:-15),v??'·',has?paper:amber,22);text(c,X(j),945,j,'#f2d1a3',19)
      }
      if(args[1].length<=7)args[1].forEach(([a,b,v],j)=>{const y=676+j*19;if(a<count){line(c,[[X(a)-16,y],[X(min(b,count-1))+16,y]],v>0?amber:aqua,4);text(c,X(a)-24,y+6,v>0?'+'+v:v,paper,18,'right')}});
      }else{
        if(seq.length===2){const [a,b]=seq;c.fillStyle='#6deada25';c.fillRect(X(a)-12,731,X(b)-X(a)+24,204);line(c,[[X(a),734],[X(b),734]],grade,5)}
        const pts=values.slice(0,count).map((v,j)=>[X(j),Y(v)]);line(c,pts,paper,3);
        pts.forEach(([x,y],j)=>{text(c,x,y-12,values[j],paper,21);text(c,x,936,j,amber,19)});
        const needle=X(min(count-1,now*1.75));line(c,[[needle,706],[needle,915]],aqua,2)
      }
      if(count<m)text(c,1144,656,`First ${count} / ${m}`,paper,20,'right');
    }
    if(i===4){
      const image=args[0],h=image.length,w=image[0].length,d=min(66,Math.floor(548/w),Math.floor(527/h)),x=856-w*d/2,y=389-h*d/2;
      const chosen=new Set(seq), expected=new Set(test.expected);
      c.fillStyle='#160f28d0';c.fillRect(x-13,y-13,w*d+26,h*d+26);
      image.forEach((row,r)=>row.forEach((v,j)=>{
        const idx=r*w+j,lit=chosen.has(idx),xx=x+d*j,yy=y+d*r;
        c.fillStyle=lit?expected.has(idx)?aqua:hot:v?'#292241':`hsl(${22+seed(idx)*16},66%,${59+seed(idx+12)*18}%)`;
        c.fillRect(xx,yy,d-1,d-1);
        if(d>38){c.fillStyle=v&&!lit?paper:ink;c.font='20px Code';c.textAlign='center';c.fillText(idx,xx+d/2,yy+d/2+6)}
      }));
      text(c,60,834,'Dark pixels connect along an edge.',paper,28,'left');text(c,60,898,has?`Marked ${seq.length}   ·   expected ${test.expected.length}`:`${w} across   ×   ${h} down`,has?grade:amber,28,'left');
    }
    if(nav){
      const dx=1020/n,X=j=>120+(j+.5)*dx,Z=k=>735+k*151/(lanes-1);
      for(let k=0;k<lanes;k++){text(c,60,Z(k)+8,k,paper,21);line(c,[[95,Z(k)],[1140,Z(k)]],'#fff3d439',1)}
      for(let j=0;j<n;j++){
        if(n<=18){text(c,X(j),698,j,paper,20);text(c,X(j),938,commands[j]==null?'·':['↑','–','↓'][commands[j]+1]||'?',amber,27)}
        for(let k=0;k<lanes;k++){
          if(i===2&&args[2][j]===k)text(c,X(j),Z(k)+8,'◇',aqua,34);
          else if(args[1][j][k]===9)text(c,X(j),Z(k)+7,'×',hot,22);
          else if(i>=5&&n<=16)text(c,X(j),Z(k)+7,args[2][j][k],paper,19);
        }
      }
      const route=(cells,color,w)=>{const pts=cells.map((v,j)=>[X(j),Z(v)]);line(c,[[95,Z(start)],...pts],color,w);for(const [x,y] of pts){c.beginPath();c.arc(x,y,n>24?3:17,0,2*PI);c.strokeStyle=color;c.lineWidth=2;c.stroke()}};
      if(branch)route(playback.path,'#ffda9ba0',2);
      route(path,playback?.crash!=null?hot:aqua,3);
      if(has){const mark=clamp(u-.5,0,n-.5);line(c,[[X(mark-.5),714],[X(mark-.5),911]],amber,2)}
      if(branch)text(c,X(playback.worst),663,'Gust',hot,22);
    }
    c.restore();
  }
  return draw;
})();
