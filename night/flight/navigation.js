// Build an exposure sheet from the actual program. Each column has time
// for its particular maneuver. A gust gets its own beat after the wind.
function flightSheet(test, result, diversion) {
  const [start, wind, light, fuel, gust] = test.args, f = result?.flight;
  const branch = diversion && (f?.recovery.length || f?.diversion);
  const path = branch ? f.diversion || f.recovery : f?.path || [];
  const commands = branch ? f.diverted || f.commands : Array.isArray(result?.answer) ? result.answer : [];
  let clock=.3, total=0, spent=0, lane=start;
  const beats=[];
  if(f) for(let j=0;j<wind.length && (j<path.length || j===f.crash);j++){
    const stop=f.crash===j, cmd=commands[j], blocked=stop && j===path.length && !!f.reason;
    const entry=blocked?lane:lane+cmd, push=wind[j][entry], storm=push===9;
    const offset=blocked||storm||push==null?0:push;
    const kick=branch&&j===f.worst?gust[j]:0, end=path[j]??entry+offset+kick;
    const reason=stop? f.reason || (storm?'Storm':'Outside sky'):'';
    const scale=Math.min(1,13/wind.length+.16);
    // Vents bite immediately. Burns need time to fill the envelope. In
    // constant wind a coast keeps its speed into the next column.
    const action=blocked?.28:cmd<0?.57:cmd>0?.4:offset?.11:.33;
    const crossing=offset?.28+.11*Math.abs(offset):.13;
    const duration=scale*(action+crossing+(kick?.48:0)+(stop?.45:.16));
    if(!stop){spent+=Math.abs(cmd);if(fuel!=null)total+=light[j][end]}
    beats.push({j,lane,entry,end,cmd,offset,kick,blocked,stop,reason,storm,spent,total,at:clock,duration,
      act:action*scale,air:crossing*scale});
    lane=end;clock+=duration;
  }
  return {branch,beats,commands,path};
}

function navigateFlight(kit,c,t,age,i,test,result,diversion,art){
  const {p,rect,glint,light,stitch,key,balloon,drift,show,text,line,clamp,seed,fract,windArrow}=kit;
  const {min,max,abs,floor,round,sin,exp}=Math;
  const gold='#ffd17c',aqua='#74ffeb',hot='#ff8468',white='#fff3d3';
  const [start,wind,values,fuel,gust]=test.args, n=wind.length, lanes=wind[0].length;
  const {beats,commands,branch,path}=flightSheet(test,result,diversion);
  const last=beats.at(-1),b=beats.find(v=>age<v.at+v.duration)||last;
  const dt=b?max(0,age-b.at):0,phase=b?clamp(dt/b.duration):0;
  const here=b?.j??0,lag=phase-.5, complete=phase>=.94;
  const ground=i>=5&&test.patch!=null;
  if(ground){
    p.drawImage(art[i===5?'terrain-ground':'terrain-night'],0,0);
    if(art['terrain-mist']){p.globalAlpha=.65;p.drawImage(art['terrain-mist'],-round(30*drift(t*.23,101))-14,0,644,360);p.globalAlpha=1}
    rect(0,0,600,360,i===5?'#18082344':'#10081920');
  }
  const count=min(n,10),scroll=clamp(here+phase-5,0,n-count),dx=(ground?600:511)/count;
  const X=j=>(ground?0:57)+(j-scroll+.5)*dx,Y=k=>ground?90+k*60:75+209*k/(lanes-1);
  const height=k=>clamp(Y(k),37,328);
  // Static landmarks in the same coordinates as the readings. Weather
  // streams run vertically; gates mark the landing *after* that push.
  for(let k=0;k<lanes;k++){
    rect(0,Y(k),600,1,'#fff6c329');
    for(let j=max(0,floor(scroll));j<min(n,scroll+count+1);j++){
      const x=X(j),y=Y(k),w=wind[j][k],chosen=test.patch?.includes((k+1)*9+j);
      if(chosen){light(x,y,35,'#3bcdff',.54);for(let s of [-1,1]){rect(x+s*20,y-7,1,15,aqua);rect(x+s*19-3,y-8,6,1,aqua)}}
      if(w===9){p.drawImage(art['winds-squall'],round(x)-25,y-16,50,32);stitch(x+4,y-10,x-4,y+1,gold,2);stitch(x-4,y+1,x+4,y+1,gold,2);stitch(x+4,y+1,x-4,y+11,gold,2)}
      else if(w){windArrow(x-(i===2?0:13),y,w,t+j*.3+k,.84)}
      if(i===2&&values[j]===k){
        const color=b?.stop&&here===j&&complete?hot:aqua;
        for(const side of [-1,1]){
          stitch(x-9,y+side*22,x,y+side*14,color,3);stitch(x+1,y+side*14,x+10,y+side*22,color,3);
        }
        light(x,y,33,color,.47)
      }
      if(gust?.[j]&&k===0)windArrow(x,44,gust[j],t,.48,hot);
    }
  }
  if(branch){
    const calm=result.flight.path;
    for(let j=1;j<calm.length;j++){
      const x=X(j);if(x<0||x>665)continue;
      for(let q=0;q<1;q+=.15)rect(x-dx*(1-q),Y(calm[j-1])*(1-q)+Y(calm[j])*q,3,2,'#ffca81cc');
    }
  }
  let x=max(15,X(-1)),y=Y(start),force=0,heat=0,pulse=0;
  if(b){
    const a=clamp(dt/b.act),v=clamp((dt-b.act)/b.air),kick=clamp((dt-b.act-b.air)/(.39*b.duration/(b.act+b.air+.64)));
    const burn=key(a,[[0,0],[.16,0],[.24,.025],[.49,.44],[.73,.86],[.87,.98],[1,1]]);
    const vent=key(a,[[0,0],[.1,.038],[.49,.6],[.84,.96],[1,1]]);
    const carried=key(v,[[0,0],[.12,.05],[.55,.68],[.9,.98],[1,1]]);
    const gusted=key(kick,[[0,0],[.25,.45],[.61,1.06],[.78,1.03],[1,1]]);
    const position=b.lane+(b.entry-b.lane)*(b.cmd<0?burn:vent)+b.offset*carried+b.kick*gusted;
    y=height(position);x=max(13,X(b.j-1))+(X(b.j)-max(13,X(b.j-1)))*min(1,phase*1.1);
    if(b.cmd<0&&!b.blocked)heat=key(a,[[0,0],[.05,1],[.23,.9],[.31,.1],[.47,0]]);
    for(const beat of beats){
      if(beat.at>age)break;
      const residual=(at,strength)=>{const elapsed=age-at;if(elapsed>0&&elapsed<2.6)force+=strength*exp(-elapsed*2.95)*sin(elapsed*8)};
      if(!beat.blocked)residual(beat.at+beat.act*.34,beat.cmd*11);
      residual(beat.at+beat.act,beat.offset*16);
      residual(beat.at+beat.act+beat.air,beat.kick*48);
      if(beat.j<here||complete){
        const xx=X(beat.j),yy=height(beat.end),tint=beat.stop?hot:aqua;
        stitch(max(-75,X(beat.j-1)),Y(beat.lane),xx,yy,'#19142d',3);
        stitch(max(-75,X(beat.j-1)),Y(beat.lane),xx,yy,tint,1);
        glint(xx,yy,3,tint);
      }
    }
    if(!complete)stitch(X(here-1),Y(b.lane),x,y,aqua);
    if(b.kick&&kick>0){for(let r=0;r<13;r++){
      const q=fract(kick+r*.47),xs=x+seed(r)*60-30,ys=y+(q*70-32)*b.kick;
      p.globalAlpha=clamp((1-kick)*1.5);stitch(xs,ys,xs-4,ys+b.kick*18,white,1);
    }p.globalAlpha=1}
    if(i>=5&&!b.stop)pulse=key(phase,[[0,0],[.81,0],[.89,1],[1,0]]);
    if(b.stop&&complete){
      light(x,y,62,'#ff391b',.92);
      for(const sign of [-1,1])stitch(x-18,y+sign*18,x+18,y-sign*18,hot,3);
    }
  }
  if(ground){p.save();p.globalAlpha=.53;p.drawImage(art['cinema-shadow'],x-29,y+22,38,44);p.restore()}
  balloon(t,x,y-4,.217,heat,force*.008,force,art,pulse);
  const grad=p.createLinearGradient(0,312,0,389);grad.addColorStop(0,'#100e1c00');grad.addColorStop(.63,'#100e1cf3');grad.addColorStop(1,'#100e1c');rect(0,312,600,168,grad);
  show(c);
  for(let k=0;k<lanes;k++){
    text(c,20,Y(k)*2+8,k,gold,20);
    if(i>=5)for(let j=max(0,floor(scroll));j<min(n,scroll+count+1);j++){
      const mark=path[j]===k&&(j<here||j===here&&complete),hit=test.patch?.includes((k+1)*9+j);
      text(c,X(j)*2+12,Y(k)*2+9,values[j][k],mark?aqua:hit?gold:white,mark?27:21)
    }
  }
  const failed=b?.stop&&complete;
  const spent=complete?b?.spent:beats[here-1]?.spent,total=complete?b?.total:beats[here-1]?.total;
  const title=failed?b.reason:branch?(here<result.flight.worst?'Gust ahead':`Gust at ${result.flight.worst}`):i===6?'No gust':i===5?'Survey pass':'Pass the gates';
  const right=i===2?`${spent||0} pulses`:`${total||0} light   ·   ${fuel-(spent||0)} fuel left`;
  text(c,42,52,title,failed?hot:branch?gold:white,25,'left');text(c,1156,52,right,white,25,'right');
  const label=(n)=>n>0?'+'+n:String(n);
  let caption='';
  if(!b) caption=i===2?'Arrows show wind. Pass through each blue gate.':ground?'Gold readings include 3 light from the dark patch.':'Light is collected after the wind.';
  else if(b.blocked)caption=`Column ${here}   ·   ${b.reason}`;
  else{
    const action=['Burn','Coast','Vent'][b.cmd+1];
    caption=`${here}   ${action}  ${b.lane} → ${b.entry}`;
    if(b.storm)caption+='   ·   Storm';
    else if(b.entry>=0&&b.entry<lanes)caption+=`   Wind ${label(b.offset)} → ${b.entry+b.offset}`;
    if(b.kick)caption+=`   Gust ${label(b.kick)} → ${b.end}`;
    if(!b.stop&&i>=5)caption+=`   +${values[here][b.end]} light`;
    if(i===2&&values[here]>=0)caption+=`   Gate ${values[here]}`;
  }
  text(c,600,751,caption,failed?hot:white,26);
  // A clickable flight log. Compare gusts or return to any individual step.
  const cols=min(n,14),from=clamp(here-6,0,n-cols),gap=988/cols;
  for(let j=from;j<from+cols;j++){
    const cx=147+(j-from+.5)*gap;
    text(c,cx,819,j,j===here&&b?gold:'#bdb2c8',21);
    text(c,cx,861,['↑','–','↓'][commands[j]+1]??'·',gold,26);
    text(c,cx,904,path[j]??(j===result?.flight?.crash?'×':'·'),j===result?.flight?.crash?hot:aqua,24);
    if(j===here&&b)line(c,[[cx-gap*.32,923],[cx+gap*.32,923]],gold,3);
  }
  for(const [j,s] of ['Column','Command','Lane'].entries())text(c,35,819+j*42,s,'#d6c7bd',21,'left');
  return {from,cols,beats};
}
