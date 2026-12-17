// node build.mjs [path to node_modules]. Requires @pierre/diffs 1.2.10.
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
import samples from './programs.mjs';
process.chdir(fileURLToPath(new URL('.', import.meta.url)));
const {preloadFile}=await import(process.argv[2]?process.argv[2]+'/@pierre/diffs/dist/ssr/index.js':'@pierre/diffs/ssr');
const text=f=>fs.readFileSync(f,'utf8');
const book=JSON.parse(text('voice.json'));
let syntax;
const programs=[];
for(const [name,oldLines,before,newLines,after] of samples){
  const html=[];
  for(const contents of [before,after]){
    const {prerenderedHTML}=await preloadFile({file:{name,contents},options:{theme:'github-dark',themeType:'dark',disableFileHeader:true,overflow:'wrap'}});
    const split=prerenderedHTML.indexOf('<pre ');
    syntax=prerenderedHTML.slice(0,split)+`<style>:host{background:#202124;--diffs-bg:#202124;--diffs-fg-number:#909398} [data-running]{background:#40392c} [data-line]{line-height:1.75}</style>`;
    html.push(prerenderedHTML.slice(split));
  }
  programs.push({name,html,lines:[oldLines,newLines]});
}
const paths={sky:'moon/sky',terrain:'moon/terrain',earth:'moon/earth',rocks:'rock/bg',probe:'rock/probe',lip:'rock/fg',dust:'dust/bg',rover:'dust/rover'};
for(const name of ['balloon','craft','eclipse','front','ground','haze','note','ocean','sails','spray'])paths[name]='art/'+name;
const assets={};
for(const [name,file] of Object.entries(paths)){
  assets[name]='data:image/webp;base64,'+fs.readFileSync(file+'.webp').toString('base64');
}
const data=`const {assets,syntax,book,programs}=${JSON.stringify({assets,syntax,book,programs}).replaceAll('<','\\u003c')};`;
const page=text('player.html').replace('/*DATA*/',()=>data).replace('/*ART*/',()=>text('scenes.js')).replace('/*PLAYER*/',()=>text('player.js'));
fs.writeFileSync('assembled.html',page);
// A thread embeds the panel on the reader's own background, without viewport sizing.
const inlineCSS=`<style>html,body,.lavish-page{background:transparent;min-height:0;width:100%;margin:0;padding:0;display:block;color:var(--foreground)}:root{--paper:var(--foreground);--quiet:color-mix(in srgb,var(--foreground) 72%,var(--background));--fine:var(--border);--gold:light-dark(#9e5516,#ffca75);color-scheme:light dark}body.coding main{width:100%}#buffer{color:#f4eedf}#time{color:var(--foreground)}button:hover{color:var(--foreground)}nav{border-color:var(--border)}nav canvas{opacity:.87}</style>`;
fs.writeFileSync(process.env.FAR_INLINE || 'thread.html',page.replaceAll('100dvh','840px').replace('<link rel="stylesheet" href="./lavish-remotion.css">','<style>*{box-sizing:border-box}body{margin:0}button{border-radius:0}canvas{max-width:100%}</style>').replace('</head>',inlineCSS+'</head>'));
