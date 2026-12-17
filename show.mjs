import {readFileSync as read,writeFileSync as write,existsSync,mkdirSync} from 'node:fs';
import {execFileSync as exec} from 'node:child_process';
const test=process.argv.includes('--test');
const dir=test?'.trial':'exhibit';mkdirSync(dir,{recursive:true});
const escape=s=>s.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const collection=[];
for (const [letter,model] of [['a','Astra 6.3'],['o','Opus 5.5']]){
 const src='studio-'+letter;
 const notes=test?Array.from({length:5},(_,i)=>({title:`Proof ${i+1}`,caption:'A short line about the scene and what it depicts.',url:'https://example.org',source:'Reference',influence:'This is a placeholder.'})):JSON.parse(read(src+'/notes.json','utf8'));
 if(notes.length!==5)throw Error('Expected five directions');
 notes.forEach(({title,caption,source,url,influence},i)=>{
 const tag=letter.toUpperCase()+(i+1),file=test?'art/'+(letter==='a'?'astra':'opus')+(i%3+1)+'.webp':['png','webp'].map(ext=>`${src}/${i+1}.${ext}`).find(p=>existsSync(p));
 if(!file||![title,caption,source,url,influence].every(x=>typeof x==='string'&&x.length))throw Error('Check '+tag);
 const out=dir+'/'+tag;
 exec('magick',[file,'-strip','-quality','94',out+'.webp']);
 exec('magick',[file,'-resize','570x','-strip','-quality','76',out+'-small.webp']);
 collection.push({tag,model,title,caption,source,url,influence});
 });
}
const css=read('far-side/remotion.css','utf8');
const page=read('exposure.html','utf8');
const order=(process.env.PAIRS||'0011223344').match(/../g).flatMap(([a,o])=>[collection[+a],collection[5+Number(o)]]);
function render(item,compact){const {tag,title,caption,source,url,influence}=item;const img=compact?'data:image/webp;base64,'+read(`${dir}/${tag}-small.webp`).toString('base64'):tag+'.webp';return `<figure id="${tag}"><button class="frame" aria-label="Enlarge ${tag}: ${escape(title)}"><img src="${img}" width="1440" height="900" alt="${escape(caption)}"></button><figcaption><span class="number">${tag}</span> <span class="name">${escape(title)}</span>${compact?'':`<p>${escape(caption)}</p><details><summary>Reference</summary><p><a href="${escape(url)}" target="_blank" rel="noopener">${escape(source)}</a>. ${escape(influence)}</p></details>`}</figcaption></figure>`}
const build=compact=>page.replace('/*base*/',compact?'':css).replace('<!--plates-->',()=>order.map(item=>render(item,compact)).join('')).replace('class="book"',compact?'class="proof"':'class="book"');
write(dir+'/index.html',build(false));write(dir+'/proof.html',build(true));
console.log('Proof size',read(dir+'/proof.html').length);
