import {scrollProbe} from '/workspace/mini-agent-runtime/scripts/smoke-mar.mjs';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const {chromium}=createRequire(import.meta.url)(process.env.MAR_PLAYWRIGHT_MODULE);
const browser=await chromium.launch({executablePath:process.env.MAR_BROWSER_EXECUTABLE});
try {
for(const [width,height,javaScriptEnabled] of [[1200,639,true],[1200,640,true],[1200,641,true],[320,900,false],[390,844,true],[1536,864,true]]){
const p=await browser.newPage({offline:true,viewport:{width,height},javaScriptEnabled});
const url='file://'+import.meta.dirname+'/page.html';
await p.goto(url);
const target=await p.locator('.lds-toc a').first().getAttribute('href');
if(!await p.locator('.lds-toc').evaluate(el=>el.open))await p.locator('.lds-toc summary').press('Enter');
await p.locator('.lds-toc a').first().press('Enter');
for(const phase of ['toc','fragment']){
if(phase==='fragment'){await p.goto('about:blank');await p.goto(url+'#'+encodeURIComponent(target.slice(1)))}
if(javaScriptEnabled)await p.evaluate(()=>new Promise(requestAnimationFrame));
const r=await p.evaluate(scrollProbe,{target,phase});
console.log(JSON.stringify(r));assert(!r.error&&r.rect&&(phase!=='toc'||!javaScriptEnabled||r.focused));
}
if(width===1536){
await p.goto('file://'+import.meta.dirname+'/fixture.html');
assert.equal(await p.locator('main figure img').count(),2);
const r=await p.evaluate(scrollProbe);
fs.writeFileSync(import.meta.dirname+'/scroll.json',JSON.stringify(r));
console.log('fold',r.error,r.frames.length);assert(!r.error&&r.frames.every(f=>f.images.length===1));
}
await p.close();
}
}finally{await browser.close()}
