// hwpx/hwp -> 쪽별 PNG (rhwp WASM + Chromium). 한글 조판의 근사치이며 최종 확인이 아님.
const fs=require('fs'),path=require('path');
let pw;try{pw=require('playwright')}catch{pw=require(require('child_process').execSync('npm root -g').toString().trim()+'/playwright')}
const [,,input,outdir,pagesArg,corePath]=process.argv;
const core=corePath||path.join(process.env.HWPX_NODE||'/tmp/hwpx_env/node','node_modules/@rhwp/core');
(async()=>{
  const b=await pw.chromium.launch();const p=await b.newPage({viewport:{width:900,height:1200}});
  const files={'/':['text/html','<html><body style="margin:0"></body></html>'],'/rhwp.js':['text/javascript',fs.readFileSync(core+'/rhwp.js')],
    '/rhwp_bg.wasm':['application/wasm',fs.readFileSync(core+'/rhwp_bg.wasm')],'/doc':['application/octet-stream',fs.readFileSync(input)]};
  await p.route('**/*',r=>{const f=files[new URL(r.request().url()).pathname];return f?r.fulfill({contentType:f[0],body:f[1]}):r.abort();});
  await p.goto('http://local.test/');
  const n=await p.evaluate(async()=>{
    const m=await import('/rhwp.js');const c=document.createElement('canvas').getContext('2d');
    window.measureTextWidth=(font,t)=>{c.font=font;return c.measureText(t).width};
    await document.fonts.ready;await m.default({module_or_path:'/rhwp_bg.wasm'});
    window.d=new m.HwpDocument(new Uint8Array(await (await fetch('/doc')).arrayBuffer()));return window.d.pageCount();});
  fs.mkdirSync(outdir,{recursive:true});
  let want=[...Array(n).keys()].map(i=>i+1);
  if(pagesArg&&pagesArg!=='all')want=pagesArg.split(',').flatMap(s=>{const [a,z]=s.split('-').map(Number);return z?Array.from({length:z-a+1},(_,i)=>a+i):[a]}).filter(i=>i>=1&&i<=n);
  for(const i of want){await p.evaluate(i=>{document.body.innerHTML=window.d.renderPageSvg(i-1)},i);
    await p.locator('svg').first().screenshot({path:`${outdir}/p${String(i).padStart(2,'0')}.png`});}
  console.log(JSON.stringify({pages:n,rendered:want.length,outdir}));await b.close();
})().catch(e=>{console.error(String(e));process.exit(1)});
