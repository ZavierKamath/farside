const $=s=>document.querySelector(s), ui=book.ui, ctx=$('#view').getContext('2d',{alpha:false});
const images={},editorRoot=$('#listing').attachShadow({mode:'open'});
const shots=[1,.61,.682,.79,1,1,.66];
let chapter=3, t=shots[chapter], fixed=true, playing=false, lastBeat=-1, lastFrame=0;
const icon=(selector,label)=>{const node=$(selector);node.setAttribute('aria-label',label);node.title=label};
function beat(){
  const resultAt=[.90,.83,.93,.767,.972,.85,.90];
  return t<.19?0:t<.46?1:t<resultAt[chapter]?2:3;
}
function clock(){
  const z=n=>('0'+n).slice(-2);
  switch(chapter){
    case 0:return z(Math.floor(t*9))+':'+z(Math.floor(t*540)%60);
    case 1:return `${(t*3.92).toFixed(2)} s`;
    case 2:return `${Math.floor(82*span(t,0,.94))} min`;
    case 3:return `${(t*6).toFixed(1)} s`;
    case 4:return `${(t*12).toFixed(1)} h`;
    case 5:return `${1+Math.floor(span(t,.09,.803)*11)} / 12`;
    case 6:return `${(4.2*span(t,0,.76)).toFixed(1)} yr`;
  }
}
function code(){
  const file=programs[chapter];
  $('#filename').textContent=file.name;
  const version=document.createElement('span');version.textContent=fixed?ui.after:ui.before;$('#filename').append(version);
  editorRoot.innerHTML=syntax+file.html[+fixed];
  lastBeat=-1;
}
function draw(){
  ctx.save();scenes[chapter](ctx,t,fixed);ctx.restore();
  const bar=$('#scrub');bar.value=Math.round(t*1000);bar.style.setProperty('--at',(t*100)+'%');
  const value=clock();$('#time').textContent=value;bar.setAttribute('aria-valuetext',value);
  const b=beat();if(b===lastBeat)return;lastBeat=b;
  const story=book.chapters[chapter];
  $('#voice').textContent=b<2?story.common[b]:story[fixed?'after':'before'][b-2];
  editorRoot.querySelector('[data-running]')?.removeAttribute('data-running');
  editorRoot.querySelector(`[data-line="${programs[chapter].lines[+fixed][b]}"]`)?.setAttribute('data-running','');
}
function updatePlay(){
  icon('#play',playing?ui.pause:ui.play);
  $('#play path').setAttribute('d',playing?'M5 3h5v18H5zM14 3h5v18h-5z':'M5 3L21 12 5 21Z');
}
let raf;
function play(on,reset=false){
  cancelAnimationFrame(raf);playing=on;
  if(reset||(playing&&t===1)){t=0;draw()}
  updatePlay();
  if(!on)return;
  lastFrame=performance.now();
  const advance=now=>{
    t=Math.min(1,t+Math.min(100,now-lastFrame)/14500);lastFrame=now;draw();
    if(t===1)play(false);else raf=requestAnimationFrame(advance);
  };
  raf=requestAnimationFrame(advance);
}
function version(after){fixed=after;$('#before').setAttribute('aria-pressed',!fixed);$('#after').setAttribute('aria-pressed',fixed);code();draw()}
function select(i){
  const story=book.chapters[i];chapter=i;t=shots[i];play(false);
  $('nav [aria-current]')?.removeAttribute('aria-current');$('nav').children[i].setAttribute('aria-current','true');
  $('#number').textContent='0'+(i+1);$('#name').textContent=story.title;$('#goal').textContent=story.goal;
  $('#view').setAttribute('aria-label',story.place+'. '+story.goal);version(fixed);
}
function layout(){
  const coding=document.body.classList.contains('coding'),small=document.body.classList.contains('small');
  $('#code').setAttribute('aria-expanded',coding);$('#code span').textContent=coding?ui.closeEditor:ui.editor;
  $('#size path').setAttribute('d',small?'M9 3H3v6M15 3h6v6M3 15v6h6m6 0h6v-6':'M3 9h6V3m6 0v6h6M9 21v-6H3m18 0h-6v6');
  icon('#size',small?ui.expand:ui.shrink);
}
function init(){
  book.chapters.forEach(({place,title},i)=>{
    const button=document.createElement('button'),thumb=document.createElement('canvas'),text=document.createElement('span');
    thumb.width=360;thumb.height=225;const c=thumb.getContext('2d');c.scale(.25,.25);scenes[i](c,shots[i],true);
    text.textContent=place;button.append(thumb,text);button.title=title;button.onclick=()=>select(i);$('nav').append(button);
  });
  $('#before').textContent=ui.before;$('#after').textContent=ui.after;
  icon('nav',ui.chapters);icon('.switch',ui.switch);icon('#restart',ui.replay);icon('#scrub',ui.seek);
  $('#code').onclick=()=>{document.body.classList.toggle('coding');layout()};
  $('#size').onclick=()=>{document.body.classList.toggle('small');layout()};
  $('#play').onclick=$('#frame').onclick=()=>play(!playing);$('#restart').onclick=()=>play(true,true);
  $('#scrub').oninput=e=>{t=+e.target.value/1000;play(false);draw()};
  $('#before').onclick=()=>version(false);$('#after').onclick=()=>version(true);
  document.addEventListener('keydown',e=>{
    if(e.metaKey||e.ctrlKey||e.altKey||e.target.tagName==='INPUT')return;
    if(e.key===' '&&e.target.tagName!=='BUTTON'){e.preventDefault();play(!playing)}
    if(e.key==='ArrowRight'||e.key==='ArrowLeft')select((chapter+(e.key==='ArrowLeft'?6:1))%7);
    if(e.key>='1'&&e.key<='7')select(+e.key-1);
    if(e.key==='c')$('#code').click();if(e.key==='r')play(true,true);
  });
  layout();select(chapter);
}
for(const [name,url] of Object.entries(assets)){
  const im=images[name]=new Image();im.decoding='sync';im.src=url;
}
window.addEventListener('load',init,{once:true});
